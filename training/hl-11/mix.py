from pathlib import Path
from array import array
from results import sha,read,store
blends={'base':(0,0,0,0),'direct':(225,0,0,0),'near':(0,270,0,0),'mixed':(35,122,86,46),'space':(0,42,0,140),'far':(48,0,210,0)}
def floats(p):return array('f',Path(p).read_bytes())
def blend(name):
    if name=='base':return 'climb.dat'
    a=floats('climb.dat')
    assert len(a)==5*65536
    for j,w in enumerate(blends[name]):
        if not w:continue
        b=floats('work/residual-'+str(j)+'.dat')
        assert len(a)==len(b)
        for k,v in enumerate(b):a[k]+=v*w
    p='work/'+name+'.dat'
    Path(p).write_bytes(a.tobytes())
    return p
if __name__=='__main__':
    v={k:sha(blend(k)) for k in blends}
    print(v)
