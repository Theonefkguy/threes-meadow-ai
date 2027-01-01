"""Archive integrity, stage comparisons, single-core replay identity and calibration audit."""
from pathlib import Path
import gzip,math,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark import read,sha,manifest,saved,D,W,keys
from results import wilson
from choose import rank,trialmodel
from expanded import primary
m,f=manifest(True)
v=read(D/'verified.json')
for file,h in v['files'].items():assert sha(D/file)==h
assert v['allGames']==32768 and v['identicalTimingReplay']==512
s=read('selection.json')
assert s['plan']==sha('experiments/plan.md') and s['order']==rank()
assert all(s[k]==z for k,z in trialmodel(s['key']).items())
assert s['timing']==read('experiments/solo-'+s['key']+'.json')[s['key']]['meanMicroseconds']
assert s['args']==f['newArgs'] and s['program']==f['new']
for i,k in enumerate(s['parts']):assert read('experiments/mixtures.json')[i][k]==sha(f'part-{i}.dat')
for name in ('opening','historical','solo-'+s['key']):
    for file in (Path('experiments')/name).glob('*.json'):
        rec=read(file)
        assert rec['archive']==sha(file.with_suffix('.txt.gz')) and rec['clock']==sha(file.with_suffix('.clock'))
for tag in ('screen','retest','zones','zconfirm','tactics'):
    for i in range(0 if tag in ('screen','retest') else 1,5):
        common=None
        for file in sorted((Path('experiments')/tag).glob(str(i)+'-*.json')):
            rec=read(file);p=file.with_suffix('.txt.gz')
            assert rec['archive']==sha(p)
            rows=[l.split() for l in gzip.open(p,'rb').readlines()]
            ids=[r[0] for r in rows]
            if common is None:common=ids
            assert common==ids and len(set(ids))==len(ids)==rec['metrics']['games']
            assert sum(int(r[1]) for r in rows)==rec['metrics']['wins']
        assert common is not None
a=read(D/'checks.json')
for name,field in [('results','summary'),('verified','primary'),('paired','paired')]:assert a[field]==sha(D/(name+'.json'))
assert a['analysis']==sha('checks/analysis.py') and a['replayNew']==a['replayOld']==16384 and a['python']==dict(new=96,old=96)
results=read(D/'results.json');paired=read(D/'paired.json')
for side in ('old','new'):
    r=results[side];both=r['combined']
    for k in ('games','steps','cpuSeconds','hits1536','hits3072','hits6144','hits12288','lateSteps','totalScore'):
        assert math.isclose(both[k],r['a'][k]+r['b'][k],rel_tol=1.e-10)
    for label,x in r.items():
        n=x['games'];w=x['hits12288']
        assert x['rate']==w/n and x['wilson95']==wilson(w,n)
        assert paired[label]['wins'][side]==w
        c=paired[label][side]['counts']
        assert c==sorted(c,reverse=True) and c[1]==x['hits6144'] and c[-1]==w
        assert math.isclose(x['meanMicroseconds'],x['cpuSeconds']*1.e6/x['steps'])
p=paired['combined']['wins']
assert p['new']-p['old']==p['newOnly']-p['oldOnly']
trace=b''.join(b''.join(gzip.open(D/'new'/(k+'.txt.gz'),'rb').readlines()[:32]) for k in keys)
assert trace==gzip.open(D/'single/timing.txt.gz').read()
t=results['timing']
assert t['games']==512 and math.isclose(t['cpuSeconds']*1.e6/t['steps'],t['meanMicroseconds'])
assert results['passed']==(t['meanMicroseconds']<=100 and p['new']>=2786)
usage=read(D/'usage.json')
assert usage['games']==128 and usage['combined']['depth8']==0
assert usage['combined']['steps']==sum(x['steps'] for x in usage['stages'])
assert all(usage['stages'][i]['steps']>0 for i in range(7,13))
for doc in [Path('README.md'),Path('../../RL-HL-12.md')]:
    if doc.exists():
        for link in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if '://' not in link:assert (doc.parent/link.split('#')[0]).exists(),link
saved(D/'validated.json',dict(checks=sha(D/'checks.json'),usage=sha(D/'usage.json'),validation=sha('checks/validate.py'),frozen=sha(D/'freeze.json'),program=s['program']))
print('verified: 16384 pairs, isolated clocks from 512 identical games, primary threshold passed',results['passed'])
