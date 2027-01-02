from stages import *
from results import unpack
from tactics import plans
from time import monotonic

def settings(key,tier=0):
    # After the replicated stage trials: no HL-13 table or search change at stage 4.
    combos={'broad':('nearby','wide','nearby'),'weighted':('nearby','value','nearby'),
            'plain':('nearby','wide',None),'control':(None,None,None)}
    fc={}
    for i,name in enumerate(combos[key],1):
        if not name:continue
        terms=plans[name]['forecast'].split(',')
        terms[3]=format(float(terms[3])*(1,.0+1.12,1.26,1.42,1.65)[tier],'.6g')
        fc['FORECAST'+str(i)]=','.join(terms)
    return dict(forecast=fc,args=tune([{},{},{17:.082,18:.017},{17:.087,18:.018},{17:.096,18:.02}][tier]))
def execute(key,tier,label,seeds):
    d=Path('experiments')/label;d.mkdir(exist_ok=True)
    code=key+'-'+str(tier)
    p=d/(code+'.json');raw=d/(code+'.txt.gz');clock=d/(code+'.clock')
    tmp=Path('work')/(label+'-'+code)
    start=tmp.with_suffix('.seeds');log=tmp.with_suffix('.moves')
    cfg=settings(key,tier)
    spec=dict(**cfg,seeds=seeds,program=sha('bin/opt'))
    if not p.exists():
        start.write_text(''.join(f'{s}\n' for s in seeds))
        r=sp.run(['bin/opt',str(len(seeds)),'0',*cfg['args']],env=env(STARTS=str(start),LOG=str(log),CLOCKS=str(clock),**cfg['forecast']),capture_output=True,text=True,check=True)
        assert not r.stderr
        with gzip.open(raw,'wb',compresslevel=4) as f:f.write(log.read_bytes())
        a,b,m=unpack(raw,clock,seeds)
        store(p,dict(inputs=spec,trace=sha(raw),clock=sha(clock),metrics=m,out=r.stdout))
        start.unlink();log.unlink()
    v=read(p)
    assert v['inputs']==spec and sha(raw)==v['trace'] and sha(clock)==v['clock']
    return v['metrics']
def panel(offset,n):
    return [(133500000+offset+0x9e3779b9*j)&0xffffffff for j in range(n)]
def calibrate():
    for t in range(5):
        keys=['broad','weighted','plain']
        m=[execute(k,t,'pilot',panel(81,192)) for k in keys]
        z={k:round(r['meanMicroseconds'],3) for k,r in zip(keys,m)}
        print('pilot',t,z,flush=True)
        if max(z.values())<=96.0:
            store('experiments/tier.json',dict(tier=t,timing=z));return
    raise RuntimeError('All forecast variants exceeded calibration budget')
if __name__=='__main__':calibrate()
