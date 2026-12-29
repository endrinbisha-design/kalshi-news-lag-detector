# Full technical brief: predicting Central Park's daily high and trading it on Kalshi

> **Status, 2026-12-29: trading research is closed; only the daily temperature log continues.** None of the
> pre-set tests gave a credible, executable edge over Kalshi's prices: early calls (`EARLY_CALL_BACKTEST.md`),
> afternoon calls (`CALL_STRATEGY_BACKTEST.md`), the DSM release in New York (`DSM_BACKTEST.md`) and in other cities
> (`OTHER_CITIES_DSM.md`), limit orders (`MAKER_BACKTEST.md`) and a hidden Markov model (`HMM_TEST.md`).

*Written 2026-12-27, corrected 2026-12-28, for review by another model. It is self-contained; you do not need the code. All
P&L figures are backtests or paper scoring of logged calls, using real Kalshi prices unless marked
otherwise. Times are Eastern Standard Time (EST = UTC-5) unless marked. Temperatures are °F.*

**Contents:** 0 Request · 1 Contract and settlement · 2 When information arrives · 3 Data ·
4 Model A (machine learning) · 5 Model B (early call) · 6 Model C (afternoon call) ·
7 Other components · 8 Betting rules and scoring · 9 Results · 10 The market · 11 Known flaws ·
12 Ideas already tested · 13 Not tested · 14 Limits and acceptance rules ·
Appendix A core code · Appendix B day-by-day record

---

## Update, 2026-12-28: read this first

Two outside reviews led to checks that changed several things in this brief.

1. **The Daily Summary Message (DSM) was missing.** NWS product `DSMNYC` gives the station's official
   maximum so far at **20:15Z and 21:15Z** (3:15 and 4:15 PM EST; 4:15 and 5:15 PM EDT). Archive: 2019 on.

   | How often it already equals the final high | 2019-24 | 2025-26 |
   |---|---|---|
   | Highest public hourly or 6-hour reading by 2:51 PM EST | 52% | 50% |
   | DSM at 20:15Z | 85% | 82% |
   | DSM at 21:15Z | 92% | 90% |

   It is above the highest public reading on 37% of days. On the 99 scored days the 20:15Z DSM was exact
   86 times and my call, made 15 minutes earlier, 61 times. After the 20:15Z DSM the high still rises on
   about 21% of November-February days, 11% of May-August days and 9% of September-October days.
2. **Tenths of a degree carry no information here.** Over 99.9% of KNYC hourly readings since 2019 are
   whole degrees F converted to Celsius. "Distance to the next .5" is therefore not usable.
3. **Settlement source:** since 2026-08-14 the rules name The Weather Company instead of the NWS report. Its
   value matched the final climate report on all 135 days since. The one mismatch in about 1,900 days is
   2025-06-18 (Kalshi 84, archived report 83).
4. **Highs are sometimes revised down:** 2026-11-13 (52 to 47, after trading closed) and 2026-08-27 (81 to
   77, the same afternoon), about 3 of 710 days since 2025.
5. **The favorite/longshot pattern in section 10 changed sign.** Average profit per contract at the 8 AM
   midpoint, before costs, with 95% intervals:

   | | 2021-24 | 2025-26 |
   |---|---|---|
   | Bet against 8-25c buckets | -3.1c (-5.7 to -0.5) | +3.8c (+1.4 to +6.1) |
   | Buy 55-85c buckets | -5.7c (-11.8 to +0.7) | +2.5c (-3.2 to +8.3) |

6. **Maker fees:** Kalshi's API lists this series as `quadratic`, the type without maker fees. The fee
   schedule itself could not be opened to confirm.
7. **Checked and not supported:** the blend does not inflate odds (they sum to 0.97 per day); the 0.5F
   smoothing helps rather than hurts; separate winter and summer error pools do not improve forecasts.
8. **Checked and supported:** 51 of the 341 main-test bets fell on days whose high came before 6 AM, and
   lost $215. The other 290 made about $41. With equal contracts instead of $10 orders the main test is +$3
   (interval -$319 to +$318). Model C should separate a banked high set by the 6-hour maximum (later beaten on
   43% of days) from one set or tied by a late hourly reading (67-69%).
9. **Evening clue, not yet compared with prices:** in October-April, when the forecast for 7 or 10 PM was
   within 2F of the highest hourly reading so far, the final high beat that reading by 2F or more on 64 of
   169 days, against 54 of 454 otherwise.
10. **Two log errors fixed:** the highs on 2026-07-21 and 2026-07-25 were 81, not 80.

**Three tests with rules committed before any result have now been run, and all three failed:** trading the DSM
release in New York (`DSM_BACKTEST.md`), resting limit orders (`MAKER_BACKTEST.md`), and trading the DSM release in
24 other cities (`OTHER_CITIES_DSM.md`). A hidden Markov model of the day's weather also failed: it added nothing to
the 3 PM price (`HMM_TEST.md`). (Updated 2026-12-29.)

---

## 0. What I want from you

The forecasts are decent. **None of them beats the market price.** Please:

1. **Critique the approach.** What is wrong, missing or badly specified? Section 11 lists the flaws I
   know about; look for others.
2. **Propose new ideas**, ranked by the chance that they add information *the price does not already
   contain*. For each, give:
   - why the market would be slow or wrong, and who is on the other side;
   - the exact data needed, and whether it exists historically *as it was known at the time*;
   - the model or rule, specific enough to code;
   - the cheapest test that could kill it, and the result that would make you drop it;
   - your honest probability that it works after fees.
3. **Say whether this market is worth pursuing.** Compare with other cities, the daily-low market,
   other contract types, or posting limit orders instead of paying the ask.

Ground rules: "use a more accurate forecast" is not enough unless you explain why the price lacks it.
Do not re-propose section 12 unless you can say what was wrong with that test. You cannot run
anything from here, so label guesses as guesses.

---

## 1. Contract and settlement

- **Market:** Kalshi series `KXHIGHNY` (older name `HIGHNY`). Each contract pays $1 if the day's high
  at NYC Central Park (station KNYC) lands in its bucket, else $0. YES and NO can both be bought.
- **Buckets:** usually six: four buckets 2°F wide (e.g. 46-47) and two open-ended tails (e.g. "45 or
  below", "54 or above"). In 2021-22 there were often fewer, and some were overlapping "X or above".
- **Trading hours:** opens about 10 AM the previous day, closes 11:59 PM Eastern on the day.
- **Settlement value:** the whole-degree maximum in the National Weather Service (NWS) Daily Climate
  Report (CLI) for Central Park. Since 2026-08-14 the named source is The Weather Company (see the update).
- **Which day:** the report uses midnight to midnight **standard time all year**. During daylight
  saving that is 1 AM to 1 AM on the clock.
- **Which reading:** the report uses the station's near-continuous record, not the hourly readings.
- **Rounding:** the settled value is a whole degree. KNYC's own readings are already whole degrees F, so
  their decimals (from the Celsius conversion) say nothing about how close the next degree is.
- **Verification:** Kalshi's results match the archived climate report on 10,163 of 10,165 comparable
  buckets. My reconstruction from station reports matched the paying bucket on 204 of 204 settled
  city-days (68 days x New York, Phoenix, Las Vegas).
- **Fee:** taker fee = 0.07 x contracts x price x (1 - price), rounded up to the cent. That is 1.75c
  per contract at 50c, 0.63c at 10c or 90c.

## 2. When information arrives

| Time (EST) | What | Notes |
|---|---|---|
| Day before, and all day | NBM hourly cycles; GFS every 6 h; NAM; HRRR hourly; ensembles | NBM = National Blend of Models, already statistically corrected |
| :51 every hour | KNYC reading, whole °F reported as 0.1°C | On a public feed 1-3 minutes later. `api.weather.gov` can lag by up to an hour; `aviationweather.gov` does not |
| 6:51 AM | 6-hour max/min for about 1-7 AM | |
| 12:51 PM | 6-hour max/min for about 7 AM-1 PM | First true maximum covering the morning |
| ~4:30 PM clock time (EST or EDT) | **Preliminary climate report** | Official high so far, "valid as of 4 PM". Usually 4:30-5:15 PM; once as late as 9:41 PM |
| **3:15 PM and 4:15 PM EST** (20:15Z, 21:15Z all year) | **Daily Summary Message** (`DSMNYC`) | Official maximum so far, with its time |
| 6:51 PM | 6-hour max/min for about 1-7 PM | Confirms the afternoon after the DSM |
| 12:51 AM | 6-hour max/min for about 7 PM-1 AM | Spans two climate days, so it is ambiguous |
| ~1:30 AM next day | **Final climate report** | Settles the contract |

**The measurement gap.** Hourly readings miss short peaks. Warm seasons 2021-25, 762 afternoons: the
true afternoon 6-hour maximum exceeded the highest hourly reading inside it by a **median 0.98°F**;
at least 0.5°F on 69% of days, at least 1.0°F on 50%. Percentiles: 25th 0.06, 75th 1.08, 90th 2.08,
95th 3.02. Replicated on 394 other days for the morning group: median +0.96°F, positive on 76%.

**When the high is already in** (warm seasons 2021-25, hourly readings, Eastern Daylight Time,
readings through the end of the hour):

| Hour | No further rise | At most 1°F more | At most 2°F more |
|---|---|---|---|
| 11 AM | 13% | 21% | 37% |
| 12 PM | 28% | 51% | 72% |
| 1 PM | 56% | 78% | 90% |
| 2 PM | 75% | 89% | 97% |
| 3 PM | 88% | 96% | 99% |
| 4 PM | 95% | 98% | 100% |
| 5 PM | 99% | 100% | 100% |

These come from hourly readings, so they overstate certainty about the official high.

**When the official high occurs** (2,033 days, Jun 2021-Dec 2026):

| Time of the official high | Share of days |
|---|---|
| Midnight-6 AM | 7.0% |
| 6-10 AM | 1.3% |
| 10 AM-6 PM | 81.8% |
| 6 PM-midnight | 9.1% |
| Not recorded | 0.8% |

Highs outside daytime (midnight-6 AM or after 6 PM) are 32-36% of days in Dec-Feb and 4-6% in Jun-Aug.

**Source reliability** (148 logged days; how often each equals the final high): morning 6-hour maximum
30%; afternoon 6-hour maximum 79%; preliminary report 85% (106 of 125); highest of all same-day 6-hour
maximums 91%. Most misses are highs that fall in the window split across two climate days.

## 3. Data

| Data | Coverage | Used in |
|---|---|---|
| Official climate reports, KNYC (Iowa Environmental Mesonet, "IEM") | 2019-2026 | Target for B and C, all scoring |
| NBM, GFS and NAM station-text forecasts **as issued** (IEM) | 2021-2026 | B |
| NBM grids from NOAA's public archive | Extracted for 184 days only | A |
| GFS station forecasts, 00Z run | 2015-2025 | 9-year study |
| KNYC hourly observations and 6-hour maximums | 2019-2026 | C, remaining-rise studies |
| JFK, LaGuardia and harbor buoy 44065 | Warm seasons 2015-2025 | Sea-breeze study |
| Kalshi NYC markets and results | Aug 2021-Dec 2026: 10,192 buckets, 1,967 days | Scoring |
| Kalshi hourly closing bid/ask, 6 PM day before to noon | Same | B |
| Kalshi hourly closing bid/ask, 1-4 PM | 130 days from 2026-08-19 | C |

**Available but not yet used:** one-minute candles and every individual trade on Kalshi; HRRR, GFS and
GEFS ensemble grids; hourly data at nearby airports; satellite; weather balloons. **Not available:**
historical order-book depth. No paid feeds or co-located servers.

---

## 4. Model A: machine-learning correction of NBM (the original model)

**Status:** built first and most elaborate, but trained on very little data. **It is not used for the
daily call or the early-call backtest.**

**Target.** `residual = official high - NBM high`; prediction = NBM high + predicted residual. For
same-day forecasts the baseline is `max(highest observed so far, highest forecast for remaining hours)`,
and nothing below the observed high gets any probability.

**Training data.** 184 consecutive days, 2024-08-01 to 2025-01-31, one NBM run per day for each of two
decision times (7 PM the evening before, 4 PM on the day), 3-hourly temperatures. Labels are the NOAA
GHCN daily archive, not the climate report itself.

**Learner.** Gradient-boosted trees, squared error: 600 rounds, learning rate 0.03, depth 4, row and
column subsampling 0.8, L2 penalty 1.0, minimum child weight 5, early stopping after 50 rounds, median
imputation fitted on training rows only. Up to 8 fixed candidate settings compared on a
later-in-time tuning slice (depth 3/4/6, learning rate 0.015/0.03/0.06, stronger regularization).

**Spread.** Quantile boosting (levels 5/10/25/50/75/90/95%; 400 trees, depth 3, learning rate 0.05),
sorted so quantiles never cross, plus empirical out-of-sample residuals. 20,000 simulated draws are
rounded half-up into whole-degree odds, then summed into buckets.

**Validation.** Expanding window in time, never random. Separate training, tuning and calibration
periods, split by whole date.

**Inputs actually filled in the saved training table**
- *Forecast temperature:* NBM high; NBM temperature at 0, 3, 6, 9, 12, 15, 18, 21 h; warming 6-12 h,
  9-15 h, 12-15 h; cooling 15-21 h; forecast hour of the peak; overnight minimum; lead time.
- *Space:* forecast high differences Central Park-JFK, Central Park-LaGuardia, Newark-JFK, inland
  NJ-coastal NJ, harbor-inland NJ; inland mean minus coastal mean; Central Park's position in that
  gradient; mean, min, max, spread and range over 9 neighboring points.
- *Season and history:* day of year (sine and cosine), month, season flags, climate normal (1991-2020),
  forecast minus normal, mean anomaly over the past 7/14/30 days, yesterday's high, heat-wave and
  warm-spell flags.
- *Ground moisture:* rain over the past 1/3/7/14 days, wet-ground flag (over 5 mm in 3 days), dry-spell
  length.
- *Sun:* day length, and a solar-elevation proxy.
- *Same-day only:* highest temperature so far, current temperature, warming rate, expected maximum over
  the remaining hours, forecast remaining maximum minus observed maximum, hours left in the day.

**Important: written in code but empty or missing in that table**
- **Cloud cover** (daylight, morning, noon-4 PM): 100% missing, so the sun proxy assumed clear skies.
- **Wind** (speed, gusts, onshore component using a 150° reference, onset hour of onshore flow): absent.
- **Forecast rain chance and amount by time of day:** absent.
- **Disagreement among NBM, HRRR and GFS:** absent here; tried in a separate build, where it barely
  changed average error.
- **Short-term trend** (1/2/3-hour warming, hours since peak, drop from peak, stalled-before-peak flag):
  added later. In a separate test it cut the 4 PM miss from 1.37 to 1.11°F and did nothing at noon.

**Safeguards at prediction time**
- *Unfamiliar inputs:* among the top 15 inputs by importance, count those outside the training range or
  over 3 standard deviations out. Correction kept in full up to 15%, scaled linearly down to 25% of its
  size at 60%.
- *Model agreement:* correction capped at 2 x the standard deviation of NBM/HRRR/GFS highs, never
  tighter than 1.5°F.

**Results: 111 out-of-sample days, one autumn-winter**

| Method | Evening before: average miss | Within 2°F | 4 PM: average miss | Within 2°F |
|---|---|---|---|---|
| Raw NBM | 2.20 (bias: 1.6 too cool) | 50% | 1.40 | 82% |
| NBM + 30-day rolling bias | 1.85 | 65% | 1.63 | 77% |
| Linear regression | 2.90 | 33% | 1.87 | 66% |
| **Boosted trees** | **1.70** | 67% | **1.24** | 84% |

Exact degree 19% the evening before and 41% at 4 PM; top two degrees 35% and 68%. After stricter
separation of tuning and calibration data, the boosted model scored 1.81 and 1.25. Part of the raw NBM
cool bias comes from sampling temperature only every 3 hours.

---

## 5. Model B: the early-call model (newest, largest test)

**Purpose:** probabilities for every bucket at three fixed times, tested on 5+ years.

| Decision time (EST) | Prices used | Newest forecast allowed |
|---|---|---|
| 9 PM the night before | Hourly candle ending 9 PM | NBM run at or before 7 PM; GFS/NAM at or before 6 PM |
| **8 AM (main test)** | Candle ending 8 AM | NBM run at or before 6 AM; GFS/NAM at or before 5 AM |
| 10 AM | Candle ending 10 AM | NBM run at or before 8 AM; GFS/NAM at or before 7 AM |

This allows 2 hours for NBM and 3 hours for GFS/NAM to be published. **The archive only holds the NBM
station text every 6 hours**, so the run actually used is usually older than the limit: about 2 PM for
the night call, 2 AM for the 8 AM call and 8 AM for the 10 AM call. (In part of 2026 the runs shift to
7 PM, 1 AM and 7 AM.) NBM itself updates hourly, so traders had fresher guidance than this model.

**Step 1: expected high.** Ridge-stabilized linear regression of (official high - NBM high) on:
constant; NBM high minus 60; GFS minus NBM; NAM minus NBM; sine and cosine of day of year. If GFS or NAM
is missing, NBM is substituted. Refitted at the start of each month on all earlier days since 2021-01-01,
minimum 150 days. Coefficients fitted on all data, for reference:

| Time | Constant | NBM-60 | GFS-NBM | NAM-NBM | Sine | Cosine |
|---|---|---|---|---|---|---|
| Night | 0.23 | 0.047 | 0.20 | 0.04 | 0.52 | 1.79 |
| 8 AM | 0.16 | 0.049 | 0.26 | 0.10 | 0.71 | 1.67 |
| 10 AM | 0.15 | 0.049 | 0.26 | 0.10 | 0.74 | 1.64 |

**Step 2: spread.** Variance = a + b x (NBM's stated standard deviation)², fitted by least squares on
squared training errors (each capped at 100), then limited to 1-60. At 8 AM: a = 1.74, b = 0.90, giving
a standard deviation of 1.6 / 2.3 / 3.1 / 4.0°F when NBM says 1 / 2 / 3 / 4.

**Step 3: odds.** Past errors divided by their fitted spread give a pool of standardized errors. For a
new day: expected high + spread x each pooled error, smoothed with a 0.5°F normal kernel. Probability of
whole degree k is the mass between k - 0.5 and k + 0.5. Sum over the bucket.

**Step 4: blend with the price.** Logistic regression:
`log-odds(win) = w0 + w1 x log-odds(model) + w2 x log-odds(market midpoint)`. Probabilities are clipped
to 1-99%. Fitted on earlier Kalshi days only (minimum 60), refitted monthly, using quotes with a spread of
10c or less. Latest weights at 8 AM: w0 0.13, **w1 0.21, w2 0.98**. Buckets are treated as independent
and the blended odds are not rescaled to sum to 1.

**What it does not use:** any observation, HRRR, ensembles, clouds, wind, rain, or neighboring stations.

**Forecast accuracy, out of sample**

| Time | Days | Raw NBM miss | Model miss |
|---|---|---|---|
| Night | 2,003 | 1.95 | 1.86 |
| 8 AM | 2,033 | 1.88 | **1.75** |
| 10 AM | 2,032 | 1.88 | 1.76 |

Raw misses over all days at 8 AM: NBM 1.89, GFS 2.14, NAM 2.45. Their errors are correlated (NBM-GFS
0.63, NBM-NAM 0.64), so they add limited independent information.

8 AM errors (actual minus model): bias +0.10, root-mean-square 2.38, within 1°F 40%, within 2°F 68%.
Percentiles: 2.5th -4.4, 10th -2.7, 25th -1.3, 50th 0.0, 75th +1.4, 90th +2.8, 97.5th +5.0. The
correlation between one day's error and the next is 0.19, which is not currently used.

| Month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Average miss | 1.95 | 2.17 | 2.16 | 2.13 | 1.91 | 1.91 | 1.79 | 1.59 | 1.27 | 1.20 | 1.54 | 1.65 |
| Bias | +0.16 | +0.28 | +0.07 | +0.37 | -0.57 | -0.23 | +0.26 | +0.48 | -0.06 | -0.16 | +0.38 | +0.21 |

| Year | NBM miss | NBM bias | Model miss |
|---|---|---|---|
| 2021 (Jun-Dec) | 1.38 | +0.08 | 1.62 |
| 2022 | 1.98 | +0.58 | 1.83 |
| 2023 | 1.82 | +0.43 | 1.67 |
| 2024 | 1.86 | +0.35 | 1.67 |
| 2025 | 1.85 | +0.41 | 1.70 |
| 2026 | 2.19 | -0.04 | 1.95 |

| NBM's stated uncertainty | 1°F | 2°F | 3°F | 4°F | 5°F |
|---|---|---|---|---|---|
| Days | 769 | 928 | 276 | 45 | 10 |
| Model's average miss | 1.35 | 1.75 | 2.44 | 2.78 | 5.85 |

**Largest misses (NBM / model / actual):** 2022-02-04 43/43/57; 2026-12-25 41/42/55; 2026-03-12
52/52/63; 2026-03-27 53/54/65; 2025-02-01 36/37/48; 2022-01-20 35/36/46; 2026-02-07 17/17/27;
2025-03-30 59/58/48; 2026-12-16 46/47/57; 2026-07-16 94/94/85. On 2026-12-25, for example, the high came
at midnight as a cold front passed. See section 11, flaw 1.

**Worked example, 2026-12-15 at 8 AM** (settled 64-65):

| Bucket | Bid / ask | Model | Blend |
|---|---|---|---|
| 63 or below | 0 / 1c | 9.5% | 0.8% |
| **64-65** | 84 / 85c | 23.4% | 82.5% |
| 66-67 | 11 / 13c | 35.0% | 12.4% |
| 68-69 | 1 / 2c | 22.6% | 1.4% |
| 70-71 | 0 / 1c | 7.3% | 0.7% |
| 72 or above | 0 / 1c | 2.3% | 0.6% |

The market was already far more certain than the model at 8 AM, and right.

---

## 6. Model C: the afternoon call (runs every day)

Made from the 2:51 PM reading, recorded about 3 PM, before any climate report.

1. **Banked high** = the highest of (a) hourly readings since midnight, each rounded, and (b) the 6-hour
   maximums sent at 6:51 AM and 12:51 PM. The 12:51 AM one is left out because it is mostly yesterday.
2. **Shape** = the 2:51 PM reading compared with 1:51 PM, both rounded: rising, flat or falling.
3. **Gap** = banked high minus the 2:51 PM reading.
4. **Pool** = how far the official high finished above the banked high on past days with the same shape
   (and gap when there are enough). Half a pseudo-count is added to each of +0, +1, +2, +3.

Pool as of 2026-12-26 (156 days since 2026-07-21):

| Shape | Days | -1 or lower | +0 | +1 | +2 | +3 or more |
|---|---|---|---|---|---|---|
| Rising | 46 | 1 | 18 | 21 | 4 | 2 |
| Flat | 65 | 1 | 23 | 32 | 6 | 3 |
| Falling | 45 | 0 | 32 | 12 | 1 | 0 |
| All | 156 | 2 | 73 | 65 | 11 | 5 |

5. **Judgment.** An AI assistant combines the pool with sky, wind, the NWS hourly forecast and the
   current prices and writes down one whole-degree estimate. This is not a formula, it is allowed to see
   the market price, and so its accuracy is not independent of the market.

**Example, 2026-12-27.** Four straight readings of 46; 12:51 PM 6-hour maximum 47; so banked 47, flat,
gap 1. Similar days (12): +0 four times, +1 six times, +2 once, +5 once. The NWS expected no more than 47.
Market: 46-47 at 92%, 48-49 at 8%. The pool alone gives 46-47 only about 35%. Call: 47, no trade.
(Not settled when this was written.)

---

## 7. Other components (built; advisory or research only)

- **Post-peak calculator.** Observed high + measurement gap + remaining-rise table, rounded, gives
  whole-degree odds. It calls the high "determined" only at 90% or more and only if the last reading fell
  by over 0.2°F.
- **Conditional remaining-rise model.** Table by hour, drop from peak (cut at 0.5/2/5°F) and warming rate
  (cut at -0.2/+0.2°F per hour), shrunk toward the hour-only average with weight n/(n+30). 846 test days,
  2021-26: Brier 0.0546 vs 0.0573 for hour-only, better in all six years.
- **Direct report-high model.** Same table, but the target is (official high - rounded observed high), so
  warming and measurement gap are learned together. 844 test days, decisions 1-6 PM Eastern:

  | | Average miss | Ranked probability score | Log loss (whole degree) |
  |---|---|---|---|
  | Uses hourly readings only | 1.06 | 0.822 | 2.55 |
  | Official target, hour only | 0.735 | 0.543 | 1.374 |
  | Official target, conditional | **0.729** | **0.535** | **1.363** |

- **Market anchor.** `probability = market + w x (model - market)`, with w between 0 and 1, shrunk toward
  0 and fitted on earlier days. It learned w = 7.9% (three cities) and 9.7% (New York, better model).
- **Sea-breeze risk.** Logistic model for the chance the high falls 2.5°F+ below the GFS forecast, using
  forecast high, Central Park-JFK difference, afternoon wind, harbor water temperature and season. AUC
  0.61; the riskiest 15% of days bust 20% of the time vs 13% overall. Correcting for it did not reduce
  the average miss. A same-day version scores JFK running cooler and onshore wind at JFK or the park.
- **Weather-type weights.** Hand-set: with a rain chance of 50%+, NBM/HRRR/GFS weighted 60/20/20; under
  25%, 20/40/40; otherwise 50/25/25. Never validated; off by default.
- **Wet vs dry.** Warm season, 9 years of GFS forecasts: average miss 2.53 on wet days vs 1.88 on dry.
- **Hot days** (forecast 86°F+, 407 days): median error 0; 23% finish 2°F+ hotter and 17% 2°F+ cooler.

---

## 8. Betting rules and scoring

- **Order size:** flat $10. **Entry:** buy at the ask at the close of the hourly candle; buying NO costs
  1 - bid. **Exit:** hold to settlement.
- **Signal (Model B):** buy when model probability - price - fee is at least 5c (10c in the stricter
  version), price between 3c and 97c, spread at most 10c. Several buckets can be bought on one day.
- **P&L per $10 order:** 10/price contracts; win pays $1 each; minus $10 and the fee.
- **Uncertainty:** 95% interval from resampling whole days, since buckets on one day move together.
- **Forecast quality:** log loss and Brier score per bucket (lower is better) against the market midpoint.
- **Control:** always buy the market's favorite. Its win rate should be near its price; if not, the test
  has a bug. This caught a look-ahead error that had shown $100 growing to $4.2 million.
- **Pass mark, set before looking at results:** the 8 AM, 5c, blended version must be profitable with an
  interval above zero **and** stay profitable if every order fills an hour later.

## 9. Results

### 9.1 Early call (Model B): 1,965 priced days, 2021-08-06 to 2026-12-26

| Version | Bets | Days | Won | Avg price | Net | Return | 95% interval |
|---|---|---|---|---|---|---|---|
| **8 AM, blend, 5c (main test)** | 341 | 297 | 50% | 49c | **-$174** | **-5.1%** | -$565 to +$243 |
| ...filled one hour later | 335 | 292 | 50% | 51c | -$302 | -9.0% | -$719 to +$131 |
| 8 AM, blend, 10c | 85 | 76 | 41% | 40c | -$90 | -10.5% | -$311 to +$149 |
| 8 AM, model alone, 5c | 2,976 | 1,399 | 38% | 37c | -$2,278 | -7.7% | -$4,658 to +$227 |
| 8 AM, model alone, 10c | 1,970 | 1,162 | 37% | 36c | -$2,188 | -11.1% | -$3,905 to -$256 |
| 8 AM, always the favorite | 1,318 | 1,318 | 55% | 57c | -$913 | -6.9% | -$1,610 to -$218 |
| Night, blend, 5c | 472 | 327 | 53% | 49c | +$346 | +7.3% | -$283 to +$1,018 |
| ...filled one hour later | 468 | 325 | 54% | 51c | +$353 | +7.5% | -$302 to +$1,059 |
| **Night, blend, 10c** | 196 | 143 | 57% | 46c | **+$597** | **+30.5%** | +$147 to +$1,072 |
| ...filled one hour later | 195 | 143 | 57% | 47c | +$589 | +30.2% | +$113 to +$1,121 |
| Night, model alone, 5c | 3,476 | 1,569 | 42% | 42c | -$2,857 | -8.2% | -$5,281 to -$264 |
| Night, model alone, 10c | 2,068 | 1,163 | 42% | 41c | -$1,417 | -6.9% | -$3,232 to +$528 |
| Night, always the favorite | 1,723 | 1,723 | 49% | 50c | -$1,302 | -7.6% | -$2,132 to -$454 |
| 10 AM, blend, 5c | 173 | 150 | 38% | 37c | +$13 | +0.8% | -$442 to +$516 |
| ...filled one hour later | 170 | 147 | 37% | 39c | -$149 | -8.8% | -$557 to +$267 |
| 10 AM, blend, 10c | 45 | 38 | 31% | 33c | +$23 | +5.2% | -$260 to +$404 |
| 10 AM, model alone, 5c | 3,169 | 1,512 | 34% | 34c | -$2,353 | -7.4% | -$5,121 to +$559 |
| 10 AM, model alone, 10c | 2,287 | 1,328 | 33% | 33c | -$1,331 | -5.8% | -$3,615 to +$1,095 |
| 10 AM, always the favorite | 1,407 | 1,407 | 57% | 61c | -$1,409 | -10.0% | -$2,064 to -$731 |

**The main test failed.** By year: 2021 +$36, 2022 -$63, 2023 +$52, 2024 -$31, 2025 -$75, 2026 -$93. YES
bets -$65 on 34; NO bets -$109 on 307. Fees were about $123.

**Why I don't trust the night 10c result**

| Slice | Bets | Net | Return |
|---|---|---|---|
| 2021 | 50 | +$191 | +38% |
| 2022 | 98 | +$456 | +47% |
| 2023 | 10 | +$26 | +26% |
| 2024 | 3 | -$14 | -48% |
| 2025 | 22 | +$20 | +9% |
| 2026 | 13 | -$81 | -63% |
| YES / NO bets | 119 / 77 | +$541 / +$56 | +46% / +7% |
| Under 25 contracts traded in the last two candles | 64 | +$389 | +61% |
| 25 or more contracts | 132 | +$208 | +16% (interval includes zero) |

- Net for minimum edge 3/5/7/8/10/12/15c: +345, +346, +496, +488, +597, +407, +270.
- Removing the best 5 days cuts it from $597 to $261.
- It is one of 12 blend/model versions and was not the main test.

**Forecast quality, log loss per bucket** (quotes with a spread of 10c or less)

| Time | Buckets | Model | Market | Blend |
|---|---|---|---|---|
| Night | 8,382 | 0.4329 | 0.3883 | 0.3877 |
| 8 AM | 7,474 | 0.3887 | 0.3170 | 0.3170 |
| 10 AM | 8,179 | 0.3831 | **0.2925** | 0.2931 |

| Year (model / market / blend) | Night | 8 AM | 10 AM |
|---|---|---|---|
| 2022 | .547 / .506 / .508 | .498 / .446 / .447 | .518 / .425 / .424 |
| 2023 | .453 / .437 / .430 | .389 / .364 / .358 | .378 / .312 / .312 |
| 2024 | .453 / .432 / .430 | .389 / .344 / .344 | .312 / .261 / .259 |
| 2025 | .387 / .335 / .337 | .354 / .269 / .271 | .354 / .257 / .258 |
| 2026 | .384 / .308 / .310 | .375 / .267 / .269 | .379 / .258 / .259 |

**The blend matched or slightly beat the market in 2023-24 and has been slightly worse since 2025.** The
market's lead over the model has widened.

**Right bucket** (complete days, every bucket quoted with a spread of 10c or less)

| Time | Days | Market favorite | Blend | Model alone |
|---|---|---|---|---|
| Night | 876 | 431 (49%) | 434 (50%) | 339 (39%) |
| 8 AM | 759 | 442 (58%) | 450 (59%) | 323 (43%) |
| 10 AM | 819 | 503 (61%) | 504 (62%) | 346 (42%) |

### 9.2 Afternoon call (Model C)

**The logged estimates**, 99 days from 2026-09-16 to 2026-12-26:
- Exact 61 (62%); within 1°F 93 (94%); average miss 0.54°F; **right bucket 78 (79%)**.
- $10 on that bucket at the 3 PM ask: 91 bets (on 8 days the ask was already 100c), 70 won, **-$124.07 on
  $875 (-14.2%)**, interval -$219 to -$31.
- Average win +$1.20 (average ask 90c). Average loss -$9.92 (average ask 59c). Break-even needs about 89%.
- Market favorite on the same days: 77-14, -$39.80, interval -$120 to +$35.
- **When the call disagreed with the favorite: 1 win, 8 losses, -$68.**
- Asks of 95c or more: 27-0, +$5.80. An hour later the same rule went 36-2, -$12.

**Fixed rules**, 130 priced days from 2026-08-19 to 2026-12-26 (the first few only build the pool):

| Rule | Bets | Won | Avg price | Net | Return | 95% interval |
|---|---|---|---|---|---|---|
| Buy the favorite at 3 PM | 121 | 85% | 87c | -$32 | -2.8% | -$127 to +$58 |
| Buy YES if the pool is 10+ points above the ask | 71 | 18% | 17c | -$88 | -12.5% | -$421 to +$281 |
| Buy NO if the pool says 10+ points overpriced | 80 | 19% | 19c | -$138 | -17.3% | -$472 to +$239 |
| Buy the preliminary report's bucket at 4 PM* | 73 | 92% | 93c | +$4 | +0.5% | -$65 to +$87 |

*This uses the candle ending 4 PM EST (5 PM EDT in summer). Under EST the preliminary usually comes out
after that, so its winter results assume information that was not yet public. Treat it as optimistic.

Pool vs market over 774 bucket-days: Brier 0.060 vs **0.037**; log loss 0.214 vs **0.119**. Rolling 14, 21
and 30-day pools were worse than using all history.

### 9.3 Earlier studies at real prices

| Study | Sample | Result |
|---|---|---|
| Post-peak calculator, raw odds | 68 days x 3 cities, 507 bets | +8.3%, interval -4.2% to +20.9% |
| Same, after calibrating the odds | Same | **+1.2%**: the profit came from overconfident odds |
| Calibrated model vs market (Brier) | Same | New York 0.182 vs 0.147; Las Vegas 0.182 vs 0.122; Phoenix 0.209 vs 0.136 |
| Bet right after the 12:51 PM EST (1:51 PM EDT) maximum | 62 days | +0.6% per bet at a 5% edge; **0 for 4** at a 25% edge |
| Same, only when 90%+ certain and 5c+ cheap | 62 days | Never happened |
| Buy the bucket that maximum points to | 28 bets, Aug 2026 | 43% won, -29% per bet |
| Buy the preliminary's bucket on cooling days | 9 bets, Aug 2026 | 9 of 9 won, **0% return**: every ask was 100c |
| Direct report-high model blended with the market | 230 buckets, 33 days | Brier 0.1410 vs 0.1447; interval includes zero |

Live bucket bets placed on forecasts before the peak, summer 2026: 5 of 16 won.

---

## 10. What the market looks like

- **8 AM calibration, all years:**

  | Price band | Buckets | Average price | Won | Model said |
  |---|---|---|---|---|
  | 0-10c | 3,863 | 3 | 2% | 8% |
  | 10-20c | 838 | 14 | 15% | 20% |
  | 20-30c | 637 | 25 | 24% | 25% |
  | 30-40c | 685 | 35 | 32% | 29% |
  | 40-50c | 677 | 44 | 42% | 31% |
  | 50-60c | 455 | 54 | 58% | 35% |
  | 60-70c | 183 | 64 | 57% | 38% |
  | 70-80c | 76 | 75 | 71% | 46% |
  | 80-90c | 49 | 84 | 92% | 51% |
  | 90-100c | 89 | 96 | 97% | 52% |

- **2025-26 only, 8 AM (average price then win rate):** 2/1%, 15/11%, 25/22%, 35/33%, 45/45%, 54/61%,
  64/62%, 75/76%, 84/100% (24 buckets), 97/100% (33). Cheap buckets win slightly less often than priced
  and mid-priced favorites slightly more. **This was seen after the fact and has not been tested as a
  strategy.** Fees and spread may well consume it.
- **2025-26, 9 PM the night before:** 3/2%, 15/13%, 25/22%, 35/33%, 44/48%, 54/56%, 64/67%.
- **Spread, median, for buckets priced 10-90c:**

  | Year | Night | 8 AM | 10 AM |
  |---|---|---|---|
  | 2023 | 6c | 20c | 8c |
  | 2024 | 6c | 12c | 22c |
  | 2025 | 3c | 3c | 4c |
  | 2026 | 1c | 1c | 2c |

- **Volume, 2026, average contracts per bucket per hour:** 235-420 in hours ending 6-10 PM; 460-930
  ending 11 PM-3 AM; 335-560 ending 4-6 AM; 890-1,480 ending 7-8 AM; 1,660-2,530 ending 9 AM-noon.
- **Learning speed** (360 markets, summer 2026, 3 cities, local time): average gap between price and
  outcome is flat at 0.19-0.20 from 6 AM to 2 PM, then 0.17 at 3 PM, 0.16 at 4 PM, 0.13 at 5 PM and 0.11
  after that. Winners first reach 80c at a median of 4 PM.
- **Reaction speed:** in the one release I watched live, the correct bucket went from 52c to 89c within
  about a minute of the 6-hour maximum appearing.

---

## 11. Known flaws

1. **The early model ignores highs that have already happened.** The official day starts at midnight, but
   NBM/GFS/NAM forecast a *daytime* high. When a cold front passes overnight, the day's high is set just
   after midnight and is public knowledge by 8 AM. Model B never looks.

   | Time of the actual high | Share | Model miss | Model bias | Log loss: model | Log loss: market |
   |---|---|---|---|---|---|
   | Midnight-6 AM | 7% | 3.33 | +2.56 | 0.526 | **0.099** |
   | 6-10 AM | 1% | 2.69 | +1.08 | 0.310 | 0.185 |
   | 10 AM-6 PM | 82% | 1.55 | +0.02 | 0.378 | **0.335** |
   | 6 PM-midnight | 9% | 2.19 | -1.19 | 0.391 | 0.341 |

   Fixing this is easy and should make the model better, but **the market already prices it almost
   perfectly**, and the market is also ahead on ordinary daytime-high days. (The split uses the actual
   time of the high, which is not known in advance.)
2. **Evening highs are not modeled.** On 9% of days the high comes after 6 PM.
3. **No same-day information in Model B:** no temperature so far, cloud, wind, dew point or neighbors.
4. **Model B's NBM input is up to 6 hours stale**, because only 6-hourly station text is archived.
5. **Model A was trained on 184 days** and its cloud, wind and rain inputs were empty or missing.
6. **Model C's last step is judgment**, sees the price, and rests on 156 days from one half-year.
7. **The three models were never combined** into one system tested end to end.
8. **The target differs between models:** the climate report for B and C, the GHCN archive for A.
9. **Errors are correlated from day to day (0.19)**, and nothing uses that.
10. **Blended odds are fitted bucket by bucket,** ignoring that exactly one bucket wins and that errors
   in neighboring buckets are linked.
11. **Fills are assumed.** A $10 order is assumed filled at the hourly closing ask. No depth, queue or
    price impact.
12. **Older prices may not have been tradable.** Median 8 AM spreads were 12-20c in 2023-24.
13. **Many ideas have been tried on overlapping days,** so a new "winner" on the same data needs a higher
    bar.

---

## 12. Already tested, and what happened

| Idea | Test | Result |
|---|---|---|
| Boosted trees on GFS forecasts + calendar + recent errors | 3,283 days, 2017-25 | New York 2.29 vs 2.30 raw: no gain |
| 30-day rolling bias correction | Same | New York 2.27 (tiny); Phoenix 1.61 to 1.40; Las Vegas 1.94 to 1.61 |
| EMOS spread model | 2,554 days | New York log loss 2.480 vs 2.520 for a simple Gaussian; no gain in Phoenix, worse in Las Vegas |
| Conditional distribution model | 2,554 days | Much worse: 3.33 vs 2.52 |
| Night-before sea-breeze risk | 1,269 warm-season days | AUC 0.61; no reduction in average miss |
| HRRR afternoon shape as a bust signal | 144 days, case-control | AUC 0.37-0.51: no skill |
| Matching today's curve to 25 similar days | 401 held-out days | Worse than simple climatology at every hour |
| Regression on temperature so far, 3-hour rise and season | 401 held-out days | At 1:51 PM EDT: miss 0.87 vs 0.94 and right bucket 60% vs 56% for climatology. No gain before noon |
| GFS + temperature so far | Same | 9:51 AM 1.92; 11:51 AM 1.53; 1:51 PM 0.89 |
| Isotonic probability calibration | 204 city-days | Fixed calibration, removed the apparent profit |
| Different blend weights for rising / falling / stalled days | 33 days | No better than one weight |
| Shorter rolling pools (14/21/30 days) | 71 days | Worse |
| Two-bucket "barbell" after the 12:51 PM EST maximum | 62 days | -5.8% per bet; dry days +2.8%, wet days -15.6%; all intervals include zero |
| Only buy at 95c or more | 27 bets | 27-0, +$5.80; an hour later 36-2, -$12 |
| Buy the favorite at any time | 121-1,723 days | Loses 3-10% |

**Pattern:** forecast accuracy keeps improving and the price already has it. Large disagreements with
the market have mostly been my error. Apparent profits have come from overconfident odds, thin early
markets, look-ahead bugs or small samples.

---

## 13. Not tested

- **Limit orders** inside the spread or at the bid, including the cost of being filled mainly when wrong.
- **Fading cheap buckets / buying mid-priced favorites** (section 10) at real prices, 2025-26.
- **Trading price moves** before settlement, instead of holding.
- **Minute-level reaction** to new model runs, :51 readings, 6-hour maximums and the preliminary report.
- **Price consistency** across all six buckets, and combinations of buckets.
- **Overnight and morning observations** in Model B, at Central Park and upwind.
- **Cloud and wind** from satellite, airports or HRRR, by time of day.
- **Full ensembles** (GEFS, ECMWF), NBM percentiles, and AI weather models.
- **Evening-high and midnight-high days** as their own problem.
- **One- or five-minute station data** to close the measurement gap before the 3:15 PM EST DSM.
- **Disagreement by forecaster:** whether the price over-follows NBM, the NWS point forecast or phone
  weather apps.
- **The daily-low market,** and other cities beyond the 68-day, 3-city study.

## 14. Limits, and the standard for accepting an idea

**Resources:** one person, public data, Python, a modest budget, small orders ($10-50). Not a
high-speed trader.

A new idea is accepted only if it:
1. uses only information public at the decision time, including publication delay;
2. was written down, with one main test, before its results were seen, and counts every variant tried;
3. beats the **market** on log loss or Brier, not just the old model;
4. makes money after fees at the ask, with a day-resampled 95% interval above zero;
5. still makes money with fills an hour later, and in the liquid 2025-26 period;
6. then survives at least 60 days of paper trading before any real money.

---

## Appendix A. Core code (simplified from the repository; same logic)

**Model B: expected high, spread and whole-degree odds**

```python
# One row per day: nbm, gfs, nam = latest highs allowed at the decision time;
# xnd = NBM's stated standard deviation; y = official high; doy = day of year.
w = 2 * pi * doy / 365.25
X = [1, nbm - 60, gfs - nbm, nam - nbm, sin(w), cos(w)]

# Refit on the first of each month using only earlier days (minimum 150).
c     = solve(X'X + diag(0,1,1,1,1,1), X'(y - nbm))
resid = (y - nbm) - X c
a, b  = least_squares(min(resid**2, 100) ~ 1 + xnd**2)
sd(xnd) = sqrt(clip(a + b * xnd**2, 1, 60))
z = resid / sd(xnd)                       # pooled standardized errors

# Forecast day:
mu = nbm + X_new c
u  = mu + sd(xnd_new) * z                 # one scenario per past day
P(high = k) = mean over u of [Phi((k + .5 - u) / .5) - Phi((k - .5 - u) / .5)]
P(bucket)   = sum of P(high = k) for k in the bucket
```

**Model B: blend and bet**

```python
# Logistic regression on earlier Kalshi days (minimum 60), refit monthly, tiny ridge (0.001).
p = sigmoid(w0 + w1 * logit(clip(p_model, .01, .99)) + w2 * logit(clip(mid, .01, .99)))

for side, prob, price in [("YES", p, ask), ("NO", 1 - p, 1 - bid)]:
    fee = 0.07 * price * (1 - price)
    if ask - bid <= 0.10 and 0.03 <= price <= 0.97 and prob - price - fee >= 0.05:
        buy 10 / price contracts          # $10, held to settlement
```

**Model C: banked high, shape and pool**

```python
banked = max(round_half_up(each hourly reading since midnight),
             round_half_up(6h max sent 6:51 AM), round_half_up(6h max sent 12:51 PM))
now, before = round_half_up(T_2:51PM), round_half_up(T_1:51PM)
shape = "rising" if now > before else "falling" if now < before else "flat"
rise  = official_high - banked            # collected over past days with the same shape
P(rise = k) = (count_k + 0.5 for k in 0..3) / total      # all shapes if fewer than 8 days
P(bucket)   = sum of P(rise = k) where banked + k is inside the bucket
```

**Check on the test itself.** In a simulated world where each bucket wins exactly as often as its 8 AM
price says, the main betting rule lost money in all four runs, as it should.

---

## Appendix B. Every scored afternoon call

99 days. "Call" is the whole-degree estimate recorded about 3 PM EST before any climate report. Prices are
bid/ask in cents at the close of the 3 PM EST candle. "Net" is a $10 YES order on the call's bucket at the
ask, after fees; "no trade" means nothing was for sale below 100c. High times are EST and blank where not
recorded in this form. Rain is the day's total in inches.

| Date | Call | Official high | Time of high | Rain | Call's bucket | Bid/ask | Market favorite | Right bucket | Net $ |
|---|---|---|---|---|---|---|---|---|---|
| 2026-09-16 | 77 | 77 | 2:32 PM | 0.0 | 77-78 | 86/92 | 77-78 (89c) | yes | +0.74 |
| 2026-09-17 | 82 | 82 | 12:55 PM | 0.0 | 82-83 | 99/100 | 82-83 (99.5c) | yes | no trade |
| 2026-09-18 | 80 | 80 | 2:16 PM | 0.0 | 80-81 | 96/98 | 80-81 (97c) | yes | +0.18 |
| 2026-09-19 | 69 | 69 | 3:24 PM | 0.0 | 69-70 | 95/98 | 69-70 (96.5c) | yes | +0.18 |
| 2026-09-20 | 67 | 69 | 7:23 PM | 0.24 | 70 or below | 95/98 | 70 or below (96.5c) | yes | +0.18 |
| 2026-09-21 | 71 | 72 | 1:00 PM | 0.0 | 70-71 | 89/91 | 70-71 (90c) | **no** | -9.16 |
| 2026-09-22 | 68 | 68 | 3:01 PM | 0.0 | 67-68 | 91/93 | 67-68 (92c) | yes | +0.65 |
| 2026-09-23 | 67 | 67 | 3:42 PM | 0.0 | 67-68 | 87/90 | 67-68 (88.5c) | yes | +1.03 |
| 2026-09-24 | 67 | 66 | 3:05 PM | 0.0 | 66-67 | 86/87 | 66-67 (86.5c) | yes | +1.34 |
| 2026-09-25 | 69 | 69 | 2:28 PM | 0.0 | 69-70 | 80/83 | 69-70 (81.5c) | yes | +1.92 |
| 2026-09-26 | 61 | 61 | 1:51 PM | 0.0 | 61 or below | 76/79 | 61 or below (77.5c) | yes | +2.38 |
| 2026-09-27 | 64 | 63 | 3:22 PM | 0.4 | 64 or below | 97/99 | 64 or below (98c) | yes | +0.09 |
| 2026-09-28 | 62 | 62 | 5:07 PM | 0.45 | 63 or below | 96/98 | 63 or below (97c) | yes | +0.18 |
| 2026-09-29 | 70 | 70 | 12:27 PM | 0.0 | 69-70 | 94/96 | 69-70 (95c) | yes | +0.37 |
| 2026-09-30 | 73 | 74 | 3:31 PM | 0.0 | 72-73 | 65/67 | 72-73 (66c) | **no** | -9.60 |
| 2026-10-01 | 76 | 76 | 1:03 PM | 0.0 | 75-76 | 85/88 | 75-76 (86.5c) | yes | +1.23 |
| 2026-10-02 | 83 | 83 | 4:14 PM | 0.0 | 83-84 | 79/80 | 83-84 (79.5c) | yes | +2.26 |
| 2026-10-03 | 70 | 70 | 2:23 PM | 0.0 | 70-71 | 88/89 | 70-71 (88.5c) | yes | +1.13 |
| 2026-10-04 | 62 | 62 | 12:00 PM | 0.15 | 62 or below | 99/100 | 62 or below (99.5c) | yes | no trade |
| 2026-10-05 | 68 | 68 | 12:39 PM | 0.0 | 68-69 | 97/99 | 68-69 (98c) | yes | +0.09 |
| 2026-10-06 | 61 | 60 | 4:36 PM | 0.0 | 62 or below | 94/98 | 62 or below (96c) | yes | +0.18 |
| 2026-10-07 | 65 | 65 | 2:09 PM | 0.0 | 65 or below | 84/88 | 65 or below (86c) | yes | +1.23 |
| 2026-10-08 | 74 | 73 | 2:51 PM | 0.0 | 74-75 | 19/22 | 72-73 (79.5c) | **no** | -10.45 |
| 2026-10-09 | 70 | 70 | 3:30 PM | 0.0 | 69-70 | 64/68 | 69-70 (66c) | yes | +4.26 |
| 2026-10-10 | 68 | 69 | 1:58 PM | 0.0 | 68-69 | 98/100 | 68-69 (99c) | yes | no trade |
| 2026-10-11 | 60 | 60 | 7:41 AM | 1.84 | 61 or below | 89/91 | 61 or below (90c) | yes | +0.84 |
| 2026-10-12 | 69 | 70 | 2:11 PM | 0.0 | 69-70 | 91/92 | 69-70 (91.5c) | yes | +0.74 |
| 2026-10-13 | 69 | 71 | 9:50 PM | 0.0 | 70 or below | 89/90 | 70 or below (89.5c) | **no** | -9.97 |
| 2026-10-14 | 77 | 77 | 2:59 PM | 0.02 | 77 or below | 84/88 | 77 or below (86c) | yes | +1.23 |
| 2026-10-15 | 64 | 64 | 2:05 PM | 0.0 | 64-65 | 96/97 | 64-65 (96.5c) | yes | +0.27 |
| 2026-10-16 | 71 | 72 | 5:57 PM | 0.18 | 74 or below | 97/99 | 74 or below (98c) | yes | +0.09 |
| 2026-10-17 | 62 | 62 | 12:08 AM | 0.03 | 62-63 | 88/90 | 62-63 (89c) | yes | +1.03 |
| 2026-10-18 | 57 | 57 | 4:00 PM | 0.0 | 56-57 | 66/67 | 56-57 (66.5c) | yes | +4.40 |
| 2026-10-19 | 63 | 62 | 3:43 PM | 0.0 | 62-63 | 95/98 | 62-63 (96.5c) | yes | +0.18 |
| 2026-10-20 | 67 | 67 | 3:12 PM | 0.0 | 67-68 | 89/92 | 67-68 (90.5c) | yes | +0.74 |
| 2026-10-21 | 62 | 62 | 3:15 PM | 0.0 | 61-62 | 91/93 | 61-62 (92c) | yes | +0.65 |
| 2026-10-22 | 67 | 67 | 2:49 PM | 0.0 | 67-68 | 36/39 | 65-66 (62c) | yes | +14.83 |
| 2026-10-23 | 59 | 59 | 1:54 PM | 0.0 | 59-60 | 78/83 | 59-60 (80.5c) | yes | +1.92 |
| 2026-10-24 | 61 | 60 | 3:56 PM | 0.0 | 61-62 | 88/92 | 61-62 (90c) | **no** | -9.26 |
| 2026-10-25 | 64 | 64 | 3:19 PM | 0.0 | 64-65 | 87/89 | 64-65 (88c) | yes | +1.13 |
| 2026-10-26 | 69 | 69 | 2:34 PM | 0.0 | 68-69 | 85/87 | 68-69 (86c) | yes | +1.34 |
| 2026-10-27 | 60 | 61 | 12:27 AM | 0.0 | 60-61 | 97/98 | 60-61 (97.5c) | yes | +0.18 |
| 2026-10-28 | 62 | 61 | 2:54 PM | 0.0 | 62-63 | 32/39 | 60-61 (64c) | **no** | -10.17 |
| 2026-10-29 | 67 | 66 | 3:29 PM | 0.0 | 67-68 | 41/47 | 66 or below (54.5c) | **no** | -10.24 |
| 2026-10-30 | 70 | 70 | 12:04 PM | 0.0 | 69-70 | 99/100 | 69-70 (99.5c) | yes | no trade |
| 2026-10-31 | 59 | 58 | 4:51 PM | 0.0 | 59-60 | 53/58 | 59-60 (55.5c) | **no** | -10.15 |
| 2026-11-01 | 58 | 59 | 2:30 PM | 0.0 | 59 or below | 91/92 | 59 or below (91.5c) | yes | +0.74 |
| 2026-11-02 | 66 | 66 | 2:45 PM | 0.0 | 65-66 | 93/95 | 65-66 (94c) | yes | +0.46 |
| 2026-11-03 | 68 | 68 | 3:36 PM | 0.0 | 68-69 | 88/90 | 68-69 (89c) | yes | +1.03 |
| 2026-11-04 | 71 | 72 | 1:24 PM | 0.0 | 70-71 | 80/82 | 70-71 (81c) | **no** | -9.97 |
| 2026-11-05 | 71 | 72 | 6:15 PM | 0.09 | 70-71 | 83/87 | 70-71 (85c) | **no** | -9.66 |
| 2026-11-06 | 70 | 70 | 1:06 AM | 0.82 | 69-70 | 89/91 | 69-70 (90c) | yes | +0.84 |
| 2026-11-07 | 61 | 61 | 10:52 AM | 0.0 | 61-62 | 97/98 | 61-62 (97.5c) | yes | +0.18 |
| 2026-11-08 | 60 | 60 | 1:48 PM | 0.0 | 60 or below | 91/93 | 60 or below (92c) | yes | +0.65 |
| 2026-11-09 | 58 | 58 | 2:22 PM | 0.0 | 57-58 | 89/91 | 57-58 (90c) | yes | +0.84 |
| 2026-11-10 | 63 | 62 | 4:51 PM | 0.0 | 63-64 | 18/19 | 61-62 (81.5c) | **no** | -10.45 |
| 2026-11-11 | 63 | 63 | 3:16 PM | 0.0 | 63-64 | 88/91 | 63-64 (89.5c) | yes | +0.84 |
| 2026-11-12 | 61 | 61 | 10:14 AM | 1.66 | 61-62 | 99/100 | 61-62 (99.5c) | yes | no trade |
| 2026-11-13 | 52 | 47 | 1:11 AM | 0.27 | 52-53 | 80/81 | 52-53 (80.5c) | **no** | -9.85 |
| 2026-11-14 | 45 | 46 | 3:40 PM | 0.0 | 45 or below | 83/84 | 45 or below (83.5c) | **no** | -9.35 |
| 2026-11-15 | 50 | 49 | 3:35 PM | 0.0 | 49-50 | 87/89 | 49-50 (88c) | yes | +1.13 |
| 2026-11-16 | 55 | 55 | 2:25 PM | 0.0 | 54-55 | 88/89 | 54-55 (88.5c) | yes | +1.13 |
| 2026-11-17 | 57 | 57 | 3:55 PM | 0.0 | 57-58 | 74/76 | 57-58 (75c) | yes | +2.95 |
| 2026-11-18 | 64 | 64 | 2:48 PM | 0.0 | 64-65 | 91/94 | 64-65 (92.5c) | yes | +0.56 |
| 2026-11-19 | 65 | 64 | 3:02 PM | 0.0 | 65-66 | 28/29 | 63-64 (71.5c) | **no** | -10.36 |
| 2026-11-20 | 69 | 68 | 3:10 PM | 0.0 | 68-69 | 97/99 | 68-69 (98c) | yes | +0.09 |
| 2026-11-21 | 65 | 65 | 2:47 PM | 0.0 | 64-65 | 89/91 | 64-65 (90c) | yes | +0.84 |
| 2026-11-22 | 59 | 61 | 8:55 PM | 0.0 | 60 or below | 82/85 | 60 or below (83.5c) | **no** | -9.45 |
| 2026-11-23 | 69 | 69 | 1:39 PM | 0.0 | 68-69 | 96/97 | 68-69 (96.5c) | yes | +0.27 |
| 2026-11-24 | 50 | 51 | 12:38 AM | 0.0 | 49-50 | 30/34 | 51-52 (68.5c) | **no** | -10.32 |
| 2026-11-25 | 44 | 45 | 1:14 PM | 0.0 | 46 or below | 90/94 | 46 or below (92c) | yes | +0.56 |
| 2026-11-26 | 44 | 52 | 11:59 PM | 2.18 | 55 or below | 94/95 | 55 or below (94.5c) | yes | no trade |
| 2026-11-27 | 57 | 57 | 5:32 AM | 0.26 | 57-58 | 99/100 | 57-58 (99.5c) | yes | no trade |
| 2026-11-28 | 52 | 51 | 4:45 PM | 0.0 | 52-53 | 77/78 | 52-53 (77.5c) | **no** | -9.51 |
| 2026-11-29 | 57 | 58 | 2:05 PM | 0.0 | 57-58 | 96/98 | 57-58 (97c) | yes | +0.18 |
| 2026-11-30 | 58 | 58 | 1:24 PM | 0.42 | 57-58 | 95/97 | 57-58 (96c) | yes | +0.27 |
| 2026-12-01 | 50 | 49 | 2:59 PM | 0.0 | 50-51 | 20/21 | 48-49 (81c) | **no** | -10.42 |
| 2026-12-02 | 49 | 49 | 3:42 PM | 0.0 | 48-49 | 86/89 | 48-49 (87.5c) | yes | +1.13 |
| 2026-12-03 | 57 | 57 | 1:18 PM | 0.0 | 56-57 | 96/98 | 56-57 (97c) | yes | +0.18 |
| 2026-12-04 | 59 | 59 | 3:54 PM | 0.16 | 58-59 | 91/92 | 58-59 (91.5c) | yes | +0.74 |
| 2026-12-05 | 66 | 66 | 3:23 PM | 0.35 | 65-66 | 87/91 | 65-66 (89c) | yes | +0.84 |
| 2026-12-06 | 53 | 53 | 11:59 PM | 0.23 | 53 or below | 50/51 | 53 or below (50.5c) | yes | +8.97 |
| 2026-12-07 | 67 | 67 | 11:00 AM | 0.65 | 66-67 | 99/100 | 66-67 (99.5c) | yes | no trade |
| 2026-12-08 | 49 | 49 | 3:43 PM | 0.0 | 49-50 | 97/98 | 49-50 (97.5c) | yes | +0.18 |
| 2026-12-09 | 52 | 51 | 3:37 PM | 0.0 | 52-53 | 6/7 | 50-51 (94c) | **no** | -10.59 |
| 2026-12-10 | 50 | 50 | 2:45 PM | 0.0 | 49-50 | 94/95 | 49-50 (94.5c) | yes | +0.46 |
| 2026-12-11 | 50 | 50 | 3:18 PM | 0.0 | 49-50 | 69/70 | 49-50 (69.5c) | yes | +3.99 |
| 2026-12-12 | 49 | 48 | 1:52 PM | 0.0 | 48-49 | 98/99 | 48-49 (98.5c) | yes | +0.09 |
| 2026-12-13 | 56 | 56 | 2:24 PM | 0.0 | 55-56 | 96/98 | 55-56 (97c) | yes | +0.18 |
| 2026-12-14 | 63 | 65 | 11:41 PM | 1.97 | 63-64 | 52/53 | 63-64 (52.5c) | **no** | -9.86 |
| 2026-12-15 | 65 | 65 | 3:03 AM | 0.4 | 64-65 | 96/97 | 64-65 (96.5c) | yes | +0.27 |
| 2026-12-16 | 57 | 57 | 12:11 AM | 0.11 | 57-58 | 83/88 | 57-58 (85.5c) | yes | +1.23 |
| 2026-12-17 | 44 | 44 | 2:47 PM | 0.0 | 43-44 | 97/98 | 43-44 (97.5c) | yes | +0.18 |
| 2026-12-21 | 52 | 52 | 3:14 PM | 0.0 | 51-52 | 85/90 | 51-52 (87.5c) | yes | +1.03 |
| 2026-12-22 | 46 | 47 | 3:40 PM | 0.0 | 45-46 | 73/79 | 45-46 (76c) | **no** | -9.62 |
| 2026-12-23 | 62 | 62 | 11:59 PM | 0.0 | 62-63 | 91/92 | 62-63 (91.5c) | yes | +0.74 |
| 2026-12-24 | 65 | 65 | 2:32 PM | 3.03 | 64-65 | 95/96 | 64-65 (95.5c) | yes | +0.37 |
| 2026-12-25 | 55 | 55 | 12:00 AM | 0.23 | 55-56 | 90/92 | 55-56 (91c) | yes | +0.74 |
| 2026-12-26 | 46 | 47 | 7:07 PM | 0.0 | 46-47 | 96/97 | 46-47 (96.5c) | yes | +0.27 |

**Totals:** 61 exact, 78 right buckets of 99, net -124.07.
