"""Score the point estimates that were logged BEFORE any CLI product, and price them.

One flat $10 YES order per day on the bucket holding the logged point estimate, at the
quoted ask, held to settlement. Outcomes are Kalshi's own settlement values
(track_record/kalshi_settlements.json). The benchmark buys the market favourite on the same
days. Prices are candle-close asks (no depth), so fills are assumed, not observed.

Usage (from central_park_tmax/):  python3 scripts/my_call_backtest.py [--csv PATH]
"""
import collections, csv, json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from call_strategy_backtest import settle_bet  # noqa: E402

log = [json.loads(x) for x in (ROOT / "track_record/call_log.jsonl").open()]
px = json.loads((ROOT / "track_record/kalshi_candles_pm.json").read_text())
settled = json.loads((ROOT / "track_record/kalshi_settlements.json").read_text())


def estimate(r):
    """The logged integer estimate; text and error field must agree when both exist."""
    if not str(r["call_issued"]).startswith("advance_prediction"):
        return None
    txt = {int(x) for x in re.findall(r"point estimate (?:at )?(\d\d)\b", json.dumps(r["guidance"]), re.I)}
    err = r.get("model_error_f")
    if err is not None:
        e = r["actual_high_f"] - err
        assert not txt or e in txt, r["target_date"]
        return int(e)
    assert len(txt) <= 1, (r["target_date"], txt)
    return txt.pop() if txt else None


days = []
for r in log:
    d, e = r["target_date"], estimate(r)
    if e is None:
        continue
    H = settled[d]
    assert H == r["actual_high_f"], (d, H, r["actual_high_f"])
    days.append({"day": d, "est": e, "H": int(H), "b": px[d]})


def boot(v, n=5000):
    rnd = random.Random(7)
    s = sorted(sum(rnd.choices(v, k=len(v))) for _ in range(n))
    return s[int(.025 * n)], s[int(.975 * n)]


def trade(hour, pick, keep=lambda x: True):
    out = []
    for x in days:
        q = [(b, b["px"].get(hour)) for b in x["b"]]
        q = [(b, p) for b, p in q if p and p[0] is not None and p[1] is not None]
        if len(q) < len(x["b"]):
            continue
        b, p = pick(x, q)
        s = settle_bet("yes", p[1], b["lo"] <= x["H"] <= b["hi"])
        if s and keep((x, b, p)):
            out.append((x["day"], p[1], b["lo"] <= x["H"] <= b["hi"], s[0], s[2], b))
    return out


mine = lambda x, q: next(z for z in q if z[0]["lo"] <= x["est"] <= z[0]["hi"])
fav = lambda x, q: max(q, key=lambda z: z[1][1])


def show(name, t):
    if not t:
        return print(f"{name:34s} n=0")
    net, st = sum(z[3] for z in t), sum(z[4] for z in t)
    lo, hi = boot([z[3] for z in t])
    w = sum(z[2] for z in t)
    print(f"{name:34s} n={len(t):3d} W-L {w}-{len(t)-w} ({w/len(t):.0%}) ask {sum(z[1] for z in t)/len(t):.1f}c "
          f"net ${net:+.2f} on ${st:.0f} ({net/st:+.1%}) CI95 [{lo:+.0f},{hi:+.0f}]")


n = len(days)
err = [x["H"] - x["est"] for x in days]
hit = [any(b["lo"] <= x["H"] <= b["hi"] and b["lo"] <= x["est"] <= b["hi"] for b in x["b"]) for x in days]
print(f"{n} days {days[0]['day']}..{days[-1]['day']}  exact {err.count(0)}  within 1F {sum(abs(e) <= 1 for e in err)}  "
      f"bucket right {sum(hit)}  wrong {n - sum(hit)}  MAE {sum(map(abs, err))/n:.2f}  errors {sorted(collections.Counter(err).items())}")
for m in sorted({x["day"][:7] for x in days}):
    i = [k for k, x in enumerate(days) if x["day"][:7] == m]
    print(f"  {m}: days {len(i)} exact {sum(err[k] == 0 for k in i)} bucket {sum(hit[k] for k in i)}")
for h, lab in (("20", "20:00 UTC"), ("21", "21:00 UTC")):
    print("--", lab)
    a, f = trade(h, mine), trade(h, fav)
    show("my bucket, every day", a)
    show("market favourite, same days", f)
    fb = {z[0]: z[5]["lo"] for z in trade(h, fav)}
    show("  mine == favourite", [z for z in a if fb.get(z[0]) == z[5]["lo"]])
    dis = [z for z in a if z[0] in fb and fb[z[0]] != z[5]["lo"]]
    show("  mine != favourite", dis)
    show("  favourite on those days", [z for z in f if z[0] in {q[0] for q in dis}])
    for lo, hi in ((0, 50), (50, 80), (80, 95), (95, 100)):
        show(f"  mine, ask {lo}-{hi}c", [z for z in a if lo <= z[1] < hi])
    if h == "20":
        for m in sorted({z[0][:7] for z in a}):
            show(f"  mine {m}", [z for z in a if z[0][:7] == m])
        cum = peak = dd = 0
        for z in a:
            cum += z[3]; peak = max(peak, cum); dd = max(dd, peak - cum)
        print(f"  max drawdown ${dd:.2f}; best days", [(z[0], round(z[1]), round(z[3], 2)) for z in sorted(a, key=lambda z: -z[3])[:4]])
print("untraded (no complete quotes or ask 0/100):", sorted({x['day'] for x in days} - {z[0] for z in trade('20', mine)}))
print("bucket misses:", [(x["day"], x["est"], x["H"]) for x, k in zip(days, hit) if not k])
if "--csv" in sys.argv:
    t20 = {z[0]: z for z in trade("20", mine)}
    with open(sys.argv[sys.argv.index("--csv") + 1], "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow("day estimate settled error bucket_right ask_c net_usd".split())
        for x, k in zip(days, hit):
            z = t20.get(x["day"])
            w.writerow([x["day"], x["est"], x["H"], x["H"] - x["est"], int(k), round(z[1]) if z else "", round(z[3], 2) if z else ""])
