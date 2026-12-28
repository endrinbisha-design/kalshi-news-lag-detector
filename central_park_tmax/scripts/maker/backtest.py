"""Limit-order test. Rules: MAKER_BACKTEST.md. Usage: maker_bt.py [--null SEED] (each bucket wins with the chance given by its last midpoint before 15:25Z)."""
import json,sys,math,random,collections,re,gzip,pathlib
import numpy as np
Z=pathlib.Path(__file__).resolve().parents[2]/'backtest_datasets'; rd=lambda n: gzip.open(Z/n,'rt')
SES=[(13*3600,13*3600+50*60),(13*3600+57*60,14*3600+50*60),(14*3600+57*60,15*3600+25*60)]
NULL=int(sys.argv[2]) if len(sys.argv)>2 and sys.argv[1]=='--null' else None
def iso(x,y):
    o=np.argsort(x,kind='stable'); B=[]
    for i in o:
        B.append([y[i],1,x[i],x[i]])
        while len(B)>1 and B[-2][0]/B[-2][1]>=B[-1][0]/B[-1][1]: b=B.pop(); B[-1]=[B[-1][0]+b[0],B[-1][1]+b[1],B[-1][2],b[3]]
    return B
def cal(B,m):
    for s,n,a,b in B:
        if m<=b+1e-9: return s/n
    return B[-1][0]/B[-1][1]
def sec(t): h,m,s=t.rstrip('Z').split(':'); return int(h)*3600+int(m)*60+float(s)
def simulate(rec,B,filt=True,optim=False,lat=60):
    """returns list of posted orders: side, limit, filled?"""
    out=[]
    for a,z in SES:
        q=[c for c in rec['c'] if c[0]<=a]
        if not q or q[-1][1] is None or q[-1][2] is None or a-q[-1][0]>1800: continue
        bid,ask=float(q[-1][1]),float(q[-1][2]); mid=(bid+ask)/2
        if ask-bid>.10+1e-9 or not 0<bid<ask<1: continue
        if .55-1e-9<=mid<=.85+1e-9: side,lim,p='Y',bid,cal(B,mid)
        elif .08-1e-9<=mid<=.25+1e-9: side,lim,p='N',1-ask,1-cal(B,mid)
        else: continue
        if filt and p-lim<.02-1e-9: continue
        hit=None
        for t,px,n,_ in rec['tr']:
            s=sec(t)
            if s<a+lat or s>=z: continue
            thru=(px<bid-1e-9 if side=='Y' else px>ask+1e-9); at=(abs(px-(bid if side=='Y' else ask))<1e-9)
            if thru or (optim and at): hit=s; break
        out.append(dict(d=rec['d'],t=rec['t'],side=side,p=lim,mid=mid,fill=hit))
        if hit: break
    return out
def ev(o,y,contracts=None,fee=0): 
    w=y if o['side']=='Y' else 1-y; n=contracts or 10/o['p']; return n*(w-o['p'])-fee*.07*n*o['p']*(1-o['p']),w
def boot(by,n=4000):
    v=np.array(list(by.values()),float); g=np.random.default_rng(1); s=np.concatenate([v[g.integers(0,len(v),(500,len(v)))].sum(1) for _ in range(n//500)]); return np.percentile(s,[2.5,97.5])
def rep(nm,O,Y,**k):
    if not O: print(f'{nm:42s} none'); return
    by=collections.defaultdict(float); W=[]; cost=0
    for o in O: e,w=ev(o,Y[o['t']],**k); by[o['d']]+=e; W.append(w); cost+=(k.get('contracts') or 10/o['p'])*o['p']
    lo,hi=boot(by); net=sum(by.values()); print(f"{nm:42s} orders {len(O):4d} days {len(by):3d} won {np.mean(W):.1%} avg price {np.mean([o['p'] for o in O]):.3f} net {net:+8.2f} ({100*net/cost:+.1f}%) CI {lo:+.0f}..{hi:+.0f}")
def main():
    allm=json.load(rd('early_call/markets.json.gz')); Y={t:int(x['result']=='yes') for t,x in allm.items() if x['result'] in('yes','no')}
    tr=json.load(open(Z/'maker/calibration_2025.json'))
    B=iso(np.array([r[0] for r in tr]),np.array([r[1] for r in tr])); print('2025 calibration (mid up to -> win rate, n)',[(round(b[3],3),round(b[0]/b[1],3),b[1]) for b in B])
    T=[json.loads(l) for l in rd('maker/tape_2026.jsonl.gz')]; print('buckets',len(T),'days',len({r['d'] for r in T}),'errors',sum(bool(r['err']) for r in T)); T=[r for r in T if not r['err'] and r['t'] in Y]
    if NULL is not None:
        g=random.Random(NULL)
        for r in T:
            q=[c for c in r['c'] if c[0]<=15*3600+1500 and c[1] is not None and c[2] is not None]; m=(float(q[-1][1])+float(q[-1][2]))/2 if q else .5; Y[r['t']]=int(g.random()<m)
    S=[simulate(r,B) for r in T]; post=[o for s in S for o in s]; F=[o for o in post if o['fill']]
    print('posted',len(post),'filled',len(F),'fill rate %.0f%%'%(100*len(F)/max(1,len(post)))); rep('MAIN: filled orders, $10 each',F,Y)
    rep('1 YES side',[o for o in F if o['side']=='Y'],Y); rep('2 NO side',[o for o in F if o['side']=='N'],Y)
    rep('3 no calibration filter',[o for r in T for o in simulate(r,B,filt=False) if o['fill']],Y); rep('4 20 contracts each',F,Y,contracts=20); rep('5 quarter maker fee',F,Y,fee=.25)
    rep('6 optimistic fills',[o for r in T for o in simulate(r,B,optim=True) if o['fill']],Y)
    first=[s[0] for s in S if s]; rep('7a every bucket posted, as if filled (1st)',first,Y); done={o['t'] for o in F}; rep('7b posted but never filled (1st)',[o for o in first if o['t'] not in done],Y)
if __name__=='__main__': main()
