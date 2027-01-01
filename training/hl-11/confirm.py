from screen import *
from mix import blend
def metrics(p):
    s=read(p)
    return {k:float(v) for k,v in (x.split('=') for x in s['out'].split())}
def rank(r):return r['pairs'],r['wins'],-r['cpu']
def top():
    return sorted([n for n in blends if n!='base'],key=lambda k:rank(metrics('experiments/sweep/'+k+'-0.json')),reverse=True)[:2]
def best():
    def pooled(n):
        r=[metrics('experiments/'+p+'/'+n+'-0.json') for p in ('sweep','confirm')]
        return rank({k:sum(a[k] for a in r) for k in ('pairs','wins','cpu')})
    return max(top(),key=pooled)
if __name__=='__main__':
    old=run('confirm','base',0,'confirm')
    assert old['pairs']==old['wins']==319 and old['games']==792
    assert metrics('experiments/confirm/base-0.json')['changed']==0
    for n in top():run('confirm',n,0,'confirm')
    print('selected table',best())
