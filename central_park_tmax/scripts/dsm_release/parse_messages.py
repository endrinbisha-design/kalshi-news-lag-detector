"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py and speed.py run from the repo as they are."""
import re,json,glob,collections,datetime as dt
D={}; bad=[]; hdr=collections.Counter()
for f in sorted(glob.glob('dsm_20*.txt')):
    yr=int(f[4:8]); T=open(f).read()
    for p in re.split(r'(?=CXUS\d\d KOKX \d{6})',T)[1:]:
        h=re.match(r'CXUS\d\d KOKX (\d\d)(\d\d)(\d\d)\s*(COR|AAA|CCA)?',p); b=re.search(r'KNYC DS\s+(COR\s+)?(?:(\d{4})\s+)?(\d\d)/(\d\d)\s+(.*)',p,re.S)
        if not b: bad.append(p[:120]); continue
        cor,asof,dd,mm,rest=b.groups(); y=yr; d=None
        for yy in(yr,yr-1):
            try: d=dt.date(yy,int(mm),int(dd))
            except ValueError: continue
            # issue date: within 0-3 days after target
            for k in range(0,20):
                q=d+dt.timedelta(days=k)
                if q.day==int(h[1]) and q.year==yr: break
            else: q=None
            if q: break
        else: q=None
        if not d or not q: bad.append(p[:120]); continue
        tok=re.split(r'/',re.sub(r'\s+','',rest))[0]; m=re.match(r'(-?\d{1,3})(\d{4})$',tok)
        iss=dt.datetime(q.year,q.month,q.day,int(h[2]),int(h[3]))
        D[(d.isoformat(),iss.isoformat(),asof or 'final')]=dict(d=d.isoformat(),iss=iss.isoformat(),asof=asof,max=int(m[1]) if m else None,maxt=m[2] if m else None,cor=bool(cor or h[4]),raw=rest[:60])
R=sorted(D.values(),key=lambda r:(r['iss'],r['d'])); json.dump(R,open('dsm.json','w'))
print(len(R),'bad',len(bad),bad[:4]); print('missing max',sum(r['max'] is None for r in R))
for y in range(2019,2027):
    c=collections.Counter((r['asof'],r['iss'][11:16]) for r in R if r['iss'][:4]==str(y)); print(y,c.most_common(8))
