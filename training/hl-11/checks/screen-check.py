"""Cross-check every development summary, hashes and eligibility, without running the policy."""
from pathlib import Path
import sys,subprocess as sp,gzip
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import sha,read,store
from confirm import best,top
from nominate import choices
s=read('selection.json')
assert s['name']==best() and s['plan']==sha('experiments/plan.md')
assert s['options']==choices()
assert len(trial.args)==92
assert s['timing']<=100
assert s['program']==sha('bin/opt') if not Path('formal/freeze.json').exists() else s['program']==read('formal/freeze.json')['binary']
assert s['deployed']==sha('bridge.dat')
for tag,origin in [('sweep','dev'),('confirm','confirm'),('budget','reserve')]:
    common=None
    for path in sorted(Path('experiments',tag).glob('*.json')):
        v=read(path)
        a=path.with_suffix('.txt.gz')
        assert sha(a)==v['archive']
        spec=v['spec']
        assert spec['input']==read('inputs.json')[origin]['combined']
        assert spec['cmd'][3:-1]==trial.args[:-1]
        if spec['name']=='base':assert spec['weights']==sha('climb.dat')
        if spec['name']==s['name']:assert spec['weights']==sha('bridge.dat')
        raw=gzip.open(a).read()
        assert list(map(int,sp.check_output(['bin/audit'],input=raw).split()))==v['audit']
        seq=[row.split()[0] for row in raw.splitlines()]
        if common is None:common=seq
        assert len(set(seq))==len(seq) and common==seq
    print('checked',tag,len(common))
assert 'changed=0 ' in read('experiments/confirm/base-0.json')['out']
