"""Count milestones from already verified moves, without more strategy calls."""
import sys,subprocess as sp,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import read,store
src=Path('audit.cpp').read_text()
def edit(a,b):
    global src
    assert src.count(a)==1
    src=src.replace(a,b)
edit('    while(cin>>','    long count[6]={};\n    while(cin>>')
edit('        int t=0,','        bool mark[6]={};\n        int t=0,')
edit('            if(t==(int)history.size())break;', '''            if(mx==14){
                int c[16]={};
                for(int k:g)c[k]++;
                mark[0]=true;
                mark[1]|=c[13]>0||c[14]>1;
                mark[2]|=(c[13]>0&&c[12]>0)||c[13]>1||c[14]>1;
                mark[3]|=c[13]>1||c[14]>1;
                mark[4]|=c[14]>1;
            }
            if(t==(int)history.size())break;''')
edit('        assert(atHalf==prefix);','''        assert(atHalf==prefix);
        mark[5]=(mx==15);
        for(int j=0;j<6;j++){
            if(j>0)assert(!mark[j]||mark[j-1]);
            count[j]+=mark[j];
        }''')
edit('    cout<<seeds.size()', '    for(int i=0;i<6;i++)cout<<count[i]<<" ";\n    cout<<seeds.size()')
w=Path('work');w.mkdir(exist_ok=True)
(w/'stages.cpp').write_text(src)
sp.run(['clang++','-std=c++20','-O3','work/stages.cpp','-o','work/stages'],check=True)
out={}
for tag,parts in [('hl10',['../hl-10/focused/formal/a','../hl-10/focused/formal/b']),('hl11',['formal/a','formal/b'])]:
    raw=b''.join(gzip.open(p+'.txt.gz','rb').read() for p in parts)
    vals=list(map(int,sp.check_output(['work/stages'],input=raw).split()))
    m=vals[:6]
    assert m[0]==vals[10] and m[-1]==vals[11]
    out[tag]=dict(zip(['half','rebuild3072','rebuild1536After3072','pair3072','pair6144','win'],m))
if Path('stages.json').exists():assert read('stages.json')==out
else:store('stages.json',out)
print(out)
