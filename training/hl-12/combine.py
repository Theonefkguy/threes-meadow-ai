from pathlib import Path
from array import array
from results import read,sha,store
from concurrent.futures import ProcessPoolExecutor
# Components in order: longer, near, medium, relative strength.
variants={'old':(0,0,0,0),'near':(0,270,0,0),'bold':(0,500,0,0),'balanced':(0,210,84,95),'trend':(110,75,75,0),'shape':(0,0,0,180)}
def path(i,name):return Path('work')/(f'mix-{i}-'+name+'.dat')
def build(i):
    n=65536*5*4
    model=Path('model.dat').read_bytes()
    raw=[model[n:2*n],model[2*n:4*n],Path('climb.dat').read_bytes(),Path('climb.dat').read_bytes(),Path('bridge.dat').read_bytes()][i]
    assert len(raw)==n*(1+(i==1))
    w=[array('f',Path(f'work/change-{i}-{j}.dat').read_bytes()) for j in range(4)]
    for name,z in variants.items():
        x=array('f',raw)
        for j,k in enumerate(z):
            if not k:continue
            y=w[j]
            for m in range(len(x)):x[m]+=k*y[m%len(y)]
        path(i,name).write_bytes(x.tobytes())
    return {name:sha(path(i,name)) for name in variants}
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:r=list(pool.map(build,range(5)))
    target=Path('experiments/mixtures.json')
    if target.exists():assert read(target)==r
    else:store(target,r)
