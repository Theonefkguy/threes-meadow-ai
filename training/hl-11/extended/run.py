"""Sequential replication of frozen HL-11. Save every completed block atomically."""
from pathlib import Path
import os,sys,secrets,subprocess as sp,gzip,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import sha,store,read,unpack,summarize
if not __debug__:raise RuntimeError("assertions required")
D=Path('extended')
W=Path('work/full')
W.mkdir(exist_ok=True,parents=True)
N=1024
keys=[p+str(i) for p in 'ab' for i in range(8)]
def saved(p,x):
    if p.exists():assert read(p)==x,p
    else:store(p,x)
def manifest(verify):
    src=Path('formal')
    known=trial.verify_freeze(src,not verify)
    for name,h in read(src/'verified.json')['files'].items():assert sha(src/name)==h
    for v in read(src/'starts.json')['starts'].values():
        assert len(set(v))==1024 and known.isdisjoint(v)
        known.update(v)
    f=read(src/'freeze.json')
    assert trial.args[-1]=='0' and len(trial.args)==92
    desc=dict(original=sha(src/'freeze.json'),verified=sha(src/'verified.json'),program=f['binary'],audit=f['audit'],
          excluded=len(known),args=trial.args,protocol=sha(D/'protocol.md'),runner=sha(D/'run.py'),
          blocks=keys,perBlock=N,minimum=2786,budget=100,threshold=17)
    lock=D/'freeze.json'
    if not verify and not lock.exists():store(lock,dict(**desc,frozen=trial.now()))
    info=read(lock);start=info.pop('frozen')
    assert info==desc
    seeds=D/'starts.json'
    if not verify and not seeds.exists():
        assert not any((D/'new').iterdir())
        seen=set(known);groups={}
        for k in keys:
            a=[]
            while len(a)<N:
                s=secrets.randbits(32)
                if s not in seen:seen.add(s);a.append(s)
            groups[k]=a
        store(seeds,dict(created=trial.now(),freeze=sha(lock),groups=groups))
    m=read(seeds);assert m['freeze']==sha(lock) and start<=m['created'] and list(m['groups'])==keys
    for a in m['groups'].values():
        assert len(a)==len(set(a))==N and known.isdisjoint(a)
        known.update(a)
    return m
def integrity():
    f=read(D/'freeze.json')
    assert sha('bin/opt')==f['program'] and sha('bin/audit')==f['audit']
    assert trial.source()==read('formal/freeze.json')['sources']
    assert f['runner']==sha(D/'run.py')
def record(k,mode,cmd,inp,check):
    d=D/mode
    raw=d/(k+'.txt.gz');clock=d/(k+'.clock');info=d/(k+'.json')
    if not info.exists() and not check:
        integrity()
        log=W/'current.moves'
        env=trial.clean(LOG=str(log))
        if mode=='new':
            s=W/'current.txt';s.write_bytes(inp)
            env.update(STARTS=str(s),CLOCKS=str(clock))
            data=b''
        else:
            env.update(ARRIVALS='1',BRIDGE='climb.dat')
            data=inp
        begin=trial.now()
        r=sp.run(cmd,env=env,input=data,capture_output=True,check=True)
        end=trial.now()
        assert not r.stderr
        tmp=raw.with_suffix('.part')
        with gzip.open(tmp,'wb',compresslevel=5) as z:z.write(log.read_bytes())
        tmp.replace(raw)
        store(info,dict(command=cmd,input=hashlib.sha256(inp).hexdigest(),trace=sha(raw),clock=sha(clock) if mode=='new' else None,
              start=begin,finish=end,stdout=r.stdout.decode(),seeds=sha(D/'starts.json')))
        print(end,mode,k,'archived',flush=True)
    m=read(info)
    assert m['command']==cmd and m['input']==hashlib.sha256(inp).hexdigest() and m['trace']==sha(raw)
    assert m['seeds']==sha(D/'starts.json') and m['start']<m['finish']
    if mode=='new':assert m['clock']==sha(clock)
    return raw,clock,m
def execute(check=False):
    m=manifest(check);t=m['created'];groups=m['groups']
    A={};T={};S={}
    for k,a in groups.items():
        p,c,meta=record(k,'new',['bin/opt',str(N),'0',*trial.args],''.join(str(x)+'\n' for x in a).encode(),check)
        assert t<=meta['start'];t=meta['finish']
        rows,times,v=unpack(p,c,a,17.0)
        out=meta['stdout']
        assert f"us={v['meanMicroseconds']:.4f}" in out and f"avgScore={v['meanScore']:.3f}" in out
        assert f"12288={v['hits12288']}" in out and f"6144={v['hits6144']}" in out and f"lateSteps={v['lateSteps']}" in out
        A[k]=rows;T[k]=times;S[k]=v
    saved(D/'blocks.json',S)
    out={}
    for label in ['a','b','combined']:
        q=[k for k in keys if label=='combined' or k.startswith(label)]
        out[label]=summarize([r for k in q for r in A[k]],[r for k in q for r in T[k]],17.)
    saved(D/'results.json',out)
    assert out['combined']['games']==16384
    for k in keys:
        inp=gzip.open(D/'new'/(k+'.txt.gz')).read()
        p,_,meta=record(k,'control',['bin/opt',str(N),'0',*trial.args],inp,check)
        assert t<=meta['start'];t=meta['finish']
        raw=gzip.open(p).read()
        stats=list(map(int,sp.check_output(['bin/audit'],input=raw).split()))
        v=dict(z.split('=') for z in meta['stdout'].split())
        assert int(v['games'])==stats[0] and int(v['wins'])==stats[5]
    names=[D/'starts.json',D/'freeze.json',D/'blocks.json',D/'results.json']+[p for d in ['new','control'] for p in sorted((D/d).iterdir())]
    saved(D/'verified.json',dict(files={str(p.relative_to(D)):sha(p) for p in names},new=16384))
    print('complete',trial.now(),flush=True)
if __name__=='__main__':
    assert sys.argv[1:] in ([],['--verify'])
    execute(bool(sys.argv[1:]))
