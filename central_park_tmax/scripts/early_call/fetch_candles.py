import os; os.chdir(os.environ.get('EARLY_CALL_WORK','early_call_work'))
"""Hourly candles D-1 23Z..D 17Z for every KNYC high market; resumable, seeded random event order."""
import json,time,urllib.request,urllib.error,os,re,random,calendar,collections,sys
B="https://api.elections.kalshi.com/trade-api/v2"; OUT="candles.jsonl"
while "DONE" not in open("markets.log").read(): time.sleep(3)
allm=json.load(open("allm.json")); M={m:i+1 for i,m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
ev=collections.defaultdict(list)
for t,x in allm.items():
    k=re.match(r"\w+-(\d\d)([A-Z]{3})(\d\d)",x["event_ticker"])
    if k: ev[(2000+int(k[1]),M[k[2]],int(k[3]))].append(t)
done={json.loads(l)["t"] for l in open(OUT)} if os.path.exists(OUT) else set()
keys=sorted(ev); random.Random(1).shuffle(keys); gap=.1; n=0; t0=time.time(); bad=0
with open(OUT,"a") as fh:
    for d in keys:
        base=calendar.timegm(d+(0,0,0)); s,e=base-3600,base+17*3600
        for t in ev[d]:
            if t in done: continue
            r=None
            for a in range(2000):
                live=t.startswith("KX") and allm[t].get("_live")
                p=(f"/series/KXHIGHNY/markets/{t}" if live else f"/historical/markets/{t}")+f"/candlesticks?start_ts={s}&end_ts={e}&period_interval=60"
                try:
                    r=json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25)); break
                except urllib.error.HTTPError as x:
                    if x.code==429: bad+=1; time.sleep(.3+max(0,50-float(x.headers.get('x-ratelimit-remaining') or 0))/200); continue
                    if x.code==404 and not allm[t].get("_live"): allm[t]["_live"]=True; continue
                    r={"err":x.code}; break
                except Exception: time.sleep(2)
            c=[]
            for z in (r or {}).get("candlesticks",[]):
                f=lambda q: (z.get(q) or {}).get("close") if (z.get(q) or {}).get("close") is not None else (z.get(q) or {}).get("close_dollars")
                c.append([z["end_period_ts"],f("yes_bid"),f("yes_ask"),z.get("volume",z.get("volume_fp"))])
            fh.write(json.dumps({"t":t,"d":"%04d-%02d-%02d"%d,"c":c,"err":(r or {"err":"none"}).get("err")})+"\n"); fh.flush(); n+=1
            if n%100==0: print(n,round(n/(time.time()-t0),2),"rps gap",round(gap,2),"429s",bad,flush=True)
            time.sleep(gap)
print("DONE",n)
