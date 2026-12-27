import os; os.chdir(os.environ.get('EARLY_CALL_WORK','early_call_work'))
import json,time,urllib.request,urllib.error,os
B="https://api.elections.kalshi.com/trade-api/v2"; D="/tmp/claude-0/s/933782313243/scratchpad/early/"
allm={}
def g(p):
    a=0
    while a<12:
        try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25))
        except urllib.error.HTTPError as e:
            if e.code!=429: return {"err":e.code}
        except Exception as e: pass
        a+=1; time.sleep(min(2*a,15))
    return {"err":"giveup"}
for ser in("KXHIGHNY","HIGHNY"):
    for path in("/historical/markets","/markets"):
        cur=""
        while True:
            d=g(f"{path}?series_ticker={ser}&limit=1000"+(f"&cursor={cur}" if cur else "")); m=d.get("markets",[])
            for x in m: allm[x["ticker"]]=x
            json.dump(allm,open(D+"allm.json","w")); print(ser,path,len(m),d.get("err"),m[-1]["ticker"] if m else "",flush=True)
            cur=d.get("cursor")
            if not cur or not m: break
            time.sleep(1.5)
print("DONE",len(allm))
