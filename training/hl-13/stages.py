"""Stage continuation experiments. Compare to archived HL-12 on identical entries."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from results import read,store,sha
from array import array
import os,gzip,subprocess as sp,sys
args=read('parent.json')['args']
old=Path('../hl-12')
def env(**extra):
    e=dict(os.environ)
    for k in [*('FORECAST'+str(i) for i in range(1,5)),'LOG','STARTS','CLOCKS','BRIDGE','CLIMB','ARRIVALS','MODEL','FINISH','LLVM_PROFILE_FILE',*('PART'+str(i) for i in range(5)),*('PATCH'+str(i) for i in range(1,5))]:e.pop(k,None)
    e.update(extra)
    return e
def tune(params):
    a=args.copy()
    for k,v in params.items():a[int(k)]=str(v)
    return a
variants={'short':(.76,0,0,0),'long':(0,.62,0,0),'relative':(0,0,1.25,0),'blend':(0,.3,0,1.55)}
def file(i,k):
    return old/f'part-{i}.dat' if k=='base' else Path(f'work/{i}-{k}.dat')
def make(i,k):
    changes=variants[k]
    buf=array('f',(old/f'part-{i}.dat').read_bytes())
    for j,weight in enumerate(changes):
        if not weight:continue
        p=Path(f'work/delta-{i}-{j}.dat')
        assert sha(p)==read('training.json')[str(i)][str(j)]
        adjustment=array('f',p.read_bytes())
        for ix in range(len(buf)):buf[ix]+=adjustment[ix%len(adjustment)]*weight
    file(i,k).write_bytes(buf.tobytes())
def reference():
    from checks.analysis import binary,mark
    binary()
    raw=Path('work/screen.txt').read_bytes().splitlines(True)
    assert sha('work/screen.txt')==read('inputs.json')['screen']['raw']
    marks,_=mark(raw)
    ref={i:[] for i in range(1,5)}
    for rec,r in zip(raw,marks):
        u,h=map(int,rec.split()[:2])
        if h>=13:ref[1].append([u,int(h>=14)])
        for i in (2,3,4):
            if r[i-2] and r[i-2]!=r[i-1]:ref[i].append([u,int(r[i-1]>0)])
    store('work/ref.json',ref)
    return ref
def job(spec):
    phase,tag,name,offset,n,model,opts,exe=spec
    d=Path('experiments')/tag
    d.mkdir(exist_ok=True)
    key=f'{phase}-{name}-{offset}'
    target=d/(key+'.json');archive=d/(key+'.txt.gz')
    tmp=Path('work')/(tag+'-'+key+'.txt')
    mode=opts.get('forecast','21,21,1,1,0')
    cmd=[exe,str(n),str(offset),*tune({k:v for k,v in opts.items() if k!='forecast'})]
    inp=dict(cmd=cmd,binary=sha(exe),table=sha(file(phase,model)),model=model,phase=phase,source=read('inputs.json')['screen']['raw'])
    if 'forecast' in opts:inp['forecast']=mode
    if target.exists():
        saved=read(target)
        assert saved['input']==inp and sha(archive)==saved['sha']
        return saved['metrics']
    with open('work/screen.txt','rb') as source:
        outcome=sp.run(cmd,stdin=source,capture_output=True,text=True,check=True,env=env(ARRIVALS=str(phase),LOG=str(tmp),**{'PART'+str(phase):str(file(phase,model)), 'FORECAST'+str(phase):mode}))
    assert not outcome.stderr
    metrics={k:(float(v) if k in ('cpu','us') else int(v)) for k,v in (s.split('=') for s in outcome.stdout.split())}
    data=tmp.read_bytes()
    results=[list(map(int,r.split()[:2])) for r in data.splitlines()]
    ref=read('work/ref.json')[str(phase)][offset:offset+n]
    assert len(results)==n==len(ref) and [r[0] for r in results]==[r[0] for r in ref]
    assert sum(r[1] for r in results)==metrics['wins']
    metrics.update(old=sum(r[1] for r in ref),plus=sum(b>y for (_,b),(_,y) in zip(results,ref)),minus=sum(b<y for (_,b),(_,y) in zip(results,ref)))
    with gzip.open(archive,'wb',compresslevel=3) as f:f.write(data)
    store(target,dict(input=inp,metrics=metrics,sha=sha(archive)))
    tmp.unlink()
    return metrics
def series(tag,setup,exe='../hl-12/bin/opt'):
    jobs=[]
    for i,(offset,n,options) in sorted(setup.items(),reverse=True):
        for start in range(offset,offset+n,128):
            for label,(model,opts) in options.items():
                jobs.append((i,tag,label,start,min(offset+n-start,128),model,opts,exe))
    with ThreadPoolExecutor(16) as pool:
        values=list(pool.map(job,jobs))
    table={}
    for (i,_,label,*_),m in zip(jobs,values):
        item=table.setdefault(str(i),{}).setdefault(label,{k:0 for k in m if k!='us'})
        for k in item:item[k]+=m[k]
    for i,v in table.items():
        for row in v.values():row['us']=row['cpu']*1e6/row['steps']
        print(tag,i,[(k,r['wins'],r['old'],round(r['us'])) for k,r in v.items()],flush=True)
    store(f'experiments/{tag}.json',table)
    return table
def screen():
    assert sha(old/'bin/opt')==read('parent.json')['program']
    for f in old.glob('*.dat'):assert sha(f)==sha(f.name)
    print('entries',[(k,len(x),sum(b for _,b in x)) for k,x in reference().items()],flush=True)
    for i in range(1,5):
        for k in variants:make(i,k)
    sizes=[0,640,640,512,512]
    table=series('screen',{i:(0,sizes[i],{k:(k,{}) for k in variants}) for i in range(1,5)})
    options={}
    for i,rows in table.items():
        best=sorted(rows,key=lambda k:rows[k]['wins'],reverse=True)[:2]
        options[int(i)]=(sizes[int(i)],896 if i!='4' else 768,{k:(k,{}) for k in best if rows[k]['wins']>=rows[k]['old']-4})
    series('retest',{i:o for i,o in options.items() if o[2]})
if __name__=='__main__':screen()
