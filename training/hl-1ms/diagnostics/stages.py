"""Post-survey replay. Count the highest milestone reached in each archived game."""
import gzip,os,sys,json,hashlib,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
checked=read('verified.json')
assert checked['summary']==sha('results.json')
assert checked['starts']==sha('starts.json')
f=read('freeze.json')
base=Path('../hl-13')
frozen=read(base/'formal/freeze.json')
assert sha(base/'audit.cpp')==frozen['sources']['audit.cpp']
src=(base/'audit.cpp').read_text()
def inject(anchor,code):
    global src
    assert src.count(anchor)==1
    src=src.replace(anchor,code+'\n'+anchor)
inject('        int t=0,','        int stage=0;')
inject('            if(t==(int)history.size())break;', '''
            if(mx==14){
                int c[16]={};for(int x:g)c[x]++;
                int k=1;
                if(c[14]>=2)k=9;
                else if(c[13]>=2)k=8;
                else if(c[13]&&c[12]){
                    k=c[12]>=2?7:c[11]>=2?6:c[11]&&c[10]?5:c[11]?4:3;
                }else if(c[13])k=2;
                stage=max(stage,k);
            }''')
inject('        assert(atHalf==prefix);','        cout<<seed<<" "<<(mx==15?10:stage)<<"\\n";')
work=Path('work')
work.mkdir(exist_ok=True)
(work/'milestones.cpp').write_text(src)
sp.run(['clang++','-std=c++20','-O3','work/milestones.cpp','-o','work/milestones'],check=True)
groups=read('starts.json')['groups']
output={}
for name,info in read('results.json')['arms'].items():
    raw=b''
    for key in groups:
        path=f'games/{name}/{key}.txt.gz'
        assert sha(path)==checked['files'][path]
        with gzip.open(path) as fp:raw+=fp.read()
    rows=sp.check_output(['work/milestones'],input=raw).splitlines()
    turns=[list(map(int,r.split())) for r in rows[:-1]]
    assert [k for k,_ in turns]==sum(groups.values(),[])
    hit=[len(turns)]+[sum(v>=i for k,v in turns) for i in range(1,11)]
    total=info['total']
    assert hit[0]==total['games'] and hit[1]==total['hits6144'] and hit[-1]==total['hits12288']
    output[name]=dict(counts=hit,conversion=[b/a for a,b in zip(hit,hit[1:])])
    print(name,hit)
report=dict(inputs=sha('results.json'),labels=['start','6144','+3072','+1536','+768','+384 or higher',
    'second 768 or higher','second 1536 or higher','second 3072','second 6144','12288'],arms=output)
result=Path('diagnostics/milestones.json')
if result.exists():assert read(result)==report
else:result.write_text(json.dumps(report,indent=2)+'\n')
