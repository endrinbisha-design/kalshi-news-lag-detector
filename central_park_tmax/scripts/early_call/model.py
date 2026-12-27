"""Walk-forward bucket odds from as-issued NBM/GFS/NAM maxima. Reads EARLY_CALL_WORK (see fetch_forecasts.sh)."""
import os,csv,json,datetime as dt,numpy as np,bisect,sys
D=os.environ.get('EARLY_CALL_WORK','early_call_work')+'/'
cli={r['valid']:r['high'] for y in range(2021,2027) for r in json.load(open(f'{D}cli_{y}.json'))['results']}
F={}
P=lambda s:dt.datetime.strptime(s,'%Y-%m-%d %H:%M:%S')
for m in('NBS','GFS','NAM'):
    for y in range(2021,2027):
        for r in csv.DictReader(open(f'{D}mos_{m}_{y}.csv')):
            v=r.get('txn') if m=='NBS' else r.get('n_x')
            if not v or r['ftime'][11:13]!='00': continue
            d=(P(r['ftime'])-dt.timedelta(days=1)).date().isoformat()
            F.setdefault((m,d),{})[P(r['runtime'])]=(float(v),float(r['xnd']) if m=='NBS' and r['xnd'] else None)
def feat(d,cut_n,cut_m):
    out=[]
    for m,c in(('NBS',cut_n),('GFS',cut_m),('NAM',cut_m)):
        q={k:v for k,v in F.get((m,d),{}).items() if c-dt.timedelta(hours=30)<=k<=c}
        out.append(q[max(q)] if q else None)
    return out
T={'night':(2,),'morning':(13,),'late':(15,)}
rows={}
for h,(z,) in T.items():
    R=[]
    for d in sorted(cli):
        t=dt.datetime.fromisoformat(d)+dt.timedelta(hours=z); f=feat(d,t-dt.timedelta(hours=2),t-dt.timedelta(hours=3))
        if f[0] is None or f[0][1] is None: continue
        n=f[0][0]; g=f[1][0] if f[1] else n; a=f[2][0] if f[2] else n
        w=2*np.pi*dt.date.fromisoformat(d).timetuple().tm_yday/365.25
        R.append((d,[1,n-60,g-n,a-n,np.sin(w),np.cos(w)],n,f[0][1],cli[d]))
    rows[h]=R
def dist(h):
    """date -> dict int temperature->prob, fitted on strictly earlier days, monthly refit"""
    R=rows[h]; X=np.array([r[1] for r in R]); off=np.array([r[2] for r in R]); s=np.array([r[3] for r in R]); Y=np.array([r[4] for r in R],float); ds=[r[0] for r in R]
    out={}; mu_all=np.full(len(R),np.nan); months=sorted({d[:7] for d in ds})
    for mth in months:
        a=bisect.bisect_left(ds,mth+'-01'); b=bisect.bisect_left(ds,mth+'-99')
        a_tr=a-1   # the day before the month's first day has no final CLI yet at night time
        if a_tr<150: continue
        Xt,yt=X[:a_tr],Y[:a_tr]-off[:a_tr]
        c=np.linalg.solve(Xt.T@Xt+np.diag([0,1,1,1,1,1]),Xt.T@yt); res=yt-Xt@c
        S=np.c_[np.ones(a_tr),s[:a_tr]**2]; v=np.linalg.lstsq(S,np.minimum(res**2,100),rcond=None)[0]
        sg=lambda x:np.sqrt(np.clip(v[0]+v[1]*x**2,1,60)); z=res/sg(s[:a_tr])
        for i in range(a,b):
            mu=off[i]+X[i]@c; mu_all[i]=mu; g=sg(s[i]); k=np.arange(-20,121)
            from math import erf
            u=mu+g*z; bw=.5
            cdf=lambda x:np.mean([.5*(1+erf((x-q)/(bw*2**.5))) for q in u]) if False else None
            # smoothed empirical CDF on half-integer grid
            grid=np.concatenate([[-1e9],k[:-1]+.5,[1e9]])
            zz=(grid[:,None]-u[None,:])/(bw*2**.5); from math import sqrt
            C=.5*(1+np.vectorize(erf)(np.clip(zz,-6,6))).mean(1) if len(u)<1 else fast(zz).mean(1)
            out[ds[i]]=dict(zip(k.tolist(),np.diff(C).tolist()))
    return out,ds,Y,mu_all,off,s
def fast(x):
    x=np.clip(x,-6,6); t=1/(1+.3275911*np.abs(x)); p=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*np.exp(-x*x)
    return .5*(1+np.sign(x)*p)
if __name__=='__main__':
    res={}
    for h in T:
        o,ds,Y,mu,off,s=dist(h); ok=~np.isnan(mu); e=Y-mu
        print(h,'days',ok.sum(),ds[0],ds[-1],'NBM MAE %.2f bias %.2f'%(np.abs(Y-off)[ok].mean(),(Y-off)[ok].mean()),'model MAE %.2f bias %.2f'%(np.abs(e[ok]).mean(),e[ok].mean()),'P(actual) logloss %.3f'%-np.mean([np.log(max(o[d][int(y)],1e-6)) for d,y in zip(ds,Y) if d in o]))
        res[h]=o
    json.dump(res,open(D+'model_pmf.json','w'))
