"""Independent reference replay of this challenge's 12288 stopping rule."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'benchmarks/meadow-bench'))
from meadow_bench.game import Game
def replay(path,limit=None):
    game=Game();steps=wins=n=0
    with open(path) as f:
        for row in f:
            if limit is not None and n==limit:break
            seed,m,b,p,h=row.split();half=-1
            v,_=game.reset(seed=int(seed))
            for j,a in enumerate(h):
                d='LRUD'.index(a);assert d in v.legal,(seed,j,h[:j],v)
                v,_,over,_,_=game.step(d)
                if max(v.board)==14 and half<0:half=j+1
                assert over==(j==len(h)-1),(seed,j)
            assert half==int(p) and max(v.board)==int(m) and sum(x<<(4*k) for k,x in enumerate(v.board))==int(b),seed
            n+=1;steps+=len(h);wins+=int(m)==15
    print('reference',n,steps,wins)
if __name__=='__main__':replay(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None)
