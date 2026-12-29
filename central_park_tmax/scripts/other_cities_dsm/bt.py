# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/other_cities_dsm/ under the names the scripts use
# (messages=msgs2.json, markets=mk.json, minute_candles=px.jsonl, sample_trades=race.json).
"""DSM reaction speed in other cities. Rules: OTHER_CITIES_DSM.md. Usage: bt.py [--null SEED]"""
import json,sys,math,random,collections,numpy as np
from px import targets
NULL=int(sys.argv[2]) if len(sys.argv)>2 else None
A,miss=targets(); C={}
for l in open('px.jsonl'):
    r=json.loads(l)
    if not r['err']: C[r['t'],r['iss']]=r['c']
def quote(c,m):
    q=[z for z in c if z[0]<=m*60]
    if not q or q[-1][1] is None or q[-1][2] is None or m*60-q[-1][0]>1800: return None
    return float(q[-1][1]),float(q[-1][2])
drop=collections.Counter(); R={'sur':[],'all':[]}
for (k,t),r in A.items():
    if (t,r['iss']) not in C: drop[k+' no price file']+=1; continue
    if r['res'] not in('yes','no'): drop[k+' no result']+=1; continue
    R[k].append(dict(r,y=int(r['res']=='yes'),c=C[t,r['iss']]))
if NULL is not None:
    for k in R:
        for r in R[k]:
            q=quote(r['c'],3); r['y']=int(random.Random(f"{NULL}{r['t']}").random()<(sum(q)/2 if q else .5))
def bet(r,m,slip=0,gate=3):
    g=quote(r['c'],gate); q=quote(r['c'],m)
    if g is None or not .03-1e-9<=g[1]<=.97+1e-9 or g[1]-g[0]>.10+1e-9 or q is None: return None
    p=q[1]+slip
    if not .005<p<.995: return None
    n=10/p; return (n if r['y'] else 0)-10-math.ceil(round(7*n*p*(1-p),6))/100,p
def boot(v,a=.05,n=20000):
    v=np.array(v,float)
    if len(v)<2: return float('nan'),float('nan')
    g=np.random.default_rng(1); s=np.concatenate([v[g.integers(0,len(v),(500,len(v)))].sum(1) for _ in range(n//500)]); return np.quantile(s,a/2),np.quantile(s,1-a/2)
def rep(name,rows,m,slip=0,gate=None,a=.05):
    x=[(r,bet(r,m,slip,m if gate is None else gate)) for r in rows]; x=[z for z in x if z[1]]
    if not x: print(f'{name:36s} no bets'); return
    by=collections.defaultdict(float)
    for r,z in x: by[r['d']]+=z[0]
    net=sum(z[0] for _,z in x); lo,hi=boot(list(by.values()),a); n=len(x)
    print(f"{name:36s} bets {n:5d} dates {len(by):4d} won {np.mean([r['y'] for r,_ in x]):.0%} avg price {np.mean([z[1] for _,z in x]):.2f} net {net:+9.0f} ({10*net/n:+.1f}%) CI {lo:+.0f}..{hi:+.0f}")
if __name__=='__main__':
    print('messages without market:',dict(miss),'| dropped:',dict(drop)); S,L=R['sur'],R['all']
    print('=== MAIN TEST: surprise, 3 min after stamp'); rep('main',S,3); rep('  1c worse',S,3,.01); rep('  same bets filled at 5 min',S,5,gate=3); rep('  2026-07-01 on',[r for r in S if r['d']>='2026-07-01'],3)
    if NULL is None:
        print('=== speed (not a strategy at 0-2 min)'); [rep(f'  surprise at {m} min',S,m) for m in(-1,0,1,2,3,4,5,10)]
        print('=== all DSM days'); [rep(f'  all at {m} min',L,m) for m in(3,5)]
        print('=== each city, 3 min, 99.8% interval'); [rep('  '+s,[r for r in S if r['s']==s],3,a=.002) for s in sorted({r['s'] for r in S})]
