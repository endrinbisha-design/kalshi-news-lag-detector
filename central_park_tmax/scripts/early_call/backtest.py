"""Evaluate EARLY_CALL_BACKTEST.md rules. --selftest [seed] draws outcomes from market odds (plumbing check; should lose about its costs)."""
import gzip,os
DATA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','backtest_datasets','early_call','')
import json,re,math,sys,random,calendar,collections,numpy as np
SELF='--selftest' in sys.argv
allm=json.load(gzip.open(DATA+'markets.json.gz')); pmf=json.load(gzip.open(DATA+'model_pmf.json.gz'))
def strikes(x):
    s=x.get('yes_sub_title') or ''; n=[int(v) for v in re.findall(r'\d+',s)]; l=s.lower()
    if 'above' in l or 'higher' in l or 'more' in l: return n[0],999
    if 'below' in l or 'lower' in l or 'less' in l: return -999,n[0]
    if len(n)==2: return n[0],n[1]
C={}
for l in gzip.open(DATA+'candles.jsonl.gz','rt'):
    r=json.loads(l)
    if not r['err']: C[r['t']]=r
nev=collections.Counter(t.rsplit('-',1)[0] for t in allm); got=collections.Counter(t.rsplit('-',1)[0] for t in C)
HR={'night':2,'morning':13,'late':15}
def quote(c,ts):
    q=[z for z in c if z[0]<=ts and z[1] is not None and z[2] is not None]
    return (float(q[-1][1]),float(q[-1][2])) if q else None
rows=[]; drop=collections.Counter(); days=set()
for t,r in C.items():
    x=allm[t]; ek=t.rsplit('-',1)[0]
    if got[ek]<nev[ek]: drop['event incomplete']+=1; continue
    k=strikes(x)
    if x['result'] not in('yes','no') or k is None: drop['no result/strike']+=1; continue
    d=r['d']; base=calendar.timegm(tuple(map(int,d.split('-')))+(0,0,0)); days.add(d)
    try: v=float(x['expiration_value']); 
    except Exception: v=None
    if v is not None and (k[0]<=v<=k[1])!=(x['result']=='yes'): drop['strike/result mismatch']+=1; continue
    for h,z in HR.items():
        q,q2=quote(r['c'],base+z*3600),quote(r['c'],base+(z+1)*3600)
        if q is None or d not in pmf[h]: drop[h+' no quote/model']+=1; continue
        p=sum(v for a,v in pmf[h][d].items() if k[0]<=int(a)<=k[1])
        rows.append(dict(h=h,d=d,t=t,lo=k[0],hi=k[1],bid=q[0],ask=q[1],q2=q2,pm=p,y=int(x['result']=='yes')))
if SELF:   # null world: each bucket wins with the morning market's own probability
    seed=int(sys.argv[sys.argv.index('--selftest')+1]) if len(sys.argv)>sys.argv.index('--selftest')+1 else 0
    rg0=random.Random(seed); mid0={}
    for r in rows:
        if r['h']=='morning': mid0[r['t']]=(r['bid']+r['ask'])/2
    win={t:int(rg0.random()<m) for t,m in sorted(mid0.items())}
    rows=[r for r in rows if r['h']=='morning' and r['t'] in win]
    for r in rows: r['y']=win[r['t']]
print('days',len(days),min(days),max(days),'rows',len(rows),dict(drop))
lg=lambda p:math.log(p/(1-p)); cl=lambda p:min(.99,max(.01,p))
def fit(X,y):
    w=np.zeros(3)
    for _ in range(200):
        p=1/(1+np.exp(-X@w)); g=X.T@(p-y)+1e-3*w; H=(X*(p*(1-p))[:,None]).T@X+1e-3*np.eye(3); s=np.linalg.solve(H,g); s*=min(1,1/max(abs(s).max(),1e-12)); w=w-s
        if abs(s).max()<1e-8: break
    return w
W={}
for h in HR:
    R=sorted((r for r in rows if r['h']==h),key=lambda r:r['d'])
    q=[r for r in R if r['ask']-r['bid']<=.10+1e-9]
    X=np.array([[1,lg(cl(r['pm'])),lg(cl((r['bid']+r['ask'])/2))] for r in q]); y=np.array([r['y'] for r in q],float); ds=np.array([r['d'] for r in q])
    wm={}
    for m in sorted({r['d'][:7] for r in R}):
        i=ds<max(m+'-01','')  # strictly before the month; drop last day (not final yet)
        if i.any(): i&=ds<max(ds[i])
        wm[m]=fit(X[i],y[i]) if len(set(ds[i]))>=60 else None
    W[h]=[w for w in wm.values() if w is not None][-1] if any(w is not None for w in wm.values()) else None
    for r in R:
        w=wm[r['d'][:7]]; mid=(r['bid']+r['ask'])/2
        r['pb']=None if w is None else float(1/(1+math.exp(-(w[0]+w[1]*lg(cl(r['pm']))+w[2]*lg(cl(mid))))))
fee=lambda n,p:math.ceil(.07*n*p*(1-p)*100-1e-9)/100
def bets(h,key,th,later=False,flt=lambda r:True):
    out=[]
    for r in rows:
        if r['h']!=h or r[key] is None or not flt(r) or r['ask']-r['bid']>.10+1e-9: continue
        for side in('yes','no'):
            p=r[key] if side=='yes' else 1-r[key]; a=r['ask'] if side=='yes' else 1-r['bid']
            if not .03<=a<=.97 or p-a-.07*a*(1-a)<th: continue
            if later:
                if not r['q2']: continue
                a=r['q2'][1] if side=='yes' else 1-r['q2'][0]
                if not 0<a<1: continue
            n=10/a; win=r['y']==(side=='yes'); out.append((r['d'],side,a,win,(n if win else 0)-10-fee(n,a),r))
    return out
def show(name,b):
    if not b: print(f'{name:40s} none'); return
    dd=collections.defaultdict(float)
    for x in b: dd[x[0]]+=x[4]
    v=np.array(list(dd.values())); rg=np.random.default_rng(3); s=v[rg.integers(0,len(v),(4000,len(v)))].sum(1); lo,hi=np.percentile(s,[2.5,97.5]); net=v.sum()
    print(f'{name:40s} bets {len(b):5d} days {len(v):4d} won {np.mean([x[3] for x in b]):.0%} avg price {100*np.mean([x[2] for x in b]):.0f}c net ${net:+.0f} on ${10*len(b)} ({net/10/len(b):+.1%}) CI [{lo:+.0f},{hi:+.0f}]')
def ll(R,f): return -np.mean([math.log(cl(f(r)) if r['y'] else 1-cl(f(r))) for r in R])
print('PRIMARY'); show('morning blend 5c',bets('morning','pb',.05)); show('  same bets filled 1h later',bets('morning','pb',.05,True))
print('BY YEAR');
for y in sorted({d[:4] for d in days}): show('  '+y,bets('morning','pb',.05,flt=lambda r:r['d'][:4]==y))
for s in('yes','no'): show('  side '+s,[b for b in bets('morning','pb',.05) if b[1]==s])
print('SECONDARY')
for h in HR:
    for key,lab in(('pb','blend'),('pm','model alone')):
        for th in(.05,.10):
            show(f'{h} {lab} {int(th*100)}c',bets(h,key,th)); 
            if th==.05: show('   1h later',bets(h,key,th,True))
    E=collections.defaultdict(list)
    for r in rows:
        if r['h']==h: E[r['d']].append(r)
    fv=[]
    for d,R in E.items():
        r=max(R,key=lambda r:r['bid']+r['ask'])
        if r['ask']-r['bid']<=.1 and 0<r['ask']<1: n=10/r['ask']; fv.append((d,'yes',r['ask'],r['y']==1,(n if r['y'] else 0)-10-fee(n,r['ask']),r))
    show(f'{h} always buy favourite',fv)
print('FORECAST QUALITY per bucket (lower better), same rows')
for h in HR:
    R=[r for r in rows if r['h']==h and r['pb'] is not None and r['ask']-r['bid']<=.10+1e-9]
    if R: print(h,len(R),'model %.4f market %.4f blend %.4f'%(ll(R,lambda r:r['pm']),ll(R,lambda r:(r['bid']+r['ask'])/2),ll(R,lambda r:r['pb'])),'last weights [const,model,market]',np.round(W[h],2))
print('CALIBRATION of the morning market')
B=collections.defaultdict(list)
for r in rows:
    m=(r['bid']+r['ask'])/2
    if r['h']=='morning' and r['ask']-r['bid']<=.10+1e-9: B[min(int(m*10),9)].append((m,r['y'],r['pm']))
for k in sorted(B): v=B[k]; print(f'  {k*10}-{k*10+10}c n={len(v)} priced {100*np.mean([a[0] for a in v]):.0f} won {100*np.mean([a[1] for a in v]):.0f} model said {100*np.mean([a[2] for a in v]):.0f}')
if '--rows' in sys.argv: json.dump(rows,open(sys.argv[sys.argv.index('--rows')+1],'w'))
