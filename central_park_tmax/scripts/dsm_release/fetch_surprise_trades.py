"""As run on 2026-12-28 from a scratch folder; paths need adjusting. Data: backtest_datasets/dsm_release/surprise_trades.jsonl.gz"""
"""Exploratory: trades 20:14-20:21Z in the bucket holding the 20:15Z DSM maximum, on days it beat the best public reading (2025-26)."""
import json,calendar,time,urllib.request,urllib.error,os
import dsm_bt as b
B="https://api.elections.kalshi.com/trade-api/v2"; P=json.load(open('pub.json'))
def g(p):
    for a in range(500):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=20))
        except urllib.error.HTTPError as e:
            if e.code!=429: return {'trades':[],'err':e.code}
            time.sleep(.35)
        except Exception: time.sleep(1)
T=[]
for l in open('mcand.jsonl'):
    r=json.loads(l); d=r['d']
    if d<'2025' or d not in P or P[d][1]<=P[d][0]: continue
    k=b.strikes(b.allm[r['t']])
    if k and k[0]<=P[d][1]<=k[1]: T.append((d,r['t']))
done={json.loads(x)['t'] for x in open('race.jsonl')} if os.path.exists('race.jsonl') else set(); print(len(T),flush=True)
with open('race.jsonl','a') as f:
    for d,t in T:
        if t in done: continue
        s=calendar.timegm(tuple(map(int,d.split('-')))+(20,14,0)); E=(['/historical/trades'] if d<'2026-11-18' else ['/markets/trades']) if not '2026-11-18'<=d<='2026-11-21' else ['/historical/trades','/markets/trades']
        X={}
        for e in E:
            for x in g(f'{e}?ticker={t}&min_ts={s}&max_ts={s+420}&limit=1000').get('trades',[]): X[x['trade_id']]=[x['created_time'][11:].rstrip('Z'),float(x['yes_price_dollars']),float(x['count_fp']),x['taker_side']]
        f.write(json.dumps({'t':t,'d':d,'tr':sorted(X.values())})+'\n'); f.flush()
