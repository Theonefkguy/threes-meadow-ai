"""Bounded block queue with resumable metadata. One logical game per native single-thread engine."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,sys,subprocess as sp,time,signal,threading
from run import D,W,trial,manifest,keys,read,sha
def worker(k,mode):
    if (D/mode/(k+'.json')).exists():return
    sp.run([sys.executable,'-B','extended/worker.py',k,mode],check=True,env=trial.clean())
def handle(k):
    worker(k,'new')
    worker(k,'control')
def handoff(pid):
    cmd=sp.check_output(['ps','-p',str(pid),'-o','command='],text=True)
    assert 'extended/run.py' in cmd
    while not (D/'new/a7.json').exists():time.sleep(3)
    os.kill(pid,signal.SIGCONT)
    print(trial.now(),'serial driver released after a7 record; it will stop at the serial-only timestamp check',flush=True)
    for _ in range(240):
        if (D/'new/a6.json').exists():break
        time.sleep(3)
    assert (D/'new/a6.json').exists()
    worker('a6','control')
if __name__=='__main__':
    manifest(False)
    pending=['a7']+['b'+str(i) for i in range(8)]+['a'+str(i) for i in range(6)]
    with ThreadPoolExecutor(max_workers=15) as pool:
        fs=[pool.submit(handle,k) for k in pending]
        if len(sys.argv)==2:handoff(int(sys.argv[1]))
        else:fs.append(pool.submit(handle,'a6'))
        for f in fs:f.result()
    for k in keys:
        for mode in ('new','control'):assert (D/mode/(k+'.json')).exists()
    print(trial.now(),'queue complete',flush=True)
