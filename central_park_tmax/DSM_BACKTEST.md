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
