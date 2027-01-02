"""Search-only budget survey with unchanged HL-13 weights and preview policy."""
from pathlib import Path
import sys,os,subprocess as sp,gzip,time
D=Path(__file__).resolve().parent
ROOT=D.parent
BASE=ROOT/'hl-13'
sys.path.insert(0,str(BASE))
from results import sha,read,store
os.chdir(BASE)
from stages import env
os.chdir(D)
selection=read(BASE/'selection.json')
def setting(level):
    # Interpolate search widths. Zero-based positions in the frozen argument list.
    def lin(low,high):return round(low+(high-low)*level,5)
    def ix(low,high):return round(lin(low,high))
    overrides={
        3:ix(550,750),4:ix(125,230),5:11,6:ix(124,165),7:ix(170,275),8:ix(210,345),9:ix(115,207),10:ix(65,160),
        11:ix(19,48),13:ix(4,6),15:ix(5,7),16:ix(30,65),
        17:lin(.061,.010),18:lin(.013,.0015),19:lin(1.95,.85),20:ix(88,166),21:ix(49,115),
        23:ix(10,14),24:ix(12,14),25:ix(12,14),26:lin(.78,.35),27:lin(1.4,.65),28:ix(4,6),29:ix(3,5),
        36:lin(1.55,.91),37:lin(.68,.44),38:ix(4,6),45:ix(3,6),46:ix(4,6),47:lin(1.7,1.0),48:lin(1.05,.7),
        51:ix(198,335),54:ix(4,6),56:ix(95,165),57:ix(55,115),58:ix(200,325),
        62:ix(114,202),63:ix(65,138),69:ix(10400,6144),70:ix(1,3),71:ix(31,78),
        74:ix(-60,100),75:ix(-10,105),79:ix(8560,6650),80:ix(16,10),81:ix(15,11),82:ix(19,15),
        83:ix(3650,3072),85:ix(6010,3150),86:ix(1,3),87:ix(12,58),88:ix(11820,9600),89:ix(0,2),90:ix(7,33)}
    args=selection['args'].copy()
    for i,value in overrides.items():args[i]=str(value)
    return dict(level=level,args=args,forecast=selection['forecast'],program=selection['program'],settings={str(i):str(v) for i,v in overrides.items()})
def pilot(level,n,seed,tag):
    profile=setting(level)
    assert sha(BASE/'bin/opt')==profile['program']
    path=Path('calibration')/(tag+'.json')
    record=dict(profile=profile,n=n,seed=seed)
    if not path.exists():
        r=sp.run(['bin/opt',str(n),str(seed),*profile['args']],cwd=BASE,env=env(**profile['forecast']),capture_output=True,text=True,check=True)
        assert not r.stderr
        # Intentionally discard pilot performance; choose solely on CPU time.
        info=dict(t.split('=') for t in r.stdout.split())
        store(path,dict(input=record,us=float(info['us']),steps=int(info['steps']),cpu=float(info['cpu'])))
    a=read(path)
    assert a['input']==record
    print(tag,level,n,a['us'],flush=True)
    return a['us']
if __name__=='__main__':pilot(.60,12,133500094,'probe-0')
