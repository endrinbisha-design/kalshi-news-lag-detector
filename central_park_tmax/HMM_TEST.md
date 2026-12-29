# Hidden Markov model test: rules (written before fitting any HMM or downloading any 3 PM price)

Written 2026-12-29. Question: does a hidden Markov model (HMM) of the day's weather add anything to Kalshi's
3 PM EST price for the Central Park high?

**Already known when this was written:** simpler models lost to the market at this hour (`CALL_STRATEGY_BACKTEST.md`,
`DSM_BACKTEST.md`), and 2025-26 has been used in those tests, so a pass here is a lead, not proof.

## Decision time
20:00 UTC (3:00 PM EST all year), after the 19:51Z reading and before the 20:15Z climate message.
**Banked max:** highest reading for the climate day so far, from all hourly and special reports 05:00Z-20:00Z and
the 6-hour groups sent at about 11:51Z and 17:51Z. **Target:** R = official high minus banked max, clipped to -5..+10.

## Model
- **Inputs:** ten hourly readings, 10:51Z to 19:51Z. For each: temperature, 1-hour change, gap below the highest
  reading so far, dew point depression, 1-hour pressure change, wind (two components), cloud cover, rain amount
  (log). Each is standardized by month and hour using training years only. Missing values are skipped.
- **HMM:** K hidden states, one transition matrix, independent Gaussian inputs per state, and R as a final output
  that depends on the last state and on season (Nov-Apr / May-Oct) x gap (0-1, 2-3, 4+). R tables are smoothed
  toward the season x gap table with weight 30. Fitted by EM, 5 random starts, best training likelihood kept.
- **K** is chosen from 2, 3, 4, 6, 8, 10 by leave-one-year-out log score of R on **2019-2024 only**.
- **Comparison model:** the simple table we already use (season x gap x rising or not), same data and smoothing.

## Main test (one)
Buckets that end below the banked max are dropped and the rest rescaled to sum to 1. Market probability is the
middle of the latest quote, at most 3 hours old, floor 0.5%. A day counts if every remaining bucket has a quote
with a spread of 20c or less and the winning bucket is still in play.

- **Price alone:** P proportional to market^a. **Blend:** P proportional to market^a x HMM^b. The powers are
  fitted on 2021-2024 with leave-one-year-out HMM predictions, then frozen.
- **2025-01-01 to 2026-12-27:** mean daily log score of the blend minus the price, with a 95% interval from
  resampling 7-day blocks. **It passes only if the interval is above zero against both the price alone (refitted
  power) and the raw price.** If it fails, the idea is dropped with no retuning.

## Only if it passes
Buy YES or NO where the blend beats the price paid by the fee plus 5c; price 3-97c, spread at most 10c, $10 a bet, held
to settlement. It must show profit with a 95% interval above zero, at 1c worse, and when filled an hour later. Then 60+ days of
paper trading. These bets are also reported if the main test fails, but cannot rescue it.

## Also reported
HMM against the simple table on R (is it a better forecast of ours?), the raw HMM against the market, and a check
with R shuffled between days, where the HMM should add nothing.

---

# Results (2026-12-29)

**The main test failed. The idea is dropped, with no retuning.**

K = 3 was chosen on 2019-2024. Fit 213 days, test 646 days (2025-01-01 to 2026-12-26).

| 2025-26, log score per day (higher is better) | Difference | 95% interval |
|---|---|---|
| **Blend minus price alone (refitted power)** | **-0.0020** | **-0.0211 to +0.0172** |
| **Blend minus raw price** | **+0.0029** | **-0.0170 to +0.0220** |
| HMM alone minus raw price | -0.1718 | -0.2304 to -0.1168 |
| Simple table alone minus raw price | -0.1711 | -0.2208 to -0.1233 |
| HMM minus simple table, forecasting R (711 days) | +0.0075 | -0.0187 to +0.0325 |

Typical (geometric mean) probability given to the bucket that won: raw price 68.7%, HMM 57.9%, blend 68.9%.
Powers: price alone 1.18; blend 0.90 on the market and 0.42 on the HMM.

- **As a forecast of ours** the HMM names the exact final degree 57.1% of the time against 53.7% for the simple
  table, but the difference in log score is within noise on 2025-26.
- **Shuffle check:** with R shuffled between days of the same season and gap, the blend scored +0.0000 against the price
  alone (-0.0156 to +0.0166): the real hidden states did no better than scrambled ones.
- **Best case with hindsight:** even with powers picked on the test days themselves, the HMM adds only +0.0058 a day.
- **Bets (cannot rescue the test):** 192 bets, +$88 (-$361 to +$601); 1c worse +$25; an hour later +$79.

## Every variant looked at
- K on 2019-2024, HMM minus simple table: 2 +0.0098, 3 +0.0202, 4 +0.0139, 6 +0.0172, 8 +0.0129, 10 +0.0150.
- **First run, before a fix:** on 39 fitting days in 2021-24 the script treated separate yes/no questions
  ("60 or above", "62 or above") as one full set of buckets. No test days were affected. That run gave -0.0041
  (-0.0240 to +0.0160) against the price alone and -0.0004 against the raw price, with 217 bets at -$56. The rerun
  requires a complete ladder. Three odd bucket labels from 2022 were also parsed before any scoring.
- 2025 alone -0.0137, 2026 alone +0.0080 (blend minus price alone).

## Limits
Wind direction is missing for 44% of readings (light or variable wind). The powers rest on 213 days, mostly 2022, because early
markets were often thin or wide.
