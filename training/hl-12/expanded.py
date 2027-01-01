from stages import *
from array import array
def patch(i,key):
    if key.startswith('flat'):return 'off'
    return 'work/zone-'+str(i)+'-'+key+'.dat'
def create(i,key):
    z={'shape':(0,90,0,185),'near':(0,390,0,0),'mix':(0,195,120,85)}[key]
    a=array('f',[0.])*262144
    for j,w in enumerate(z):
        if w:
            b=array('f',Path(f'work/patch-{i}-{j}.dat').read_bytes())
            assert len(b)==len(a)
            for k,v in enumerate(b):a[k]+=v*w
    Path(patch(i,key)).write_bytes(a.tobytes())
def primary(i):
    order=shortlist(i)
    r=scores(i)
    # Require a positive pooled gain with no decline of >1% on the second panel.
    cand=[k for k in order if result('retest',i,k)['wins']>=result('retest',i,'old')['wins']-result('retest',i,k)['games']*.01]
    return max(cand,key=lambda k:r[k])
def probe(i,key,tag,offset,n,src='screen',settings=None):
    p=patch(i,key)
    st=f'{i}-{key}'
    model=primary(i)
    cmd=['bin/opt',str(n),str(offset),*(settings or args)]
    spec=dict(cmd=cmd,table=model,digest=sha(path(i,model)),patch=sha(p) if p!='off' else None,bin=sha('bin/opt'),source=src,stage=i)
    d=Path('experiments')/tag;d.mkdir(exist_ok=True,parents=True)
    rec=d/(st+'.json'); raw=d/(st+'.txt.gz')
    if rec.exists():
        v=read(rec)
        assert v['spec']==spec and sha(raw)==v['archive']
        return v['metrics']
    out=Path('work')/(st+'-'+tag+'.txt')
    e=env(LOG=str(out),ARRIVALS=str(i),**{'PART'+str(i):str(path(i,model)),'PATCH'+str(i):p})
    with open('work/'+src+'.txt','rb') as f:r=sp.check_output(cmd,stdin=f,text=True,env=e)
    m={k:float(v) if k in ('cpu','us') else int(v) for k,v in [x.split('=') for x in r.split()]}
    with gzip.open(raw,'wb') as fp:fp.write(out.read_bytes())
    assert m['games']==n and sum(int(x.split()[1]) for x in out.read_bytes().splitlines())==m['wins']
    store(rec,dict(spec=spec,metrics=m,archive=sha(raw)))
    return m
def options(i):
    return ['flat']+sorted(['shape','near','mix'],key=lambda k:(-result('zones',i,k)['wins'],result('zones',i,k)['cpu']))[:1]
def summary(tag):
    for i in range(1,5):
        ks=['flat','shape','near','mix'] if tag=='zones' else options(i)
        print(tag,i,primary(i),[(k,result(tag,i,k)['wins'],round(result(tag,i,k)['us'],1)) for k in ks],flush=True)
if __name__=='__main__':
    for i in range(1,5):
        for k in ['near','mix','shape']:create(i,k)
    offsets=[0,1792,2048,1888,1344]
    n=[0,640,768,704,544]
    parallel([lambda i=i,k=k:probe(i,k,'zones',offsets[i],n[i]) for i in (4,1,2,3) for k in ('flat','shape','near','mix')])
    summary('zones')
    m=[0,896,960,808,640]
    parallel([lambda i=i,k=k:probe(i,k,'zconfirm',offsets[i]+n[i],m[i]) for i in (4,1,2,3) for k in options(i)])
    summary('zconfirm')
