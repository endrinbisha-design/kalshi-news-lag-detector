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
