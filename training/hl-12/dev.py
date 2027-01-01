"""Compare upright full games without moving any of the previously frozen HL data."""
from expanded import *
from results import unpack,summarize
def tables(model):
    names={};h={}
    for i,name in enumerate(model['parts']):
        p=path(i,name)
        h[str(p)]=sha(p)
        names['PART'+str(i)]=str(p)
    for i,key in enumerate(model['zones'],1):
        p=patch(i,key)
        if p!='off':h[p]=sha(p)
        names['PATCH'+str(i)]=p
    return names,h
def game(tag,k,model,n,seed):
    folder=Path('experiments')/tag;folder.mkdir(exist_ok=True,parents=True)
    rec=folder/(k+'.json');clock=folder/(k+'.clock');log=Path('work')/(tag+'-'+k+'.moves')
    archive=folder/(k+'.txt.gz')
    names,h=tables(model);cmd=['bin/opt',str(n),str(seed),*model['args']]
    info=dict(cmd=cmd,weights=h,program=sha('bin/opt'),model=model)
    if not rec.exists():
        raw=sp.check_output(cmd,env=env(LOG=str(log),CLOCKS=str(clock),**names),text=True)
        with gzip.open(archive,'wb') as f:f.write(log.read_bytes())
        log.unlink()
    else:
        v=read(rec)
        assert info==v['spec'] and v['archive']==sha(archive) and v['clock']==sha(clock)
        raw=v['out']
    a,t,m=unpack(archive,clock,[(seed+0x9e3779b9*j)&0xffffffff for j in range(n)])
    assert f"us={m['meanMicroseconds']:.4f}" in raw and f"12288={m['hits12288']}" in raw
    data=dict(spec=info,archive=sha(archive),clock=sha(clock),out=raw,metrics=m)
    if rec.exists():assert v==data
    else:store(rec,data)
    return a,t
def compare(tag,models,n,start,blocks):
    keys=list(models)
    r=parallel([lambda k=k,j=j:game(tag,k+'-'+str(j),models[k],n,start+j) for j in range(blocks) for k in keys])
    out={}
    for i,k in enumerate(keys):
        g=r[i::len(keys)]
        v=summarize([s for a,t in g for s in a],[x for a,t in g for x in t])
        out[k]=v
        print(tag,k,v['games'],v['hits6144'],v['hits12288'],round(100*v['rate'],3),round(v['meanMicroseconds'],3),round(v['meanScore']),flush=True)
    dst=Path('experiments')/(tag+'.json')
    if dst.exists():assert read(dst)==out
    else:store(dst,out)
    return out
def solo(k,model,n=192,seed=133500022):
    return compare('solo-'+k,{k:model},n,seed,1)[k]
