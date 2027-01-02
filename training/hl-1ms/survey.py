"""Resumable three-way test. Run from this directory with assertions enabled."""
from budget import BASE,D,ROOT,Path,read,store,sha,env,setting,os,sys,sp,gzip
from results import unpack,summarize,score,wilson
from concurrent.futures import ThreadPoolExecutor
import datetime,math,secrets,statistics
if not __debug__:raise RuntimeError('Enable assertions')
VER='--verify' in sys.argv
keys=[p+str(i) for p in 'ab' for i in range(8)]
arms=['wide','hl-13','hl-12']
folders={'wide':BASE,'hl-13':BASE,'hl-12':ROOT/'hl-12'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def saved(path,value):
    if Path(path).exists():assert read(path)==value,path
    else:
        assert not VER
        store(path,value)
def excluded():
    os.chdir(BASE)
    try:
        from benchmark import exclude
        seen=exclude()
        assert len(seen)==read('formal/freeze.json')['excluded']
        for block in read('formal/starts.json')['groups'].values():
            assert not seen.intersection(block)
            seen.update(block)
        for p in (D/'calibration').glob('*.json'):
            c=read(p)['input']
            assert all((c['seed']+i*0x9e3779b9)&0xffffffff in seen for i in range(c['n']))
        return seen
    finally:os.chdir(D)
def freeze():
    seen=excluded()
    refs={}
    for name in ['hl-12','hl-13']:
        base=folders[name]
        fr=read(base/'formal/freeze.json')
        for p,d in fr['sources'].items():assert sha(base/p)==d,p
        if not VER:
            assert sha(base/'bin/opt')==fr['new']
            assert sha(base/'bin/audit')==fr['audit']
        refs[name]=dict(program=fr['new'],args=fr['newArgs'],forecast=fr.get('forecast',{}),
                        fingerprint=sha(base/'formal/freeze.json'))
    c=read('selection.json')
    assert all(c[k]==v for k,v in setting(c['level']).items())
    assert c['pilotUs']<=956 and c['program']==refs['hl-13']['program']
    assert c['forecast']==refs['hl-13']['forecast']
    refs['wide']={**refs['hl-13'],'args':c['args']}
    files=['budget.py','calibrate.py','survey.py','protocol.md','selection.json',*sorted(map(str,Path('calibration').glob('*.json')))]
    desc=dict(profiles=refs,sources={p:sha(p) for p in files},games=2048,perBlock=128,
              timingPerBlock=8,excluded=len(seen),budgetUs=1000,audit=read(BASE/'formal/freeze.json')['audit'])
    if not Path('freeze.json').exists():
        assert not VER and not Path('starts.json').exists()
        store('freeze.json',dict(**desc,created=now()))
    spec=read('freeze.json');created=spec.pop('created')
    assert spec==desc
    if not Path('starts.json').exists():
        assert not VER and not Path('games').exists()
        used=set();groups={}
        for k in keys:
            batch=[]
            while len(batch)<128:
                seed=secrets.randbits(32)
                if seed and seed not in seen and seed not in used:
                    used.add(seed);batch.append(seed)
            groups[k]=batch
        store('starts.json',dict(freeze=sha('freeze.json'),created=now(),groups=groups))
    starts=read('starts.json')
    assert starts['freeze']==sha('freeze.json') and created<=starts['created']
    groups=starts['groups']
    assert list(groups)==keys and all(len(v)==128 for v in groups.values())
    allSeeds=[s for v in groups.values() for s in v]
    assert len(set(allSeeds))==2048 and not seen.intersection(allSeeds)
    return refs,groups,starts['created']
def run_block(name,block,seeds,cfg):
    out=Path('games')/name
    out.mkdir(exist_ok=True,parents=True)
    trace=out/(block+'.txt.gz');clock=out/(block+'.clock');record=out/(block+'.json')
    folder=folders[name]
    cmd=['bin/opt',str(len(seeds)),'0',*cfg['args']]
    task=dict(arm=name,block=block,command=cmd,environment=cfg['forecast'],program=cfg['program'],starts=sha('starts.json'))
    if not record.exists():
        assert not VER and sha(folder/'bin/opt')==cfg['program']
        start=D/'work'/f'{name}-{block}.seeds'
        log=start.with_suffix('.moves')
        start.write_text(''.join(f'{u}\n' for u in seeds))
        variables=env(STARTS=str(start),LOG=str(log),CLOCKS=str(clock.resolve()),**cfg['forecast'])
        t=now()
        r=sp.run(cmd,env=variables,cwd=folder,text=True,capture_output=True,check=True)
        end=now()
        assert not r.stderr
        tmp=trace.with_suffix('.tmp')
        with gzip.open(tmp,'wb',compresslevel=5) as fp:fp.write(log.read_bytes())
        tmp.replace(trace)
        store(record,dict(task=task,start=t,end=end,stdout=r.stdout,clock=sha(clock),trace=sha(trace)))
        start.unlink();log.unlink()
    info=read(record)
    assert info['task']==task and info['trace']==sha(trace) and info['clock']==sha(clock)
    rows,times,stats=unpack(trace,clock,seeds,exe=str(BASE/'bin/audit'))
    ref=dict(it.split('=') for it in info['stdout'].split())
    for n in ('1536','3072','6144','12288'):assert stats['hits'+n]==int(ref[n])
    assert stats['steps']==int(ref['steps']) and stats['lateSteps']==int(ref['lateSteps'])
    assert ref['us']==format(stats['meanMicroseconds'],'.4f') and ref['avgScore']==format(stats['meanScore'],'.3f')
    assert abs(stats['cpuSeconds']-float(ref['cpu']))<.000051
    assert info['start']<info['end']
    return rows,times,info
def delta(rows,baseline):
    assert [r[0] for r in rows]==[r[0] for r in baseline]
    out={}
    for label,metric in [('win',lambda r:int(int(r[1])>=15)),('half',lambda r:int(int(r[1])>=14)),('score',lambda r:score(int(r[2])))]:
        vals=[metric(a)-metric(b) for a,b in zip(rows,baseline)]
        mean=statistics.mean(vals);se=statistics.stdev(vals)/math.sqrt(len(vals))
        desc=dict(mean=mean,ci=[mean-1.96*se,mean+1.96*se])
        if label!='score':
            a=vals.count(1);b=vals.count(-1);n=a+b
            desc.update(wideOnly=a,baselineOnly=b,exactP=min(1,2*sum(math.comb(n,i) for i in range(min(a,b)+1))/(1<<n)))
        out[label]=desc
    return out
def main():
    refs,groups,epoch=freeze()
    print('Frozen',epoch,flush=True)
    samples={};complete={};last=epoch
    for name in arms:
        with ThreadPoolExecutor(16) as pool:
            tasks={k:pool.submit(run_block,name,k,groups[k],refs[name]) for k in keys}
            results={k:f.result() for k,f in tasks.items()}
        assert all(a[2]['start']>=epoch for a in results.values())
        last=max(last,max(a[2]['end'] for a in results.values()))
        samples[name]=[r for k in keys for r in results[k][0][:8]]
        complete[name]=results
        print('Checked',name,flush=True)
    timing={}
    for name in arms:
        subset=[s for k in keys for s in groups[k][:8]]
        records,clocks,info=run_block(name,'isolated',subset,refs[name])
        assert info['start']>=last and records==samples[name]
        last=info['end']
        timing[name]=summarize(records,clocks)
        timing[name].pop('microsecondsCI') # Only two 64-game clock intervals
    report={};full={}
    for name in arms:
        results=complete[name]
        def group(selected):
            rows=[r for k in selected for r in results[k][0]]
            times=[t for k in selected for t in results[k][1]]
            z=summarize(rows,times)
            z['wilson6144']=wilson(z['hits6144'],z['games'])
            z['movesPerGame']=z['steps']/z['games']
            z['parallelUs']=z.pop('meanMicroseconds')
            z.pop('microsecondsCI')
            return z
        full[name]=[r for k in keys for r in results[k][0]]
        report[name]=dict(a=group(keys[:8]),b=group(keys[8:]),total=group(keys),isolated=timing[name])
        sample=Path('work')/(name+'-reference.txt')
        sample.write_text(''.join(' '.join(row)+'\n' for row in full[name][::64]))
        sp.run([sys.executable,'-B',str(BASE/'replay.py'),str(sample)],check=True,stdout=sp.DEVNULL)
    paired={name:delta(full['wide'],full[name]) for name in arms[1:]}
    saved('results.json',dict(arms=report,paired=paired,withinBudget=timing['wide']['meanMicroseconds']<=1000))
    files=sorted(Path('games').glob('*/*'))
    assert len(files)==3*3*17
    saved('verified.json',dict(freeze=sha('freeze.json'),starts=sha('starts.json'),summary=sha('results.json'),
        audited=6144,timingIdentical=384,pythonReference=96,files={str(p):sha(p) for p in files}))
    for name,r in report.items():
        s=r['total'];t=r['isolated']
        print(name,s['hits6144'],s['hits12288'],round(100*s['rate'],3),round(s['meanScore']),round(t['meanMicroseconds'],3),round(t['cpuSeconds']/128,4))
    print('matched',paired['hl-13']['win'])
if __name__=='__main__':main()
