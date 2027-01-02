"""Frozen, resumable HL-13 benchmark. One thread per game engine."""
from pathlib import Path
import os,sys,datetime,gzip,time,subprocess as sp,hashlib,secrets,math
from concurrent.futures import ThreadPoolExecutor
from results import sha,store,read,unpack,summarize
from stages import env
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError('Do not disable assertions')
D=Path('formal');W=Path('work/test');OLD=Path('../hl-12')
W.mkdir(exist_ok=True,parents=True)
keys=[p+str(i) for p in 'ab' for i in range(8)]
N=1024
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def saved(path,value):
    if path.exists():assert read(path)==value,path
    else:store(path,value)
def sources():
    files=[x for x in Path('.').iterdir() if x.suffix in ('.cpp','.h','.py','.sh','.dat','.json')]+[Path('protocol.md'),Path('experiments/plan.md')]
    files.extend(Path('checks').glob('*.py'))
    return {str(x):sha(x) for x in files}
def exclude():
    prior=Path('../hl-11')
    with gzip.open(prior/'formal/excluded.txt.gz','rt') as fp:seen=set(map(int,fp))
    for f,k in [('formal/starts.json','starts'),('extended/starts.json','groups')]:
        for a in read(prior/f)[k].values():seen.update(a)
    for name,h in read(OLD/'inputs.json').items():
        for f,digest in h['files'].items():
            assert sha(OLD/f)==digest
            with gzip.open(OLD/f) as fp:
                for line in fp:seen.add(int(line.split(maxsplit=1)[0]))
    for first in range(133500001,133500081):
        seen.update((first+j*0x9e3779b9)&0xffffffff for j in range(8192))
    seen.add(777)
    assert len(seen)==read(OLD/'formal/freeze.json')['excluded']
    for block in read(OLD/'formal/starts.json')['groups'].values():
        assert not seen.intersection(block)
        seen.update(block)
    for group in read('inputs.json').values():
        for path,digest in group['files'].items():
            assert sha(path)==digest
            with gzip.open(path) as inp:assert all(int(row.split(None,1)[0]) in seen for row in inp)
    for offset in range(81,101):
        seen.update((133500000+offset+0x9e3779b9*j)&0xffffffff for j in range(8192))
    return seen
def manifest(verify):
    f=read(OLD/'formal/freeze.json')
    assert read('parent.json')==read(OLD/'selection.json')
    for p,h in f['sources'].items():assert sha(OLD/p)==h
    assert sha('audit.cpp')==f['sources']['audit.cpp']
    opt=read('selection.json')
    if not verify:
        assert sha('bin/opt')==opt['program'] and sha(OLD/'bin/opt')==f['new']
        assert sha('bin/audit')==opt['audit']
    seen=exclude()
    desc=dict(parent=sha(OLD/'formal/freeze.json'),old=f['new'],new=opt['program'],oldArgs=f['newArgs'],newArgs=opt['args'],audit=opt['audit'],forecast=opt['forecast'],
        excluded=len(seen),blocks=keys,perBlock=N,minimum=2950,thresholdPercent=18,budget=100,timingPerBlock=32,sources=sources())
    file=D/'freeze.json'
    if not verify and not file.exists():
        assert not D.exists()
        for name in ('old','new','single'):(D/name).mkdir(exist_ok=True,parents=True)
        store(file,dict(**desc,frozen=now()))
    h=read(file);t=h.pop('frozen');assert h==desc
    start=D/'starts.json'
    if not start.exists() and not verify:
        assert not any((D/'new').iterdir()) and not any((D/'old').iterdir())
        groups={};s=set(seen)
        for k in keys:
            block=[]
            while len(block)<N:
                seed=secrets.randbits(32)
                if seed not in s:s.add(seed);block.append(seed)
            groups[k]=block
        store(start,dict(created=now(),frozen=sha(file),groups=groups))
    m=read(start);assert m['frozen']==sha(file) and m['created']>=t and list(m['groups'])==keys
    for a in m['groups'].values():
        assert len(set(a))==len(a)==N and not seen.intersection(a);seen.update(a)
    return m,desc
def measure(k,mode,seeds,desc,verify):
    d=D/mode;p=d/(k+'.json');trace=d/(k+'.txt.gz');clk=d/(k+'.clock')
    old=mode=='old'
    cwd=OLD if old else Path('.')
    cmd=['bin/opt',str(len(seeds)),'0',*desc['oldArgs' if old else 'newArgs']]
    if not p.exists() and not verify:
        assert sha(cwd/'bin/opt')==desc['old' if old else 'new']
        if not old:assert sources()==desc['sources']
        else:
            for name,digest in read(OLD/'formal/freeze.json')['sources'].items():assert sha(OLD/name)==digest
        inp=W/(mode+k+'.seeds');log=W/(mode+k+'.moves')
        inp.write_text(''.join(str(z)+'\n' for z in seeds))
        e=env(STARTS=str(inp.resolve()),LOG=str(log.resolve()),CLOCKS=str(clk.resolve()))
        if not old:e.update(desc['forecast'])
        t=now()
        r=sp.run(cmd,cwd=cwd,env=e,check=True,capture_output=True,text=True)
        end=now()
        assert not r.stderr
        tmp=trace.with_suffix('.part')
        with gzip.open(tmp,'wb',compresslevel=5) as fp:fp.write(log.read_bytes())
        tmp.replace(trace)
        store(p,dict(start=t,finish=end,command=cmd,out=r.stdout,trace=sha(trace),clock=sha(clk),manifest=sha(D/'starts.json')))
        log.unlink();inp.unlink()
        print(end,mode,k,'archived',flush=True)
    m=read(p)
    assert m['manifest']==sha(D/'starts.json') and m['start']<m['finish'] and m['command']==cmd
    assert sha(trace)==m['trace'] and sha(clk)==m['clock']
    a,b,c=unpack(trace,clk,seeds)
    v=dict(x.split('=') for x in m['out'].split())
    assert v['us']==f"{c['meanMicroseconds']:.4f}" and v['avgScore']==f"{c['meanScore']:.3f}"
    for n in ('1536','3072','6144','12288'):assert int(v[n])==c['hits'+n]
    assert int(v['steps'])==c['steps'] and int(v['lateSteps'])==c['lateSteps']
    assert abs(float(v['cpu'])-c['cpuSeconds'])<=.000051
    return a,b,c,m
def execute(verify):
    m,f=manifest(verify)
    groups=m['groups']
    results={}
    latest=m['created']
    sample=[]
    for mode in ('new','old'):
        with ThreadPoolExecutor(16) as pool:
            jobs=[pool.submit(measure,k,mode,groups[k],f,verify) for k in keys]
            v={k:job.result() for k,job in zip(keys,jobs)}
        latest=max(latest,max(r[3]['finish'] for r in v.values()))
        assert all(x[3]['start']>=m['created'] for x in v.values())
        if mode=='new':sample=[r for k in keys for r in v[k][0][:32]]
        saved(D/(mode+'-blocks.json'),{k:r[2] for k,r in v.items()})
        def summary(q):
            return summarize([x for k in q for x in v[k][0]],[t for k in q for t in v[k][1]])
        results[mode]=dict(a=summary(keys[:8]),b=summary(keys[8:]),combined=summary(keys))
        saved(D/(mode+'.json'),results[mode])
    # All preceding engine processes have exited. The following measurement runs alone.
    seeds=[x for k in keys for x in groups[k][:32]]
    rows,clocks,r,meta=measure('timing','single',seeds,f,verify)
    assert meta['start']>=latest and rows==sample and len(rows)==512
    main=results['new']['combined']
    assert main['games']==16384
    results['timing']=r
    results['passed']=main['hits12288']>=2950 and r['meanMicroseconds']<=100
    saved(D/'results.json',results)
    names=[p for p in D.glob('*.json') if p.name in ('freeze.json','starts.json','old.json','new.json','results.json','new-blocks.json','old-blocks.json')]
    names.extend(p for mode in ['old','new','single'] for p in (D/mode).iterdir())
    assert len(names)==106
    saved(D/'verified.json',dict(files={str(p.relative_to(D)):sha(p) for p in names},allGames=32768,identicalTimingReplay=512))
    print('primary',main['hits12288'],r['meanMicroseconds'],results['passed'],flush=True)
if __name__=='__main__':execute('--verify' in sys.argv)
