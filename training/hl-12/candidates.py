from dev import *
from tactics import tune
# Keep the original 1536 phase (only four extra hits in 3072 stage trials).
parts=['old','near','old','old','old']
early={83:3750,84:10,20:76,21:42,17:.079,18:.0165,22:12}
middle={79:8650,80:16,81:15,82:19,59:712,53:9350,55:.51,60:10350,64:11,68:-1750}
late={70:1,71:28,61:.30,62:102,63:55,64:11,68:-1750}
def spec(zones,cfg):
    return dict(parts=parts,zones=['flat',*zones],args=tune(cfg))
line=['flat']*3
models={'tables':spec(line,{}),'tactics':spec(line,{**early,**middle,**late}),
        'zones':spec(['near','near','mix'],{**late,80:17,81:15}),
        'both':spec(['near','near','flat'],{**early,**middle,**late})}
if __name__=='__main__':
    compare('opening',models,384,133500001,4)
