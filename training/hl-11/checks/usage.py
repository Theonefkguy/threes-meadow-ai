"""Instrument the frozen selector in a temporary copy. Never use these timings."""
from pathlib import Path
import os,gzip,subprocess as sp,json,shutil
root=Path(__file__).resolve().parent.parent
os.chdir(root)
frozen=json.loads(Path('formal/freeze.json').read_text())
w=Path('work/usage')
w.mkdir(exist_ok=True)
for p in list(root.glob('*.h'))+[root/'main.cpp']:
    shutil.copy2(p,w/p.name)
f=w/'focus.h'
s=f.read_text().replace('int focus(const State &s){','''struct Tally{long steps,forced,two,three,four,five,six,seven,eight,changedFive,changedSix,changedSeven,changedEight,bonus;};
Tally counts[7];
int focus(const State &s){''')
s=s.replace('    if(c.n==1||c.initial[0]>90000){', '''    auto& tally=counts[int(current-banks)];tally.steps++;
    if(c.n==1||c.initial[0]>90000){tally.forced++;''')
s=s.replace('if(depth<=2||count<=1)return c.m[root].dir;', '''if(depth<=2||count<=1){tally.two++;return c.m[root].dir;}
    if(depth==3)tally.three++;else tally.four++;''')
s=s.replace('        int prev=leader;', '''        tally.four--;tally.five++;
        int prev=leader;''')
s=s.replace('        if(rate6>0','        tally.changedFive+=leader!=prev;\n        if(rate6>0')
s=s.replace('                bool finalSeven=', '                tally.five--;tally.six++;tally.changedSix+=t>a;\n                bool finalSeven=')
s=s.replace('                    a=propagate<7>', '                    tally.six--;tally.seven++;bool former=t>a;\n                    a=propagate<7>')
s=s.replace('t=propagate<7>(c.m[other],s);','t=propagate<7>(c.m[other],s);tally.changedSeven+=former!=(t>a);')
s=s.replace('                        a=propagate<8>', '                        tally.seven--;tally.eight++;bool past=t>a;\n                        a=propagate<8>')
s=s.replace('t=propagate<8>(c.m[other],s);','t=propagate<8>(c.m[other],s);tally.changedEight+=past!=(t>a);')
s=s.replace('    float corr[4]={};','    tally.bonus+=specialNext;float corr[4]={};')
f.write_text(s)
m=w/'main.cpp'
s=m.read_text().replace('    auto warm=game(777u);','    auto warm=game(777u);memset(counts,0,sizeof counts);')
s=s.replace('    long steps=0,late=0,score=0;', '''    for(auto x:counts)cerr<<x.steps<<" "<<x.forced<<" "<<x.two<<" "<<x.three<<" "<<x.four<<" "<<x.five<<" "<<x.six<<" "<<x.seven<<" "<<x.eight<<" "<<x.changedFive<<" "<<x.changedSix<<" "<<x.changedSeven<<" "<<x.changedEight<<" "<<x.bonus<<endl;
    long steps=0,late=0,score=0;''')
m.write_text(s)
samples=[]
for p in 'ab':samples.extend(gzip.open(f'formal/{p}.txt.gz','rb').readlines()[::16])
from diagnostic_build import build
build(w,"usage")
(w/'starts').write_bytes(b''.join(x.split()[0]+b'\n' for x in samples))
env=dict(os.environ,MODEL='model.dat',FINISH='finish.dat',CLIMB='climb.dat',LOG=str(w/'moves'),STARTS=str(w/'starts'))
r=sp.run(['bin/usage',str(len(samples)),'0',*frozen['args']],env=env,check=True,text=True,capture_output=True)
rows=[list(map(int,s.split())) for s in r.stderr.splitlines()]
assert (w/'moves').read_bytes()==b''.join(samples)
assert len(rows)==7 and all(x[0]==sum(x[1:9]) for x in rows)
total=[sum(c) for c in zip(*rows)]
assert total[0]==sum(len(s.split()[-1]) for s in samples)
keys='steps forcedOrWin depth2 depth3 depth4 depth5 depth6 depth7 depth8 changesAt5 changesAt6 changesAt7 changesAt8 bonusForecast'.split()
out=dict(games=len(samples),every=16,stages=[dict(zip(keys,r)) for r in rows],combined=dict(zip(keys,total)))
Path('usage.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out))
