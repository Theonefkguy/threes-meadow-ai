from stages import *

def ranking(a,b):
    final={}
    for key in a:
        follow=b.get(key,{})
        eligible={k:r['wins']-r['old']+a[key][k]['wins']-a[key][k]['old'] for k,r in follow.items() if r['wins']>=r['old']}
        name=max(eligible,key=eligible.get) if eligible else None
        final[int(key)]=name if name and eligible[name]>0 else 'base'
    return final
def preferred():
    return ranking(read('experiments/screen.json'),read('experiments/retest.json'))

# Parameters are first excluded slot, second draw limit, bonus weight,
# relative threshold for depth 5+, and reuse of shallow bonus evaluations.
plans={
 'wide':{'forecast':'0,21,1,1,1'},
 'nearby':{'forecast':'6,13,1,1.05,0'},
 'value':{'forecast':'2,16,1.6,1,1'},
 'safe':{'forecast':'7,17,1,0.88,1',50:-1875,68:-2020,14:-2100,60:10000,63:58,80:18},
}
def screenTactics():
    chosen=preferred()
    print('tables',chosen,flush=True)
    offsets=[0,1536,1536,1408,1280]
    counts=[0,640,640,512,448]
    tests={}
    for i in range(1,5):
        choices={k:(chosen[i],v) for k,v in plans.items()}
        if chosen[i]!='base':choices['table']=(chosen[i],{})
        tests[i]=(offsets[i],counts[i],choices)
    table=series('bonus',tests,'bin/opt')
    retest={}
    for key,rows in table.items():
        i=int(key)
        best=sorted(rows,key=lambda k:rows[k]['wins'],reverse=True)[:2]
        opt={k:tests[i][2][k] for k in best if rows[k]['wins']>=rows[k]['old']-3}
        if opt:retest[i]=(offsets[i]+counts[i],[0,1024,1024,896,896][i],opt)
    series('confirm',retest,'bin/opt')
if __name__=='__main__':screenTactics()
