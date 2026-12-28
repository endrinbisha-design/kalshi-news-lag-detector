"""Exploratory: buy the bucket holding the 20:15Z DSM maximum at the ask, by minute. Not part of the committed test."""
import json,collections,math,sys,types
import backtest as b
raw=[json.loads(l) for l in b.rd('dsm_release/minute_candles.jsonl.gz')]
for per,a,z in(('2025-26','2025-01-01','2026-12-27'),('2026','2026-01-01','2026-12-27'),('2021-24','2021-01-01','2024-12-31')):
    for m in(14,15,16,17,18,19,20,25):
        by=collections.defaultdict(float); n=w=0; ps=[]; vol=0
        for r in raw:
            d=r['d']; x=b.allm[r['t']]
            if not a<=d<=z or not b.F['1500'].get(d) or x['result'] not in('yes','no'): continue
            k=b.strikes(x); M=b.F['1500'][d][0]
            if not k[0]<=M<=k[1]: continue
            q=b.quote(r['c'],1200+m)
            if q is None or q[1]-q[0]>.10+1e-9 or not .03<=q[1]<=.97+1e-9: continue
            p=q[1]; N=10/p; y=x['result']=='yes'; by[d]+=(N if y else 0)-10-math.ceil(round(7*N*p*(1-p),6))/100; n+=1; w+=y; ps.append(p)
        lo,hi=b.boot(by.values()); print(f'{per} ask at 20:{m} bets {n} won {w/n:.0%} avg ask {sum(ps)/n:.2f} net {sum(by.values()):+.0f} ({10*sum(by.values())/n:+.1f}%) CI {lo:+.0f}..{hi:+.0f}')
