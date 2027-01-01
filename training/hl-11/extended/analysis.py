"""Independent matrix replay, matched comparison, precision checks and full resimulation sample."""
from pathlib import Path
import concurrent.futures as cf
import gzip,math,sys,subprocess as sp,statistics,hashlib,shutil
from run import D,W,keys,trial,saved,manifest,sha,read,store,N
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
    gate=[j for j,s in enumerate(ma) if s[2]]
    def desc(records,marks):
        values=[score(int(x.split()[2])) for x in records]
        return dict(steps=describe([len(x.split()[-1]) for x in records]),score=describe(values),
            counts=[len(records)]+[sum(bool(a) for a in col) for col in zip(*marks)],
            maxRank=dict(sorted(Counter(x.split()[1].decode() for x in records).items())))
    def c(ix,idx):
        return compare([int(ma[i][idx]>0) for i in ix],[int(mb[i][idx]>0) for i in ix])
    return dict(new=desc(new,ma),old=desc(old,mb),wins=c(range(len(rows)),5),stage=c(gate,3),
        deltaScore=describe([score(int(a.split()[2]))-score(int(b.split()[2])) for a,b in zip(new,old)]),
        changed=sum(x!=y for x,y in zip(new,old)))
def recompute(rows):
    result={}
    path=D/'recomputation.json'
    fn=read('formal/freeze.json')
    exe=Path('work/clean/bin/opt')
    refresh=not path.exists() or '--recompute' in sys.argv
    if refresh:
        if not exe.exists():
            exe.parents[1].mkdir(exist_ok=True,parents=True)
            for k in fn['sources']:shutil.copy2(k,exe.parents[1]/k)
            sp.run(['./release.sh'],check=True,cwd=exe.parents[1])
        assert sha(exe)==fn['binary']
    for idx,t in enumerate(['new','old']):
        trace=[z[idx] for z in rows[::128]]
        expected=b''.join(trace)
        if refresh:
            def repeat(i):
                starts=W/('sample-'+t+str(i)+'.txt')
                subset=trace[i::8]
                starts.write_bytes(b''.join(x.split()[0]+b'\n' for x in subset))
                log=W/('test-'+t+str(i))
                env=trial.clean(STARTS=str(starts),LOG=str(log),BRIDGE='bridge.dat' if idx==0 else 'climb.dat')
                sp.run([str(exe),str(len(subset)),'0',*trial.args],env=env,stdout=sp.PIPE,check=True)
                assert log.read_bytes()==b''.join(subset)
            with cf.ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(repeat,range(8)))
        result[t]=dict(games=len(trace),steps=sum(len(x.split()[-1]) for x in trace),binary=fn['binary'],actions=hashlib.sha256(expected).hexdigest())
        # Full games in the reference Python API, including an extra sample with table-dependent outcomes.
        subset=[z[idx] for z in rows[::256]]
        switches=[z[idx] for i,z in enumerate(rows) if i%256 and bool(z[2][-1])!=bool(z[3][-1])][:32]
        assert len(switches)==32
        sample=W/('python-'+t)
        sample.write_bytes(b''.join(subset+switches))
        def reference(i):
            path=W/('python-'+t+str(i)+'.txt')
            path.write_bytes(b''.join((subset+switches)[i::8]))
            sp.run([sys.executable,'-B','replay.py',str(path)],check=True,stdout=sp.DEVNULL)
        with cf.ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(reference,range(8)))
        result[t]['python']=len(subset+switches)
    saved(path,result)
    return result
def run():
    assert '--recompute' not in sys.argv or '--verify' in sys.argv
    seeds=manifest(True)['groups']
    for k,h in read(D/'verified.json')['files'].items():assert sha(D/k)==h,k
    assert abs(upper_tail(4,3,.5)-.3125)<1.e-10
    binary()
    panels={};stats=read(D/'results.json')
    blocks=read(D/'blocks.json')
    def audit_block(k):
        current=gzip.open(D/'new'/(k+'.txt.gz')).readlines()
        cmp=gzip.open(D/'control'/(k+'.txt.gz')).readlines()
        assert [int(x.split()[0]) for x in current]==seeds[k]
        m,z=mark(current)
        assert z==[blocks[k][key] for key in ('games','steps','hits1536','hits3072','hits6144','hits12288','lateSteps','totalScore')]
        changes=[i for i,x in enumerate(m) if x[2]]
        assert len(changes)==len(cmp)
        alternate=current.copy()
        for i,b in zip(changes,cmp):
            t=m[i][2];a=current[i]
            assert b.split()[0]==a.split()[0] and b.split()[-1][:t]==a.split()[-1][:t]
            alternate[i]=b
        m0,z0=mark(alternate)
        assert all(a[:3]==b[:3] for a,b in zip(m,m0))
        control=read(D/'control'/(k+'.json'))
        v=dict(x.split('=') for x in control['stdout'].split())
        assert z0[5]==int(v['wins']) and sum(bool(y[3]) for y in m0)==int(v['pairs'])
        return k,list(zip(current,alternate,m,m0))
    with cf.ThreadPoolExecutor(max_workers=8) as ex:panels=dict(ex.map(audit_block,keys))
    allrows=[z for k in keys for z in panels[k]]
    counts=recompute(allrows)
    results={}
    for label in ('a','b','combined'):
        current=[z for k in keys if label=='combined' or label==k[0] for z in panels[k]]
        item=paired(current)
        r=stats[label]
        assert item['new']['counts'][0]==r['games'] and item['new']['counts'][1]==r['hits6144'] and item['new']['counts'][-1]==r['hits12288']
        assert item['new']['score']['mean']==r['meanScore']
        n=r['games'];w=r['hits12288']
        item['test17']=dict(exactPAbove=upper_tail(n,w,.17),oneSidedLower95=lower_bound(n,w),wilson95=wilson(w,n))
        results[label]=item
    r=stats['combined'];x=results['combined']
    assert r['target']==(r['hits12288']>=2786 and r['meanMicroseconds']<=100)
    saved(D/'paired.json',results)
    batch={}
    for k in keys:
        a=blocks[k]
        batch[k]=dict(hits=a['hits12288'],rate=a['rate'],us=a['meanMicroseconds'],old=sum(bool(row[3][5]) for row in panels[k]))
    saved(D/'stability.json',batch)
    saved(D/'checks.json',dict(analysis=sha(D/'analysis.py'),replayNew=len(allrows),replayOld=len(allrows),samples=counts,primary=sha(D/'verified.json'),
        paired=sha(D/'paired.json'),stability=sha(D/'stability.json'),summary=sha(D/'results.json'),replication=sha(D/'recomputation.json')))
    for k,v in stats.items():print(k,v['games'],v['hits6144'],v['hits12288'],round(v['rate']*100,4),v['meanMicroseconds'],v['meanScore'],v['target'])
    print('counts',x['new']['counts'],x['old']['counts'])
    for t in ['stage','wins','test17']:print(t,x[t])
    print('verified',len(allrows))
if __name__=='__main__':run()
