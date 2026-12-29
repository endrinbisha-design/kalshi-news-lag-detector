# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/other_cities_dsm/ under the names the scripts use
# (messages=msgs2.json, markets=mk.json, minute_candles=px.jsonl, sample_trades=race.json).
"""Exploratory: every trade 0-5 min after the stamp for a random sample of 360 surprise messages whose ask was <=90c two minutes before."""
import json,random,time,calendar,threading,queue,datetime as dt,collections,urllib.request,urllib.error,numpy as np
from bt import R,quote,boot
from mk import g
X=sorted([r for r in R['sur'] if (q:=quote(r['c'],-2)) and q[1]<=.90 and q[1]-q[0]<=.10],key=lambda r:r['t']); X=random.Random(1).sample(X,360)
Q=queue.Queue(); [Q.put(r) for r in X]; out=[]; stop=time.time()+95
def work():
    while time.time()<stop:
        try: r=Q.get_nowait()
        except queue.Empty: return
        e=calendar.timegm(dt.datetime.fromisoformat(r['iss']).timetuple()); T={}
        for p in(['/historical/trades'] if r['d']<'2026-11-18' else ['/markets/trades'] if r['d']>'2026-11-22' else ['/historical/trades','/markets/trades']):
            for x in (g(f"{p}?ticker={r['t']}&min_ts={e}&max_ts={e+300}&limit=1000") or {}).get('trades',[]):
                h=x['created_time'].rstrip('Z').split('.'); s=calendar.timegm(time.strptime(h[0],'%Y-%m-%dT%H:%M:%S'))-e+float('0.'+(h[1] if len(h)>1 else '0')); T[x['trade_id']]=[s,float(x['yes_price_dollars']),float(x['count_fp']),x['taker_side']]
        out.append(dict(t=r['t'],s=r['s'],d=r['d'],iss=r['iss'],y=r['y'],tr=sorted(T.values())))
W=[threading.Thread(target=work) for _ in range(3)]; [w.start() for w in W]; [w.join() for w in W]
json.dump(out,open('race.json','w')); print('messages',len(out),'with trades',sum(bool(r['tr']) for r in out))
V=collections.defaultdict(list); st=collections.defaultdict(list)
for r in out:
    T=r['tr']; t0=next((s for i,(s,p,n,sd) in enumerate(T) if 30<=s<=240 and sd=='yes' and sum(x[2] for x in T[i:] if x[0]<s+2 and x[3]=='yes')>=50),None)
    if t0 is None: continue
    st[r['s']].append(t0)
    for s,p,n,sd in T:
        if sd=='yes' and p<=.97 and s>=t0:
            for a,z in((0,.5),(.5,2),(2,10),(10,60)):
                if a<=s-t0<z: V[a,z].append((r['d'],p,n,r['y']))
print('bursts (50+ contracts in 2 s):',sum(map(len,st.values())),'| median start s after stamp:',{k:round(float(np.median(v))) for k,v in sorted(st.items()) if len(v)>=5})
for k in sorted(V):
    v=V[k]; n=sum(x[2] for x in v); by=collections.defaultdict(float)
    for d,p,q,y in v: by[d]+=q*(y-p-.07*p*(1-p))
    lo,hi=boot(list(by.values())); print(k,'contracts',round(n),'avg price %.2f'%(sum(x[1]*x[2] for x in v)/n),'profit %+.0f CI %+.0f..%+.0f'%(sum(by.values()),lo,hi))
