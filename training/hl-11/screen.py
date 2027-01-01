"""Continuation screening. Process one policy at a time and validate every saved trace."""
from pathlib import Path
import json,subprocess as sp,gzip,os
from results import read,store,sha
from mix import blends
args=read('../hl-10/focused/selection.json')['args']
def run(tag,name,mode,source,n=2048,offset=0,exe='bin/opt',weights=None):
    out=Path('experiments')/tag
    out.mkdir(exist_ok=True,parents=True)
    label=name+'-'+str(mode)
    record=out/(label+'.json')
    archive=out/(label+'.txt.gz')
    inp=Path('work/'+source+'.txt')
    weights=weights or ('climb.dat' if name=='base' else 'work/'+name+'.dat')
    cmd=[exe,str(n),str(offset),*args,str(mode)]
    identity=dict(name=name,mode=mode,program=sha(exe),input=sha(inp),weights=sha(weights),cmd=cmd)
    if not record.exists():
        path=Path('work/arrivals')
        with inp.open('rb') as f:
            env=dict(os.environ,MODEL='model.dat',CLIMB='climb.dat',BRIDGE=weights,ARRIVALS='1',FINISH='finish.dat',LOG=str(path))
            result=sp.check_output(cmd,env=env,stdin=f,text=True)
        raw=path.read_bytes()
        with gzip.open(archive,'wb') as fp:fp.write(raw)
    else:
        rec=read(record);assert rec['spec']==identity and sha(archive)==rec['archive']
        result=rec['out'];raw=gzip.open(archive).read()
    m=dict(x.split('=') for x in result.split())
    a=list(map(int,sp.check_output(['bin/audit'],input=raw).split()))
    assert (a[0],a[5])==(int(m['games']),int(m['wins'])) and int(m['wins'])<=int(m['pairs'])
    if not record.exists():store(record,dict(spec=identity,out=result,archive=sha(archive),audit=a))
    print(tag,label,result.strip(),flush=True)
    return dict(pairs=int(m['pairs']),wins=int(m['wins']),games=int(m['games']),us=float(m['us']),cpu=float(m['cpu']))
if __name__=='__main__':
    for name in blends:run('sweep',name,0,'dev',512)
