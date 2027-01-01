"""Verify historical artifacts, protocols and identities without rerunning a policy."""
import json,math,sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import read,sha,wilson
if not __debug__:raise RuntimeError("Assertions must be enabled.")
d=Path('formal')
p=read(d/'freeze.json')
s=read(d/'starts.json')
prior=Path('../hl-10/focused/formal')
seen=trial.verify_freeze(d,False)
assert seen==trial.exclusions(d)
assert s['frozen']==sha(d/'freeze.json') and p['time']<=s['created']
assert p['thresholdPercent']==17.0 and len(p['args'])==92
t=read('training.json')
trial.train_log(None)
assert t['metrics']==sha('experiments/holdout.log')
assert t['deployed']!=t['base']
assert p['args'][:-1]==read('../hl-10/focused/selection.json')['args']
assert p['args'][-1] in ('0','1','2')
assert p['baseline']==sha(prior/'results.json')
assert len(s['starts'])==2
start=s['created']
for panel in 'ab':
    seeds=s['starts'][panel]
    assert len(seeds)==len(set(seeds))==1024 and seen.isdisjoint(seeds)
    seen.update(seeds)
    meta=read(d/(panel+'.json'))
    assert start<=meta['start']<meta['finish']
    start=meta['finish']
    assert meta['command']==['bin/opt','1024','0',*p['args']]
v=read(d/'verified.json')
assert (v['independentNative'],v['python'])==(2048,8)
for f,h in v['files'].items():assert sha(d/f)==h
r=read(d/'results.json')
both=r['combined']
for key in ('steps','games','totalScore','hits1536','hits3072','hits6144','hits12288','lateSteps','lateCpu','cpuSeconds'):
    assert math.isclose(both[key],r['a'][key]+r['b'][key],rel_tol=1e-12)
def check(x):
    assert x['games']>=x['hits1536']>=x['hits3072']>=x['hits6144']>=x['hits12288']
    assert math.isclose(x['meanScore']*x['games'],x['totalScore'])
    assert x['rate']==x['hits12288']/x['games']
    assert x['conditionalRate']==x['hits12288']/x['hits6144']
    assert x['wilson95']==wilson(x['hits12288'],x['games'])
    assert math.isclose(x['earlyUs']*(x['steps']-x['lateSteps'])+x['lateUs']*x['lateSteps'],x['cpuSeconds']*1e6)
    assert math.isclose(x['meanMicroseconds'],1e6*x['cpuSeconds']/x['steps'])
    if 'target' in x:assert x['target']==(x['hits12288']*100>=17.0*x['games'] and x['meanMicroseconds']<=100)
for x in r.values():check(x)
stages=read('stages.json')
assert read('../hl-10/focused/stages.json')['hl10']==stages['hl10']
for key,x in [('hl10',read(prior/'results.json')['combined']),('hl11',both)]:
    y=stages[key]
    assert y['half']==x['hits6144'] and y['win']==x['hits12288']
    counts=[y[k] for k in ['half','rebuild3072','rebuild1536After3072','pair3072','pair6144','win']]
    assert counts==sorted(counts,reverse=True)
rebuilt=read('reproduction.json')
assert rebuilt['binary']==p['binary']
u=read('usage.json')
assert sum(x['n'] for x in rebuilt['panels'].values())==u['games']==128
assert sum(x['steps'] for x in rebuilt['panels'].values())==u['combined']['steps']
assert len(u['stages'])==7 and u['stages'][6]['steps']>0
matched=read('matched/results.json')
assert matched['formal']==sha('formal/verified.json')
for k in (0,int(p['args'][-1])):
    row=matched['comparisons'][str(k)]
    assert row['wins']['n']==2048 and row['wins']['new']==both['hits12288']
    assert row['stage']['n']==stages['hl11']['rebuild1536After3072'] and row['stage']['new']==stages['hl11']['pair3072']
    assert row['manifest']==sha('experiments/control/base-'+str(k)+'.json')
    assert row['archive']==sha('experiments/control/base-'+str(k)+'.txt.gz')
for doc in [Path('README.md'),Path('../../RL-HL-11.md')]:
    if not doc.exists():continue
    for link in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
        if '://' not in link:assert (doc.parent/link.split('#')[0]).exists(),link
print('verified',both['hits12288'],'/',both['games'],'mean us',both['meanMicroseconds'],'threshold passed',both['target'])
