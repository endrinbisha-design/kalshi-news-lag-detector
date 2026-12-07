"""Cross-check the backtest's settled bucket (from the log's CLI high) against Kalshi's own result.

Read-only public GETs, one per day, for every priced day Kalshi still serves (~2 months of history).
Writes backtest_datasets/research_settlement_check.json.   Usage (from central_park_tmax/): python3 scripts/check_settled_buckets.py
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


def main():
    log = {r["target_date"]: r for r in map(json.loads, (ROOT / "track_record/call_log.jsonl").open())}
    cache = {k: v for k, v in json.loads((ROOT / "track_record/kalshi_candles_pm.json").read_text()).items() if v}
    out, bad = {}, []
    for ds in sorted(cache):
        d = dt.date.fromisoformat(ds)
        time.sleep(1.5)
        ev = _get(f"{B}/events/" + f"KXHIGHNY-{d:%y%b%d}".upper() + "?with_nested_markets=true")
        ms = (ev or {}).get("event", {}).get("markets", [])
        if not ms:
            continue
        winners = [m for m in ms if m.get("result") == "yes"]
        if len(winners) != 1:
            out[ds] = {"status": "unsettled_or_ambiguous", "n_yes": len(winners)}
            continue
        lo, hi = _bucket(winners[0].get("yes_sub_title") or "")
        H = log[ds]["actual_high_f"]
        ok = lo <= H <= hi
        out[ds] = {"kalshi_bucket": [lo, hi], "log_high": H, "agrees": ok}
        if not ok:
            bad.append(ds)
    n = sum(1 for v in out.values() if "agrees" in v)
    print(f"checked {n} days; disagreements: {bad}")
    (ROOT / "backtest_datasets/research_settlement_check.json").write_text(json.dumps(
        {"checked_days": n, "disagreements": bad, "days": out}, indent=1) + "\n")


if __name__ == "__main__":
    main()
