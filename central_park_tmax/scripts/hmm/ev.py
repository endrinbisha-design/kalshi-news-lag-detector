# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/hmm/ beside these scripts (prices_3pm.jsonl = px3.jsonl).
"""Score the HMM against Kalshi at 20:00Z. Rules: HMM_TEST.md. Usage: ev.py K"""
import json,sys,math,collections,datetime as dt,numpy as np
from hmm import *
from px3 import strikes,mk
bank={x['d']:x['bank'] for x in DAYS}
def load():
    B=collections.defaultdict(list); drop=collections.Counter()
    for l in open('px3.jsonl'):
        r=json.loads(l); s=strikes(mk[r['t']]['yes_sub_title'])
        def q(h):
            z=[c for c in r['c'] if c[0]<=h and c[1] is not None and c[2] is not None]
            return (float(z[-1][1]),float(z[-1][2])) if z and h-z[-1][0]<=3 else None
        B[r['d']].append(dict(lo=s[0],hi=s[1],q=q(20),q2=q(21),y=int(mk[r['t']]['result']=='yes'),t=r['t']))
    out={}
    for d,L in B.items():
        L.sort(key=lambda b:b['lo']); n='' if d<'2025' else ' test'
        if L[-1]['hi']!=999 or any(x['hi']+1!=z['lo'] for x,z in zip(L,L[1:])): drop['not one full ladder'+n]+=1; continue
        if any(b['q'] is None for b in L): drop['no quote'+n]+=1; continue
        if any(b['q'][1]-b['q'][0]>.20+1e-9 for b in L): drop['wide'+n]+=1; continue
        if sum(b['y'] for b in L)!=1: drop['winner not in play'+n]+=1; continue
        if len(L)<2: drop['one bucket left'+n]+=1; continue
        out[d]=L
    return out,drop
def mprob(L): m=np.maximum([(b['q'][0]+b['q'][1])/2 for b in L],.005); return m/m.sum()
def hprob(L,d,p):
    f=np.maximum([sum(p[r-LO] for r in range(LO,HI+1) if b['lo']<=bank[d]+r<=b['hi']) for b in L],.0005); return f/f.sum()
def ls(a,b,E):   # E: list of (log m, log h, winner)
    o=[]
    for m,h,w in E: z=a*m+b*h; z-=z.max(); o.append(z[w]-math.log(np.exp(z).sum()))
    return np.array(o)
def fitpow(E,two):
    from itertools import product
    a=b=None; best=-1e9; ga=np.arange(.0,2.01,.1); gb=np.arange(-.5,1.51,.1) if two else [0.]
    for x,y in product(ga,gb):
        s=ls(x,y,E).sum()
        if s>best: best,a,b=s,x,y
    for st in(.02,):
        for x,y in product(a+np.arange(-5,6)*st,(b+np.arange(-5,6)*st) if two else [0.]):
            s=ls(x,y,E).sum()
            if s>best: best,a,b=s,x,y
    return a,b
def bci(v,ds,n=10000):
    w=np.array([dt.date.fromisoformat(d).toordinal()//7 for d in ds]); u,i=np.unique(w,return_inverse=True); S=np.bincount(i,v); N=np.bincount(i); g=np.random.default_rng(1).integers(0,len(u),(n,len(u))); x=S[g].sum(1)/N[g].sum(1); return np.quantile(x,[.025,.975])
def show(nm,v,ds): lo,hi=bci(v,ds); print(f'{nm:52s} {v.mean():+.4f}  CI {lo:+.4f}..{hi:+.4f}  ({len(v)} days)')
def main(K,shuf=False,verbose=True):
    A,drop=load(); P={}; Ptab={}
    for k,h,p,S in run([K],shuf,(2021,2022,2023,2024,0)):
        for d,x in zip(D[(YR==h) if h else YR>=2025],p): P[d]=x
    for h in(2021,2022,2023,2024,0):
        for d,x in zip(D[(YR==h) if h else YR>=2025],table_pred(h)): Ptab[d]=x
    E=lambda ds,Q:[(np.log(mprob(A[d])),np.log(hprob(A[d],d,Q[d])),[b['y'] for b in A[d]].index(1)) for d in ds]
    tr=sorted(d for d in A if d<'2025'); te=sorted(d for d in A if '2025'<=d<='2026-12-27'); Etr,Ete=E(tr,P),E(te,P)
    a0,_=fitpow(Etr,False); a,b=fitpow(Etr,True); raw,cal,ble=ls(1,0,Ete),ls(a0,0,Ete),ls(a,b,Ete)
    print(f'\n== K={K} shuffled={shuf}: fit days {len(tr)}, test days {len(te)}; price-alone power {a0:.2f}; blend powers market {a:.2f}, HMM {b:.2f}')
    print(f'2021-24 fit gain of blend over price alone: {(ls(a,b,Etr)-ls(a0,0,Etr)).mean():+.4f}'); show('MAIN blend minus price alone (refitted power)',ble-cal,te); show('MAIN blend minus raw price',ble-raw,te)
    if shuf: return
    show('HMM alone minus raw price',ls(0,1,Ete)-raw,te); show('simple table alone minus raw price',ls(0,1,E(te,Ptab))-raw,te)
    i=YR>=2025; r=R[i]; ph=np.stack([P[d] for d in D[i]]); pt=np.stack([Ptab[d] for d in D[i]]); show('HMM minus simple table, forecasting R',lsc(ph,r)-lsc(pt,r),D[i]); print(f'   top pick exactly right: HMM {np.mean(ph.argmax(1)==r):.1%}, table {np.mean(pt.argmax(1)==r):.1%}')
    print('mean log score per day: raw price %.4f, HMM %.4f, blend %.4f'%(raw.mean(),ls(0,1,Ete).mean(),ble.mean())); print('dropped',dict(drop))
    for yy in('2025','2026'): j=np.array([d[:4]==yy for d in te]); print(yy,'blend minus price alone %+.4f'%(ble-cal)[j].mean())
    x0,_=fitpow(Ete,False); x,y=fitpow(Ete,True); print(f'HINDSIGHT (upper bound): powers fitted on the test days: price alone {x0:.2f}; market {x:.2f}, HMM {y:.2f}; gain {(ls(x,y,Ete)-ls(x0,0,Ete)).mean():+.4f} per day')
    bets=[]
    for d,(m,h,w) in zip(te,Ete):
        z=a*m+b*h; z=np.exp(z-z.max()); z/=z.sum()
        for o,pr in zip(A[d],z):
            bid,ask=o['q']
            if ask-bid>.10+1e-9: continue
            for side,q,p in(('Y',pr,ask),('N',1-pr,1-bid)):
                if .03-1e-9<=p<=.97+1e-9 and q-p-.07*p*(1-p)>=.05: bets.append((d,o,side,p))
    def pnl(sl=0,late=False):
        by=collections.defaultdict(float); n=0; k=0
        for d,o,s,p in bets:
            if late:
                if o['q2'] is None: continue
                p=o['q2'][1] if s=='Y' else 1-o['q2'][0]
            p+=sl
            if not .005<p<.995: continue
            c=10/p; won=o['y'] if s=='Y' else 1-o['y']; by[d]+=(c if won else 0)-10-math.ceil(round(7*c*p*(1-p),6))/100; n+=1; k+=won
        v=np.array(list(by.values())); 
        if len(v)<2: return f'{n} bets'
        g=np.random.default_rng(1).integers(0,len(v),(10000,len(v))); x=v[g].sum(1); return f'{n} bets, won {k}, net {v.sum():+.0f}, CI {np.quantile(x,.025):+.0f}..{np.quantile(x,.975):+.0f}'
    print('BETS (cannot rescue a failed main test):',pnl(),'| 1c worse:',pnl(.01),'| hour later:',pnl(0,True))
if __name__=='__main__':
    K=int(sys.argv[1]); main(K,shuf=len(sys.argv)>2)
