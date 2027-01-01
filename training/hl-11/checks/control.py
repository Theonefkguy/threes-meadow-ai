"""Matched counterfactuals on the same 2048 starts. Replay identical prefixes and recompute the suffix."""
import gzip,sys,math,statistics,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from screen import run
from results import sha,read,store,score
d=Path('formal')
match=Path('matched')
match.mkdir(exist_ok=True)
assert __debug__
s=read('selection.json')
mode=int(s['args'][-1])
trial.verify_freeze(d,False)
for name,h in read(d/'verified.json')['files'].items():assert sha(d/name)==h
live=b''.join(gzip.open(d/(k+'.txt.gz')).read() for k in 'ab')
rows=live.splitlines(True)
assert len(rows)==2048
Path('work/live.txt').write_bytes(live)
raw=Path('work/stages.cpp').read_text()
key='        mark[5]=(mx==15);'
assert raw.count(key)==1
raw=raw.replace(key,key+'''
        cout<<seed;
        for(bool v:mark)cout<<" "<<int(v);
        cout<<"\\n";''')
Path('work/mark.cpp').write_text(raw)
sp.run(['clang++','-std=c++20','-O3','work/mark.cpp','-o','work/mark'],check=True)
def seeds(rows):return [int(x.split()[0]) for x in rows]
def evaluate(rows):
    lines=sp.check_output(['work/mark'],input=b''.join(rows)).splitlines()
    obs=[list(map(int,x.split())) for x in lines[:-1]]
    assert [x[0] for x in obs]==seeds(rows)
    totals=list(map(int,lines[-1].split()))
    assert totals[:6]==[sum(x) for x in list(zip(*obs))[1:]]
    assert totals[6]==2048
    return obs
factual=evaluate(rows)
indices=[i for i,x in enumerate(factual) if x[3]]
assert len(indices)==read('stages.json')['hl11']['rebuild1536After3072']
def describe(x,y):
    a=[j-i for i,j in zip(x,y)]
    u=a.count(1);v=a.count(-1)
    mean=statistics.mean(a)
    w=1.96*statistics.stdev(a)/math.sqrt(len(a))
    p=min(1.,2*sum(math.comb(u+v,k) for k in range(min(u,v)+1))/2**(u+v))
    return dict(n=len(a),control=sum(x),new=sum(y),onlyControl=v,onlyNew=u,gain=mean,ci=[mean-w,mean+w],mcnemarExact=p)
def compare(old):
    return dict(stage=describe([old[i][4] for i in indices],[factual[i][4] for i in indices]),
        wins=describe([x[6] for x in old],[x[6] for x in factual]))
summary={}
for i in sorted({0,mode}):
    path=Path('experiments/control')/('base-'+str(i)+'.txt.gz')
    info=path.with_name(path.name.split('.')[0]+'.json')
    if not info.exists():
        trial.verify_freeze(d)
        run('control','base',i,'live')
    ver=read(info)
    assert ver['archive']==sha(path) and ver['spec']['weights']==sha('climb.dat')
    assert ver['spec']['program']==read(d/'freeze.json')['binary']
    assert ver['spec']['cmd']==['bin/opt','2048','0',*trial.args[:-1],str(i)]
    assert ver['spec']['input']==sha('work/live.txt')
    counter=gzip.open(path).read().splitlines(True)
    assert seeds(counter)==seeds([rows[j] for j in indices])
    rebuilt=rows.copy()
    for j,r in zip(indices,counter):rebuilt[j]=r
    obs=evaluate(rebuilt)
    assert all(x[:4]==y[:4] for x,y in zip(obs,factual))
    summary[str(i)]=dict(**compare(obs),archive=sha(path),manifest=sha(info))
    print(i,summary[str(i)]['stage'],summary[str(i)]['wins'])
p=match/'results.json'
record=dict(formal=sha(d/'verified.json'),mode=mode,comparisons=summary)
if p.exists():assert read(p)==record
else:store(p,record)
