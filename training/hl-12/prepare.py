from results import read,sha,store
from pathlib import Path
import gzip,shutil
def source():
    base=Path('../hl-11')
    records=read(base/'inputs.json')
    prior=[Path(x) for v in records.values() for x in v['hashes']]
    ext=base/'extended'
    return dict(training=prior+[ext/'new'/('a'+str(i)+'.txt.gz') for i in range(8)],
        screen=[ext/'new'/('b'+str(i)+'.txt.gz') for i in range(8)],
        confirm=[base/'formal'/(k+'.txt.gz') for k in 'ab'])
if __name__=='__main__':
    root=Path('work');root.mkdir(exist_ok=True)
    known=set()
    manifest={}
    base=Path('../hl-11')
    records=read(base/'inputs.json')
    h={k:v for group in records.values() for k,v in group['hashes'].items()}
    for sub in ('formal','extended'):
        for name,v in read(base/sub/'verified.json')['files'].items():h[str(base/sub/name)]=v
    for key,files in source().items():
        out=root/(key+'.txt');pairs={}
        with out.open('wb') as f:
            for p in files:
                pairs[str(p)]=sha(p)
                assert h[str(p)]==pairs[str(p)]
                with gzip.open(p,'rb') as inp:shutil.copyfileobj(inp,f)
        count=0
        with out.open('rb') as f:
            for row in f:
                seed=int(row.split(maxsplit=1)[0])
                assert seed not in known
                known.add(seed);count+=1
        manifest[key]=dict(games=count,raw=sha(out),files=pairs)
        print(key,count)
    p=Path('inputs.json')
    if p.exists():assert read(p)==manifest
    else:store(p,manifest)
