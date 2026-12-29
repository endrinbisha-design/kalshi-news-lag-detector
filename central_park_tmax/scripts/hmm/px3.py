# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/hmm/ beside these scripts (prices_3pm.jsonl = px3.jsonl).
"""Hourly candles 17Z-21Z for every bucket not already below the banked max. Resumable."""
import json,gzip,re,time,calendar,os,threading,queue,urllib.request,urllib.error
from feat import DAYS,RP
B="https://api.elections.kalshi.com/trade-api/v2"; mk=json.load(gzip.open(RP+'backtest_datasets/early_call/markets.json.gz')); MON={q:i+1 for i,q in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
def strikes(s):
    n=[int(v) for v in re.findall(r'\d+',s or '')]; l=(s or '').lower()
    if any(w in l for w in('above','higher','more')): return n[0],999
    if any(w in l for w in('below','lower','less')): return -999,n[0]
    if len(n)==2: return n[0],n[1]
    if len(n)==1: return (-999,n[0]-1) if '<' in l else (n[0]+1,999) if '>' in l else (n[0],n[0])
bank={x['d']:x['bank'] for x in DAYS}; todo=[]; amb=0
for t,m in mk.items():
    k=re.match(r"(\w+)-(\d\d)([A-Z]{3})(\d\d)-",t); d=f"20{k[2]}-{MON[k[3]]:02d}-{k[4]}"; s=strikes(m['yes_sub_title'])
    if d not in bank: continue
    if s is None: amb+=1; continue
    if s[1]>=bank[d]: todo.append((d,t,k[1]))
if __name__=='__main__':
    done={json.loads(l)['t'] for l in open('px3.jsonl')} if os.path.exists('px3.jsonl') else set(); Q=queue.Queue(); [Q.put(x) for x in sorted(todo,reverse=True) if x[1] not in done]; print('buckets',len(todo),'todo',Q.qsize(),'unparsed',amb,flush=True)
    lk=threading.Lock(); fh=open('px3.jsonl','a'); n=[0]; t0=time.time()
    def w():
        while True:
            try: d,t,ser=Q.get_nowait()
            except queue.Empty: return
            b=calendar.timegm(tuple(map(int,d.split('-')))+(0,0,0)); q=f"/candlesticks?start_ts={b+17*3600}&end_ts={b+21*3600}&period_interval=60"; P=[f"/historical/markets/{t}",f"/series/{ser}/markets/{t}"]; P=P[::-1] if d>='2026-11-01' else P; i=0; o=None
            for a in range(2000):
                try: o=json.load(urllib.request.urlopen(urllib.request.Request(B+P[i]+q,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25)); break
                except urllib.error.HTTPError as x:
                    if x.code==429: time.sleep(.6); continue
                    if x.code==404 and i==0: i=1; continue
                    o={'err':x.code}; break
                except Exception: time.sleep(1.5)
            f=lambda z,k:(z.get(k) or {}).get('close_dollars',(z.get(k) or {}).get('close'))
            c=[[(z['end_period_ts']-b)//3600,f(z,'yes_bid'),f(z,'yes_ask')] for z in (o or {}).get('candlesticks',[])]
            with lk:
                fh.write(json.dumps(dict(t=t,d=d,c=c,err=(o or {'err':'none'}).get('err')))+'\n'); fh.flush(); n[0]+=1
                if n[0]%500==0: print(n[0],round(n[0]/(time.time()-t0),2),d,flush=True)
    W=[threading.Thread(target=w) for _ in range(3)]; [x.start() for x in W]; [x.join() for x in W]; print('DONE',n[0],flush=True)
