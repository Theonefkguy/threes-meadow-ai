"""Score full games and replay all actions with the independent board."""
from pathlib import Path
import math,statistics,gzip,hashlib,json,subprocess as sp
from replay import replay

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def store(p,v):
    p=Path(p)
    part=p.with_suffix('.part')
    part.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
    part.replace(p)
def wilson(w,n):
    z=1.95996398454
    if not n:return [0,1]
    p=w/n;a=(p+z*z/(2*n))/(1+z*z/n)
    b=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [a-b,a+b]
def score(board):
    return sum(3**(v-2) for i in range(16) if (v:=(board>>(4*i))&15)>=3)
def summarize(rows,times,threshold=None):
    size=len(rows);lengths=[len(r[-1]) for r in rows]
    tops=[int(r[1]) for r in rows]
    steps=sum(lengths);wins=tops.count(15);halves=sum(t>=14 for t in tops)
    points=sum(score(int(r[2])) for r in rows)
    late=sum(len(r[-1])-int(r[3]) for r in rows if int(r[3])>=0)
    seconds=sum(t[0] for t in times);end=sum(t[1] for t in times)
    us=seconds*1e6/steps
    blocks=[sum(lengths[i:i+64]) for i in range(0,size,64)]
    assert len(blocks)==len(times) and len({r[0] for r in rows})==size
    se=statistics.stdev(t[0]*1e6-u*us for t,u in zip(times,blocks))*math.sqrt(len(blocks))/steps
    out=dict(games=size,steps=steps,cpuSeconds=seconds,meanMicroseconds=us,
        microsecondsCI=[us-1.96*se,us+1.96*se],hits1536=sum(x>=12 for x in tops),
        hits3072=sum(x>=13 for x in tops),hits6144=halves,hits12288=wins,rate=wins/size,
        wilson95=wilson(wins,size),conditionalRate=wins/max(halves,1),conditional95=wilson(wins,halves),
        totalScore=points,meanScore=points/size,lateSteps=late,lateCpu=end,lateUs=end*1e6/max(1,late),
        earlyUs=(seconds-end)*1e6/(steps-late))
    if threshold is not None:out.update(thresholdPercent=threshold,target=(100*wins>=threshold*size and us<=100))
    return out
def unpack(path,clock,seeds,threshold=None,python=False,exe='bin/audit'):
    raw=gzip.open(path,'rb').read()
    rows=[l.split() for l in raw.decode().splitlines()]
    assert [int(r[0]) for r in rows]==seeds
    tick,*ticks=map(int,Path(clock).read_text().split())
    times=[(a/tick,b/tick) for a,b in zip(ticks[::2],ticks[1::2])]
    assert all(0<=b<a for a,b in times) and len(ticks)*32==len(rows)
    v=summarize(rows,times,threshold)
    assert list(map(int,sp.check_output([exe],input=raw).split()))==[v[k] for k in ('games','steps','hits1536','hits3072','hits6144','hits12288','lateSteps','totalScore')]
    if python:
        sample=Path('work/sample.txt')
        sample.write_text(''.join(' '.join(x)+'\n' for x in rows[::256]))
        replay(sample)
    return rows,times,v
