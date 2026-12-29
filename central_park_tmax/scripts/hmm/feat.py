# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/hmm/ beside these scripts (prices_3pm.jsonl = px3.jsonl).
import csv,re,math,json,gzip,collections,datetime as dt,numpy as np
RP='/home/user/kuki/central_park_tmax/'; rh=lambda x: math.floor(x+.5); H=dt.timedelta(hours=1)
cli={d:v[0] for d,v in json.load(gzip.open(RP+'backtest_datasets/dsm_release/cli_highs.json.gz')).items() if isinstance(v[0],int)}
for l in open(RP+'track_record/call_log.jsonl'):
    r=json.loads(l)
    if r.get('city','nyc')=='nyc' and r.get('actual_high_f') is not None: cli[r['target_date']]=int(r['actual_high_f'])
COV={'CLR':0,'SKC':0,'FEW':.2,'SCT':.45,'BKN':.8,'OVC':1,'VV':1}
obs=collections.defaultdict(list); seen=set()
for y in range(2019,2027):
    for r in csv.DictReader(open(f'o{y}.csv')):
        k=(r['valid'],r['metar'])
        if k in seen: continue
        seen.add(k); v=dt.datetime.fromisoformat(r['valid']); obs[(v-5*H).date().isoformat()].append((v,r))
fl=lambda s: float(s) if s not in('M','T','') else (0.001 if s=='T' else np.nan)
def temp(m):
    g=re.search(r'\bT([01])(\d{3})([01])(\d{3})',m)
    if g: return (-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32,(-1 if g[3]=='1' else 1)*int(g[4])/10*1.8+32
    g=re.search(r' (M?)(\d\d)/(M?)(\d\d) ',m)
    if g: return (-1 if g[1] else 1)*int(g[2])*1.8+32,(-1 if g[3] else 1)*int(g[4])*1.8+32
    return np.nan,np.nan
F=['T','dT','gap','dpd','dP','u','v','cloud','rain']; HRS=list(range(10,20))
def day(d):
    if d not in obs or d not in cli: return None
    O=sorted(obs[d],key=lambda z:z[0]); D0=dt.datetime.fromisoformat(d); cut=D0+20*H; mx=-99; byh={}; run={}
    for v,r in O:
        if v>=cut or v<D0+5*H: continue
        t,td=temp(r['metar']); 
        if t==t: mx=max(mx,rh(t))
        g=re.search(r'\s1([01])(\d{3})\b',r['metar'].split('RMK')[-1])
        if g and v.minute>=40 and v.hour in(11,17): mx=max(mx,rh((-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32))
        if v.minute==51: byh[v.hour]=(t,td,r); run[v.hour]=mx
    if mx<-50 or 19 not in byh or 18 not in byh or byh[19][0]!=byh[19][0] or byh[18][0]!=byh[18][0]: return None
    X=np.full((10,9),np.nan)
    for i,h in enumerate(HRS):
        if h not in byh: continue
        t,td,r=byh[h]; p=byh.get(h-1); s,dr=fl(r['sknt']),fl(r['drct']); 
        c=[COV[r[k]] for k in('skyc1','skyc2','skyc3') if r[k] in COV]
        X[i]=[t,t-p[0] if p else np.nan,run[h]-t,t-td,fl(r['alti'])-fl(p[2]['alti']) if p else np.nan,np.nan,np.nan,max(c) if c else np.nan,math.log1p(100*(0 if r['p01i']=='M' else fl(r['p01i'])))]
        if s==0: X[i,5:7]=0
        elif s==s and dr==dr: X[i,5:7]=s*math.sin(math.radians(dr)),s*math.cos(math.radians(dr))
    g=mx-rh(byh[19][0]); se=int(5<=int(d[5:7])<=10); gb=0 if g<=1 else 1 if g<=3 else 2
    return dict(d=d,X=X,bank=mx,hi=cli[d],R=min(10,max(-5,cli[d]-mx)),cell=se*3+gb,rise=int(rh(byh[19][0])>rh(byh[18][0])))
DAYS=[x for x in (day(d) for d in sorted(cli) if d<='2026-12-27') if x]
if __name__=='__main__':
    print(len(cli),len(DAYS),collections.Counter(x['d'][:4] for x in DAYS)); T=[x for x in DAYS if x['d']<'2025']
    print('R, 2019-24',sorted(collections.Counter(x['R'] for x in T).items())); print('missing share',dict(zip(F,np.isnan(np.stack([x['X'] for x in T])).mean((0,1)).round(3))))
    print(DAYS[-1])
