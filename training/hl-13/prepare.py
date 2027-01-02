"""Partition historical games by seed before looking at any development outcomes."""
from results import read,sha,store
import gzip,shutil
from pathlib import Path

def prepare():
    groups={'train':[Path('../hl-12/formal/new')/f'a{i}.txt.gz' for i in range(8)]
            +[Path('../hl-11/extended/new')/f'{k}{i}.txt.gz' for k in 'ab' for i in range(8)]
            +[Path(d)/f'{k}.txt.gz' for d in ('../hl-11/formal','../hl-10/focused/formal') for k in 'ab'],
            'screen':[Path('../hl-12/formal/new')/f'b{i}.txt.gz' for i in range(8)]}
    Path('work').mkdir(exist_ok=True)
    known=set()
    meta={}
    for tag,paths in groups.items():
        f=Path(f'work/{tag}.txt')
        with f.open('wb') as out:
            for p in paths:
                with gzip.open(p) as src:shutil.copyfileobj(src,out)
        rows=0
        with f.open('rb') as inp:
            for row in inp:
                seed=int(row.split(None,1)[0]);assert seed not in known
                known.add(seed);rows+=1
        meta[tag]=dict(files={str(p):sha(p) for p in paths},raw=sha(f),games=rows)
        print(tag,rows)
    if Path('inputs.json').exists():assert read('inputs.json')==meta
    else:store('inputs.json',meta)
if __name__=='__main__':prepare()
