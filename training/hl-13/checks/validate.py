"""Check selection provenance, paired inputs, frozen clocks and the decision rule."""
from pathlib import Path
import gzip,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark import read,sha,manifest,saved,D,OLD
from calibrate import settings
from choose import blocks
from results import unpack

m,f=manifest(True)
v=read(D/'verified.json')
for file,h in v['files'].items():assert sha(D/file)==h
assert v['allGames']==32768 and v['identicalTimingReplay']==512
s=read('selection.json')
assert s['plan']==sha('experiments/plan.md')
assert s['ranking']==sha('experiments/development.json')
assert s['timing']==read(f"experiments/isolated/{s['key']}-{s['tier']}.json")['metrics']['meanMicroseconds']
assert s['timing']<=97 and s['forecast']==f['forecast'] and s['program']==f['new']
assert all(s[k]==val for k,val in settings(s['key'],s['tier']).items())
for name,h in s['tables'].items():assert sha(name)==sha(OLD/name)==h
data=read('experiments/development.json')
tier=data['tier']
timing=read('experiments/tier.json')['timing']
assert max(timing.values())<=96
chunks=blocks()
total={}
for name,rows in data['metrics'].items():
    tally=0
    for kind in ('past','fresh'):
        counted=[]
        for key,seeds in chunks.items():
            if not key.startswith(kind):continue
            p=Path('experiments')/key/(name+'-'+str(tier))
            rec=read(p.with_suffix('.json'))
            assert rec['inputs']==dict(**settings(name,tier),seeds=seeds,program=f['new'])
            assert rec['trace']==sha(p.with_suffix('.txt.gz')) and rec['clock']==sha(p.with_suffix('.clock'))
            raw=gzip.open(p.with_suffix('.txt.gz'),'rb').read().splitlines()
            assert [int(r.split()[0]) for r in raw]==seeds
            counted.extend(int(r.split()[1])==15 for r in raw)
        assert sum(counted)==rows[kind]['hits12288'] and len(counted)==rows[kind]['games']
        tally+=sum(counted)
    assert tally==rows['total']['hits12288']
    total[name]=tally
assert sorted(total,key=lambda k:(-total[k],timing[k]))==data['order']
assert s['key']==data['order'][0]
for tag in ['screen','retest','bonus','confirm']:
    for index,variants in read('experiments/'+tag+'.json').items():
        group=None
        for label,summary in variants.items():
            ident=[];wins=0
            for p in sorted(Path('experiments',tag).glob(f'{index}-{label}-*.json')):
                rec=read(p)
                assert rec['sha']==sha(p.with_suffix('.txt.gz'))
                with gzip.open(p.with_suffix('.txt.gz')) as inp:
                    for line in inp:
                        seed,hit=line.split()[:2];ident.append(seed);wins+=int(hit)
            assert wins==summary['wins'] and len(ident)==len(set(ident))==summary['games']
            if group is None:group=ident
            else:assert group==ident
checks=read(D/'checks.json')
for name,field in [('results','summary'),('verified','primary'),('paired','paired')]:assert checks[field]==sha(D/(name+'.json'))
assert checks['analysis']==sha('checks/analysis.py') and checks['replayNew']==checks['replayOld']==16384 and checks['python']==dict(new=96,old=96)
results=read(D/'results.json')
a=results['new']['combined'];b=results['old']['combined'];t=results['timing']
assert a['games']==b['games']==16384 and t['games']==512
assert results['passed']==(100*a['hits12288']>=18*a['games'] and t['meanMicroseconds']<=100)
pair=read(D/'paired.json')['combined']
assert pair['wins']['newOnly']-pair['wins']['oldOnly']==a['hits12288']-b['hits12288']
saved(D/'validated.json',dict(checks=sha(D/'checks.json'),validation=sha('checks/validate.py'),frozen=sha(D/'freeze.json'),program=s['program'],thresholdPassed=results['passed']))
print('verified: 16384 pairs, 512 identical timing replays, 18% and 100 us',results['passed'])
