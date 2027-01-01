"""Independent matrix replay, matched comparison, precision checks and full resimulation sample."""
from pathlib import Path
import concurrent.futures as cf
import gzip,math,sys,subprocess as sp,statistics,hashlib,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark import D,W,keys,saved,manifest,sha,read,store,N,OLD,env
from results import wilson,score,summarize
from replay import replay
from collections import Counter

def upper_tail(n,k,p):
    if k<=0:return 1.
    if k>n or p<=0:return 0.
    if p>=1:return 1.
    # Sum the binomial probability at the observed count and all larger counts.
    log_a=math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+k*math.log(p)+(n-k)*math.log1p(-p)
    if log_a<-740:return 0. if k>p*n else 1.
    val=math.exp(log_a)
    terms=[val]
    for i in range(k,n):
        val*=((n-i)/(i+1))*(p/(1-p))
        terms.append(val)
        if val==0:break
    return min(1.,math.fsum(terms))
def lower_bound(n,k):
    if k==0:return 0.
    l=0.;h=k/n
    for _ in range(50):
        m=(l+h)/2
        if upper_tail(n,k,m)<.05:l=m
        else:h=m
    x=(l+h)/2
    assert abs(upper_tail(n,k,x)-.05)<1.e-7
    return x
def compare(a,b):
    assert len(a)==len(b)
    d=[x-y for x,y in zip(a,b)]
    n=len(d);m=statistics.mean(d)
    w=1.95996398454*statistics.stdev(d)/math.sqrt(n)
    u=d.count(1);v=d.count(-1)
    assert u-v==sum(a)-sum(b)
    # Discordant pairs under the sharp null are equiprobable.
    pval=min(1.,(2*sum(math.comb(u+v,i) for i in range(min(u,v)+1)))/(1<<(u+v)))
    assert math.isclose(pval,min(1.,2*upper_tail(u+v,max(u,v),.5)),abs_tol=1e-9)
    return dict(n=n,new=sum(a),old=sum(b),newOnly=u,oldOnly=v,both=sum(a)-u,gain=m,ci=[m-w,m+w],mcnemar=pval)
def describe(v):
    n=len(v);sd=statistics.stdev(v);mu=statistics.mean(v);err=1.96*sd/math.sqrt(n)
    v=sorted(v)
    return dict(mean=mu,ci=[mu-err,mu+err],sd=sd,median=statistics.median(v),p10=v[math.ceil(n*.10)-1],p90=v[math.ceil(n*.90)-1])
def binary():
    # Instrument only the independent referee with stage counters. No policy code is included.
    x=Path('audit.cpp').read_text()
    def replace(before,after):
        nonlocal x
        assert x.count(before)==1
        x=x.replace(before,after)
    replace('        int t=0,','        int reached[6]={};\n        int t=0,')
    replace('            if(t==(int)history.size())break;', '''            if(mx==14){
                int c[16]={};for(int z:g)c[z]++;
                bool yes[5]={true,c[13]>=1,c[13]==1&&c[12]>=1&&c[14]==1,c[13]>=2,c[14]>=2};
                for(int j=0;j<5;j++)if(!reached[j]&&yes[j])reached[j]=t;
            }
            if(t==(int)history.size())break;''')
    replace('        assert(atHalf==prefix);','''        assert(atHalf==prefix);
        if(mx==15)reached[5]=t;
        assert((atHalf<0?0:atHalf)==reached[0]);
        cout<<seed;
        for(int i=0;i<6;i++){
            if(i>0&&reached[i])assert(reached[i-1]&&reached[i-1]<=reached[i]);
            cout<<" "<<reached[i];
        }
        cout<<"\\n";''')
    (W/'marks.cpp').write_text(x)
    sp.run(['clang++','-std=c++20','-O3',str(W/'marks.cpp'),'-o',str(W/'marks')],check=True)
def mark(rows):
    q=sp.check_output([str(W/'marks')],input=b''.join(rows)).splitlines()
    assert len(q)==len(rows)+1
    last=list(map(int,q[-1].split()))
    r=[list(map(int,t.split())) for t in q[:-1]]
    assert all(len(x)==7 for x in r)
    assert [x[0] for x in r]==[int(row.split()[0]) for row in rows]
    assert last[0]==len(r) and last[4]==sum(bool(x[1]) for x in r) and last[5]==sum(bool(x[6]) for x in r)
    return [t[1:] for t in r],last
def paired(rows):
    new,old,ma,mb=map(list,zip(*rows))
    def desc(records,marks):
        values=[score(int(x.split()[2])) for x in records]
        return dict(steps=describe([len(x.split()[-1]) for x in records]),score=describe(values),
            counts=[len(records)]+[sum(bool(a) for a in col) for col in zip(*marks)],
            maxRank=dict(sorted(Counter(x.split()[1].decode() for x in records).items())))
    def c(ix,idx):
        return compare([int(ma[i][idx]>0) for i in ix],[int(mb[i][idx]>0) for i in ix])
    return dict(new=desc(new,ma),old=desc(old,mb),wins=c(range(len(rows)),5),
        unconditionalStages=[c(range(len(rows)),i) for i in range(6)],
        deltaScore=describe([score(int(a.split()[2]))-score(int(b.split()[2])) for a,b in zip(new,old)]),
        changed=sum(x!=y for x,y in zip(new,old)))
def sample(rows):
    checks={}
    for idx,t in enumerate(['new','old']):
        subset=[z[idx] for z in rows[::256]]
        switches=[z[idx] for i,z in enumerate(rows) if i%256 and bool(z[2][-1])!=bool(z[3][-1])][:32]
        assert len(switches)==32
        def reference(i):
            path=W/('python-'+t+str(i)+'.txt')
            path.write_bytes(b''.join((subset+switches)[i::8]))
            sp.run([sys.executable,'-B','replay.py',str(path)],check=True,stdout=sp.DEVNULL)
        with cf.ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(reference,range(8)))
        checks[t]=len(subset+switches)
    return checks
def run():
    seeds=manifest(True)[0]['groups']
    for k,h in read(D/'verified.json')['files'].items():assert sha(D/k)==h,k
    assert abs(upper_tail(4,3,.5)-.3125)<1.e-10
    binary()
    stats=read(D/'results.json')
    blocks={k:read(D/(k+'-blocks.json')) for k in ('new','old')}
    def audit_block(k):
        a=[]
        for mode in ('new','old'):
            current=gzip.open(D/mode/(k+'.txt.gz')).readlines()
            assert [int(x.split()[0]) for x in current]==seeds[k]
            m,z=mark(current)
            assert z==[blocks[mode][k][key] for key in ('games','steps','hits1536','hits3072','hits6144','hits12288','lateSteps','totalScore')]
            a.extend([current,m])
        return k,list(zip(a[0],a[2],a[1],a[3]))
    with cf.ThreadPoolExecutor(max_workers=8) as ex:panels=dict(ex.map(audit_block,keys))
    merged=[z for k in keys for z in panels[k]]
    checks=sample(merged)
    out={}
    for label in ('a','b','combined'):
        item=paired([z for k in keys if label=='combined' or k[0]==label for z in panels[k]])
        for tag in ('new','old'):
            r=stats[tag][label]
            assert item[tag]['counts'][0]==r['games'] and item[tag]['counts'][1]==r['hits6144'] and item[tag]['counts'][-1]==r['hits12288']
            assert item[tag]['score']['mean']==r['meanScore']
        r=stats['new'][label]
        n=r['games'];w=r['hits12288']
        item['test17']=dict(exactPAbove=upper_tail(n,w,.17),oneSidedLower95=lower_bound(n,w),wilson95=wilson(w,n))
        out[label]=item
    saved(D/'paired.json',out)
    block=stats['new']['combined']
    assert stats['passed']==(block['hits12288']>=2786 and stats['timing']['meanMicroseconds']<=100)
    saved(D/'checks.json',dict(replayNew=len(merged),replayOld=len(merged),python=checks,primary=sha(D/'verified.json'),
              paired=sha(D/'paired.json'),analysis=sha('checks/analysis.py'),summary=sha(D/'results.json')))
    for name in ('old','new'):
        for k,v in stats[name].items():print(name,k,v['games'],v['hits6144'],v['hits12288'],round(v['rate']*100,4),round(v['meanMicroseconds'],4),round(v['meanScore'],2))
        print(name,out['combined'][name]['counts'])
    print('wins',out['combined']['wins'])
    print('test17',out['combined']['test17'])
    print('single',stats['timing']['meanMicroseconds'],stats['timing']['microsecondsCI'],stats['passed'])
if __name__=='__main__':run()
