# Weather-trading research: which KXHIGHNY ideas survive fees and slippage?

Research branch `claude/intelligent-volta-pao1en`, written 2026-12-07 against the logged days
2026-08-19 → 2026-12-06 (110 days with a full set of afternoon Kalshi candles).
Everything here is a **backtest on archived data**. No order was placed and no authenticated Kalshi call was
made — the only network use was public, read-only market-data and METAR downloads. The parent routine's
branch (`claude/central-park-temp-forecast-u9gsw8`) was only *read*; nothing was pushed to it.

Reproduce: `python3 scripts/weather_strategy_research.py` (≈3 s; writes
`backtest_datasets/weather_strategy_research.json`). Every figure below is copied from that output.


## Bottom line

**No candidate shows a real, tradeable edge after fees and slippage.** Of 31 rules scored, exactly two clear the
mechanical pass bar (below), and they are the two I *found by looking at the data* and that fail every robustness
check — leads for a forward paper test, not strategies. A third lead, buying the winter evening-high tail after
the preliminary, is backed by a real mechanism and a 7-year base rate but cannot be confirmed or priced from 36
winter days and unknown order-book depth. The expensive, honest part of the result is the baseline:
at the 16:00 candle the market is a better probability estimate than any model I could build from the public
trace, and mixing even 5 % of a model into it does not improve it.

| # | Idea | Verdict | Evidence (flat $10 bets, fills at the ask **+1¢**, Kalshi fee included, 110 days) |
|---|---|---|---|
| M0 | Buy the market's favourite at 16:00 | **No edge** (slightly negative) | 109 bets, 85.3 % hit at 88.2¢ avg, ROI −3.2 % |
| P1 | Short-history shape pool vs market (project's own rule) | **Loses** | YES −25 % (n=60), NO −15 % (n=73); reproduces the project's earlier −30 % / −14 % on the old days at +0¢ slippage (−35 % / −19 % at +1¢); still negative on the 39 new days |
| P2 | **New:** seasonal multi-year pool (2019-25 only) vs market | **No edge, unstable** | YES −2 % (n=52), NO +2 % (n=53); both CIs ≈ ±55 pts; sign flips between old and new days (+44 % → −52 % / +43 % → −40 %) |
| B1 | Free-boundary bucket (bank at bottom of a 2-wide bucket), 16:00 | **No edge** | 34 bets, 94.1 % hit at 91.3¢, ROI +0.3 %, CI −10 … +8 % |
| B2/B3 | Top-of-bucket: sell the bank's bucket / buy the one above | **Not robust** | pooled +8 % / +12 % but +23 % / +24 % on old days → −10 % / −3 % on new days; CI spans ±40 pts |
| B4 | Dead-bucket NO (bucket wholly below the bank) | **No edge** | 116 bets, 99.1 % hit at 98.4¢, ROI 0.0 % (the one loss is 08-27's rejected spike) |
| E1 | Bet the bucket holding the preliminary CLI, first candle after it is out | **Loses in winter, ≈ 0 in summer** | 99 bets, 95.0 % hit at 97.2¢, ROI −1.9 %; EDT days (n=63) −0.2 %, **EST days (n=36) 91.7 % hit, −5.0 %** — the true hit rate beats break-even with probability 0.01 |
| E1a | …only when the preliminary is at the *bottom* of a 2-wide bucket | **Loses** (the "29/29" record broke) | 40 bets, 39 hit at 98.9¢, ROI −1.5 %; the miss is 11-13, where the preliminary was *too high* (52 vs 47) |
| E2 | Evening-high tail: YES on the bucket above the preliminary's | **No edge shown; one winter lead** | 99 bets, 4.0 % hit at 4.8¢, ROI −48 % (EDT −80 %, n=63; **EST +9 %, n=36, CI −107 … +192**); depth at 1-3¢ unknowable |
| N1 | NWS hourly forecast as a filter | **Untestable** (13 days) | the "climbing" flag was right on 2/2, but on neither day did it move the settling bucket |
| X1 | *Exploratory:* buy YES on 10–30 % buckets at 16:00 | **Not significant after selection** | +55 % ROI (n=38) but p = 0.34 after correcting for 42 rules searched; gone if the top 5 days are removed |
| X2 | *Exploratory:* buy NO on 70–90 % buckets at 16:00 | **Not significant after selection** | +50 % ROI (n=48), p = 0.65 after correction |

## What was done

### Data
* `track_record/call_log.jsonl` — 139 days (settled high, preliminary high, high time where recorded).
* `track_record/kalshi_candles_pm.json` — hourly bid/ask closes for every bucket at the candles ending
  18Z-21Z (14:00-17:00 EDT; 13:00-16:00 EST). 110 days have them (08-19 → 12-06).
* **Added here:** `track_record/research_candles_late.json` — candles ending 22Z-01Z for the EST days
  (11-01 on). The existing archive stops at 21Z, which after DST ends is 16:00 EST — *before* the ~16:38 EST
  preliminary — so no preliminary-based rule could be priced in winter without it.
* **Added here:** full-year KNYC METAR history 2019-01 → 2026-12 (`backtest_datasets/research_metar_*`).
  The repo's `knyc_hourly_2019_2026.csv` covers only May-Sep each year; a first version of my multi-year pool
  silently had *no* October-December history and fell back to a uniform distribution. It is fixed (the pool now
  raises instead of falling back) and every P2 number here is from the repaired version.
* `backtest_datasets/cli_research/knyc_cli_highs.csv` — settled highs 2019 → 2026-09-15 for training the pool.
* **Settlement cross-check** (`scripts/check_settled_buckets.py` → `backtest_datasets/research_settlement_check.json`):
  for the 68 priced days Kalshi still serves, the bucket Kalshi actually settled "yes" contains the log's CLI
  high on all 68. P&L here is therefore against real settlements, not just the log.

**Time labels.** "16:00" means the hourly candle ending 20:00 UTC and "17:00" the one ending 21:00 UTC (22:00 UTC
for post-preliminary winter entries), following the project's EDT-equivalent labels. After 2026-11-01 that is
3 PM / 4 PM / 5 PM *EST* on the wall clock; the information content (the 19:51Z observation) is the same all year.

### Rules fixed before looking at results (see the header of `scripts/weather_strategy_research.py`)
* Fill = taker at the quoted ask (YES) or 100 − yes_bid (NO) of the named candle close; flat $10 per bet;
  `ceil(7 % · C · p · (1−p))` fee per order (the project's own `settle_bet`).
* **Slippage is a sensitivity** (0 / +1 / +2¢); the headline is **+1¢**. For scale, the candle bid-ask spread
  averages 1.0¢ at the extremes and 2.3-2.9¢ in the 10-90 % range, so a taker already pays half of that
  before the +1¢. Depth is unknown (see limits).
* Intervals are 95 % bootstrap over **days**. For rules that almost never lose, the bootstrap is degenerate
  (27/27 wins gives a "CI" of ±0.2 pts), so those also get a Wilson interval and the posterior probability that
  the true hit rate beats the break-even cost.
* "New" days = 2026-10-29 onward — days that were not in `CALL_STRATEGY_BACKTEST.md`.
* **Pass criterion** (also fixed in code): n ≥ 30, ROI > 0 at +1¢, bootstrap P(ROI ≤ 0) < 0.10, for rules priced
  ≥ 90¢ also P(hit rate > break-even) > 0.90, and ROI > 0 on *both* the old and new halves.
  31 hypotheses were scored, so even this bar would let ~3 false positives through at random;
  anything that clears it is a lead, not a result.
* **Replication check:** my engine reproduces the project's published `POOL_YES` −30.1 % (n=36) and `POOL_NO`
  −13.9 % (n=46) on the old days (at +0¢ slippage, as the project ran it) to the digit.

## 1. The market is the benchmark, and it is hard to beat

Probability quality over 654 bucket-outcomes (110 days, 16:00 candle; lower is better):

| forecaster | Brier | log-loss |
|---|---|---|
| **market (normalised mid)** | **0.0397** | **0.1277** |
| seasonal multi-year pool (new, trained on 2019-25) | 0.0564 | 0.2064 |
| short-history shape pool (project's) | 0.0583 | 0.2121 |
| 50/50 market + multi-year pool | 0.0427 | 0.1376 |

*Blend scan* — log-loss of `mid + w·(pool − mid)`: short pool 0.1277 (w=0), 0.1273 (w=0.05), 0.1275 (0.1),
0.1291 (0.2), 0.1404 (0.5); multi-year pool 0.1277, 0.1275, 0.1277, 0.1289, 0.1376. **Adding any pool to the
market buys at most 0.0004 nats at w=0.05 and costs more beyond it.** The pools carry no information the
16:00 price lacks. That is the structural reason every "pool disagrees with the market" rule below loses or
washes: the disagreements are the pool's errors.

The new multi-year pool is better than the project's short one (Brier 0.056 vs 0.058; and it needs no warm-up
period), but it is still 40 % worse than the market and gets *worse* on the 39 new winter days (0.068 vs the
market's 0.046) — a shape-only pool cannot see sky, wind, advection or the NWS forecast, all of which the
market prices.

### Market calibration by price band (buy at the ask, +0¢ slippage, fees in)

| 16:00 candle: mid band | n | mean mid | hit | buy-YES ROI | buy-NO ROI |
|---|---|---|---|---|---|
| 0-3 % | 456 | 0.6 % | 0.0 % | −107 % | +1.3 % |
| 3-10 % | 39 | 6.5 % | 5.1 % | −57 % | +0.1 % |
| **10-30 %** | 38 | 17.4 % | **28.9 %** | +65 % | −15 % |
| 30-70 % | 27 | 50.7 % | 55.6 % | −5 % | −24 % |
| **70-90 %** | 48 | 83.0 % | **72.9 %** | −16 % | +60 % |
| 90-97 % | 39 | 93.9 % | 100 % | +3.7 % | −107 % |
| 97-100 % | 7 | 97.5 % | 100 % | +0.9 % | −107 % |

Two features stand out and I went looking at both. At 16:00 the 10-30 % buckets win 29 % of the time against a
17 % price, and the 70-90 % buckets win 73 % against 83 %: a market that looks over-confident in the modal
bucket. Fees alone are brutal on the extremes (a bet at 1¢ loses 107 % when it loses, because the fee on 1,000
contracts is $0.70 on a $10 stake), so the 0-3 % row says only "lottery tickets are not free".

**This is rule X1/X2, and it does not survive scrutiny:**
* **I chose these two cells after looking at a 7-band × 2-side × 3-candle table (42 cells).** Corrected for the
  search with a studentised reality check (3,000 simulations drawing each day's winner from the candle's own
  normalised prices), the best cell's own p-value of 0.016 becomes **0.115 within the 16:00 hour and 0.34 after a
  ×3 Bonferroni for the three hours examined.** X2: 0.030 → 0.22 → 0.65.
* **It is absent one hour earlier.** At the 15:00 candle the same bands hit 22 % vs 17 % and 83 % vs 81 % —
  roughly calibrated — and a genuine over-confidence in the mode should be *larger* earlier in the day.
* **Concentrated in a few days.** Dropping the five biggest winning days turns X1's +$208 into −$49 and X2's
  +$238 into −$62 (09-21, 08-21, 08-28 and 11-05 are top days for both). The two rules are the same ~50 days seen from
  opposite sides, not independent confirmations.
* **Sample.** At the observed variance (σ of per-bet return ≈ 2.6) a rule like this needs ≈ 4,000 bets to
  confirm a +10 % ROI and ≈ 170 bets to confirm +50 %. At X1's 0.35 bets/day that is roughly 16 months for the
  *optimistic* case. It cannot be resolved on this series alone.
* The new-days half is much stronger (X1 hit 46 % at 19¢, n=13), which is suggestive of a *winter* mechanism
  (rises of ≥ 2 °F after the 15:51 bank are three times as common in Dec-Feb as in August-September — 17 % vs 6 %
  in the 2019-26 base rates, section 2) that the market might under-price. It is one of two leads worth a
  forward paper test (the other is the winter evening tail, section 5); n=13 is not evidence.

## 2. Market-vs-pool disagreement

*Project's short pool (replicated):* YES −25 % (θ=0.10, n=60), NO −15 % (n=73). Higher thresholds move the
sign around inside intervals of ±60-80 pts (YES θ=0.20: +12 %, n=34) — the pattern `CALL_STRATEGY_BACKTEST.md`
already identified as the smallest-sample, best-looking variant. On the 39 new days both are still negative
(YES −10 %, NO −8 %), so the earlier conclusion held out of sample.

*Seasonal multi-year pool:* same cells, conditioned on shape and on how far the 15:51 reading sits below the
bank, over ±21 days of the calendar from 2019-25. θ=0.10: YES −2.2 % (n=52, CI −56 … +58), NO +2.2 % (n=53,
CI −52 … +61). Old days +44 % / +43 %, **new days −52 % / −40 %** — a rule whose sign flips by season is a
rule that has not found anything. (At θ=0.20: NO +19 %, YES −11 %, n≈31-35: same story.)

*Why a long history does not rescue it* — the pool's information is the conditional distribution of the
afternoon rise. The 2019-26 base rates of (settled − bank at 15:51) show where that distribution is wide:

| season (2019-26) | n | P(+0) | P(≥ +2) | P(≥ +3) |
|---|---|---|---|---|
| Aug-Sep | 480 | 61 % | 5.8 % | 0.4 % |
| Oct | 245 | 58 % | 6.1 % | 1.2 % |
| Nov | 236 | 60 % | 7.2 % | 3.8 % |
| **Dec-Feb** | 612 | 46 % | **17.2 %** | **9.2 %** |
| Mar-May | 660 | 45 % | 18.2 % | 4.4 % |
| Jun-Jul | 477 | 60 % | 9.4 % | 3.6 % |

The right tail is fat in winter and spring, and it is wider on "rising" days (Dec-Feb: 26 % ≥ +2). That is
real structure, but the 16:00 market already conditions on it (and on the sky and the NWS forecast); the
backtest shows no residual.

## 3. Free-boundary buckets (B1)

*Definition used:* the day's bank (max of the :51 hourly obs and the 02/08 six-hour groups, as at 15:51)
equals the *low* end of a 2-wide bucket, so the bucket survives both +0 and +1.

* 34 days at the 16:00 candle: **hit 94.1 % (32/34) at 91.3¢ average ask**, ROI +0.3 % at +1¢
  (+1.2 % at +0¢, −0.3 % at +2¢), CI −10 … +8 %.
* Both misses are instructive: **08-27** (the rain-spike the CLI's QC rejected: bank 80, settled 77 — the
  market had the bucket at 29¢, i.e. it did not trust the bank) and **09-30** (flat 72 for three hours, settled
  74 after a rise the hourly feed sampled around; ask 67¢).
* The multi-year pool's average probability for these buckets was 93 %, the market's price 90.6¢, and the
  realised rate 94.1 %: the price is about right. It is also priced by shape — falling days (n=11) 96.2¢ and
  11/11 won, flat days (n=13) 92.2¢ and 12/13, rising days (n=10) 84.6¢ and 9/10 — i.e. the market already
  charges more where the afternoon is more likely to add a degree.
* On the nine new days all won at 96.7¢ (+3.3 %, n=9): too few to say anything.

## 4. Top-of-bucket and dead buckets (B2, B3, B4)

* **B2/B3** (bank at the *high* end of a 2-wide or open-low bucket, so the bucket survives only +0): selling
  that bucket (buy NO) returned +8 % on 51 days and buying the one above +12 % on 50 — but the two are the
  same days, and they are +23 % / +24 % on the 28-29 old days and −10 % / −3 % on the 22-23 new days. The
  sample would need ≈ 2,200 bets to confirm a +10 % ROI.
* **B4** (NO on buckets that end below the bank): 115 of 116 win; ROI 0.0 %. The market charges 98.4¢ for a
  99.1 % thing. Not an edge, and the single loss is the 08-27 rain spike.


## 5. The preliminary CLI, and the evening-high tail (E1, E2)

The archive stops at the candle ending 21Z. That is 17:00 EDT (after the ~16:35 EDT preliminary) in summer but
16:00 EST in winter — **before** the ~16:38 EST preliminary. So for the 36 EST days I archived the 22Z-01Z
candles (`scripts/archive_late_candles.py`, read-only) and entered at the **first candle that closes after the
preliminary is out** (21Z in EDT, 22Z in EST): the same wall-clock moment, 17:00 local, in both seasons.

| rule (entry 17:00 local, ask +1¢) | days | n | hit | avg price | net | ROI | 95 % CI on ROI | P(true hit > break-even) |
|---|---|---|---|---|---|---|---|---|
| E1 prelim's bucket, all | 99 | 99 | 95.0 % | 97.2¢ | −$18.9 | −1.9 % | −7.1 … +2.3 | **0.048** |
| ‑ EDT (08-19 → 10-31) | 63 | 63 | 96.8 % | 97.1¢ | −$1.3 | −0.2 % | −5.3 … +3.5 | 0.25 |
| ‑ **EST (11-01 → 12-06)** | 36 | 36 | **91.7 %** | 97.4¢ | −$17.6 | **−5.0 %** | −16.0 … +4.6 | **0.012** |
| E1a prelim at *bottom* of a 2-wide bucket | 40 | 40 | 97.5 % | 98.9¢ | −$5.9 | −1.5 % | −7.3 … +1.2 | 0.064 |
| E1b prelim at *top* of a 2-wide / open-low bucket | 44 | 44 | 95.5 % | 96.6¢ | −$4.8 | −1.1 % | −9.0 … +4.4 | 0.16 |
| E2 YES on the bucket above the prelim's | 99 | 99 | 4.0 % | 4.8¢ | −$473 | −47.9 % | −98.5 … +25.3 | 0.42 |
| ‑ EDT | 63 | 63 | 3.2 % | 5.2¢ | −$505 | −80.3 % | −106.7 … −38.5 | 0.30 |
| ‑ **EST** | 36 | 36 | 5.6 % | 4.0¢ | +$32 | +8.9 % | −106.9 … +192 | 0.80 |
| E2 NO on that bucket (sell the tail) | 99 | 99 | 96.0 % | 97.4¢ | −$12.4 | −1.3 % | −5.8 … +2.4 | 0.09 |
| E2d *exploratory*: YES on the tail only if ask ≥ 3¢ | 37 | 37 | 10.8 % | 9.2¢ | +$190 | +51 % | −85 … +243 | 0.69 |

("net" for E2 rows is dominated by whether one 50-to-1 ticket landed; use the CI column.)

**What the numbers say**

1. **The preliminary "lock" is not an edge, and in winter it is a small, statistically visible loss.** In
   summer the rule is a wash (EDT: 96.8 % at 97.1¢, n=63; the project's earlier 71-day run had 95 % at 95.6¢, n=39). On the 36 EST days the preliminary's
   bucket won 33 times (91.7 %) against a 97.4¢ price. Wilson interval for the true hit rate: 78-97 %, while
   break-even is 97.6 % — the probability that the true rate exceeds break-even is ~1 %.
2. **Five days broke the rule** (of 99): 09-30 (73 → 74), 10-13 (69 → 71, the 9:50 PM evening high), 11-05 (71 → 72),
   11-13 (**preliminary 52, final 47** — the preliminary was too *high*; Kalshi settled it "49 or below",
   confirming the log) and 11-22 (59 → 61, an 8:55 PM LST high). Four settled *above* the preliminary and across
   a bucket edge (+1, +2, +1, +2); one settled 5 °F *below* it.
3. **E1a — the project's "29/29 genuine 2-wide buckets" — is now 39/40** (27/27 EDT, 12/13 EST), with the miss
   being the wrong-direction 11-13 day at 99¢. A near-certainty priced 99¢ with a 2.5 % failure rate has negative expected
   value: break-even is ≈ 99.0 % vs a point estimate of 97.5 % (CI 87-100 %).
4. **The tail (E2) is priced by someone who looks at the weather.** The bucket above the preliminary's cost ≤ 2¢
   on 62 days and **won 0**; on the 22 days it cost 3-5¢ it won 2; on the 15 days it cost ≥ 6¢ (avg 14.7¢) it won
   2. That is what an informed market looks like, and why the unconditional version of the idea loses (−48 %).
5. **Winter is where the tail is real — and the only mechanism-backed lead here.** From 2019-2026 hourly obs
   (2,900+ days; `evening_exceedance` in the script), the share of days on which the hourly high *after
   16:51 LST* beats everything earlier is:

   | month | days | ≥ +1 °F | ≥ +2 °F | ≥ +3 °F |
   |---|---|---|---|---|
   | Aug-Oct | ~730 | 3.8-4.4 % | 0.8-1.6 % | ≈ 0 % |
   | Nov | 239 | 9.2 % | 4.2 % | 2.1 % |
   | **Dec** | 219 | **19.6 %** | **11.0 %** | 6.4 % |
   | Jan | 248 | 12.1 % | 7.3 % | 5.2 % |
   | Feb | 218 | 15.1 % | 8.3 % | 5.0 % |

   On the 30 November days the market's tail ask averaged 1.8¢ (median 1¢) against a base rate of ≈ 6.4 % for
   the crossing needed — and 2 of 30 did cross (6.7 %; 11-05 at 3¢ and 11-22 at 5¢). Taking the base rate at face
   value gives a model EV of +176 % at +1¢ slippage (+35 % with the base rate halved). **I do not believe that
   number**, for three reasons: (a) the base rate is unconditional while the 1¢ days are the ones the market has
   identified as dead (0/62 at ≤ 2¢; the upper 95 % bound on that rate, 5.8 %, cannot rule out a 3 % true rate
   either — the data are simply silent); (b) the base rate is measured against hourly obs, which are ≤ the
   preliminary the tail must beat; (c) **a 1-2¢ ask is a last quote with unknown depth** — $10 at 2¢ is 500
   contracts. In December the six days' tail ask averaged 9¢ (median 1¢), the base rate is 16 %, and 0/6
   crossed. The EV is large only if the cheap tickets are fillable *and* the market's 1¢ is wrong on the days
   it is warm — and the sample cannot say either.

   What would settle it: Dec-Feb 17:00-EST prices (they do not exist in the archive yet — only 6 December days),
   order-book depth at 1-5¢, and the NWS hourly forecast as a structured field to condition on.


## 6. First-LST-hour and evening-high blind spots

*First LST hour* = the CLI day starts at 00:00 LST, so on a front day the maximum can occur in the first
hour, between the 23:51-LST and 00:51-LST observations, in no hourly ob, SPECI or six-hour group. *Evening high*
= a maximum after 20:00 LST, which the afternoon-shape pool cannot see.

**Calendar** (hourly obs, 2019-26, % of LST days whose hourly maximum sits in the first hour / after 20 LST):

| month | days | first-hour max | after-20 LST max |
|---|---|---|---|
| Jan | 248 | 8.5 % | 9.7 % |
| Feb | 218 | 5.0 % | 5.5 % |
| Mar | 242 | 5.4 % | 2.9 % |
| Apr | 237 | 5.9 % | 0.8 % |
| May-Sep | ~1,220 | 0.8-3.2 % | 0-0.4 % |
| Oct | 248 | 1.2 % | 2.8 % |
| Nov | 239 | 5.4 % | 5.4 % |
| **Dec** | 219 | 3.7 % | **12.3 %** |

(Counts are visible-trace only; the true first-hour excursions are larger because they are by definition
invisible here.) These are seasonal, concentrated Nov-Feb, and a January evening high is far more likely than a
July one (9.7 % vs 0.0 %) — the blind-spot rules are a *seasonal* concern.

**Did the market know?** The seven logged days with a CLI high time in the first LST hour or after 20:00 LST
(`blind_spot_days` in the JSON), and what the winning bucket cost:

| day | kind | bank@15:51 | prelim | settled | winner's mid at 16:00 | at 17:00 |
|---|---|---|---|---|---|---|
| 10-13 | evening 21:50 | 69 | 69 | 71 | 8.5¢ | 10.0¢ |
| 10-17 | first hour 00:08 | 58 | 62 | 62 | **89.0¢** | 99.5¢ |
| 10-27 | first hour 00:27 | 60 | 61 | 61 | **97.5¢** | 99.5¢ |
| 11-22 | evening 20:55 | 59 | 59 | 61 | 14.5¢ | 4.0¢ |
| 11-24 | first hour 00:38 | 50 | 51 | 51 | **68.5¢** | 97.0¢ |
| 11-26 | evening 23:59 | 44 | 44 | 52 | 94.5¢ | 89.5¢ (wide bucket) |
| 12-06 | evening 23:59 | 48 | 50 | 53 | 50.5¢ | 51.5¢ |

* **First-LST-hour days are a blind spot in *our* public trace, not in the market.** The 16:00 market already
  had the winning bucket at 89¢, 97.5¢ and 68.5¢ (98¢ by 4 PM EST on 11-24, ahead of the preliminary) on days
  when the hourly bank was 1-4 °F lower. The information is in the past by 16:00, so there is nothing to buy
  — the fix is to the *call*: when the 23:51/00:51 obs sit above the afternoon, treat the preliminary as the
  floor (the project already does this).
* **Evening highs are real, rare, and mostly priced as rare.** On two of the four days (10-13, 11-22) the winning
  bucket cost 8.5-14.5¢ at 16:00; on 11-26 and 12-06 the rise stayed inside a wide open-ended bucket (94.5¢ and
  50.5¢), so there was nothing to buy. Only the two that *crossed* a bucket edge after the preliminary (10-13,
  11-22; plus the milder 09-30 and 11-05) matter for E2, which is unresolved in winter and negative in autumn.
* These days are also E1's losses: 10-13 and 11-22 (evening highs) and 09-30 and 11-05 (smaller late rises).

## 7. The NWS hourly forecast as a filter (N1)

Only 13 days (11-24 → 12-06) record the NWS hourly shape, in prose in the log (`guidance.note`) — I coded them
by hand in `NWS_HOURLY` in the script. The "forecast climbs into the evening" flag fired on 2 of them:

| flag | days | mean (settled − bank@15:51) | days with a rise ≥ 2 °F |
|---|---|---|---|
| climbing | 11-26, 12-06 | **+6.5 °F** (+8, +5) | 2/2 |
| falling / flat | 11 days | +0.36 °F | 0/11 |

So the flag was perfectly discriminating *in this sample*. But on **neither** flagged day did the settling bucket
change: 11-26's rise from 44 to 52 stayed inside `55-or-below`, and 12-06's from 48 to 53 inside `53-or-below`
(the market had 12-06's `53-or-below` at 50 % at 3 PM EST and 23 % at 4 PM EST, and it won). **A correct warm-evening flag only pays when the rise crosses a bucket edge,**
which needs the flag *and* the bank sitting near the top of its bucket. n=2 is not a test; the filter's value is
unknown until the forecast is archived (section 8).

## 8. What the data cannot test, and what to archive to fix it

* **NWS hourly forecast (N1).** Not a structured field in the log, and the NBM dataset in the repo ends in 2025-01 (no overlap with any price). To make N1 testable, archive `api.weather.gov/gridpoints/OKX/33,37/forecast/hourly` as JSON at the 19:50Z call every day.
* **Morning/overnight prices.** The first-LST-hour hypothesis is really a statement about the *early* market: the first-hour high is already in the past for any 16:00 trader, and the 16:00 market had priced it (section 6). Whether the *morning* market under-reacts to a warm midnight on a front day needs the 05Z-17Z candles, which Kalshi will drop after ~2 months; extend `archive_pm_candles.py`'s `HOURS` (and add 22/23/24/25 as in `archive_late_candles.py`).
* **Depth and queue position.** Candle closes are last quotes; there is no order-book depth, and +1¢ is a guess. Limit-order (maker) strategies cannot be backtested at all from candles. `archive_orderbooks.py` exists; running it every day at 19:55Z would let slippage be measured instead of assumed.
* **Intra-hour information latency.** The 15:51 observation reaches the wire at ~15:53 and the 16:00 candle includes it; whether a call made at 15:54 can beat the 15:54 book needs sub-hourly prices. Not testable here; the project's own 09-24 note (a 3 PM quote vs a 4 PM call) already shows why hourly candles are the wrong tool for that.
* **Sample size.** 110 days, one season, 39 of them in a single regime (late-autumn → early winter). Lottery-style rules need thousands of bets to resolve a 10 % edge; near-certain rules (≥ 95¢) need hundreds of days just to separate 97 % from 98 %.

## 9. Recommendations

1. **Do not trade any of these.** None clears the bar the project already holds itself to, and the two that
   mechanically pass are the two I picked after seeing the table and that fail the selection-adjusted test.
2. **Paper-test (log only, without changing the daily routine) two leads:** X1/X2 (YES on 10-30 % buckets / NO on
   70-90 % buckets at the 16:00 candle) and the **winter evening tail** (YES on the bucket above the
   preliminary's, at the first candle after the preliminary, Nov-Feb, split by ask level ≤ 2¢ / 3-5¢ / ≥ 6¢).
   Pre-register the evaluation now (ROI at +1¢, day-level bootstrap, ≥ 170 bets for X1/X2 ≈ 16 months at today's
   rate; the tail needs the Dec-Feb season at minimum). Pooling other cities' high-temperature series would
   shorten this by roughly the number of cities.
3. **Archive the missing inputs (section 8)** — structured NWS hourly, 22Z-01Z candles (add `22,23,24,25` to
   `archive_pm_candles.py`'s `HOURS`, or run `archive_late_candles.py` daily), morning candles, order books. They
   cost nothing now and cannot be recovered later: Kalshi serves ~2 months of history.
4. **The blind-spot lesson is for the call, not the book.** Evening highs and first-LST-hour highs are real
   (section 6), seasonal (Nov-Feb) and mostly *priced*; the useful change is to keep treating the bank as a floor
   and to widen the call's upper tail in Dec-Feb — it is calibration of the daily estimate, not a trade.

## Limits of this study

* Fills at candle-close quotes; no depth, no queue, no partial fills; fees from the project's formula (I did
  not re-verify Kalshi's current schedule).
* The bank (`features()`) uses only :51 hourly obs and 02/08 six-hour groups, as the project's backtest does. SPECIs
  are excluded, so the *market's* information set (which includes them) is slightly larger than mine, which tends to
  make any model-vs-market comparison look worse for the model than a SPECI-aware version would.
* One station, one 15-week sample for prices (2026-08-19 → 12-06), bets within a day are correlated (bootstrap
  resamples days), and I scored 31 hypotheses — roughly three would clear p < 0.10 by chance alone.
* The multi-year pool uses the CLI high labels of 2019-2025 with hourly-ob features; the 2019-26 base rates in
  section 2 and the evening calendar in section 6 are computed from the same hourly files.
* X1/X2 and the section-6 "evening" definitions were chosen after seeing data; everything labelled
  *exploratory* should be read as hypothesis-generating.
