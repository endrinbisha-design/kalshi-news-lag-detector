"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py and speed.py run from the repo as they are."""
"""Minute candles 19:30Z-23:00Z for every bucket at/above the 20:15Z DSM maximum. Resumable. Newest first."""
import json,time,re,calendar,os,urllib.request,urllib.error,collections
B="https://api.elections.kalshi.com/trade-api/v2"; OUT="mcand.jsonl"
allm=json.load(open('../early/allm.json')); L=json.load(open('dsm_day.json')); M={q:i+1 for i,q in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
src=open('../early/evalb.py').read(); ns={'re':re}; exec(src[src.index('def strikes'):src.index('C={}')],ns)
todo=[]
for t,x in allm.items():
    k=re.match(r"\w+-(\d\d)([A-Z]{3})(\d\d)",t); d=f"20{k[1]}-{M[k[2]]:02d}-{k[3]}"; s=ns['strikes'](x); q=L.get(d,{}); m=(q.get('1500') or q.get('1600') or [None])[0]
    if s is None or m is None or s[1]<m: continue
    todo.append((d,t))
todo.sort(reverse=True); done={json.loads(l)['t'] for l in open(OUT)} if os.path.exists(OUT) else set(); print(len(todo),'markets',len({d for d,_ in todo}),'days',flush=True)
t0=time.time(); n=0; live=True
with open(OUT,'a') as fh:
    for d,t in todo:
        if t in done: continue
        b=calendar.timegm(tuple(map(int,d.split('-')))+(0,0,0)); q=f"start_ts={b+19*3600+1800}&end_ts={b+23*3600}&period_interval=1"; r=None; path=f"/series/KXHIGHNY/markets/{t}" if d>='2026-11-01' else f"/historical/markets/{t}"; alt=False
        for a in range(3000):
            try: r=json.load(urllib.request.urlopen(urllib.request.Request(B+path+"/candlesticks?"+q,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25)); break
            except urllib.error.HTTPError as e:
                if e.code==429: time.sleep(.3+max(0,50-float(e.headers.get('x-ratelimit-remaining') or 0))/200); continue
                if e.code==404 and not alt: alt=True; path=f"/historical/markets/{t}" if 'series' in path else f"/series/KXHIGHNY/markets/{t}"; continue
                r={'err':e.code}; break
            except Exception: time.sleep(2)
        f=lambda z,k:(z.get(k) or {}).get('close_dollars',(z.get(k) or {}).get('close'))
        c=[[z['end_period_ts']-b,f(z,'yes_bid'),f(z,'yes_ask'),z.get('volume_fp',z.get('volume'))] for z in (r or {}).get('candlesticks',[])]
        fh.write(json.dumps({'t':t,'d':d,'c':c,'err':(r or {'err':'none'}).get('err')})+'\n'); fh.flush(); n+=1
        if n%200==0: print(n,round(n/(time.time()-t0),2),d,flush=True)
print('DONE',n,flush=True)
