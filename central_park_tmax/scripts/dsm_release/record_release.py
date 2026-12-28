"""Record when a DSMNYC message becomes readable on public feeds, and Kalshi's best quotes meanwhile.

Read-only: it never places orders. All times are this machine's UTC clock; each feed row also stores the
server's Date header so clock error can be checked.
Usage (from central_park_tmax/): python3 scripts/dsm_release/record_release.py 2015 [--start HH:MM:SS --end HH:MM:SS --out PATH]
"""
import argparse, datetime as dt, json, re, threading, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UA = {"User-Agent": "central_park_tmax/0.1 (research)", "Cache-Control": "no-cache"}
now = lambda: dt.datetime.now(dt.timezone.utc)
FEEDS = {  # name: (url, seconds between polls)
    "tgftp": ("https://tgftp.nws.noaa.gov/data/raw/cx/cxus41.kokx.dsm.nyc.txt", 2),
    "nws_api": ("https://api.weather.gov/products/types/DSM/locations/NYC", 10),
    "iem": ("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=DSMNYC&limit=1&fmt=text", 20),
}

def get(url):
    t0 = now()
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=4) as r:
        body = r.read().decode("latin-1")
        return t0, now(), body, r.headers.get("Date"), r.headers.get("Last-Modified")

def main():
    a = argparse.ArgumentParser(); a.add_argument("stamp"); a.add_argument("--start"); a.add_argument("--end"); a.add_argument("--out")
    a = a.parse_args(); day = now().date(); hh, mm = int(a.stamp[:2]), int(a.stamp[2:])
    rel = dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=dt.timezone.utc)
    at = lambda s, d: rel + d if not s else dt.datetime.combine(day, dt.time.fromisoformat(s), dt.timezone.utc)
    start, end = at(a.start, dt.timedelta(seconds=-60)), at(a.end, dt.timedelta(minutes=8))
    out = Path(a.out) if a.out else ROOT / f"track_record/dsm_live/{day}_{a.stamp}.jsonl"; out.parent.mkdir(parents=True, exist_ok=True)
    time.sleep(max(0, (start - now()).total_seconds()))
    fh, lock = out.open("a"), threading.Lock()
    def write(**k):
        with lock: fh.write(json.dumps(k) + "\n"); fh.flush()
    want = f"{day.day:02d}{a.stamp}"
    def feed(name, url, gap):
        last = None
        while now() < end:
            try:
                t0, t1, body, date, mod = get(url)
                if name == "nws_api":
                    m = re.search(r'"issuanceTime": "([^"]+)"', body); key = m[1] if m else None; seen = bool(m) and m[1].startswith(f"{day}T{hh:02d}:{mm:02d}"); text = None
                else:
                    m = re.search(r"KOKX (\d{6})", body); key = m[1] if m else None; seen = key == want
                    text = " ".join(re.sub(r"[\x00-\x1f]", " ", body[body.find("KNYC DS"):]).split())[:200]
                if key != last: write(kind="feed", feed=name, sent=t0.isoformat(), got=t1.isoformat(), key=key, is_release=seen, text=text, server_date=date, last_modified=mod); last = key
            except Exception as e: write(kind="error", feed=name, got=now().isoformat(), err=repr(e)[:160])
            time.sleep(gap)
    def book():
        ev = f"KXHIGHNY-{day:%y%b%d}".upper(); url = f"https://api.elections.kalshi.com/trade-api/v2/markets?event_ticker={ev}&limit=20"
        while now() < end:
            try:
                t0, t1, body, date, _ = get(url)
                q = [[m["ticker"].rsplit("-", 1)[1], m["yes_bid_dollars"], m["yes_bid_size_fp"], m["yes_ask_dollars"], m["yes_ask_size_fp"], m["volume_fp"]] for m in json.loads(body)["markets"]]
                write(kind="book", sent=t0.isoformat(), got=t1.isoformat(), server_date=date, q=q)
            except urllib.error.HTTPError as e:
                if e.code != 429: write(kind="error", feed="kalshi", got=now().isoformat(), err=repr(e)[:160])
                time.sleep(.5); continue
            except Exception as e: write(kind="error", feed="kalshi", got=now().isoformat(), err=repr(e)[:160])
            time.sleep(1.5)
    T = [threading.Thread(target=feed, args=(n, u, g)) for n, (u, g) in FEEDS.items()] + [threading.Thread(target=book)]
    for t in T: t.start()
    for t in T: t.join()
    print("saved", out)

if __name__ == "__main__": main()
