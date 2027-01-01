"""Prepare locked data for training and development. No fresh HL-11 test games here."""
from pathlib import Path
from results import sha,read,store
import gzip,os,shutil
def build():
    Path('work').mkdir(exist_ok=True)
    sets={}
    seen=set()
    for name,tags in [('train',['7','8','9']),('dev',['10']),('confirm',['10/focused']),('reserve',['wide'])]:
        f=Path('work')/(name+'.txt')
        paths=[Path('../hl-'+v+'/formal/'+p+'.txt.gz') if v!='wide' else Path('../hl-100us/wide-'+p+'.txt.gz') for v in tags for p in 'ab']
        hist={}
        with f.open('wb') as out:
            for path in paths:
                h=sha(path)
                if name!='reserve':
                    assert h==read(path.parent/'verified.json')['files'][path.name]
                hist[str(path)]=h
                with gzip.open(path,'rb') as inp:shutil.copyfileobj(inp,out)
        count=0
        with f.open('rb') as raw:
            for line in raw:
                s=int(line.split(maxsplit=1)[0])
                assert s not in seen
                seen.add(s);count+=1
        assert count==(49152 if name=='train' else 2048)
        sets[name]=dict(hashes=hist,games=count,combined=sha(f))
    assert sha('climb.dat')==read('../hl-10/focused/formal/freeze.json')['climbSHA256']
    for k in ['model','finish','danger','policy','branch']:
        assert sha(k+'.dat')==sha('../hl-10/'+k+'.dat')
    if Path('inputs.json').exists():assert read('inputs.json')==sets
    else:store('inputs.json',sets)
    print('independent archived seeds',len(seen))
if __name__=='__main__':build()
