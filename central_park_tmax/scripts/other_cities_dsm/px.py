# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/other_cities_dsm/ under the names the scripts use
# (messages=msgs2.json, markets=mk.json, minute_candles=px.jsonl, sample_trades=race.json).
"""One-minute candles from 35 min before to 12 min after each DSM stamp, for the bucket holding the DSM maximum. Resumable; surprises first."""
import json,re,time,calendar,datetime as dt,os,threading,queue,urllib.request,urllib.error,collections,sys
from mk import SER,B
MON={q:i+1 for i,q in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
def strikes(s):
    n=[int(v) for v in re.findall(r'-?\d+',re.sub(r'(\d)-(\d)',r'\1 \2',s or ''))]; l=(s or '').lower()
    if 'above' in l: return n[0],999
    if 'below' in l: return -999,n[0]
    if len(n)==2: return n[0],n[1]
def index():
    I=collections.defaultdict(list)
    for t,v in json.load(open('mk.json')).items():
        k=re.match(r"[\w]+-(\d\d)([A-Z]{3})(\d\d)-",t); s=strikes(v['sub'])
        if k and s: I[v['s'],f"20{k[1]}-{MON[k[2]]:02d}-{k[3]}"].append((s,t,v['res']))
    return I
def targets(I=None):
    I=I or index(); A={}; miss=collections.Counter()
    for r in sorted(json.load(open('msgs2.json')),key=lambda r:r['iss']):
        if r['s']=='NYC' or r['d']>'2026-12-27': continue
        L=I.get((r['s'],r['d']))
        if not L: miss['no market']+=1; continue
        h=[x for x in L if x[0][0]<=r['max']<=x[0][1]]
        if len(h)!=1: miss['no unique bucket']+=1; continue
        for kind in(['all','sur'] if r['max']>r['pub'] else ['all']): A.setdefault((kind,h[0][1]),dict(r,t=h[0][1],res=h[0][2],lo=h[0][0][0],hi=h[0][0][1]))
    return A,miss
if __name__=='__main__':
    A,miss=targets(); T={}
    for (k,t),r in sorted(A.items(),key=lambda z:(z[0][0]!='sur',z[1]['iss'])): T.setdefault((t,r['iss']),r)
    done=set()
    if os.path.exists('px.jsonl'): done={(r['t'],r['iss']) for r in map(json.loads,open('px.jsonl'))}
    Q=queue.Queue(); [Q.put(r) for k,r in T.items() if k not in done]; print('targets',len(T),'surprise',sum(k[0]=='sur' for k in A),'todo',Q.qsize(),dict(miss),flush=True)
    lk=threading.Lock(); fh=open('px.jsonl','a'); n=[0]; t0=time.time()
    def work():
        while True:
            try: r=Q.get_nowait()
            except queue.Empty: return
            e=int(calendar.timegm(dt.datetime.fromisoformat(r['iss']).timetuple())); q=f"/candlesticks?start_ts={e-2100}&end_ts={e+720}&period_interval=1"
            P=[f"/series/{SER[r['s']]}/markets/{r['t']}",f"/historical/markets/{r['t']}"]; P=P if r['d']>='2026-11-01' else P[::-1]; o=None; i=0
            for a in range(2000):
                try: o=json.load(urllib.request.urlopen(urllib.request.Request(B+P[i]+q,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25)); break
                except urllib.error.HTTPError as x:
                    if x.code==429: time.sleep(.6); continue
                    if x.code==404 and i==0: i=1; continue
                    o={'err':x.code}; break
                except Exception: time.sleep(1.5)
            f=lambda z,k:(z.get(k) or {}).get('close_dollars',(z.get(k) or {}).get('close'))
            c=[[z['end_period_ts']-e,f(z,'yes_bid'),f(z,'yes_ask'),z.get('volume_fp',z.get('volume'))] for z in (o or {}).get('candlesticks',[])]
            with lk:
                fh.write(json.dumps(dict(t=r['t'],iss=r['iss'],c=c,err=(o or {'err':'none'}).get('err')))+'\n'); fh.flush(); n[0]+=1
                if n[0]%250==0: print(n[0],round(n[0]/(time.time()-t0),2),r['d'],flush=True)
    W=[threading.Thread(target=work) for _ in range(3)]; [w.start() for w in W]; [w.join() for w in W]; print('DONE',n[0],flush=True)
