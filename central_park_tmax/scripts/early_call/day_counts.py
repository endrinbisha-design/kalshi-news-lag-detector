"""Right/wrong day counts: complete ladders where every bucket has a real quote (spread <= 10c).
Usage: backtest.py --rows rows.json && day_counts.py rows.json"""
import json,collections,sys
rows=json.load(open(sys.argv[1]))
for h in('night','morning','late'):
    E=collections.defaultdict(list)
    for r in rows:
        if r['h']==h:E[r['d']].append(r)
    c=collections.Counter(); yr=collections.defaultdict(collections.Counter); t=0
    for d,R in sorted(E.items()):
        if len(R)<5 or any(r['pb'] is None for r in R) or sum(r['y'] for r in R)!=1: c['incomplete ladder/warm-up']+=1; continue
        if any(r['ask']-r['bid']>.10+1e-9 for r in R): c['wide or empty quote']+=1; continue
        f=lambda r:round(r['bid']+r['ask'],4); mk=sorted(R,key=f)[-1]; bl=max(R,key=lambda r:r['pb']); mo=max(R,key=lambda r:r['pm'])
        t+=1
        for k,x in(('market',mk),('model',mo),('blend',bl)): c[k]+=x['y']; yr[d[:4]][k]+=x['y']
        yr[d[:4]]['days']+=1
        if bl['t']!=mk['t']: c['blend differs']+=1; c['..market right']+=mk['y']; c['..blend right']+=bl['y']
    print(h,'days',t,dict(c)); print('   ',{y:dict(v) for y,v in yr.items()})
