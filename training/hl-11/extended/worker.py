"""One independent queue entry. Keep the original simulator and record format."""
import sys,gzip
import run
from run import D,keys,N,trial,read
if __name__=='__main__':
    k,mode=sys.argv[1:]
    assert k in keys and mode in ('control','new')
    run.W=run.W/(mode+'-'+k)
    run.W.mkdir(exist_ok=True)
    if mode=='new':
        data=''.join(str(x)+'\n' for x in read(D/'starts.json')['groups'][k]).encode()
    else:
        assert (D/'new'/(k+'.json')).exists()
        data=gzip.open(D/'new'/(k+'.txt.gz')).read()
    run.record(k,mode,['bin/opt',str(N),'0',*trial.args],data,False)
