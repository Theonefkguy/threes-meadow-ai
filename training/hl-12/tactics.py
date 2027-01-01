"""Three candidate policies on four stages. Unchanged HL-11 thresholds are the control."""
from expanded import *
def tune(changes):
    z=args.copy()
    for j,v in changes.items():z[j]=str(v)
    return z
# Shorter and less selective late search, or consider future bonuses more often,
# or extend in close ordinary decisions at high progress.
changes={
1:[{}, {83:4750,84:12,80:17,81:16,82:20,37:.64,85:5400,86:1,87:12},
       {83:3750,84:10,80:15,81:14,82:19,20:76,21:42,17:.079,18:.0165,22:12},
       {37:.54,20:78,21:44,17:.077,18:.015,85:5130,86:1,87:14}],
2:[{}, {79:8000,80:18,81:16,65:3,59:712,53:9350,55:.54},
       {79:7200,80:15,81:14,82:19,59:710,53:9000,55:.5,50:-1800},
       {43:7300,44:9050,47:1.5,48:.90,49:.55,53:9320,55:.40,50:-1870,75:20}],
3:[{}, {79:9216,80:18,81:16,59:712,53:9450,55:.51,69:10200,70:1,71:13},
       {79:9216,80:15,81:14,82:19,59:710,53:9350,55:.5,60:10000,64:10,68:-1720},
       {53:9400,55:.37,56:95,57:54,69:10100,70:1,71:18,60:10240,61:.30,68:-1800}],
4:[{}, {70:1,71:28,61:.30,62:102,63:55,64:11,80:17,81:15,68:-1750},
       {69:10900,71:24,80:13,81:12,64:9,82:18,68:-1570},
       {70:1,71:22,61:.39,62:87,63:42,64:14,68:-1880,79:20000,67:1.0}]}
def label(m):return 'flat_'+str(m)
def runone(i,m,src,n,offset,sub):
    import expanded
    orig=expanded.patch
    return expanded.probe(i,label(m),sub,offset,n,src,tune(changes[i][m]))
def extra():
    n=[0,672,672,592,480]
    offset=[0,3328,3776,3400,2528]
    parallel([lambda i=i,j=j:runone(i,j,'screen',n[i],offset[i],'tactics') for i in (4,1,3,2) for j in range(4)],14)
    for i in range(1,5):
        print(i,[(j,result('tactics',i,label(j))['wins'],round(result('tactics',i,label(j))['us'],1)) for j in range(4)])
if __name__=='__main__':extra()
