from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import read
def row(name,r):
 print(name,*(r[k] for k in ['games','hits1536','hits3072','hits6144','hits12288']),*[round(100*i,3) for i in [r['hits6144']/r['games'],r['rate'],r['conditionalRate'],*r['wilson95']]],*[round(r[k],4) for k in ['meanMicroseconds','earlyUs','lateUs','meanScore']],round(r['cpuSeconds']*1000/r['games'],3))
row('hl10',read('../hl-10/focused/formal/results.json')['combined'])
r=read('formal/results.json')
for k,v in r.items():row(k,v)
print('CPU, CI, steps, late steps, late CPU',*[r['combined'][k] for k in ('cpuSeconds','microsecondsCI','steps','lateSteps','lateCpu')])
for k,r in read('stages.json').items():
 s=[r[x] for x in ['half','rebuild3072','rebuild1536After3072','pair3072','pair6144','win']]
 print(k,s,[round(b/a*100,3) for a,b in zip(s,s[1:])])
u=read('usage.json')
for v in [u['combined'],*u['stages'][4:]]:
 if v['steps']:print('depth',v['steps'],[round(100*v[k]/v['steps'],3) for k in ['depth2','depth3','depth4','depth5','depth6','depth7','depth8']])
for k,r in read('matched/results.json')['comparisons'].items():
 for t,m in r.items():
    if isinstance(m,dict):
        print('effort',k,t,m['n'],m['control'],m['new'],m['onlyControl'],m['onlyNew'],[round(z*100,3) for z in (m['gain'],*m['ci'])],round(m['mcnemarExact'],5))
