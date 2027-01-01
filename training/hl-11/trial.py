"""Frozen single-thread HL-11 evaluation and independent replay."""
from pathlib import Path
import argparse, datetime, hashlib, json, math, os, re, secrets, statistics
import subprocess as sp, gzip, shutil
from results import unpack, summarize
base=Path(__file__).resolve().parent
os.chdir(base)
n=1024
stride=0x9e3779b9
args=json.loads(Path('selection.json').read_text())['args'] if Path('selection.json').exists() else []
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def store(p,value):
    t=Path(p).with_suffix('.part')
    t.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
    t.replace(p)
def read(p):return json.loads(Path(p).read_text())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def source():
    files=[f for f in base.iterdir() if f.suffix in ('.h','.cpp','.py','.sh','.dat')]+[base/'protocol.md',base/'inputs.json',base/'selection.json',base/'training.json']
    return {f.name:sha(f) for f in files}
def clean(**extra):
    env=dict(os.environ)
    for k in ['CLIMB','MODEL','FINISH','PARAM','SURV','STRONG','EXTRA','LOG','STARTS','BRIDGE','ARRIVALS','CLOCKS','LLVM_PROFILE_FILE']:env.pop(k,None)
    env.update(MODEL='model.dat',FINISH='finish.dat',CLIMB='climb.dat')
    env.update(extra)
    return env
def exclusions(root):
    seeds={777}
    def add(start,size):
        seeds.update((start+i*stride)&0xffffffff for i in range(size))
    prev=Path('../hl-10/formal')
    with gzip.open(prev/'excluded.txt.gz','rt') as f:seeds.update(map(int,f))
    for p in (prev,Path('../hl-10/focused/formal')):
        for group in read(p/'starts.json')['starts'].values():seeds.update(group)
    for k in range(123500001,123500061):add(k,4096)
    for tag in read('inputs.json').values():
        for name,digest in tag['hashes'].items():
            assert sha(name)==digest
            with gzip.open(name,'rb') as fp:
                for line in fp:seeds.add(int(line.split(maxsplit=1)[0]))
    return seeds

def train_log(root):
    t=read('training.json')
    assert sha('bridge.dat')==t['deployed']==read('selection.json')['deployed']
    assert args[:-1]==read('../hl-10/focused/selection.json')['args']
    assert sha('climb.dat')==read('../hl-10/focused/selection.json')['table']
    assert len(args)==92 and t['name']==read('selection.json')['name']
    assert sha('inputs.json')==t['inputs']
    for k in ['model','danger','branch','policy','finish']:
        assert sha(k+'.dat')==sha('../hl-10/'+k+'.dat')
def freeze(root,dest):
    if (dest/'freeze.json').exists():return
    if dest.exists():raise ValueError('new destination required')
    train_log(root)
    target=17.0
    forbidden=exclusions(root)
    dest.mkdir()
    with gzip.open(dest/'excluded.txt.gz','wt') as f:
        for seed in sorted(forbidden):print(seed,file=f)
    file=dest/'freeze.json'
    store(file,dict(sources=source(),excluded=len(forbidden),excludedSHA256=sha(dest/'excluded.txt.gz'),
           thresholdPercent=target,baseline=sha("../hl-10/focused/formal/results.json"),binary=sha('bin/opt'),audit=sha('bin/audit'),args=args,size=n,panels=['a','b'],time=now(),
           system=sp.check_output(['uname','-a'],text=True).split('Darwin Kernel')[-1].strip(),
           architecture=sp.check_output(['uname','-m'],text=True).strip(),
           compiler=sp.check_output(['clang++','--version'],text=True).splitlines()[0]))
def verify_freeze(dest,need_binary=True):
    p=read(dest/'freeze.json')
    assert p['sources']==source() and p['args']==args and p['size']==n
    assert p['thresholdPercent']==17.0 and p['baseline']==sha('../hl-10/focused/formal/results.json')
    if need_binary:
        assert p['binary']==sha('bin/opt') and p['audit']==sha('bin/audit')
    assert p['excludedSHA256']==sha(dest/'excluded.txt.gz')
    with gzip.open(dest/'excluded.txt.gz','rt') as f:known={int(l) for l in f}
    assert len(known)==p['excluded']
    return known
def draw(dest):
    known=verify_freeze(dest)
    manifest=dest/'starts.json'
    if not manifest.exists():
        if any((dest/f'{p}.txt').exists() for p in 'ab'):raise RuntimeError('starts already exist')
        info=dict(frozen=sha(dest/'freeze.json'),created=now(),starts={})
        for p in 'ab':
            a=[]
            while len(a)<n:
                seed=secrets.randbits(32)
                if seed in known:continue
                known.add(seed);a.append(seed)
            info['starts'][p]=a
        store(manifest,info)
def run(dest):
    draw(dest)
    info=read(dest/'starts.json')
    for p in 'ab':
        verify_freeze(dest)
        assert info['frozen']==sha(dest/'freeze.json')
        if (dest/f'{p}.json').exists():continue
        if (dest/f'{p}.txt.gz').exists():raise ValueError('partial run')
        starts=dest/f'{p}.txt';logs=dest/f'{p}.moves';clocks=dest/f'{p}.clock'
        starts.write_text(''.join(f'{u}\n' for u in info['starts'][p]))
        cmd=['bin/opt',str(n),'0',*args]
        begin=now()
        r=sp.run(cmd,check=True,env=clean(STARTS=str(starts),LOG=str(logs),CLOCKS=str(clocks)),text=True,capture_output=True)
        finish=now()
        turns=logs.read_bytes()
        with gzip.open(dest/f'{p}.txt.gz','wb') as f:f.write(turns)
        logs.unlink();starts.unlink()
        store(dest/f'{p}.json',dict(start=begin,finish=finish,command=cmd,stdout=r.stdout,stderr=r.stderr,
              clockSHA256=sha(clocks),logSHA256=hashlib.sha256(turns).hexdigest()))
        print(p,'recorded at',finish,flush=True)
def check(dest,binaries=True):
    known=verify_freeze(dest,binaries)
    info=read(dest/'starts.json')
    assert info['frozen']==sha(dest/'freeze.json')
    rows=[];times=[];summaries={}
    target=read(dest/'freeze.json')['thresholdPercent']
    for p in 'ab':
        clock=dest/f'{p}.clock'
        meta=read(dest/f'{p}.json')
        raw=gzip.open(dest/f'{p}.txt.gz','rb').read()
        assert hashlib.sha256(raw).hexdigest()==meta['logSHA256'] and sha(clock)==meta['clockSHA256']
        seeds=info['starts'][p]
        assert len(set(seeds))==len(seeds)==n and not known.intersection(seeds)
        known.update(seeds)
        group,seconds,r=unpack(dest/f'{p}.txt.gz',clock,seeds,target,True)
        summaries[p]=r
        for key in ('hits6144','hits12288'):
            assert f"{key[4:]}={r[key]}" in meta['stdout']
        assert f"us={r['meanMicroseconds']:.4f}" in meta['stdout']
        assert f"avgScore={r['meanScore']:.3f}" in meta['stdout']
        assert f"lateSteps={r['lateSteps']}" in meta['stdout']
        assert target==17.0 and meta['command']==['bin/opt',str(n),'0',*args]
        rows.extend(group);times.extend(seconds)
    summaries['combined']=summarize(rows,times,target)
    print(json.dumps(summaries,indent=2))
    if binaries:
        store(dest/'results.json',summaries)
        store(dest/'verified.json',dict(files={f.name:sha(f) for f in dest.iterdir() if f.name!='verified.json'},
            independentNative=len(rows),python=len(rows)//256))
    else:assert summaries==read(dest/'results.json')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--training',type=Path,default=Path('work/rebuild/work'))
    a=parser.parse_args()
    if not a.verify:
        freeze(a.training,a.folder);run(a.folder)
    else:
        for f,h in read(a.folder/'verified.json')['files'].items():assert sha(a.folder/f)==h
    check(a.folder,not a.verify)
