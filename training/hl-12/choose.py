from candidates import *
import shutil
def rank():
    data=[read('experiments/'+x+'.json') for x in ('opening','historical')]
    return sorted(models,key=lambda k:(-sum(x[k]['hits12288'] for x in data),sum(x[k]['cpuSeconds'] for x in data)))
def trialmodel(key):
    # Uniform cost reductions when single-thread calibration needs headroom.
    base=models[key.split('-')[0]]
    tier=int(key.split('-')[1])
    m=dict(base,args=base['args'].copy())
    if tier:
        for i,f in {17:1.075,18:1.095,19:1.04,36:1.12,47:1.08}.items():
            m['args'][i]=str(round(float(m['args'][i])*(f**tier),6))
        for i in (23,24,25):
            m['args'][i]=str(max(5,int(m['args'][i])-tier))
        for i,n in {4:5,9:5,10:3,11:1,20:4,21:2,62:6,63:4,71:3}.items():
            m['args'][i]=str(int(m['args'][i])-n*tier)
    return m
def deploy(key):
    m=trialmodel(key)
    for i,k in enumerate(m['parts']):shutil.copy2(path(i,k),f'part-{i}.dat')
    for i,k in enumerate(m['zones'],1):
        p=Path(f'zone-{i}.dat')
        if k=='flat':p.write_bytes(b'')
        else:shutil.copy2(patch(i,k),p)
    file=Path('pgo.sh')
    lines=file.read_text().splitlines()
    for i,s in enumerate(lines):
        if s.startswith('LLVM_PROFILE_FILE='):
            lines[i]='LLVM_PROFILE_FILE=work/profile.raw MODEL=$1 bin/instrument 12 133500058 '+' '.join(m['args'])+' >work/profile.log'
    file.write_text('\n'.join(lines)+'\n')
    sp.run(['./release.sh'],check=True)
    return m
def nominate():
    assert not Path('formal').exists()
    order=rank()
    print('score order',order,flush=True)
    for tier in range(4):
        key=order[0]+'-'+str(tier)
        candidate=deploy(key)
        u=solo(key,candidate,n=256)['meanMicroseconds']
        if u<=95 or tier==3:break
    assert u<=100
    d=dict(candidate,key=key,timing=u,order=order,program=sha('bin/opt'),audit=sha('bin/audit'),plan=sha('experiments/plan.md'))
    store('selection.json',d)
    print('nomination',key,u)
if __name__=='__main__':nominate()
