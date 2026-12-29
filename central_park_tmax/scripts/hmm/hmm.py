# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/hmm/ beside these scripts (prices_3pm.jsonl = px3.jsonl).
"""HMM of the day's weather with R (final high minus banked max) as the last output. Rules: HMM_TEST.md"""
import os; os.environ.setdefault('OMP_NUM_THREADS','1')
import numpy as np, json, sys, time
from multiprocessing import Pool
from feat import DAYS
LO,HI=-5,10; NR=HI-LO+1; KS=(2,3,4,6,8,10)
D=np.array([x['d'] for x in DAYS]); X0=np.stack([x['X'] for x in DAYS]); R=np.array([x['R']-LO for x in DAYS]); C=np.array([x['cell'] for x in DAYS]); RI=np.array([x['rise'] for x in DAYS])
MO=np.array([int(d[5:7]) for d in D]); YR=np.array([int(d[:4]) for d in D])
def scale(tr):   # month x hour mean/sd from training days, months pooled with neighbours
    Z=np.empty_like(X0)
    for m in range(1,13):
        near=tr&np.isin(MO,[(m-2)%12+1,m,m%12+1]); mu=np.nanmean(X0[near],0); sd=np.maximum(np.nanstd(X0[near],0),[1,.5,.5,1,.005,1,1,.1,.1]); s=MO==m; Z[s]=(X0[s]-mu)/sd
    return np.clip(Z,-6,6)
def tables(r,c,w):   # w: n x k weights -> k x 6 x NR smoothed tables
    A=np.zeros(NR); np.add.at(A,r,1); pa=(A+.02)/(A+.02).sum(); S=np.zeros((6,NR)); np.add.at(S,(c,r),1); ps=(S+30*pa)/(S.sum(1,keepdims=True)+30)
    T=np.zeros((w.shape[1],6,NR))
    for k in range(w.shape[1]): np.add.at(T[k],(c,r),w[:,k])
    return (T+30*ps)/(T.sum(2,keepdims=True)+30)
def logB(Z,M,mu,va):
    e=np.where(M[:,:,None,:],-.5*((np.where(M,Z,0)[:,:,None,:]-mu)**2/va+np.log(2*np.pi*va)),0); return e.sum(3)
def forward(lb,pi,A):
    N,T,K=lb.shape; al=np.empty((N,T,K)); ll=np.zeros(N); a=None
    for t in range(T):
        m=lb[:,t].max(1,keepdims=True); p=(pi if t==0 else a@A)*np.exp(lb[:,t]-m); s=p.sum(1,keepdims=True); a=p/s; al[:,t]=a; ll+=np.log(s[:,0])+m[:,0]
    return al,ll
def fit(Z,r,c,K,seed,iters=150):
    g=np.random.default_rng(seed); N,T,F=Z.shape; M=~np.isnan(Z); Z0=np.where(M,Z,0); V=Z0.reshape(-1,F); mu=V[g.choice(len(V),K,replace=False)]+g.normal(0,.1,(K,F)); va=np.ones((K,F)); pi=np.ones(K)/K; A=np.full((K,K),.2/K)+.8*np.eye(K); q=tables(r,c,np.ones((N,K))/K); old=-1e18
    for it in range(iters):
        lb=logB(Z,M,mu,va); em=np.log(q[:,c,r].T); lf=lb.copy(); lf[:,-1]+=em; al,ll=forward(lf,pi,A); L=ll.sum()
        if L-old<1e-5*abs(L) and it>10: break
        old=L; be=np.ones((N,K)); G=np.empty_like(al); G[:,-1]=al[:,-1]; xi=np.zeros((K,K))
        for t in range(T-2,-1,-1):
            b=np.exp(lf[:,t+1]-lf[:,t+1].max(1,keepdims=True))*be; x=al[:,t,:,None]*A[None]*b[:,None,:]; x/=x.sum((1,2),keepdims=True); xi+=x.sum(0); G[:,t]=x.sum(2); be=b@A.T; be/=be.max(1,keepdims=True)
        w=np.einsum('ntk,ntf->kf',G,M.astype(float))+1e-9; mu=np.einsum('ntk,ntf->kf',G,Z0)/w; va=np.maximum(np.stack([(G[:,:,k,None]*M*(Z0-mu[k])**2).sum((0,1)) for k in range(K)])/w,.05)
        pi=(G[:,0].sum(0)+1)/(N+K); A=(xi+1)/(xi+1).sum(1,keepdims=True); q=tables(r,c,G[:,-1])
    return old,(mu,va,pi,A,q)
def predict(p,Z,c):
    mu,va,pi,A,q=p; al,_=forward(logB(Z,~np.isnan(Z),mu,va),pi,A); return np.einsum('nk,nkr->nr',al[:,-1],q[:,c].transpose(1,0,2)),al[:,-1]
def job(a):
    K,hold,shuf=a; tr=(YR<=2024)&(YR!=hold); te=(YR==hold) if hold else YR>=2025; r=R.copy()
    if shuf:   # shuffle R between days within the same season x gap cell
        g=np.random.default_rng(7)
        for s in range(6): i=np.where((C==s)&(YR<=2024))[0]; r[i]=r[g.permutation(i)]
    Z=scale(tr); b=max((fit(Z[tr],r[tr],C[tr],K,s) for s in range(5)),key=lambda z:z[0]); P,S=predict(b[1],Z[te],C[te]); return K,hold,P,S
def table_pred(hold):
    tr=(YR<=2024)&(YR!=hold); te=(YR==hold) if hold else YR>=2025; w=np.stack([1-RI[tr],RI[tr]],1).astype(float); T=tables(R[tr],C[tr],w); return T[RI[te],C[te]]
def run(Ks,shuf=False,holds=(2019,2020,2021,2022,2023,2024)):
    with Pool(4) as p: return p.map(job,[(K,h,shuf) for K in Ks for h in holds],chunksize=1)
lsc=lambda P,r: np.log(np.maximum(P[np.arange(len(r)),r],1e-6))
if __name__=='__main__':
    t0=time.time(); B={h:lsc(table_pred(h),R[YR==h]) for h in range(2019,2025)}; print('simple table, mean log score 2019-24 leave-one-year-out: %.4f'%np.concatenate(list(B.values())).mean(),flush=True)
    out={}
    for K,h,P,S in run([int(k) for k in sys.argv[1:]] or KS): out.setdefault(K,{})[h]=lsc(P,R[YR==h])
    for K,o in out.items(): v=np.concatenate([o[h] for h in sorted(o)]); d=v-np.concatenate([B[h] for h in sorted(o)]); print(f'K={K:2d} HMM {v.mean():.4f}  minus table {d.mean():+.4f} (se {d.std()/len(d)**.5:.4f})  by year',[round(float((o[h]-B[h]).mean()),4) for h in sorted(o)])
    print('sec',round(time.time()-t0))
