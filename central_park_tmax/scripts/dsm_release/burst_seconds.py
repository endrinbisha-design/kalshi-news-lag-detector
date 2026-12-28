"""As run on 2026-12-28 from a scratch folder; paths need adjusting. Data: backtest_datasets/dsm_release/surprise_trades.jsonl.gz"""
import json,collections,numpy as np
from race_an import R,sec,b
def burst(T):   # first second in 55-200 s after stamp with >=100 contracts bought within 2 s
    for i,(s,p,n,sd) in enumerate(T):
        if 955<=s<=1100 and sd=='yes' and sum(x[2] for x in T[i:] if x[0]<s+2 and x[3]=='yes')>=100: return s
V=collections.defaultdict(list); t0s=[]
for r in R:
    T=[(sec(t[0]),t[1],t[2],t[3]) for t in r['tr']]; t0=burst(T)
    if t0 is None: continue
    t0s.append(t0-900); y=int(b.allm[r['t']]['result']=='yes')
    for s,p,n,sd in T:
        if sd!='yes' or p>.97 or s<t0: continue
        for a,z in((0,.5),(.5,1),(1,2),(2,5),(5,10),(10,30),(30,60)):
            if a<=s-t0<z: V[(a,z)].append((r['d'],p,n,y))
print('days with a burst',len(t0s),'of',len(R),'start (s after stamp) deciles',np.percentile(t0s,range(10,100,10)).round(1).tolist())
for k in sorted(V):
    v=V[k]; n=sum(x[2] for x in v); by=collections.defaultdict(float); one=collections.defaultdict(list)
    for d,p,q,y in v: by[d]+=q*(y-p-.07*p*(1-p)); one[d].append((p,y))
    lo,hi=b.boot(by.values()); e=[np.mean([y-p-.07*p*(1-p) for p,y in x]) for x in one.values()]
    print(k,'days',len(by),'contracts',round(n),'avg price %.2f'%(sum(x[1]*x[2] for x in v)/n),'profit %+.0f CI %+.0f..%+.0f'%(sum(by.values()),lo,hi),'| per day equal weight: %+.1fc per contract'%(100*np.mean(e)))
