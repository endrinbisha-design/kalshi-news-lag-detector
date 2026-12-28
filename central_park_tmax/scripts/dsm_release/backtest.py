"""DSM release backtest. Rules: DSM_BACKTEST.md. Usage: dsm_bt.py [--null SEED]"""
import json,re,csv,sys,math,random,collections,gzip,pathlib,datetime as dt
import numpy as np
NULL=int(sys.argv[2]) if len(sys.argv)>2 and sys.argv[1]=='--null' else None
Z=pathlib.Path(__file__).resolve().parents[2]/'backtest_datasets'; rd=lambda n: gzip.open(Z/n,'rt')
cli={d:v[0] for d,v in json.load(rd('dsm_release/cli_highs.json.gz')).items() if isinstance(v[0],int)}
D=json.load(rd('dsm_release/dsm_day.json.gz')); allm=json.load(rd('early_call/markets.json.gz'))
def strikes(x):
    s=x.get('yes_sub_title') or ''; n=[int(v) for v in re.findall(r'\d+',s)]; l=s.lower()
    if 'above' in l or 'higher' in l or 'more' in l: return n[0],999
    if 'below' in l or 'lower' in l or 'less' in l: return -999,n[0]
    if len(n)==2: return n[0],n[1]
rh=lambda x: math.floor(x+.5)
H=collections.defaultdict(dict)
for r in csv.DictReader(rd('dsm_release/hourly.csv.gz')):
    if r['tmpf'] in('M','T',''): continue
    g=re.search(r'\bT([01])(\d{3})[01]\d{3}',r['metar']); f=(-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32 if g else float(r['tmpf'])
    if r['valid'][14:16]=='51': H[r['valid'][:10]][int(r['valid'][11:13])]=rh(f)
REL={'1500':(19,20*60+20),'1600':(20,21*60+20)}
LO,HI=-5,10; K=HI-LO+1
def feat(d,k):
    v=D.get(d,{}).get(k); h=H.get(d,{}); z=REL[k][0]
    if not v or v[0] is None or not -20<v[0]<115 or z not in h or z-1 not in h: return None
    g=v[0]-h[z]; return v[0],(0 if int(d[5:7]) in(11,12,1,2,3,4) else 1, 0 if g<=1 else 1 if g<=3 else 2, int(h[z]-h[z-1]>=1))
days=sorted(set(cli)&set(D)); F={k:{d:feat(d,k) for d in days} for k in REL}
def pmfs(k):
    out={}; past=[]; i=0; cur=None; ds=[d for d in days if F[k][d]]
    for d in ds:
        if d[:7]!=cur:
            cur=d[:7]; past=[(F[k][e][1],min(HI,max(LO,cli[e]-F[k][e][0]))) for e in ds if e<cur+'-01']
            A=np.zeros(K); S=np.zeros((2,K)); C=np.zeros((2,3,2,K))
            for (s,g,t),r in past: A[r-LO]+=1; S[s,r-LO]+=1; C[s,g,t,r-LO]+=1
        if len(past)<365: continue
        pa=(A+.02)/(A+.02).sum(); s,g,t=F[k][d][1]; ps=(S[s]+30*pa)/(S[s].sum()+30); out[d]=(C[s,g,t]+30*ps)/(C[s,g,t].sum()+30)
    return out
P={k:pmfs(k) for k in REL}
def quote(c,m,maxage=30):   # last candle closing at or before minute m (UTC minutes of day)
    q=[z for z in c if z[0]<=m*60]
    if not q or q[-1][1] is None or q[-1][2] is None or m*60-q[-1][0]>maxage*60: return None
    return float(q[-1][1]),float(q[-1][2])
rows=collections.defaultdict(list); drop=collections.Counter()
for l in rd('dsm_release/minute_candles.jsonl.gz'):
    r=json.loads(l); t,d=r['t'],r['d']; x=allm[t]; s=strikes(x)
    if r['err'] or x['result'] not in('yes','no'): drop['err/no result']+=1; continue
    for k,(z,m) in REL.items():
        if d not in P[k]: drop[k+' no model']+=1; continue
        M=F[k][d][0]
        if s[1]<M: continue
        q=quote(r['c'],m)
        if q is None: drop[k+' no quote']+=1; continue
        pm=sum(P[k][d][j-LO] for j in range(LO,HI+1) if s[0]<=M+j<=s[1])
        rows[k].append(dict(d=d,t=t,lo=s[0],hi=s[1],M=M,bid=q[0],ask=q[1],q2=quote(r['c'],m+5),pm=pm,y=int(x['result']=='yes')))
if NULL is not None:
    g=random.Random(NULL)
    for k in rows:
        for r in rows[k]: r['y']=int(g.random()<(r['bid']+r['ask'])/2)
lg=lambda p: math.log(min(.99,max(.01,p))/(1-min(.99,max(.01,p))))
def fit(X,y):
    w=np.array([0,0,1.]); X=np.array(X); y=np.array(y)
    for _ in range(50):
        p=1/(1+np.exp(-X@w)); g=X.T@(p-y)+1e-3*w; h=(X*(p*(1-p))[:,None]).T@X+1e-3*np.eye(3); s=np.linalg.solve(h,g); w-=s
        if abs(s).max()<1e-9: break
    return w
W={}
for k,R in rows.items():
    R.sort(key=lambda r:(r['d'],r['t'])); cur=None; w=None
    ok=[r for r in R if r['ask']-r['bid']<=.10+1e-9]
    for r in R:
        if r['d'][:7]!=cur:
            cur=r['d'][:7]; tr=[q for q in ok if q['d']<cur+'-01']
            w=fit([[1,lg(q['pm']),lg((q['bid']+q['ask'])/2)] for q in tr],[q['y'] for q in tr]) if len({q['d'] for q in tr})>=60 else None
        r['mid']=(r['bid']+r['ask'])/2; r['pb']=None if w is None else 1/(1+math.exp(-(w[0]+w[1]*lg(r['pm'])+w[2]*lg(r['mid']))))
    W[k]=w
def bet(r,side,slip=0,later=False):
    q=(r['bid'],r['ask']) if not later else r['q2']
    if q is None: return None
    p=(q[1] if side=='Y' else 1-q[0])+slip
    if not .005<p<.995: return None
    n=10/p; fee=math.ceil(round(7*n*p*(1-p),6))/100; won=r['y'] if side=='Y' else 1-r['y']; return (n if won else 0)-10-fee,won,p
def pick(k,rule,a,b):
    out=[]
    for r in rows[k]:
        if not a<=r['d']<=b: continue
        sp=r['ask']-r['bid']
        if rule=='tail':
            if r['lo']>r['M'] and .02-1e-9<=r['ask']<=.50+1e-9 and sp<=.05+1e-9: out.append((r,'Y'))
            continue
        if sp>.10+1e-9: continue
        if rule=='hold':
            if r['lo']<=r['M']<=r['hi'] and .03-1e-9<=r['ask']<=.97+1e-9: out.append((r,'Y'))
            continue
        src,e=rule; pr=r['pb'] if src=='blend' else r['pm']
        if pr is None: continue
        for side,q,p in(('Y',pr,r['ask']),('N',1-pr,1-r['bid'])):
            if .03-1e-9<=p<=.97+1e-9 and q-p-.07*p*(1-p)>=e-1e-9: out.append((r,side))
    return out
def boot(byday,n=4000):
    v=list(byday); 
    if not v: return (float('nan'),)*2
    v=np.array(v,float); g=np.random.default_rng(1); s=np.sort(np.concatenate([v[g.integers(0,len(v),(500,len(v)))].sum(1) for _ in range(n//500)])); return s[int(.025*len(s))],s[int(.975*len(s))]
def rep(name,bets,**kw):
    x=[(r['d'],bet(r,s,**kw),s) for r,s in bets]; x=[z for z in x if z[1]]
    if not x: print(f'{name:46s} no bets'); return
    by=collections.defaultdict(float)
    for d,z,_ in x: by[d]+=z[0]
    net=sum(z[0] for _,z,_ in x); lo,hi=boot(by.values())
    print(f"{name:46s} bets {len(x):4d} days {len(by):4d} won {sum(z[1] for _,z,_ in x):4d} avgp {np.mean([z[2] for _,z,_ in x]):.2f} net {net:+8.2f} ({100*net/10/len(x):+6.1f}%) CI {lo:+.0f}..{hi:+.0f}  Y/N {sum(s=='Y' for *_,s in x)}/{sum(s=='N' for *_,s in x)}")
def ll(k,a,b):
    R=[r for r in rows[k] if a<=r['d']<=b and r['pb'] is not None and r['ask']-r['bid']<=.10+1e-9]
    f=lambda p,y:-math.log(max(1e-9,p if y else 1-p)); c=lambda p:min(.99,max(.01,p)); by=collections.defaultdict(float)
    for r in R: by[r['d']]+=f(c(r['pb']),r['y'])-f(c(r['mid']),r['y'])
    lo,hi=boot(by.values()); n=max(1,len(R))
    print(f"  log loss n {len(R)} days {len(by)}: model {sum(f(c(r['pm']),r['y']) for r in R)/n:.4f} market {sum(f(c(r['mid']),r['y']) for r in R)/n:.4f} blend {sum(f(c(r['pb']),r['y']) for r in R)/n:.4f}; blend-market {sum(by.values())/n:+.5f} CI {lo/n:+.5f}..{hi/n:+.5f}")
if __name__=='__main__':
    print('drop',dict(drop)); print('weights',{k:None if w is None else w.round(2).tolist() for k,w in W.items()})
    for per,a,b in(('2025-26','2025-01-01','2026-12-27'),('2021-24','2021-01-01','2024-12-31')):
        for k in REL:
            print(f'\n=== {per}  {k} release, days {len({r["d"] for r in rows[k] if a<=r["d"]<=b})}'); ll(k,a,b)
            for rule in((('blend',.05)),('blend',.10),('model',.05),('model',.10),'tail','hold'):
                B=pick(k,rule,a,b); nm=rule if isinstance(rule,str) else f'{rule[0]} {int(rule[1]*100)}c'; rep(nm,B)
                if rule==('blend',.05) or rule=='tail': rep('   5 min later',B,later=True); rep('   1c worse',B,slip=.01)
