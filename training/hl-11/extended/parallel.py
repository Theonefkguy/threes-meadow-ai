"""Validate original immutable block records with overlapping times allowed across independent blocks."""
import concurrent.futures as cf
from run import D,W,N,keys,sha,read,saved,trial,manifest,record,unpack,summarize,sp,gzip
import sys,math

def verify_block(k,created,starts):
    cmd=['bin/opt',str(N),'0',*trial.args]
    p,c,new=record(k,'new',cmd,''.join(str(s)+'\n' for s in starts).encode(),True)
    assert created<=new['start']
    rows,times,v=unpack(p,c,starts,17.)
    fields=dict(x.split('=',1) for x in new['stdout'].split())
    assert fields['us']==f"{v['meanMicroseconds']:.4f}"
    assert fields['avgScore']==f"{v['meanScore']:.3f}"
    for value in ['1536','3072','6144','12288']:
        assert int(fields[value])==v['hits'+value]
    assert int(fields['lateSteps'])==v['lateSteps'] and int(fields['steps'])==v['steps']
    assert abs(float(fields['cpu'])-v['cpuSeconds'])<.000051
    assert fields['n']==str(N)
    with gzip.open(p) as f:data=f.read()
    raw,_,old=record(k,'control',cmd,data,True)
    assert new['finish']<=old['start']
    with gzip.open(raw) as f:output=f.read()
    a=list(map(int,sp.check_output(['bin/audit'],input=output).split()))
    oc=dict(x.split('=') for x in old['stdout'].split())
    assert int(oc['games'])==a[0] and int(oc['wins'])==a[5]
    return k,(rows,times,v,new,old)
def execute():
    m=manifest(True)
    groups=m['groups']
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        fs=[pool.submit(verify_block,k,m['created'],groups[k]) for k in keys]
        blocks=dict(f.result() for f in fs)
    bykey={k:blocks[k][2] for k in keys}
    saved(D/'blocks.json',bykey)
    for a,b in zip(keys[:6],keys[1:7]):assert blocks[a][3]['finish']<=blocks[b][3]['start']
    def pool(q):
        return summarize([z for k in q for z in blocks[k][0]],[z for k in q for z in blocks[k][1]],17.)
    out=dict(a=pool(keys[:8]),b=pool(keys[8:]),combined=pool(keys))
    timing=dict(serial=pool(keys[:6]),transition=pool(keys[6:7]),parallel=pool(keys[7:]))
    for k in ['games','hits6144','hits12288','totalScore','steps','cpuSeconds']:
        assert math.isclose(sum(x[k] for x in timing.values()),out['combined'][k],rel_tol=1e-11)
        assert math.isclose(out['a'][k]+out['b'][k],out['combined'][k],rel_tol=1e-11)
    saved(D/'results.json',out)
    saved(D/'times.json',timing)
    assert out['combined']['games']==16384
    names=[D/f for f in ['starts.json','freeze.json','blocks.json','results.json','amendment.md','times.json','dispatch.py','worker.py','parallel.py']]
    names.extend(p for d in ['new','control'] for p in sorted((D/d).iterdir()))
    assert len(list((D/'new').iterdir()))==48 and len(list((D/'control').iterdir()))==32
    saved(D/'verified.json',dict(files={str(p.relative_to(D)):sha(p) for p in names},new=16384))
    for name,row in timing.items():print(name,row['games'],row['meanMicroseconds'],row['hits12288'])
    print('validated all primary and control blocks',trial.now())
if __name__=='__main__':execute()
