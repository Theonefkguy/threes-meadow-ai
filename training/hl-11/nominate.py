from confirm import best,metrics,read
from screen import args
from mix import blends,sha
from results import store
from pathlib import Path
import subprocess as sp,os,shutil
name=best()
def choices():
    stats=[metrics('experiments/budget/'+name+'-'+str(i)+'.json') for i in range(3)]
    costs=[x['cpu']-stats[0]['cpu'] for x in stats]
    return sorted([i for i in range(3) if costs[i]<=28],key=lambda i:(stats[i]['pairs']-.2*costs[i],stats[i]['wins'],-costs[i]),reverse=True)
def calibrate(i):
    out=Path('experiments')/('calibration-'+str(i)+'.json')
    cmd=['bin/opt','256','123500001',*args,str(i)]
    if not out.exists():
        env=dict(os.environ,BRIDGE='bridge.dat',CLIMB='climb.dat',MODEL='model.dat',FINISH='finish.dat')
        for k in ('LOG','CLOCKS','STARTS','ARRIVALS'):env.pop(k,None)
        raw=sp.check_output(cmd,text=True,env=env)
        store(out,dict(command=cmd,out=raw,sha=sha('bin/opt'),weights=sha('bridge.dat')))
    v=read(out)
    assert v['sha']==sha('bin/opt') and v['weights']==sha('bridge.dat') and v['command']==cmd
    return float(dict(x.split('=') for x in v['out'].split())['us'])
if __name__=='__main__':
    assert not Path('formal').exists()
    shutil.copyfile('work/'+name+'.dat','bridge.dat')
    sp.run(['./release.sh'],check=True)
    options=choices()
    print(name,options,flush=True)
    remaining=options[:]
    while remaining:
        candidate=remaining[0]
        us=calibrate(candidate)
        print('timing',candidate,us,flush=True)
        if us<=95 or candidate==0:break
        remaining=[x for x in remaining if x<candidate]
    assert us<=100
    store('selection.json',dict(name=name,mix=blends[name],args=args+[str(candidate)],deployed=sha('bridge.dat'),
        timing=us,program=sha('bin/opt'),options=options,plan=sha('experiments/plan.md')))
