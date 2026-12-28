# Limit-order (passive) test: rules, written before any fill was simulated

Written 2026-12-28. This is "Kill Test 1" from the outside review: post limit orders that buy favorites
and sell longshots, instead of paying the ask.

**Known in advance, and it weakens this test:** the idea came from a table that pooled 2025 and 2026, so
2026 is not unseen data. The same pattern had the opposite sign in 2021-24. A pass here therefore means
"worth paper trading", not "proven".

## Rules
- **Calibration:** isotonic (never-decreasing) curve of win rate against the 8 AM EST midpoint, fitted on
  2025 only, quotes with a spread of 10c or less.
- **Test days:** 2026-01-01 to 2026-12-26.
- **Quoting sessions (UTC):** 13:00-13:50, 13:57-14:50, 14:57-15:25. Orders are pulled at :50 for the :51
  station reading, and quoting stops before the 12Z GFS run starts to appear. Hourly NBM/HRRR updates do
  not have one fixed minute and are not avoided.
- **Which orders:** at each session start, using the last one-minute closing quote (at most 30 minutes old,
  spread at most 10c): join the bid for YES if the midpoint is 55-85c; join the bid for NO if the YES
  midpoint is 8-25c. Post only if the calibrated chance of winning beats our price by at least 2c.
- **Fill:** only when a trade prints **strictly through** our price, at least 60 seconds after the session
  start and before the pull. We are filled at our price. At most one fill per bucket per day.
- **Size:** $10 cost per fill, held to settlement. **Fee:** none (Kalshi lists this series as `quadratic`,
  the type without maker fees).

## Main test (one)
All fills together, 2026. **Drop the idea if** net return is zero or less, or if the 95% interval
(resampling whole days) includes zero.

## Reported alongside (cannot rescue the main test)
1. YES side only. 2. NO side only. 3. No calibration filter (price bands only). 4. Same number of contracts
on every fill. 5. Maker fee of a quarter of the taker fee. 6. Optimistic fills (a trade at our price counts).
7. Adverse selection check: win rate and profit of filled orders against all posted orders.

---

# Results (run 2026-12-28, rules above unchanged)

**The main test failed: the 95% interval includes zero, so by the rule set in advance the idea is dropped.**
1,310 buckets on 352 days, 686 orders posted, 515 filled (75%). A separate recount, settling from the climate
report, gives the same $145.01. Code: `scripts/maker/backtest.py`. The only change after the rules were set
was a timestamp-reading fix (a trailing "Z" crashed the first run before any result appeared).

| Version | Fills | Won | Average price | Net | 95% interval |
|---|---|---|---|---|---|
| **Main: all fills** | 515 | 80.4% | 78c | **+$145 (+2.8%)** | **-$131 to +$429** |
| 1. Buy favorites (55-85c) | 145 | 67.6% | 65c | +$68 (+4.7%) | -$110 to +$244 |
| 2. Bet against longshots (8-25c) | 370 | 85.4% | 84c | +$77 (+2.1%) | -$79 to +$223 |
| 3. No calibration filter | 613 | 79.0% | 76c | +$248 (+4.0%) | -$83 to +$561 |
| 4. 20 contracts each | 515 | 80.4% | 78c | +$214 (+2.7%) | -$179 to +$617 |
| 5. Quarter maker fee | 515 | 80.4% | 78c | +$125 (+2.4%) | -$150 to +$410 |
| 6. Optimistic fills | 580 | 81.2% | 78c | +$215 (+3.7%) | -$75 to +$503 |

## Do we get filled when we are wrong?
Yes. Each row below uses only a bucket's first posted order.

| Orders | Count | Won | Net if filled at our price |
|---|---|---|---|
| Every bucket posted | 616 | 81.7% | +$285 (+4.6%) |
| Posted but never filled | 101 | 88.1% | +$110 (+10.9%) |

What the 515 fills were worth by the market's own midpoint:

| Valued at | Total | 95% interval |
|---|---|---|
| The moment of posting | +$63 | +$57 to +$69 |
| One minute after the fill | -$31 | -$44 to -$20 |
| Ten minutes after the fill | -$16 | -$39 to +$8 |
| 10:25 AM EST | +$36 | -$25 to +$93 |
| Settlement | +$145 | -$131 to +$429 |

The half-spread we hoped to collect is more than lost within a minute of being filled. Most of the final
profit (+$109 of $145) arrives after 10:25 AM and is well within luck (-$163 to +$383).

## Self-check
The simulated worlds let each bucket win with the chance given by its last midpoint before 10:25 AM EST. They
gave +$237, +$2, +$313 and -$46. The exact average in such a world is +$36, so +$313 was a lucky draw. The
script's note first described this check wrongly (as using the first midpoint); that is corrected.

## What this does and does not show
A real edge of 2-3% per order could exist and this test could not tell it from luck. With about 515 fills a
year, separating +2.8% from zero needs roughly four years. The idea was also taken from data that included
2026, and it ran the other way in 2021-24, so there is no good reason to expect one.
