from candidates import *
import copy
def archived(tag,chosen):
    lines=Path('work/confirm.txt').read_bytes().splitlines()
    assert len(lines)==2048
    keys=list(chosen)
    def block(k,j):
        m=chosen[k];inputs=lines[j*512:(j+1)*512]
        seeds=[int(x.split()[0]) for x in inputs]
        d=Path('experiments')/tag;d.mkdir(exist_ok=True,parents=True)
        v=k+'-'+str(j)
        out=d/(v+'.txt.gz');f=d/(v+'.json');clk=d/(v+'.clock')
        log=Path('work')/(tag+v+'.moves')
        first=Path('work')/(tag+v+'.seeds')
        first.write_text(''.join(str(x)+'\n' for x in seeds))
        cmd=['bin/opt','512','0',*m['args']]
        names,h=tables(m)
        spec=dict(model=m,cmd=cmd,program=sha('bin/opt'),weights=h,seeds=sha(first))
        if not f.exists():
            raw=sp.check_output(cmd,text=True,env=env(LOG=str(log),STARTS=str(first),CLOCKS=str(clk),**names))
            with gzip.open(out,'wb') as z:z.write(log.read_bytes())
            log.unlink()
        else:
            old=read(f)
            assert old['spec']==spec and old['archive']==sha(out) and old['clock']==sha(clk)
            raw=old['out']
        a,t,r=unpack(out,clk,seeds)
        assert f"us={r['meanMicroseconds']:.4f}" in raw
        v=dict(spec=spec,archive=sha(out),clock=sha(clk),out=raw,metrics=r)
        if f.exists():assert v==read(f)
        else:store(f,v)
        return a,t
    batches=parallel([lambda k=k,j=j:block(k,j) for j in range(4) for k in keys])
    summary={}
    for i,k in enumerate(keys):
        g=batches[i::len(keys)];a=[x for b,t in g for x in b]
        r=summarize(a,[x for b,t in g for x in t])
        print(tag,k,r['games'],r['hits6144'],r['hits12288'],round(r['rate']*100,3),round(r['meanMicroseconds'],3))
        summary[k]=r
    out=Path('experiments/'+tag+'.json')
    if out.exists():assert read(out)==summary
    else:store(out,summary)
    return summary
if __name__=='__main__':archived('historical',models)
