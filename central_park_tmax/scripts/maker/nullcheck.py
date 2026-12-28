"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py runs from the repo as it is."""
import json,collections,numpy as np,maker_bt as m
tr=[r for r in json.load(open('../early/rows_repo.json')) if r['h']=='morning' and r['d'][:4]=='2025' and r['ask']-r['bid']<=.10+1e-9]
B=m.iso(np.array([(r['bid']+r['ask'])/2 for r in tr]),np.array([r['y'] for r in tr])); allm=json.load(open('../early/allm.json'))
T=[json.loads(l) for l in open('tape.jsonl')]
def midat(r,s):
    q=[c for c in r['c'] if c[0]<=s and c[1] is not None and c[2] is not None]; return (float(q[-1][1])+float(q[-1][2]))/2
A=collections.defaultdict(lambda:collections.defaultdict(float)); n=0
for r in T:
    for o in m.simulate(r,B):
        if not o['fill']: continue
        n+=1; f=lambda p:10/o['p']*((p if o['side']=='Y' else 1-p)-o['p']); y=int(allm[r['t']]['result']=='yes')
        for k,p in (('at order',o['mid']),('1 min after fill',midat(r,o['fill']+60)),('10 min after fill',midat(r,o['fill']+600)),('10:25 AM',midat(r,15*3600+1500)),('result',y)): A[k][r['d']]+=f(p)
for k,v in A.items(): lo,hi=m.boot(v); print(f'{k:18s} value of the {n} fills {sum(v.values()):+.0f} CI {lo:+.0f}..{hi:+.0f}')
d={k:A['result'][k]-A['10:25 AM'][k] for k in A['result']}; print('result minus 10:25 value %+.0f CI %+.0f..%+.0f'%(sum(d.values()),*m.boot(d)))
