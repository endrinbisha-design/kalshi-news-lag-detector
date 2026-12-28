"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py runs from the repo as it is."""
"""2026: one-minute quotes 12:30-15:30Z and every trade 13:00-15:25Z for buckets that could enter the quoted bands. Resumable."""
import json,time,re,calendar,os,urllib.request,urllib.error
B="https://api.elections.kalshi.com/trade-api/v2"; OUT='tape.jsonl'; M={q:i+1 for i,q in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
def g(p):
    for a in range(3000):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25))
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(.35); continue
            return {'err':e.code}
        except Exception: time.sleep(2)
todo=[]; skip=0
for l in open('../early/candles.jsonl'):
    r=json.loads(l); d=r['d']
    if d<'2026-01-01' or d>'2026-12-26' or r['err']: continue
    b=calendar.timegm(tuple(map(int,d.split('-')))+(0,0,0)); q=[(float(z[1])+float(z[2]))/2 for z in r['c'] if z[1] is not None and z[2] is not None and b+12*3600<=z[0]<=b+16*3600]
    if any(.03<=m<=.35 or .42<=m<=.95 for m in q): todo.append((d,r['t']))
    else: skip+=1
todo=sorted(set(todo)); done={json.loads(l)['t'] for l in open(OUT)} if os.path.exists(OUT) else set(); print(len(todo),'markets, skipped',skip,flush=True); n=0
f=lambda z,k:(z.get(k) or {}).get('close_dollars',(z.get(k) or {}).get('close'))
with open(OUT,'a') as fh:
    for d,t in todo:
        if t in done: continue
        b=calendar.timegm(tuple(map(int,d.split('-')))+(0,0,0)); s=f"start_ts={b+12*3600+1800}&end_ts={b+15*3600+1800}&period_interval=1"; err=None
        P=[f"/historical/markets/{t}/candlesticks?",f"/series/KXHIGHNY/markets/{t}/candlesticks?"]; P=P[::-1] if d>='2026-11-19' else P
        for p in P:
            r=g(p+s)
            if 'candlesticks' in r: break
        c=[[z['end_period_ts']-b,f(z,'yes_bid'),f(z,'yes_ask')] for z in r.get('candlesticks',[])]; err=r.get('err'); T={}
        for ep in (['/historical/trades'] if d<'2026-11-18' else ['/historical/trades','/markets/trades'] if d<'2026-11-22' else ['/markets/trades']):
            cur=''
            while True:
                r=g(f"{ep}?ticker={t}&min_ts={b+13*3600}&max_ts={b+15*3600+1500}&limit=1000"+(f"&cursor={cur}" if cur else ''))
                if 'err' in r: err=r['err']; break
                for x in r['trades']: T[x['trade_id']]=[x['created_time'][11:23],float(x['yes_price_dollars']),float(x['count_fp']),x['taker_side']]
                cur=r.get('cursor')
                if not cur or not r['trades']: break
        fh.write(json.dumps({'t':t,'d':d,'c':c,'tr':sorted(T.values()),'err':err})+'\n'); fh.flush(); n+=1
        if n%200==0: print(n,d,flush=True)
print('DONE',n,flush=True)
