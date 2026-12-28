"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py and speed.py run from the repo as they are."""
import json,collections,datetime as dt
cli={r['valid']:r for y in range(2019,2027) for r in json.load(open(f'cli_{y}.json'))['results'] if isinstance(r['high'],int)}
R=json.load(open('dsm.json')); L=collections.defaultdict(dict); allv=collections.defaultdict(list)
for r in R:
    if r['max'] is None: continue
    allv[r['d']].append(r)
    d0=dt.date.fromisoformat(r['d']); iss=dt.datetime.fromisoformat(r['iss'])
    if r['asof'] in('1500','1600') and iss.date()==d0:
        k=r['asof']; cut=dt.datetime(d0.year,d0.month,d0.day,20 if k=='1500' else 21,30)
        if iss<=cut and k not in L[r['d']]: L[r['d']][k]=r      # first version, on time
        if iss>cut: L[r['d']].setdefault('late'+k,r)
    if r['asof'] is None and iss.date()>d0: L[r['d']].setdefault('fin',r)
for k in('1500','1600','fin'):
    for a,b in(('2019-01-01','2024-12-31'),('2025-01-01','2026-12-31')):
        X=[(d,cli[d]['high']-v[k]['max']) for d,v in L.items() if k in v and d in cli and a<=d<=b]; c=collections.Counter(x for _,x in X); n=len(X)
        print(k,a[:4],b[:4],'n',n,'equal %.1f%%'%(100*c[0]/n),'higher %.1f%%'%(100*sum(v for x,v in c.items() if x>0)/n),'lower %.1f%%'%(100*sum(v for x,v in c.items() if x<0)/n),sorted(c.items()))
low=[(d,L[d].get('1500',{}).get('max'),L[d].get('1600',{}).get('max'),L[d].get('fin',{}).get('max'),cli[d]['high'],cli[d]['high_time']) for d in sorted(L) if d in cli and max([L[d][k]['max'] for k in('1500','1600') if k in L[d]],default=-99)>cli[d]['high']]
print('revised down',len(low)); [print(x) for x in low]
for s,ms in(('NDJF',(11,12,1,2)),('MA',(3,4)),('MJJA',(5,6,7,8)),('SO',(9,10))):
    for k in('1500','1600'):
        X=[cli[d]['high']-v[k]['max'] for d,v in L.items() if k in v and d in cli and int(d[5:7]) in ms]; c=collections.Counter(min(3,max(-1,x)) for x in X); print(s,k,len(X),{a:round(100*b/len(X),1) for a,b in sorted(c.items())})
print([ (d,sorted((r['iss'][5:16],r['asof'],r['max'],r['maxt'],r['cor']) for r in allv[d])) for d in('2026-11-13','2026-07-21','2026-07-25','2026-08-27')])
json.dump({d:{k:(v['max'],v['maxt'],v['iss']) for k,v in q.items()} for d,q in L.items()},open('dsm_day.json','w'))
