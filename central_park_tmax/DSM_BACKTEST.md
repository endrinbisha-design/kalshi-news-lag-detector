# DSM release experiment: rules (written before any profit figure was computed)

Written 2026-12-28. The outside review's file bundle was not available in this session, so this is **my**
design, built from the claims in the request. It is not a copy of that review's plan.

**Already seen when this was written:** DSM accuracy against the official high for 2019-2026, the list of
downward revisions, and minute prices for one day (2026-12-26). No strategy result had been seen.

## Question
After the Daily Summary Message (DSM) for KNYC comes out at 20:15Z (3:15 PM EST) and 21:15Z (4:15 PM EST),
does Kalshi misprice the chance that the final high ends in another bucket?

## Data
- DSMNYC messages (IEM archive). Only the first version issued within 15 minutes of schedule is used.
- KNYC hourly readings, using the last one before each release (19:51Z, 20:51Z) and the one before that.
- Kalshi one-minute closing bid/ask, for buckets that reach or exceed the 20:15Z DSM maximum.
- Outcome: Kalshi's own result.

## Model
R = official high - DSM maximum. Cells: season (Nov-Apr / May-Oct) x gap between the DSM maximum and the
latest reading (<=1, 2-3, >=4 F) x whether that reading rose at least 1 F in the hour. Odds of each R
(-5 or lower to +10 or higher) come from earlier days only, at least 365, refit monthly. Each cell is
shrunk toward its season with weight n/(n+30), and each season toward all days in the same way.
**Blend:** logistic on log-odds of model and market midpoint, clipped 1-99%, earlier Kalshi days only,
minimum 60, refit monthly (same method as the early-call test).

## Betting
$10 per order at the ask (NO costs 1 - bid), held to settlement, fee 7% x p x (1-p) per contract, rounded
up to the cent per order. Spread at most 10c, price 3-97c. A quote older than 30 minutes is not used.

## Main test (one)
**20:15Z release, blend, edge of at least 5c after fee, bought at the close of the 20:20Z minute,
2025-01-01 to 2026-12-27.** It passes only if all hold:
1. profit with a 95% interval (resampling whole days) above zero;
2. still profitable when filled 5 minutes later, and also when paying 1c worse;
3. the blend beats the market on log loss, with an interval excluding zero.

## Secondary versions (all reported; none can rescue the main test)
- 21:15Z release (filled 21:20Z), blend 5c.
- Both releases: blend 10c, model alone 5c, model alone 10c.
- Both releases: "tail" rule. Buy YES on every bucket wholly above the DSM maximum, ask 2-50c, spread at
  most 5c. This directly tests whether remaining warming risk is underpriced.
- Both releases: buy the bucket holding the DSM maximum, price 3-97c.
- All of the above on 2021-2024, reported separately.

That is 12 versions on each of two periods. Anything else is labelled exploratory.

## Exploratory (no pass mark)
Speed of price moves around the release on days when the DSM maximum is above the highest reading and
6-hour maximum already public.

---

# Results (run 2026-12-28, rules above unchanged)

**The main test failed.** Data: 6,218 buckets of one-minute prices; 704 days with a usable 20:15Z model in
2025-26. Code: `scripts/dsm_release/backtest.py`. The main net was recomputed separately, settling from the
climate report instead of Kalshi's result: same $87.73. Prices end with the 2026-12-26 market, the last one
with a result.

## Main test: 20:15Z release, blend, 5c edge, filled 20:20Z, 2025-26
| Check | Result | Pass? |
|---|---|---|
| Profit, interval above zero | +$88 on 151 bets (+5.8%), interval -$326 to +$621 | No |
| Filled 5 minutes later | -$3 | No |
| Paying 1c worse | +$33 | Yes |
| Blend beats market on log loss | Blend 0.0972, market 0.0940 (worse; interval includes zero) | No |

By year: 2025 +$51 (76 bets), 2026 +$37 (75). Without the best three days: -$261.

## All other versions
| Version | 2025-26 at 20:15Z | 2025-26 at 21:15Z | 2021-24 at 20:15Z | 2021-24 at 21:15Z |
|---|---|---|---|---|
| Blend 5c | (main test) | -$28 (79 bets) | +$652 (112), +$110 five minutes later | +$170 (57), +$67 later |
| Blend 10c | +$168 (73), -$192 to +$641 | -$42 (36) | +$644 (78) | +$179 (34) |
| Model alone 5c | -$768 (349) | +$48 (193) | +$505 (192) | -$197 (84) |
| Model alone 10c | -$573 (211) | -$196 (121) | +$464 (134) | +$76 (45) |
| Tail: buy every bucket above the DSM | **-$2,694 (491), won 6%** | -$1,093 (343) | -$3,581 (410) | -$3,792 (395) |
| Buy the DSM's own bucket | +$43 (278) | -$17 (155) | +$589 (86) | +$66 (47) |

- **Late warming is not underpriced.** Buying it lost heavily in every period and at both releases.
- The 21:15Z blend is significantly worse than the market on log loss.
- 2021-24 looks good at 20:20Z but most of it is gone five minutes later, and the books were thin.
- Self-check: in four simulated worlds where the 20:20Z price is exactly right, the main rule placed 0, 0, 3
  and 0 bets.

## Exploratory: how fast the price reacts (not part of the committed test)
Buying the bucket that holds the 20:15Z DSM maximum, at the ask, 3-97c, by minute, 2025-26:

| Minute (Z) | Bets | Won | Average ask | Net | Interval |
|---|---|---|---|---|---|
| 20:16 | 361 | 84% | 74c | +$1,410 (+39%) | +$770 to +$2,143 |
| 20:17 | 310 | 83% | 76c | +$662 (+21%) | +$201 to +$1,240 |
| 20:18 | 264 | 80% | 79c | +$131 (+5%) | -$250 to +$632 |
| 20:19 | 272 | 79% | 79c | +$56 (+2%) | -$322 to +$544 |
| 20:20 | 278 | 80% | 80c | +$43 (+2%) | -$299 to +$492 |

Where the DSM was 1F above the best public reading (234 days), its bucket's midpoint went from 78c at 20:16Z
to 86c at 20:17Z and 92c at 20:18Z; it won 94%.

**This is not yet a strategy.** The message is stamped 20:15Z, but we do not know the second at which the public
can read it. If that is 20:17Z, the 20:16Z row is impossible to trade. Size at those quotes is also unknown,
and this was found after looking. Next step: record actual arrival times on public feeds, live.

## Follow-up, same day: who gets the first two minutes? (exploratory)

**Arrival, one live recording (2026-12-28).** The 20:15Z message appeared on the NWS public file server at
20:16:12Z, 72 seconds after its stamp, and our recorder had it 2 seconds later. `api.weather.gov` listed it
by 20:20:44Z. The DSM said 46, already the public high, so the price barely moved. Best-ask size before the
release was 5 contracts on the favorite and 2 on the next bucket.

**Every trade on 259 surprise days (2025-26, DSM above the best public reading).** Of these, 153 had a burst
of at least 100 contracts bought within 2 seconds, usually starting about 70-85 or 113-136 seconds after the
stamp. Buyers of the DSM's bucket at 97c or less, after fee, by time since the burst began:

| Seconds after the burst began | Contracts | Average price | Profit | 95% interval |
|---|---|---|---|---|
| 0-0.5 | 133,945 | 77c | +$20,303 | +$8,882 to +$30,803 |
| 0.5-1 | 3,473 | 86c | +$453 | +$67 to +$1,147 |
| 1-2 | 6,256 | 81c | +$1,049 | +$67 to +$2,876 |
| 2-5 | 3,754 | 90c | +$308 | +$32 to +$673 |
| 5-10 | 6,105 | 89c | +$205 | -$579 to +$786 |
| 10-30 | 19,931 | 88c | -$818 | -$5,111 to +$2,405 |

About nine tenths of the profit made in the first ten seconds goes to orders in the first half second. The
burst is defined from the trades themselves, so the first rows describe what the fastest traders earned, not
what a new trader could.

**Conclusion.** The slow-looking one-minute prices were mostly prices from *before* the message was public. The
edge is real but belongs to automated traders reacting in under half a second. Checking a public file every
two seconds cannot compete. **The speed idea is closed for New York.**
