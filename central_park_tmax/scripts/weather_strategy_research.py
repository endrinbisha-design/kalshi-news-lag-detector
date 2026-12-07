"""Research backtest of candidate KXHIGHNY trading ideas, net of fees and slippage.

READ-ONLY RESEARCH.  No orders, no authenticated calls.  Inputs are the committed call log,
the archived Kalshi candles, the raw METAR archive, and (optionally) the late candles
written by ``archive_late_candles.py``.  Output: ``backtest_datasets/weather_strategy_research.json``
plus printed tables that ``WEATHER_STRATEGY_RESEARCH.md`` quotes.

RULES FIXED BEFORE THE FIRST RUN (so the results cannot be tuned after the fact)
  * Entry is a taker fill at the quoted ask (YES) or 100 - yes_bid (NO) of the named candle.
  * Flat $10 per bet, floor(10/p) contracts, Kalshi fee ceil(7% x C x p x (1-p)) per order
    (the same ``settle_bet`` the project's own backtest uses).
  * Slippage is a sensitivity: 0 / +1 / +2 cents added to the entry price.  The headline
    column is +1 cent, because a candle close is a *last quote*, not a guaranteed fill.
  * Intervals are 95 % bootstrap over DAYS (bets inside one day are correlated).
  * Thresholds: theta = 0.10 for model-vs-market rules (the project's own value); other
    thetas are printed as sensitivity only.
  * The multi-year pool is trained ONLY on days before 2026-01-01 and scored on 2026 days.
  * "New" days = 2026-10-29 onward, i.e. days that were not in CALL_STRATEGY_BACKTEST.md.

Usage (from central_park_tmax/):  python3 scripts/weather_strategy_research.py
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import io
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import call_strategy_backtest as csb  # noqa: E402  (reuses fee/settle/pool code verbatim)
from source_reliability import SIX, c_to_f, half_up  # noqa: E402

LOG = ROOT / "track_record/call_log.jsonl"
CANDLES = ROOT / "track_record/kalshi_candles_pm.json"
LATE = ROOT / "track_record/research_candles_late.json"
OLD_OBS = ROOT / "backtest_datasets/research_metar_2019_2026_fullyear.csv.gz"   # Jan 2019 - 2026-07-19, all months
NEW_OBS = ROOT / "backtest_datasets/research_metar_2026H2.csv"
CLI = ROOT / "backtest_datasets/cli_research/knyc_cli_highs.csv"
OUT = ROOT / "backtest_datasets/weather_strategy_research.json"

NEW_FROM = "2026-10-29"
SLIPS = (0, 1, 2)
HEADLINE_SLIP = 1
rng_seed = 7


# --------------------------------------------------------------------------- observations
def parse_obs(df: pd.DataFrame, offset: int = -4):
    """Same logic as source_reliability.load_metar, but from a frame (no network)."""
    df = df.copy()
    df["valid"] = pd.to_datetime(df["valid"], utc=True)
    snap: dict = {}
    grp: dict = {}
    seen: dict = {}
    for v, mm in zip(df["valid"], df["metar"].astype(str)):
        if v.minute < 40:
            continue
        loc = v + pd.Timedelta(hours=offset)
        key = loc.strftime("%H:51")
        g = re.search(r"\bT([01])(\d{3})", mm)
        if g:
            prev = seen.get((loc.date(), key))
            if prev is None or abs(v.minute - 51) < abs(prev - 51):
                seen[(loc.date(), key)] = v.minute
                snap.setdefault(loc.date(), {})[key] = c_to_f(int(g.group(2)), g.group(1))
        if "RMK" in mm and v.hour % 6 == 5:
            gg = SIX.search(mm.split("RMK", 1)[1])
            if gg:
                end = v.normalize() + pd.Timedelta(hours=v.hour + 1)
                sl = end - pd.Timedelta(hours=6) + pd.Timedelta(hours=offset)
                el = end + pd.Timedelta(hours=offset)
                if sl.date() == el.date():
                    grp.setdefault(sl.date(), {})[sl.strftime("%H")] = c_to_f(int(gg.group(2)), gg.group(1))
    return snap, grp


def read_obs_csv(path):
    d = pd.read_csv(path, usecols=["valid", "metar"])
    d["valid"] = pd.to_datetime(d["valid"], utc=True, format="mixed")
    return d


def load_all_obs():
    df = pd.concat([read_obs_csv(OLD_OBS), read_obs_csv(NEW_OBS)], ignore_index=True)
    df = df.drop_duplicates(subset=["valid"]).sort_values("valid")
    return parse_obs(df)


def load_cli_highs(log_rows):
    hi = {}
    with CLI.open() as f:
        for r in csv.DictReader(f):
            hi[r["date"]] = int(r["cli_high"])
    for r in log_rows.values():                     # the live log is authoritative for 2026
        hi[r["target_date"]] = r["actual_high_f"]
    return hi


# --------------------------------------------------------------------------- pools
def gap_bin(gap):
    return 0 if gap <= 0 else (1 if gap <= 2 else 2)


def build_history(snap, grp, highs, first, last):
    """One row per day with features at the 15:51 label and the settled rise."""
    rows = []
    d = first
    while d <= last:
        f = csb.features(d, snap, grp)
        H = highs.get(d.isoformat())
        if f is not None and H is not None:
            gap = f["banked"] - f["h1551"]
            rows.append({"day": d.isoformat(), "date": d, **f, "gap": gap, "gb": gap_bin(gap),
                         "H": H, "rise": H - f["banked"]})
        d += dt.timedelta(days=1)
    return rows


def doy_dist(a: dt.date, b: dt.date) -> int:
    x = abs(a.timetuple().tm_yday - b.timetuple().tm_yday)
    return min(x, 365 - x)


def multi_pmf(train, d: dt.date, shape: str, gb: int, win=21, min_n=25):
    near = [r for r in train if doy_dist(r["date"], d) <= win]
    if len(near) < min_n:                       # never fall back to a uniform pmf: say "no pool"
        raise ValueError(f"no seasonal history for {d}")
    cells = [[r for r in near if r["shape"] == shape and r["gb"] == gb],
             [r for r in near if r["shape"] == shape], near]
    rows = next((c for c in cells if len(c) >= min_n), near)
    cnt = collections.Counter(min(max(r["rise"], -1), 6) for r in rows)
    for k in range(4):
        cnt[k] += 0.5
    tot = sum(cnt.values())
    return {k: v / tot for k, v in cnt.items()}, len(rows)


# --------------------------------------------------------------------------- bet engine
def entry_price(side, q, slip):
    """q = [yes_bid, yes_ask] in cents."""
    base = q[1] if side == "yes" else 100 - q[0]
    return min(99.0, base + slip)


def make_bet(day, bucket, side, q, hit_yes, slip, tag=""):
    p = entry_price(side, q, slip)
    s = csb.settle_bet(side, p, hit_yes)
    if s is None:
        return None
    win = hit_yes if side == "yes" else (not hit_yes)
    c = s[2] / (p / 100.0)                       # contracts
    fee = s[1] - s[0]
    return {"day": day, "lo": bucket["lo"], "hi": bucket["hi"], "side": side, "price": p, "win": win,
            "net": s[0], "gross": s[1], "staked": s[2], "tag": tag, "c": c, "fee": fee}


def summ(bets, days_all, seed=rng_seed):
    if not bets:
        return {"n": 0}
    days = sorted(days_all)
    idx = {d: i for i, d in enumerate(days)}
    net = np.zeros(len(days))
    stk = np.zeros(len(days))
    for b in bets:
        net[idx[b["day"]]] += b["net"]
        stk[idx[b["day"]]] += b["staked"]
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(days), size=(4000, len(days)))
    bn, bs = net[pick].sum(1), stk[pick].sum(1)
    roi = np.where(bs > 0, 100 * bn / np.where(bs > 0, bs, 1), 0.0)
    n = len(bets)
    w = sum(b["win"] for b in bets)
    hit = w / n
    # break-even hit rate = cost per contract INCLUDING the fee (a winning contract pays $1)
    be = sum(b["price"] / 100.0 + b["fee"] / b["c"] for b in bets) / n   # unweighted: only meaningful when prices are similar
    z = 1.96
    ctr = (hit + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(hit * (1 - hit) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    post = np.random.default_rng(seed + 1).beta(1 + w, 1 + n - w, 20000)
    ret = np.array([b["net"] / b["staked"] for b in bets])
    sd_ret = float(ret.std(ddof=1)) if n > 1 else float("nan")
    # bets needed to detect a true +10% ROI at 80% power, one-sided 5% (normal approx.)
    n_req = int(math.ceil(((1.645 + 0.84) * sd_ret / 0.10) ** 2)) if (n > 1 and 0 < w < n and sd_ret > 0.15) else None   # n/a when a rule has (almost) no losses: the sample SD is meaningless there
    return {"n": n, "sd_bet_return": round(sd_ret, 3), "bets_for_80pct_power_at_10pct_roi": n_req, "breakeven_hit": round(be, 4), "hit_wilson95": [round(ctr - half, 3), round(ctr + half, 3)],
            "p_hit_gt_breakeven": round(float((post > be).mean()), 3), "days": int(sum(1 for x in stk if x > 0)), "hit": round(hit, 4),
            "mean_px": round(sum(b["price"] for b in bets) / n, 2),
            "net": round(float(net.sum()), 2), "staked": round(float(stk.sum()), 2),
            "roi_pct": round(100 * float(net.sum()) / max(float(stk.sum()), 1e-9), 2),
            "roi_ci95": [round(float(np.percentile(roi, 2.5)), 1), round(float(np.percentile(roi, 97.5)), 1)],
            "p_roi_le_0": round(float((roi <= 0).mean()), 3)}


def fmt(s):
    if not s.get("n"):
        return "n=0"
    return (f"n={s['n']:3d} d={s['days']:3d} hit={100 * s['hit']:5.1f}% px={s['mean_px']:5.1f}c "
            f"net={s['net']:8.2f} roi={s['roi_pct']:6.2f}% ci=[{s['roi_ci95'][0]},{s['roi_ci95'][1]}] "
            f"P(roi<=0)={s['p_roi_le_0']} be={100 * s['breakeven_hit']:.1f}% "
            f"wilson=[{100 * s['hit_wilson95'][0]:.0f},{100 * s['hit_wilson95'][1]:.0f}] P(hit>be)={s['p_hit_gt_breakeven']}")


class Book:
    """Collects bets per (strategy, slip) and prints a table."""

    def __init__(self, days_all):
        self.days_all = days_all
        self.b = collections.defaultdict(list)

    def add(self, name, day, bucket, side, q, hit_yes, tag=""):
        for sl in SLIPS:
            x = make_bet(day, bucket, side, q, hit_yes, sl, tag)
            if x:
                self.b[(name, sl)].append(x)

    def table(self, names, title, days_sel=None):
        print(f"\n== {title}")
        out = {}
        for nm in names:
            out[nm] = {}
            for sl in SLIPS:
                bs = self.b.get((nm, sl), [])
                if days_sel is not None:
                    bs = [x for x in bs if x["day"] in days_sel]
                s = summ(bs, days_sel or self.days_all)
                out[nm][f"slip{sl}"] = s
                print(f"{nm:22s} slip+{sl}c  {fmt(s)}")
        return out


# --------------------------------------------------------------------------- main
def main():
    log = {r["target_date"]: r for r in map(json.loads, LOG.open())}
    cache = {k: v for k, v in json.loads(CANDLES.read_text()).items() if v}
    late = {k: v for k, v in (json.loads(LATE.read_text()) if LATE.exists() else {}).items() if v}
    snap, grp = load_all_obs()
    highs = load_cli_highs(log)

    first_day = dt.date(2019, 5, 3)
    hist_all = build_history(snap, grp, highs, first_day, dt.date(2026, 12, 6))
    train = [r for r in hist_all if r["date"] < dt.date(2026, 1, 1)]
    print(f"history rows: {len(hist_all)}  train(pre-2026): {len(train)}  "
          f"priced days with candles: {len(cache)}  late-candle days: {len(late)}")

    # ---- rows for priced days -------------------------------------------------------------
    byday = {r["day"]: r for r in hist_all}
    short_hist, rows = [], []
    for ds in sorted(log):
        r = byday.get(ds)
        if r is None:
            continue
        if ds in cache:
            hs = [h for h in short_hist]
            pmf_s, n_s = csb.pool_pmf(hs, r["shape"])
            pmf_m, n_m = multi_pmf(train, r["date"], r["shape"], r["gb"])
            rows.append({**r, "buckets": cache[ds], "late": late.get(ds), "log": log[ds],
                         "prelim": log[ds].get("prelim_high_f"), "n_prior": len(hs),
                         "pmf_s": pmf_s, "pmf_m": pmf_m, "n_s": n_s, "n_m": n_m})
        short_hist.append(r)
    priced = [r for r in rows if r["n_prior"] >= 20]
    days_all = [r["day"] for r in priced]
    new_days = {d for d in days_all if d >= NEW_FROM}
    old_days = set(days_all) - new_days
    print(f"priced days (>=20 prior): {len(priced)}  {days_all[0]} .. {days_all[-1]}  "
          f"old={len(old_days)} new={len(new_days)}")

    book = Book(days_all)
    res = {"meta": {"priced_days": len(priced), "first": days_all[0], "last": days_all[-1],
                    "new_from": NEW_FROM, "n_new": len(new_days), "headline_slip_c": HEADLINE_SLIP}}

    def hit_fn(r):
        return lambda b: b["lo"] <= r["H"] <= b["hi"]

    def quotes(r, key, src="buckets"):
        bks = r["buckets"] if src == "buckets" else (r["late"] or [])
        out = []
        for b in bks:
            q = b["px"].get(key)
            if q and q[0] is not None and q[1] is not None:
                out.append((b, q))
        return out

    calib = collections.defaultdict(list)       # (hour key, band) -> [(mid, hit, yes_ask, no_ask)]
    prob_rows = []                              # for Brier / log-loss

    for r in priced:
        hit = hit_fn(r)
        for key in ("19", "20", "21"):
            qs = quotes(r, key)
            if len(qs) < len(r["buckets"]):
                continue
            z = sum((q[0] + q[1]) / 200 for _, q in qs)
            for b, q in qs:
                mid = (q[0] + q[1]) / 200 / z
                calib[key].append((mid, hit(b), q[1], 100 - q[0], r["day"]))
        qs = quotes(r, "20")
        if len(qs) < len(r["buckets"]):
            continue
        z = sum((q[0] + q[1]) / 200 for _, q in qs)
        B, H = r["banked"], r["H"]
        # ---------- M0 baseline -------------------------------------------------------------
        fav = max(qs, key=lambda bq: bq[1][1])
        book.add("M0_FAV_16", r["day"], fav[0], "yes", fav[1], hit(fav[0]))
        for b, q in qs:
            mid = (q[0] + q[1]) / 200 / z
            y = 1.0 if hit(b) else 0.0
            pp_s = csb.pool_prob(r["pmf_s"], B, b["lo"], b["hi"])
            pp_m = csb.pool_prob(r["pmf_m"], B, b["lo"], b["hi"])
            prob_rows.append((mid, pp_s, pp_m, y, r["day"]))
            ya, na = q[1], 100 - q[0]
            # ---------- X: EXPLORATORY calibration-band rules (picked after seeing the table) ---
            if 0.10 <= mid < 0.30:
                book.add("X1_MID_10_30_YES", r["day"], b, "yes", q, hit(b))
            if 0.70 <= mid < 0.90:
                book.add("X2_MID_70_90_NO", r["day"], b, "no", q, hit(b))
            # ---------- P1 / P2 : model vs market ------------------------------------------
            for tag, pp in (("P1_SHORT", pp_s), ("P2_MULTI", pp_m)):
                for th in (0.10, 0.15, 0.20):
                    if pp - ya / 100 >= th:
                        book.add(f"{tag}_YES_th{th:.2f}", r["day"], b, "yes", q, hit(b))
                    if (1 - pp) - na / 100 >= th:
                        book.add(f"{tag}_NO_th{th:.2f}", r["day"], b, "no", q, hit(b))
            # ---------- boundary structure ---------------------------------------------------
            two = b["hi"] - b["lo"] == 1
            if two and b["lo"] == B:                         # FREE boundary: +0 and +1 both inside
                book.add("B1_FREE_BOUNDARY_YES", r["day"], b, "yes", q, hit(b), tag=r["shape"])
            if (two or b["lo"] == -999) and b["hi"] == B:    # TOP boundary: only +0 stays inside
                book.add("B2_TOP_BOUNDARY_NO", r["day"], b, "no", q, hit(b), tag=r["shape"])
                book.add("B2_TOP_BOUNDARY_YES", r["day"], b, "yes", q, hit(b), tag=r["shape"])
            if two and b["lo"] == B + 1 and any(x["hi"] == B for x, _ in qs):
                book.add("B3_ABOVE_TOP_YES", r["day"], b, "yes", q, hit(b), tag=r["shape"])
            if b["hi"] < B:                                  # DEAD bucket
                book.add("B4_DEAD_NO", r["day"], b, "no", q, hit(b))

    # ---------- calibration of the market itself -------------------------------------------
    bands = [(0, 0.03), (0.03, 0.10), (0.10, 0.30), (0.30, 0.70), (0.70, 0.90), (0.90, 0.97), (0.97, 1.01)]
    res["market_calibration"] = {}
    print("\n== MARKET CALIBRATION (normalised mid vs outcome; ROI = buy at ask incl. fee, +0c slip)")
    for key, lab in (("19", "15:00 EDT-eq candle"), ("20", "16:00 EDT-eq candle"), ("21", "17:00 EDT-eq candle")):
        print(f"-- {lab}")
        res["market_calibration"][key] = []
        for lo_, hi_ in bands:
            xs = [x for x in calib[key] if lo_ <= x[0] < hi_]
            if not xs:
                continue
            n = len(xs)
            hr = sum(x[1] for x in xs) / n
            mm = sum(x[0] for x in xs) / n
            yb = [csb.settle_bet("yes", x[2], x[1]) for x in xs]
            nb = [csb.settle_bet("no", x[3], x[1]) for x in xs]
            yn = sum(s[0] for s in yb if s)
            ys = sum(s[2] for s in yb if s)
            nn = sum(s[0] for s in nb if s)
            ns = sum(s[2] for s in nb if s)
            row = {"band": f"{lo_:.2f}-{min(hi_, 1):.2f}", "n": n, "mean_mid": round(mm, 4), "hit": round(hr, 4),
                   "yes_roi_pct": round(100 * yn / ys, 2) if ys else None,
                   "no_roi_pct": round(100 * nn / ns, 2) if ns else None}
            res["market_calibration"][key].append(row)
            print(f"  mid {row['band']:10s} n={n:4d} mean_mid={mm:5.3f} hit={hr:5.3f}  "
                  f"buyYES roi={row['yes_roi_pct']}%  buyNO roi={row['no_roi_pct']}%")

    def scores(col):
        n = len(prob_rows)
        br = sum((x[col] - x[3]) ** 2 for x in prob_rows) / n
        ll = sum(-math.log(max(1e-4, x[col] if x[3] else 1 - x[col])) for x in prob_rows) / n
        return round(br, 4), round(ll, 4)
    blend = [(x[0] * 0.5 + x[2] * 0.5, x[3]) for x in prob_rows]
    bl_br = sum((p - y) ** 2 for p, y in blend) / len(blend)
    bl_ll = sum(-math.log(max(1e-4, p if y else 1 - p)) for p, y in blend) / len(blend)
    res["probability_quality"] = {"n_bucket_obs": len(prob_rows), "market": scores(0), "pool_short": scores(1),
                                  "pool_multi": scores(2), "blend_50_50_market_multi": (round(bl_br, 4), round(bl_ll, 4))}
    print("\n== PROBABILITY QUALITY (Brier, logloss) on", len(prob_rows), "bucket-outcomes:", res["probability_quality"])
    # the same on the NEW days only
    nr = [x for x in prob_rows if x[4] in new_days]
    if nr:
        def sc(rs, col):
            return (round(sum((x[col] - x[3]) ** 2 for x in rs) / len(rs), 4),
                    round(sum(-math.log(max(1e-4, x[col] if x[3] else 1 - x[col])) for x in rs) / len(rs), 4))
        res["probability_quality_new"] = {"n": len(nr), "market": sc(nr, 0), "pool_short": sc(nr, 1), "pool_multi": sc(nr, 2)}
        print("   new days only:", res["probability_quality_new"])

    # ---------- E: preliminary / evening-high / first-LST-hour ----------------------------
    # Entry candle = first one that closes AFTER the preliminary is published:
    #   EDT days (<= 10-31): key "21" (closes 21Z; prelim ~20:35Z);  EST days: key "22" (prelim ~21:38Z).
    def post_prelim(r):
        if r["day"] <= "2026-10-31":
            return quotes(r, "21"), "21"
        return quotes(r, "22", "late"), "22"

    ev_tab = evening_exceedance()
    e_rows = []
    n_post = 0
    for r in priced:
        P = r["prelim"]
        if P is None:
            continue
        qs, k = post_prelim(r)
        if len(qs) < 5:
            continue
        n_post += 1
        hit = hit_fn(r)
        two = lambda b: b["hi"] - b["lo"] == 1
        home = [bq for bq in qs if bq[0]["lo"] <= P <= bq[0]["hi"]]
        if not home:
            continue
        b0, q0 = home[0]
        season = "EDT" if k == "21" else "EST"
        typ = ("free" if (two(b0) and b0["lo"] == P) else "top" if (two(b0) and b0["hi"] == P)
               else "open_top" if b0["hi"] == 999 else "open_low" if b0["lo"] == -999 else "other")
        book.add("E1_PRELIM_BUCKET", r["day"], b0, "yes", q0, hit(b0), tag=f"{season}:{typ}")
        book.add(f"E1_PRELIM_BUCKET_{season}", r["day"], b0, "yes", q0, hit(b0), tag=typ)
        if typ == "free":
            book.add("E1a_PRELIM_FREE_YES", r["day"], b0, "yes", q0, hit(b0), tag=season)
        if typ in ("top", "open_low") and b0["hi"] == P:
            book.add("E1b_PRELIM_TOP_YES", r["day"], b0, "yes", q0, hit(b0), tag=season)
        up = [bq for bq in qs if bq[0]["lo"] == b0["hi"] + 1]
        if up:
            b1, q1 = up[0]
            book.add("E2_TAIL_UP_YES", r["day"], b1, "yes", q1, hit(b1), tag=season)
            book.add(f"E2_TAIL_UP_YES_{season}", r["day"], b1, "yes", q1, hit(b1))
            book.add("E2_TAIL_UP_NO", r["day"], b1, "no", q1, hit(b1), tag=season)
            if q1[1] <= 6:
                book.add("E2c_TAIL_UP_YES_le6c", r["day"], b1, "yes", q1, hit(b1), tag=season)
            if q1[1] >= 3:        # EXPLORATORY: chosen after seeing that every <=2c tail lost
                book.add("E2d_TAIL_UP_YES_ge3c", r["day"], b1, "yes", q1, hit(b1), tag=season)
        kk = b0["hi"] - P + 1
        pm = 0.0
        if b0["hi"] < 900 and kk <= 3 and r["date"].month in ev_tab:
            pm = ev_tab[r["date"].month][f"p_ge{kk}_pct"] / 100
        e_rows.append({"day": r["day"], "month": r["date"].month, "season": season, "prelim": P, "settled": r["H"],
                       "b0": [b0["lo"], b0["hi"]], "ask0": q0[1], "won0": hit(b0), "k_needed": kk,
                       "tail_ask": up[0][1][1] if up else None, "tail_won": hit(up[0][0]) if up else None,
                       "tail_p_base_rate": pm})
    print("\npost-prelim priced days used:", n_post)
    res["post_prelim_rows"] = e_rows
    res["e_tail_tables"] = e_tail_tables(e_rows)

    # ---------- print / store strategy tables ------------------------------------------------
    sel = lambda names: [n for n in names if any(k[0] == n for k in book.b)]
    groups = {
        "baseline": ["M0_FAV_16"],
        "pool_vs_market": sorted({k[0] for k in book.b if k[0].startswith(("P1_", "P2_"))}),
        "exploratory": ["X1_MID_10_30_YES", "X2_MID_70_90_NO"],
        "boundary": ["B1_FREE_BOUNDARY_YES", "B2_TOP_BOUNDARY_NO", "B2_TOP_BOUNDARY_YES", "B3_ABOVE_TOP_YES", "B4_DEAD_NO"],
        "prelim_and_blind_spots": ["E1_PRELIM_BUCKET", "E1_PRELIM_BUCKET_EDT", "E1_PRELIM_BUCKET_EST",
                                   "E1a_PRELIM_FREE_YES", "E1b_PRELIM_TOP_YES", "E2_TAIL_UP_YES",
                                   "E2_TAIL_UP_YES_EDT", "E2_TAIL_UP_YES_EST", "E2c_TAIL_UP_YES_le6c", "E2d_TAIL_UP_YES_ge3c", "E2_TAIL_UP_NO"],
    }
    res["strategies_all_days"] = {}
    res["strategies_new_days"] = {}
    res["strategies_old_days"] = {}
    for g, names in groups.items():
        names = sel(names)
        res["strategies_all_days"].update(book.table(names, f"{g}: ALL priced days", None))
    # in/out of sample split (the project's own report ended 2026-10-28)
    for g in ("pool_vs_market", "exploratory", "boundary", "prelim_and_blind_spots"):
        names = [n for n in sel(groups[g]) if "th0.15" not in n and "th0.20" not in n]
        res["strategies_old_days"].update(book.table(names, f"{g}: OLD days (<= 2026-10-28)", old_days))
        res["strategies_new_days"].update(book.table(names, f"{g}: NEW days (>= {NEW_FROM})", new_days))

    # ---------- shape / type breakdown of the boundary and prelim rules ---------------------
    def breakdown(name, title):
        bs = book.b.get((name, HEADLINE_SLIP), [])
        by = collections.defaultdict(list)
        for x in bs:
            by[x["tag"]].append(x)
        print(f"\n-- {title} (slip +{HEADLINE_SLIP}c)")
        out = {}
        for t, xs in sorted(by.items()):
            s = summ(xs, days_all)
            out[t] = s
            print(f"   {t:18s} {fmt(s)}")
        return out
    res["breakdowns"] = {n: breakdown(n, n) for n in ("B1_FREE_BOUNDARY_YES", "B2_TOP_BOUNDARY_NO", "E1_PRELIM_BUCKET",
                                                      "E2_TAIL_UP_YES", "E2_TAIL_UP_NO")}

    # ---------- first-LST-hour / evening blind-spot days: did the market know? --------------
    print("\n== BLIND-SPOT DAYS (CLI high time known): price of the bucket that won")
    blind = []
    for r in priced:
        t = r["log"].get("actual_high_time_lst")
        if not t:
            continue
        hh = int(str(t).zfill(4)[:2])
        kind = "first_LST_hour" if hh == 0 and int(str(t).zfill(4)) < 100 else ("evening_20h+" if hh >= 20 else None)
        if kind is None:
            continue
        hit = hit_fn(r)

        def win_px(qs):
            for b, q in qs:
                if hit(b):
                    return (q[0] + q[1]) / 2
            return None
        row = {"day": r["day"], "kind": kind, "time_lst": t, "banked_1551": r["banked"], "prelim": r["prelim"], "settled": r["H"],
               "win_mid_16": win_px(quotes(r, "20")), "win_mid_17": win_px(post_prelim(r)[0]),
               "win_mid_2100z": win_px(quotes(r, "21"))}
        blind.append(row)
        print("  ", json.dumps(row))
    res["blind_spot_days"] = blind

    # ---------- does either pool add information to the market? (blend scan) ----------------
    print("\n== BLEND SCAN: logloss of  mid + w*(pool - mid)  (w=0 is the market alone)")
    res["blend_scan"] = {}
    for nm, col in (("pool_short", 1), ("pool_multi", 2)):
        res["blend_scan"][nm] = {}
        for w in (0, 0.05, 0.1, 0.2, 0.3, 0.5):
            def _ll(x, w=w, col=col):
                p = min(1 - 1e-4, max(1e-4, x[0] + w * (x[col] - x[0])))
                return -math.log(p if x[3] else 1 - p)
            ll = sum(_ll(x) for x in prob_rows) / len(prob_rows)
            res["blend_scan"][nm][str(w)] = round(ll, 4)
        print(f"   {nm}: {res['blend_scan'][nm]}")

    # ---------- boundary rules: which days, and what a pooled multi-year base rate says ------
    print("\n== BOUNDARY DETAIL")
    detail = {"B1_misses": [], "B1_rows": []}
    for r in priced:
        qs = quotes(r, "20")
        for b, q in qs:
            if b["hi"] - b["lo"] == 1 and b["lo"] == r["banked"]:
                p_multi = csb.pool_prob(r["pmf_m"], r["banked"], b["lo"], b["hi"])
                row = {"day": r["day"], "shape": r["shape"], "banked": r["banked"], "settled": r["H"], "ask": q[1],
                       "pool_multi_p": round(p_multi, 3), "hit": b["lo"] <= r["H"] <= b["hi"]}
                detail["B1_rows"].append(row)
                if not row["hit"]:
                    detail["B1_misses"].append(row)
    print("   B1 misses:", json.dumps(detail["B1_misses"]))
    rows_ = detail["B1_rows"]
    if rows_:
        print(f"   B1: n={len(rows_)}  mean ask={np.mean([x['ask'] for x in rows_]):.1f}  "
              f"mean multi-year pool P={100 * np.mean([x['pool_multi_p'] for x in rows_]):.1f}  "
              f"realised={100 * np.mean([x['hit'] for x in rows_]):.1f}")
    res["boundary_detail"] = detail

    # multi-year base rates of the rise after the 15:51 bank, by season and shape
    print("\n== MULTI-YEAR BASE RATES of (settled - banked@15:51), all years 2019-2026")
    seasons = {"Aug-Sep": (8, 9), "Oct": (10,), "Nov": (11,), "Dec-Feb": (12, 1, 2), "Mar-May": (3, 4, 5), "Jun-Jul": (6, 7)}
    br = {}
    for nm, ms in seasons.items():
        for sh in ("rising", "flat", "falling", "all"):
            xs = [h for h in hist_all if h["date"].month in ms and (sh == "all" or h["shape"] == sh)]
            if len(xs) < 10:
                continue
            n_ = len(xs)
            br[f"{nm}|{sh}"] = {"n": n_, "p0": round(sum(h["rise"] <= 0 for h in xs) / n_, 3),
                                 "p_le1": round(sum(h["rise"] <= 1 for h in xs) / n_, 3),
                                 "p_ge2": round(sum(h["rise"] >= 2 for h in xs) / n_, 3),
                                 "p_ge3": round(sum(h["rise"] >= 3 for h in xs) / n_, 3)}
            print(f"   {nm:8s} {sh:8s} {br[f'{nm}|{sh}']}")
    res["base_rates"] = br

    # ---------- NWS hourly forecast as a filter: only 13 logged days have it (prose) --------
    res["nws_hourly_filter"] = nws_filter(priced, quotes, hit_fn)

    # ---------- every strategy at the headline slippage, one table ---------------------------
    print(f"\n== SUMMARY at +{HEADLINE_SLIP}c slippage, ALL priced days (hypotheses tested: {len({k[0] for k in book.b})})")
    summary = []
    for nm in sorted({k[0] for k in book.b}):
        bs = book.b[(nm, HEADLINE_SLIP)]
        s = summ(bs, days_all)
        so = summ([x for x in bs if x["day"] in old_days], old_days)
        sn = summ([x for x in bs if x["day"] in new_days], new_days)
        roi_o, roi_n = so.get("roi_pct"), sn.get("roi_pct")
        passes = bool(s.get("n", 0) >= 30 and s["roi_pct"] > 0 and s["p_roi_le_0"] < 0.10
                      and (s["mean_px"] < 90 or s["p_hit_gt_breakeven"] > 0.90)
                      and roi_o is not None and roi_n is not None and roi_o > 0 and roi_n > 0)
        summary.append({"strategy": nm, **s, "roi_old": roi_o, "n_old": so.get("n", 0),
                        "roi_new": roi_n, "n_new": sn.get("n", 0), "passes_criterion": passes})
        print(f"   {nm:26s} need~{s.get('bets_for_80pct_power_at_10pct_roi')} bets for +10% ROI  {fmt(s)}  old={roi_o}%(n={so.get('n', 0)}) new={roi_n}%(n={sn.get('n', 0)}) PASS={passes}")
    res["summary_headline"] = summary

    res["reality_check"] = reality_check(priced)
    res["concentration_X1"] = day_pnl_concentration(book, "X1_MID_10_30_YES")
    res["concentration_X2"] = day_pnl_concentration(book, "X2_MID_70_90_NO")

    # ---------- multi-year calendar of blind spots from hourly obs ---------------------------
    res["calendar"] = blind_spot_calendar()
    res["evening_exceedance"] = ev_tab
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print("\nwrote", OUT)


# Hand-coded from the prose in call_log.jsonl (``guidance.note``); the NWS hourly forecast is NOT a
# structured field, and these 13 days are the only ones where the note records its shape.
# climbing = the NWS hourly forecast RISES into the evening above what the day has already reached
# (the routine's own "EVENING-HIGH RISK" flag); every other listed day is flat/falling.
NWS_HOURLY = {
    "2026-11-24": "falling", "2026-11-25": "falling", "2026-11-26": "climbing", "2026-11-27": "falling",
    "2026-11-28": "falling", "2026-11-29": "falling", "2026-11-30": "falling", "2026-12-01": "falling",
    "2026-12-02": "falling", "2026-12-03": "falling", "2026-12-04": "falling", "2026-12-05": "falling",
    "2026-12-06": "climbing",
}


def nws_filter(priced, quotes, hit_fn):
    print("\n== NWS HOURLY FILTER (13 days with a recorded shape; descriptive only)")
    out = []
    for r in priced:
        sh = NWS_HOURLY.get(r["day"])
        if not sh:
            continue
        P = r["prelim"]
        row = {"day": r["day"], "nws_hourly": sh, "banked_1551": r["banked"], "prelim": P, "settled": r["H"],
               "settled_minus_banked": r["H"] - r["banked"], "settled_minus_prelim": None if P is None else r["H"] - P}
        out.append(row)
        print("  ", json.dumps(row))
    for sh in ("climbing", "falling"):
        xs = [x for x in out if x["nws_hourly"] == sh]
        if xs:
            print(f"   {sh}: n={len(xs)}  mean(settled-banked)={np.mean([x['settled_minus_banked'] for x in xs]):.2f}  "
                  f"share settled>banked+1: {np.mean([x['settled_minus_banked'] >= 2 for x in xs]):.2f}")
    return out


def reality_check(priced, n_sims=3000, seed=11, min_bets=15):
    """Selection-adjusted test of the calibration-band rules (White-style reality check).

    Family: {mid band (7)} x {buy YES / buy NO} x {15:00, 16:00, 17:00 candle} = 42 rules, bought at the
    ask +1c, flat $10, fees included.  Null: the market is calibrated -- each day's winning bucket is
    drawn from that day's normalised 16:00 mids.  Statistic: ROI.  We compare each rule's observed ROI
    with its own null distribution and the best observed rule with the null distribution of the BEST of 42.
    """
    bands = [(0, 0.03), (0.03, 0.10), (0.10, 0.30), (0.30, 0.70), (0.70, 0.90), (0.90, 0.97), (0.97, 1.01)]
    hours = ("19", "20", "21")
    D, K = len(priced), 9
    mid = {h: np.full((D, K), np.nan) for h in hours}
    ask = {h: np.full((D, K), np.nan) for h in hours}
    nask = {h: np.full((D, K), np.nan) for h in hours}
    won = np.zeros((D, K), dtype=bool)
    for i, r in enumerate(priced):
        bks = sorted(r["buckets"], key=lambda b: b["lo"])
        for j, b in enumerate(bks[:K]):
            won[i, j] = b["lo"] <= r["H"] <= b["hi"]
            for h in hours:
                q = b["px"].get(h)
                if q and q[0] is not None and q[1] is not None:
                    mid[h][i, j] = (q[0] + q[1]) / 200
                    ask[h][i, j] = min(99.0, q[1] + HEADLINE_SLIP)
                    nask[h][i, j] = min(99.0, 100 - q[0] + HEADLINE_SLIP)
    for h in hours:                                    # normalise mids per day
        z = np.nansum(mid[h], axis=1, keepdims=True)
        mid[h] = mid[h] / np.where(z > 0, z, 1)

    def pay(price_c):
        """per-bet (net_if_win, net_if_lose, staked) for a flat $10 at price_c cents; nan-safe."""
        p = price_c / 100.0
        with np.errstate(invalid="ignore", divide="ignore"):
            C = np.floor(10.0 / p)
            fee = np.ceil(0.07 * C * p * (1 - p) * 100 - 1e-9) / 100
            return C * (1 - p) - fee, -C * p - fee, C * p
    rules, obs = [], {}
    for h in hours:
        for side in ("yes", "no"):
            nw, nl, st = pay(ask[h] if side == "yes" else nask[h])
            for lo_, hi_ in bands:
                m = (mid[h] >= lo_) & (mid[h] < hi_) & np.isfinite(nw)
                if m.sum() < min_bets:
                    continue
                rules.append((h, side, lo_, hi_, m, nw, nl, st))
    rng = np.random.default_rng(seed)
    out = []
    print(f"\n== REALITY CHECK: calibration-band rules, {n_sims} null sims per candle hour.\n"
          f"   Null = that candle's own normalised mids are the true probabilities; statistic = ROI z-score vs the rule's own null;\n"
          f"   family-wise p is within an hour (14 rules), then x3 Bonferroni for having looked at 3 hours.")
    summary = {}
    for h in hours:
        ph = np.nan_to_num(mid[h])
        ok = ph.sum(1) > 0.5
        cum = ph.cumsum(1)
        u = rng.random((n_sims, D, 1))
        W = (u > cum[None]).sum(2).clip(0, K - 1)
        hitS = np.zeros((n_sims, D, K), dtype=bool)
        np.put_along_axis(hitS, W[..., None], True, axis=2)
        rows_h, null_h = [], []
        for (hk, side, lo_, hi_, m, nw, nl, st) in rules:
            if hk != h:
                continue
            m = m & ok[:, None]
            if m.sum() < min_bets:
                continue

            def roi(hit, m=m, nw=nw, nl=nl, st=st, side=side):
                w = hit if side == "yes" else ~hit
                net = np.where(w, nw, nl)
                return 100 * np.where(m, net, 0.0).sum((-1, -2)) / np.where(m, st, 0.0).sum()
            o = float(roi(won))
            sim = roi(hitS)
            null_h.append(sim)
            rows_h.append({"hour_key": h, "side": side, "band": f"{lo_:.2f}-{min(hi_, 1):.2f}", "n": int(m.sum()),
                           "roi_obs_pct": round(o, 1), "null_mean_roi": round(float(sim.mean()), 1),
                           "z_obs": round((o - float(sim.mean())) / float(sim.std()), 2),
                           "p_rule_alone": round(float((sim >= o).mean()), 4)})
        NR = np.vstack(null_h)
        mu, sd = NR.mean(1, keepdims=True), NR.std(1, keepdims=True)
        mx = ((NR - mu) / sd).max(0)
        for x in rows_h:
            x["p_family_wise_hour"] = round(float((mx >= x["z_obs"]).mean()), 4)
            x["p_bonferroni_x3"] = round(min(1.0, 3 * x["p_family_wise_hour"]), 4)
        out += rows_h
        print(f"\n -- candle key {h}: null max-z median {np.median(mx):.2f}, 95th pct {np.percentile(mx, 95):.2f}")
        for x in sorted(rows_h, key=lambda x: -x["z_obs"])[:4]:
            print("   ", json.dumps(x))
        summary[h] = {"null_maxz_median": round(float(np.median(mx)), 2), "null_maxz_p95": round(float(np.percentile(mx, 95)), 2)}
    return {"rules": out, "per_hour_null": summary, "n_sims": n_sims}


def day_pnl_concentration(book, name="X1_MID_10_30_YES"):
    bs = book.b.get((name, HEADLINE_SLIP), [])
    by = collections.defaultdict(float)
    for x in bs:
        by[x["day"]] += x["net"]
    ranked = sorted(by.items(), key=lambda kv: -kv[1])
    tot = sum(by.values())
    print(f"\n== P&L CONCENTRATION for {name} (+{HEADLINE_SLIP}c): total ${tot:.2f} over {len(by)} days")
    for k in (0, 1, 2, 3, 5):
        rest = sum(v for _, v in ranked[k:])
        print(f"   drop top {k} winning days -> ${rest:.2f}")
    print("   top days:", [(d, round(v, 1)) for d, v in ranked[:6]])
    return {"total": round(tot, 2), "top_days": [(d, round(v, 1)) for d, v in ranked[:6]],
            "drop_top": {k: round(sum(v for _, v in ranked[k:]), 2) for k in (0, 1, 2, 3, 5)}}


def evening_exceedance():
    """P(hourly-ob max from 16:51 LST on exceeds every earlier hourly ob by >= k F), by calendar month, 2019-26.

    The preliminary CLI (issued ~16:35 LST) covers the day through ~16:00 LST, so this is the base rate of
    'the settled high is set after the preliminary', measured on hourly obs (a slight under-count of true
    excursions, a slight over-count relative to the preliminary, which already holds sub-hourly peaks).
    """
    df = pd.concat([read_obs_csv(OLD_OBS), read_obs_csv(NEW_OBS)], ignore_index=True)
    df = df.drop_duplicates(subset=["valid"]).sort_values("valid")
    df = df[df["valid"].dt.minute >= 40]
    T = df["metar"].astype(str).str.extract(r"\bT([01])(\d{3})")
    df["tf"] = [c_to_f(int(b), a) if isinstance(a, str) else np.nan for a, b in zip(T[0], T[1])]
    df = df.dropna(subset=["tf"])
    lst = df["valid"] + pd.Timedelta(hours=-5)
    df["lday"], df["lh"] = lst.dt.date, lst.dt.hour
    out = collections.defaultdict(list)
    for d, g in df.groupby("lday"):
        if len(g) < 22:
            continue
        v = g["tf"].round().astype(int).to_numpy()
        h = g["lh"].to_numpy()
        early, late = v[h < 16], v[h >= 16]
        if len(early) < 10 or len(late) < 4:
            continue
        out[d.month].append(max(0, int(late.max() - early.max())))
    res = {m: {"days": len(a), "p_ge1_pct": round(100 * float(np.mean(np.array(a) >= 1)), 1),
               "p_ge2_pct": round(100 * float(np.mean(np.array(a) >= 2)), 1),
               "p_ge3_pct": round(100 * float(np.mean(np.array(a) >= 3)), 1)} for m, a in sorted(out.items())}
    print("\n== EVENING EXCEEDANCE by month (hourly obs from 16:51 LST on beat all earlier hourly obs by >= k F), 2019-26")
    for m, v in res.items():
        print(f"   month {m:2d}: days={v['days']:4d}  >=1F {v['p_ge1_pct']:5.1f}%  >=2F {v['p_ge2_pct']:5.1f}%  >=3F {v['p_ge3_pct']:5.1f}%")
    return res


def e_tail_tables(e_rows):
    """Preliminary-bucket losses, and the tail bucket's price vs the 2019-26 evening-exceedance base rate."""
    print("\n== POST-PRELIM: days the preliminary's bucket LOST")
    for x in e_rows:
        if not x["won0"]:
            print("  ", json.dumps({k: x[k] for k in ("day", "season", "prelim", "settled", "b0", "ask0", "tail_ask", "tail_won")}))
    out = {}
    groups = {"EDT Aug19-Oct31": lambda x: x["season"] == "EDT", "EST Nov": lambda x: x["day"].startswith("2026-11"),
              "EST Dec": lambda x: x["day"].startswith("2026-12"), "EST all": lambda x: x["season"] == "EST"}
    print("\n== TAIL BUCKET (one above the preliminary's) vs the 7-year base rate, at the first candle after the preliminary")
    for g, f in groups.items():
        xs = [x for x in e_rows if f(x) and x["tail_ask"] is not None]
        if not xs:
            continue
        row = {"n": len(xs), "mean_tail_ask_c": round(float(np.mean([x["tail_ask"] for x in xs])), 2),
               "median_tail_ask_c": float(np.median([x["tail_ask"] for x in xs])),
               "realised_cross_pct": round(100 * float(np.mean([x["tail_won"] for x in xs])), 1), "hits": int(sum(x["tail_won"] for x in xs)),
               "base_rate_cross_pct": round(100 * float(np.mean([x["tail_p_base_rate"] for x in xs])), 1),
               "prelim_bucket_hit_pct": round(100 * float(np.mean([x["won0"] for x in xs])), 1),
               "prelim_bucket_mean_ask_c": round(float(np.mean([x["ask0"] for x in xs])), 1)}
        # model-based EV of buying the tail: probability = base rate x haircut, price = ask + slip, fees included
        for hc in (1.0, 0.5):
            for sl in SLIPS:
                tot_ev = tot_st = 0.0
                for x in xs:
                    pr = min(99.0, x["tail_ask"] + sl)
                    sb = csb.settle_bet("yes", pr, True)
                    sl_ = csb.settle_bet("yes", pr, False)
                    if not sb:
                        continue
                    pm = x["tail_p_base_rate"] * hc
                    tot_ev += pm * sb[0] + (1 - pm) * sl_[0]
                    tot_st += sb[2]
                row[f"model_ev_roi_pct_haircut{hc}_slip{sl}"] = round(100 * tot_ev / tot_st, 1)
        out[g] = row
        print(f"   {g:16s} {json.dumps(row)}")
    # realised hit rate by tail price level (does the market discriminate?)
    print("\n   by tail ask level (all post-prelim days):")
    lv = {}
    for lab, lo, hi in (("<=2c", 0, 2), ("3-5c", 3, 5), (">=6c", 6, 100)):
        xs = [x for x in e_rows if x["tail_ask"] is not None and lo <= x["tail_ask"] <= hi]
        if xs:
            lv[lab] = {"n": len(xs), "hits": int(sum(x["tail_won"] for x in xs)), "mean_ask_c": round(float(np.mean([x["tail_ask"] for x in xs])), 1)}
            print(f"     {lab:6s} {lv[lab]}")
    out["by_ask_level"] = lv
    return out


def blind_spot_calendar():
    """Share of LST days (2019-2026) whose hourly-ob maximum sits in the first LST hour or after 20:00 LST."""
    df = pd.concat([read_obs_csv(OLD_OBS), read_obs_csv(NEW_OBS)], ignore_index=True)
    df = df.drop_duplicates(subset=["valid"]).sort_values("valid")
    df = df[df["valid"].dt.minute >= 40]
    T = df["metar"].astype(str).str.extract(r"\bT([01])(\d{3})")
    df["tf"] = [c_to_f(int(b), a) if isinstance(a, str) else np.nan for a, b in zip(T[0], T[1])]
    df = df.dropna(subset=["tf"])
    lst = df["valid"] + pd.Timedelta(hours=-5)
    df["lday"], df["lh"] = lst.dt.date, lst.dt.hour
    out = collections.defaultdict(lambda: [0, 0, 0])
    for d, g in df.groupby("lday"):
        if len(g) < 22:
            continue
        g = g.sort_values("lh")
        v = g["tf"].round().astype(int).to_numpy()
        h = g["lh"].to_numpy()
        m = v.max()
        first = (v[0] == m) and h[0] == 0 and v[0] > v[1:].max() if len(v) > 1 else False
        eve = bool((v[h >= 20].max() > v[h < 20].max())) if (h >= 20).any() and (h < 20).any() else False
        k = d.month
        out[k][0] += 1
        out[k][1] += int(first)
        out[k][2] += int(eve)
    cal = {m: {"days": a, "first_hour_max_pct": round(100 * b / a, 1), "evening_max_pct": round(100 * c / a, 1)}
           for m, (a, b, c) in sorted(out.items())}
    print("\n== CALENDAR (hourly obs, LST days 2019-2026): % of days whose max is in first LST hour / after 20 LST")
    for m, v in cal.items():
        print(f"   month {m:2d}: days={v['days']:4d} first_hour={v['first_hour_max_pct']:5.1f}%  evening={v['evening_max_pct']:5.1f}%")
    return cal


if __name__ == "__main__":
    main()
