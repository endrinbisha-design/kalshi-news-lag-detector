"""As run on 2026-12-28 from a scratch folder; paths need adjusting. backtest.py and speed.py run from the repo as they are."""
import csv,re,collections
import dsm_bt as b
six=collections.defaultdict(dict)
for r in csv.DictReader(open('hourly.csv')):
    g=re.search(r'\s1([01])(\d{3})\b',r['metar'].split('RMK')[-1]) if 'RMK' in r['metar'] else None
    if g and r['valid'][11:13] in('11','17') and r['valid'][14:16]=='51': six[r['valid'][:10]][r['valid'][11:13]]=b.rh((-1 if g[1]=='1' else 1)*int(g[2])/10*1.8+32)
out={}
for a,z in(('2019-01-01','2024-12-31'),('2025-01-01','2026-12-26')):
    c=collections.Counter(); n=0; ok=[0,0]
    for d in b.days:
        if not a<=d<=z or not b.F['1500'][d]: continue
        pub=max([v for q,v in b.H[d].items() if 5<=q<=19]+list(six[d].values())); M=b.F['1500'][d][0]; out[d]=(pub,M); n+=1; c[max(-3,min(4,M-pub))]+=1; ok[0]+=pub==b.cli[d]; ok[1]+=M==b.cli[d]
    print(a,z,'n',n,'DSM minus public max',{k:round(100*v/n,1) for k,v in sorted(c.items())},'| already final: public max',round(100*ok[0]/n,1),'DSM',round(100*ok[1]/n,1))
if __name__=='__main__':
    import json; json.dump(out,open('pub.json','w'))
