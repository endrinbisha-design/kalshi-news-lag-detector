# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/other_cities_dsm/ under the names the scripts use
# (messages=msgs2.json, markets=mk.json, minute_candles=px.jsonl, sample_trades=race.json).
import re,json,csv,collections,datetime as dt,math,zipfile,os,sys
from multiprocessing import Pool
OFF={**{s:5 for s in 'TTN SDF MCO EWR DCA BOS ATL PHL MIA NYC'.split()},**{s:6 for s in 'SAT OKC MSY MSP HOU DFW MDW AUS'.split()},**{s:7 for s in 'PHX DEN'.split()},**{s:8 for s in 'SFO SEA SAN LAS LAX'.split()}}
rh=lambda x: math.floor(x+.5); H=dt.timedelta(hours=1)
def city(s):
    o=OFF[s]; st=collections.Counter(); out=[]
    if not(os.path.exists(f'met_{s}.csv') and all(os.path.exists(f'zips/{s}_{y}.zip') for y in(2025,2026))): return s,None,[]
    by=collections.defaultdict(list)
    for r in csv.DictReader(open(f'met_{s}.csv')):
        v=dt.datetime.fromisoformat(r['valid'])-o*H; m=r['metar']; M=[]
        g=re.search(r'\bT([01])(\d{3})[01]\d{3}',m)
        if g: M.append((v,rh((-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32)))
        else:
            q=re.search(r' (M?)(\d\d)/(M?\d\d)? ',m)
            if q: M.append((v,rh((-1 if q[1] else 1)*int(q[2])*1.8+32)))
        g=re.search(r'\s1([01])(\d{3})\b',m.split('RMK')[-1]) if 'RMK' in m else None
        if g:
            e=v.replace(minute=0)+H*(v.minute>=40)
            if (e-6*H).date()==v.date(): M.append((v,rh((-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32)))
        for v,t in M: by[v.date()].append((v,t))
    seen=set(); msgs={}
    for y in(2025,2026):
        z=zipfile.ZipFile(f'zips/{s}_{y}.zip')
        for n in z.namelist():
            q=re.search(r'_(\d{12})',n)
            if q: msgs.setdefault((q[1],n),z.read(n).decode('latin1'))
    for (stamp,n),p in sorted(msgs.items()):
        b=re.search(r'K'+s+r' DS\s+(?:COR\s+)?(\d{4})\s+(\d\d)/(\d\d)\s+(.*)',p,re.S)
        if not b or not '1200'<=b[1]<='1900': continue
        iss=dt.datetime.strptime(stamp,'%Y%m%d%H%M'); loc=iss-o*H
        t=re.match(r'(-?\d{1,3})(\d{4})$',re.sub(r'\s+','',b[4]).split('/')[0])
        if not t: st['no max']+=1; continue
        d=loc.date()
        if (d.month,d.day)!=(int(b[3]),int(b[2])): st['other day']+=1; continue
        lag=(loc-dt.datetime(d.year,d.month,d.day,int(b[1][:2]),int(b[1][2:]))).total_seconds()/60
        if not 0<=lag<=45: st['late' if lag>0 else 'early']+=1; continue
        if (d,b[1]) in seen: st['dup']+=1; continue
        seen.add((d,b[1])); pub=max([x for v,x in by[d] if v<=loc],default=None)
        if pub is None or len(by[d])<8: st['no obs']+=1; continue
        x=int(t[1]); st['n']+=1; st['surprise']+=x>pub; st['below']+=x<pub; st[f'lag{int(lag)}']+=1
        out.append(dict(s=s,d=d.isoformat(),asof=b[1],iss=iss.isoformat(),max=x,pub=pub))
    return s,dict(st),out
if __name__=='__main__':
    with Pool(4) as p: R=p.map(city,OFF)
    A=[]
    for s,st,o in R: A+=o; print(s,st)
    json.dump(A,open('msgs2.json','w')); print(len(A),sum(r['max']>r['pub'] for r in A))
