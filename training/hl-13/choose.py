"""Run paired development comparisons and select one configuration before validation."""
from calibrate import *
from benchmark import exclude
from results import unpack

def blocks():
    history=[int(r.split(None,1)[0]) for r in Path('work/screen.txt').read_bytes().splitlines()][-2048:]
    assert len(set(history))==2048
    seen=set()
    for label in ['screen','retest','bonus','confirm']:
        for p in Path('experiments',label).glob('*.txt.gz'):
            with gzip.open(p) as f:seen.update(int(row.split(None,1)[0]) for row in f)
    assert not seen.intersection(history)
    new=panel(82,1536)
    assert len(set(new))==1536 and not set(history).intersection(new)
    for d in read('inputs.json').values():
        for p in d['files']:
            with gzip.open(p) as f:assert not set(new).intersection(int(row.split(None,1)[0]) for row in f)
    groups=read('../hl-12/formal/starts.json')['groups']
    assert [u for k in ('b6','b7') for u in groups[k]]==history
    return {**{'past-'+str(i):history[128*i:128*i+128] for i in range(16)},
            **{'fresh-'+str(i):new[128*i:128*i+128] for i in range(12)}}
def develop():
    tier=read('experiments/tier.json')['tier']
    names=['broad','weighted','plain']
    chunks=blocks()
    tasks=[(key,tier,label,chunk) for label,chunk in chunks.items() for key in names]
    with ThreadPoolExecutor(16) as pool:
        summaries=list(pool.map(lambda q:execute(*q),tasks))
    ranking={}
    for key in names:
        pairs=[(label,result) for (k,t,label,chunk),result in zip(tasks,summaries) if k==key]
        metrics={}
        for panelName in ['past','fresh','total']:
            selected=[r for label,r in pairs if panelName=='total' or label.startswith(panelName)]
            metrics[panelName]={field:sum(r[field] for r in selected) for field in ['games','hits6144','hits12288','steps','totalScore','cpuSeconds']}
        ranking[key]=metrics
        print(key,'wins',[(i,r['hits12288']) for i,r in metrics.items()],flush=True)
    times=read('experiments/tier.json')['timing']
    order=sorted(names,key=lambda k:(-ranking[k]['total']['hits12288'],times[k]))
    store('experiments/development.json',dict(order=order,metrics=ranking,tier=tier))
    return order[0]
def choose():
    selected=develop()
    tier=read('experiments/tier.json')['tier']
    for t in range(tier,5):
        r=execute(selected,t,'isolated',panel(83,320))
        print('isolated',selected,t,r['meanMicroseconds'],flush=True)
        if r['meanMicroseconds']<=97:
            path=Path('selection.json')
            config=dict(key=selected,tier=t,timing=r['meanMicroseconds'],program=sha('bin/opt'),audit=sha('bin/audit'),
                        plan=sha('experiments/plan.md'),ranking=sha('experiments/development.json'),
                        tables={p.name:sha(p) for p in Path('.').glob('*.dat')},**settings(selected,t))
            if path.exists():assert config==read(path)
            else:store(path,config)
            return
    raise RuntimeError('Timing check did not pass')
if __name__=='__main__':choose()
