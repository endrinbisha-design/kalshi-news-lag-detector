# As run on 2026-12-29 from a scratch folder. To rerun, unpack backtest_datasets/other_cities_dsm/ under the names the scripts use
# (messages=msgs2.json, markets=mk.json, minute_candles=px.jsonl, sample_trades=race.json).
import json,time,urllib.request,urllib.error,sys
B="https://api.elections.kalshi.com/trade-api/v2"
SER=dict(TTN='KXHIGHTTTN',SFO='KXHIGHTSFO',SEA='KXHIGHTSEA',SDF='KXHIGHTSDF',SAT='KXHIGHTSATX',SAN='KXHIGHTSAN',PHX='KXHIGHTPHX',MCO='KXHIGHTORL',OKC='KXHIGHTOKC',MSY='KXHIGHTNOLA',MSP='KXHIGHTMIN',LAS='KXHIGHTLV',HOU='KXHIGHTHOU',EWR='KXHIGHTEWR',DCA='KXHIGHTDC',DFW='KXHIGHTDAL',BOS='KXHIGHTBOS',ATL='KXHIGHTATL',PHL='KXHIGHPHIL',MIA='KXHIGHMIA',LAX='KXHIGHLAX',DEN='KXHIGHDEN',MDW='KXHIGHCHI',AUS='KXHIGHAUS')
def g(p):
    for a in range(400):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers={"User-Agent":"central_park_tmax/0.1 (research)"}),timeout=25))
        except urllib.error.HTTPError as e:
            if e.code!=429: return {'err':e.code}
            time.sleep(.4)
        except Exception: time.sleep(1)
if __name__=='__main__':
    A={}
    for s,ser in SER.items():
        n0=len(A)
        for path in('/historical/markets','/markets'):
            cur=''
            while True:
                r=g(f'{path}?series_ticker={ser}&limit=1000'+(f'&cursor={cur}' if cur else '')); m=r.get('markets',[])
                for x in m: A[x['ticker']]=dict(s=s,sub=x.get('yes_sub_title'),res=x.get('result'),val=x.get('expiration_value'),close=x.get('close_time'),rule=(x.get('rules_primary') or '')[:160])
                cur=r.get('cursor')
                if not cur or not m or min(x['close_time'] for x in m)<'2025-01-01': break
        c=[v['close'] for v in list(A.values())[n0:]]; print(s,ser,len(c),min(c)[:10] if c else '',max(c)[:10] if c else '',flush=True)
    json.dump(A,open('mk.json','w')); print('DONE',len(A))
