"""Post-hoc decomposition of the fixed evaluation by nested endgame milestones."""
from pathlib import Path
import gzip,subprocess as sp,sys,os
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.chdir(root)
from results import read,store,sha
assert sha('formal/paired.json')==read('formal/checks.json')['paired']
src=Path('audit.cpp').read_text()
def inject(where,code):
    global src
    assert src.count(where)==1
    src=src.replace(where,code+'\n'+where)
inject('        int t=0,','        int stage=0;')
inject('            if(t==(int)history.size())break;', '''
            if(mx==14){
                int c[16]={};for(int x:g)c[x]++;
                if(c[14]>=2)stage=max(stage,7);
                else if(c[13]>=2)stage=max(stage,6);
                else if(c[13]&&c[12]){
                    int k=c[12]>=2?5:c[11]>=2?4:c[11]&&c[10]?3:c[11]?2:1;
                    stage=max(stage,k);
                }
            }''')
inject('        assert(atHalf==prefix);','        cout<<seed<<" "<<(mx==15?8:stage)<<"\\n";')
work=Path('work')
work.mkdir(exist_ok=True)
(work/'arrivals.cpp').write_text(src)
sp.run(['clang++','-std=c++20','-O3','work/arrivals.cpp','-o','work/arrivals'],check=True)
groups=read('formal/starts.json')['groups']
verified=read('formal/verified.json')['files']
def collect(key):
    out=[]
    for version in ['old','new']:
        name=version+'/'+key+'.txt.gz'
        p=Path('formal')/name;assert sha(p)==verified[name]
        data=sp.check_output(['work/arrivals'],input=gzip.open(p).read()).splitlines()
        rows=[list(map(int,r.split())) for r in data[:-1]]
        assert [r[0] for r in rows]==groups[key]
        out.append([r[1] for r in rows])
    return list(zip(*out))
with ThreadPoolExecutor(12) as pool:
    pairs=[pair for chunk in pool.map(collect,groups) for pair in chunk]
labels=['6144+3072+1536','+768','+768+384 or higher','two 768 or higher','two 1536 or higher','two 3072','two 6144','12288']
analysis=[]
for i,name in enumerate(labels,1):
    old=sum(x>=i for x,y in pairs)
    new=sum(y>=i for x,y in pairs)
    analysis.append(dict(stage=name,old=old,new=new,net=new-old,newOnly=sum(x<i<=y for x,y in pairs),oldOnly=sum(y<i<=x for x,y in pairs)))
for version in ('old','new'):
    assert [analysis[i][version] for i in (0,5,6,7)]==read('formal/paired.json')['combined'][version]['counts'][3:]
groups2={}
for category,subset in [('both',[(x,y) for x,y in pairs if min(x,y)>=1]),('oldOnly',[(x,y) for x,y in pairs if y<1<=x]),('newOnly',[(x,y) for x,y in pairs if x<1<=y])]:
    groups2[category]=dict(n=len(subset),winsOld=sum(x==8 for x,y in subset),winsNew=sum(y==8 for x,y in subset))
store('diagnostics/arrivals.json',dict(source=sha('formal/paired.json'),milestones=analysis,triple=groups2))
print([(r['old'],r['new'],r['net']) for r in analysis])
print(groups2)
