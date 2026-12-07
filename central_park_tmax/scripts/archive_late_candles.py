"""Archive KXHIGHNY candles AFTER 21Z (22Z, 23Z, 00Z, 01Z) for logged days -- research only.

``archive_pm_candles.py`` stops at the candle ending 21:00 UTC.  After DST ends that is
16:00 EST, i.e. *before* the ~16:38 EST preliminary CLI, so the archive cannot price any
rule that acts on the preliminary in winter.  This script adds the candles that follow it.

Read-only: public GET market-data endpoints only, no authentication, no orders.
Writes ``track_record/research_candles_late.json`` (a NEW file; the live routine's
``kalshi_candles_pm.json`` is not touched).  Keys are candle END hour in UTC:
"22", "23", "24" (= 00Z next day), "25" (= 01Z next day).

Usage (from central_park_tmax/):  python3 scripts/archive_late_candles.py [FIRST_DAY]
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from archive_pm_candles import B, _bucket, _get  # noqa: E402
from source_reliability import _candle_cents  # noqa: E402

OUT = ROOT / "track_record" / "research_candles_late.json"
KEEP = {22: "22", 23: "23", 0: "24", 1: "25"}


def fetch_day(day: dt.date):
    ev = _get(f"{B}/events/" + f"KXHIGHNY-{day:%y%b%d}".upper() + "?with_nested_markets=true")
    markets = (ev or {}).get("event", {}).get("markets", [])
    if not markets:
        return None
    end21 = int(dt.datetime(day.year, day.month, day.day, 21, tzinfo=dt.timezone.utc).timestamp())
    out = []
    for m in markets:
        bk = _bucket(m.get("yes_sub_title") or m.get("subtitle") or "")
        if bk is None:
            continue
        time.sleep(2.0)
        cs = (_get(f"{B}/series/KXHIGHNY/markets/{m['ticker']}/candlesticks"
                   f"?start_ts={end21}&end_ts={end21 + 5 * 3600}&period_interval=60") or {}
              ).get("candlesticks", [])
        px = {}
        for c in cs:
            h = dt.datetime.fromtimestamp(c.get("end_period_ts", 0), dt.timezone.utc).hour
            if h in KEEP:
                px[KEEP[h]] = [_candle_cents(c.get("yes_bid"), "close"),
                               _candle_cents(c.get("yes_ask"), "close")]
        out.append({"lo": bk[0], "hi": bk[1], "px": px})
    return sorted(out, key=lambda r: r["lo"])


def main(argv):
    first = dt.date.fromisoformat(argv[0]) if argv else dt.date(2026, 10, 8)
    cache = json.loads(OUT.read_text()) if OUT.exists() else {}
    log = [json.loads(l) for l in (ROOT / "track_record" / "call_log.jsonl").open()]
    days = sorted(dt.date.fromisoformat(r["target_date"]) for r in log)
    for d in days:
        key = d.isoformat()
        if d < first or key in cache:
            continue
        for pause in (0, 60, 180):
            time.sleep(pause)
            try:
                cache[key] = fetch_day(d)
                break
            except RuntimeError as exc:
                print(key, "retrying after", exc, flush=True)
        else:
            print(key, "skipped; re-run to resume", flush=True)
            continue
        OUT.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n")
        print(key, "n/a" if cache[key] is None else f"{len(cache[key])} buckets", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
