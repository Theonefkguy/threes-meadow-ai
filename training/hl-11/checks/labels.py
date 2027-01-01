"""Audit all offline labels with the independent matrix-based rules, including terminal arrivals."""
import subprocess as sp, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import read,store,sha
s=Path('audit.cpp').read_text()
def edit(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
edit('    while(cin>>','    long eligible=0,pairs=0,held=0,heldPairs=0,used=0,heldRows=0,reached=0;\n    while(cin>>')
edit('        int t=0,','        bool entered=false,pair=false,legal=false,test=(seeds.size()-1)%5==0;\n        int t=0,')
edit('            assert(mx<15);','''            assert(mx<15);
            int count[16]={};
            for(int v:g)count[v]++;
            bool active=count[14]==1&&count[13]==1&&count[12]>=1;
            legal|=active;''')
edit('            int at=edge', '''            if(active){
                int c[16]={};
                for(int v:after)c[v]++;
                if(c[13]<2&&c[14]<2){used++;heldRows+=test;}
            }
            int at=edge''')
edit('            t++;\n            if(mx==14','''            t++;
            if(mx==14){
                int c[16]={};
                for(int v:g)c[v]++;
                entered|=c[14]==1&&c[13]==1&&c[12]>=1;
                pair|=entered&&(c[13]>=2||c[14]>=2);
            }
            if(mx==14''')
edit('        assert(atHalf==prefix);','''        assert(atHalf==prefix);
        reached+=entered;eligible+=legal;held+=test&&legal;
        pairs+=pair;heldPairs+=test&&pair;''')
edit('    cout<<seeds.size()', '''    cout<<reached<<" "<<eligible<<" "<<pairs<<" "<<held<<" "<<heldPairs<<" "<<used<<" "<<heldRows<<" ";
    cout<<seeds.size()''')
Path('work/labels.cpp').write_text(s)
sp.run(['clang++','-std=c++20','-O3','work/labels.cpp','-o','work/labels'],check=True)
assert sha('work/train.txt')==read('inputs.json')['train']['combined']
with open('work/train.txt','rb') as f:r=list(map(int,sp.check_output(['work/labels'],stdin=f).split()))
names='reached eligible successes heldGames heldGoals afterstates held games steps hits1536 hits3072 hits6144 hits12288 lateSteps totalScore'.split()
assert len(names)==len(r)
summary=dict(zip(names,r))
m=read('training.json')['counts'].split()
for k,v in zip(m[::2],m[1::2]):assert summary[k]==int(v),(k,v,summary[k])
assert summary['reached']==3507+4070+3967
file=Path('labels.json')
if file.exists():assert read(file)==summary
else:store(file,summary)
print(summary)
