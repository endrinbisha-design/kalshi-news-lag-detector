"""As run on 2026-12-28 from a scratch folder; paths need adjusting. Data: backtest_datasets/dsm_release/surprise_trades.jsonl.gz"""
import json,collections,numpy as np,sys
import dsm_bt as b
R=[json.loads(l) for l in open('race.jsonl')]; sec=lambda t:(lambda p:int(p[0])*3600+int(p[1])*60+float(p[2]))(t.split(':'))-20*3600
A=collections.defaultdict(list)
first=[]
for r in R:
    y=int(b.allm[r['t']]['result']=='yes'); T=[(sec(t[0]),t[1],t[2],t[3]) for t in r['tr']]
    for s,p,n,side in T:
        if side=='yes' and p<=.97: A[int(s//10)*10].append((r['d'],p,n,y))
    pre=[p for s,p,n,_ in T if s<900]; ref=pre[-1] if pre else None
    j=[s for s,p,n,side in T if s>=900 and side=='yes' and ref is not None and p>=ref+.03]
    if j and ref<=.9: first.append(j[0])
print('days',len(R),'| first jump of 3c+ after 20:15:00, seconds after stamp: n',len(first),'percentiles 5/10/25/50/75/90',[round(x-900) for x in np.percentile(first,[5,10,25,50,75,90])],'before 60 s:',sum(x<960 for x in first))
print('bin(s after stamp) days trades contracts avgprice(vol-wtd) win% profit$/after fee')
tot=0
for k in sorted(A):
    if not 870<=k<1200: continue
    v=A[k]; n=sum(x[2] for x in v); pr=sum(x[2]*(x[3]-x[1]-.07*x[1]*(1-x[1])) for x in v); print(k-900,len({x[0] for x in v}),len(v),round(n),round(sum(x[1]*x[2] for x in v)/n,3),round(sum(x[3]*x[2] for x in v)/n,2),round(pr))
for a,z in((900,960),(960,972),(972,977),(977,990),(990,1020),(1020,1080)):
    v=[(r['d'],t[1],t[2],int(b.allm[r['t']]['result']=='yes')) for r in R for t in r['tr'] if a<=sec(t[0])<z and t[3]=='yes' and t[1]<=.97]; n=sum(x[2] for x in v)
    by=collections.defaultdict(float)
    for x in v: by[x[0]]+=x[2]*(x[3]-x[1]-.07*x[1]*(1-x[1]))
    lo,hi=b.boot(by.values()); print(f'{a-900}-{z-900}s all buyers: days {len(by)} contracts {n:.0f} avg {sum(x[1]*x[2] for x in v)/max(n,1):.2f} profit {sum(by.values()):+.0f} CI {lo:+.0f}..{hi:+.0f}')
