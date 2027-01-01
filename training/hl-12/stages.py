from pathlib import Path
import sys,os,json,gzip,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from combine import variants,path
from results import sha,store,read
args=read('parent.json')['args']
def env(**extra):
    e=dict(os.environ)
    for k in ['LOG','STARTS','CLOCKS','BRIDGE','CLIMB','ARRIVALS','MODEL','FINISH','LLVM_PROFILE_FILE',*('PART'+str(i) for i in range(5)),*('PATCH'+str(i) for i in range(1,5))]:e.pop(k,None)
    e.update(extra)
    return e
def parallel(tasks,n=16):
    with ThreadPoolExecutor(n) as pool:return list(pool.map(lambda f:f(),tasks))
def result(tag,i,name):
    return read(f'experiments/{tag}/{i}-{name}.json')['metrics']
def check(tag,i,name,src,offset,n,params=None):
    d=Path('experiments')/tag;d.mkdir(exist_ok=True)
    st=f'{i}-{name}'
    f=d/(st+'.json');z=d/(st+'.txt.gz')
    log=Path('work')/(tag+'-'+st+'.txt')
    weight=path(i,name.split('_')[0])
    cmd=['bin/opt',str(n),str(offset),*(params or args)]
    spec=dict(source=src,cmd=cmd,program=sha(cmd[0]),weights=sha(weight),stage=i,variant=name)
    if f.exists():
        old=read(f);assert old['spec']==spec and old['archive']==sha(z)
        return old['metrics']
    e=env(LOG=str(log),ARRIVALS=str(i),**{'PART'+str(i):str(weight)})
    with open('work/'+src+'.txt','rb') as inp:
        r=sp.run(cmd,stdin=inp,text=True,env=e,check=True,capture_output=True)
    assert not r.stderr
    a=dict(x.split('=') for x in r.stdout.split())
    m={k:(float(v) if k in ('cpu','us') else int(v)) for k,v in a.items()}
    raw=log.read_bytes()
    rows=[r.split() for r in raw.splitlines()]
    assert len(rows)==m['games']==n and sum(int(r[1]) for r in rows)==m['wins']
    assert sum(len(r[3]) for r in rows if len(r)>3)==m['steps']
    if name=='old' and src=='screen' and not params:assert m['changed']==0,(i,m)
    with gzip.open(z,'wb') as fp:fp.write(raw)
    store(f,dict(spec=spec,metrics=m,archive=sha(z)))
    return m
def shortlist(i):
    return ['old']+sorted([k for k in variants if k!='old'],key=lambda name:(-result('screen',i,name)['wins'],result('screen',i,name)['cpu']))[:2]
def scores(i):
    return {k:sum(result(tag,i,k)['wins'] for tag in ('screen','retest')) for k in shortlist(i)}
def display(tag):
    for i in range(5):
        names=list(variants) if tag=='screen' else shortlist(i)
        r={x:result(tag,i,x)['wins'] for x in names}
        print(tag,i,result(tag,i,'old')['games'],r,flush=True)
if __name__=='__main__':
    a=[1280,640,768,768,512]
    b=[1792,1152,1280,1120,832]
    parallel([lambda i=i,k=k:check('screen',i,k,'screen',0,a[i]) for i in (4,1,3,2,0) for k in variants])
    display('screen')
    parallel([lambda i=i,k=k:check('retest',i,k,'screen',a[i],b[i]) for i in (4,1,2,3,0) for k in shortlist(i)])
    display('retest')
    for i in range(5):print('pooled',i,a[i]+b[i],scores(i))
