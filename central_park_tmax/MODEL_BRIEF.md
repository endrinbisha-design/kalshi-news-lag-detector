# Brief for an outside reviewer: predicting Central Park's daily high and trading it on Kalshi

*Written 2026-12-27. Self-contained: you do not need the code. All results are backtests or logged
calls; no real-money trades are included in any P&L below.*

## What I want from you

I have a weather model that forecasts reasonably well but **does not beat the market**. Please:

1. Tell me what you think is wrong or missing in the approach.
2. Suggest new ideas, ranked by how likely they are to add information **the market price does not
   already contain**. For each: why the market would be slow or wrong, what data it needs, whether
   that data exists historically *as it was known at the time*, and the cheapest test that could
   kill the idea.
3. Say whether you think this market is worth pursuing at all, or whether another city, contract
   type, or role (for example posting limit orders instead of buying at the ask) is better.

Please don't re-suggest things listed under "Already tried" unless you can say what was wrong with
the test. A more accurate temperature forecast alone is not enough: it must improve on the price.

---

## 1. The problem

**Contract.** Kalshi's KXHIGHNY pays $1 if the high at NYC Central Park (station KNYC) falls in a
given bucket. A day usually has six: four 2°F-wide buckets (e.g. 46-47) and two open-ended tails.
Markets open the previous morning and trade until 11:59 PM Eastern.

**Settlement.** The whole-degree maximum in the National Weather Service Daily Climate Report (CLI).
- The report's day is midnight to midnight **standard time all year**, so during daylight saving it
  runs 1 AM to 1 AM on the clock.
- It uses a near-continuous sensor record, not the hourly readings. Rounding is half-up.
- The high can occur at any hour. Some days it is just after midnight or late in the evening.

**Cost.** Taker fee = 7% x price x (1 - price) per $1 contract (1.75c at 50c), plus the spread.
Median spread for buckets priced 10-90c: 1-2c in 2026, 3-4c in 2025, and 6-22c in 2023-24.

**Public information during the day (Eastern Standard Time)**

| Time | Information |
|---|---|
| Night before onward | NBM (National Blend of Models), GFS, NAM, HRRR and other forecasts, updated through the day |
| :51 each hour | One temperature reading, to 0.1°C, usually visible 1-3 minutes later |
| 12:51 PM | True maximum for the past 6 hours (covers about 7 AM-1 PM) |
| ~4:30 PM | Preliminary climate report: official high so far, as of about 4 PM |
| 6:51 PM | True maximum for the past 6 hours (about 1-7 PM) |
| After midnight | Final climate report, which settles the contract |

**The key measurement gap:** hourly readings miss short peaks between them. In warm-season
afternoons the true 6-hour maximum is a **median 0.98°F above** the hourly readings, and at least
1°F above on 50% of days. With 2°F buckets, that matters a lot.

---

## 2. The models

There are three separate pieces, not one.

### A. Full machine-learning forecast (built first; not what drives the daily call now)
- **Target:** the error of the NBM forecast, so prediction = NBM high + learned correction.
- **Method:** gradient-boosted trees (depth 4, learning rate 0.03, up to 600 rounds, early
  stopping), quantile models and out-of-sample residuals for the spread, then conversion to odds for
  each whole degree and bucket. Same-day forecasts can't go below the high already observed.
- **Inputs (about 65):** NBM high and temperatures every 3 hours; warming and cooling rates; hour of
  peak; cloud cover by part of day and a sunshine proxy; wind including onshore flow; rain amount and
  timing; recent rain (1/3/7/14 days); forecast differences between Central Park, JFK, LaGuardia,
  Newark, inland and harbor points; disagreement among NBM/HRRR/GFS; day of year; climate normal;
  recent anomalies (7/14/30 days); yesterday's high; and, same-day, the high so far, current
  temperature and warming rate.
- **Safeguards:** corrections shrink when inputs are unlike the training data or when the weather
  models agree with each other.
- **Main weakness:** only 184 training days (Aug 2024-Jan 2025). Evening-before average miss was
  1.71°F vs 2.20°F for raw NBM on 111 test days; after stricter validation it was 1.81°F. A
  4 PM version was 1.25°F.

### B. Early-call model (newest; about 2,000 test days)
- **Target:** official high. **Method:** linear regression on the latest NBM high, GFS minus NBM,
  NAM minus NBM and a yearly cycle; refitted monthly on earlier days only.
- **Odds:** the spread depends on NBM's own stated uncertainty, with the shape taken from past errors.
- **Blend with the market:** logistic regression on model log-odds and market log-odds, also fitted
  only on earlier days.
- **It uses no observations**, no HRRR, no ensembles, and no cloud, wind or rain inputs.

| 8 AM EST forecast | Days | Raw NBM miss | Model miss |
|---|---|---|---|
| All | 2,033 | 1.88°F | **1.75°F** |
| Winter | 477 | 2.22 | 1.90 |
| Spring | 460 | 2.31 | 2.06 |
| Summer | 550 | 1.68 | 1.76 |
| Fall | 546 | 1.42 | 1.34 |

Within 1°F: 40%. Within 2°F: 68%. The 2.5%-97.5% error range is -4.4 to +5.0°F. When NBM states an
uncertainty of 1/2/3/4°F, the average miss is 1.35/1.75/2.44/2.78°F, so its uncertainty is informative.
Night-before miss: 1.86°F vs 1.95°F for NBM.

### C. Afternoon call (what runs every day, at about 3 PM EST)
1. **Banked high:** the highest of the hourly readings since midnight and the 6-hour maximums that
   belong wholly to that day.
2. **Shape:** is the last reading above, equal to or below the one before it?
3. **Pool:** how much higher the official high ended up on past days with the same shape:

| Shape | Days | +0 | +1 | +2 | Other |
|---|---|---|---|---|---|
| Rising | 46 | 18 | 21 | 4 | 3 |
| Flat | 65 | 23 | 32 | 6 | 4 |
| Falling | 45 | 32 | 11 | 1 | 1 |
| All | 156 | 73 | 64 | 11 | 8 |

4. **Judgment:** an AI assistant combines the pool, sky and wind, the NWS hourly forecast and the
   market price into one whole-degree estimate. This step is not a fixed formula.

---

## 3. Results

### The afternoon call: accurate, but the price already knows
99 logged days, Sep 16-Dec 26, 2026:
- Exact degree 62%, within 1°F 94%, average miss 0.54°F, **right bucket 79%** (78 of 99).
- Buying $10 of that bucket at the 3 PM EST ask: 91 bets, 70 won, **-$124 on $875 (-14%)**. The
  average winner made $1.20 and the average loser lost $9.92, because the average ask on winners was 90c.
- The market's favorite was right on 77 of those 91 days. When we disagreed with it, we went **1-8**.

Fixed rules over about 120 days, $10 per bet:

| Rule | Bets | Net | Return |
|---|---|---|---|
| Buy the market favorite at 3 PM EST | 121 | -$32 | -3% |
| Buy YES when the pool says 10+ points underpriced | 68 | -$161 | -24% |
| Buy NO when the pool says 10+ points overpriced | 81 | -$148 | -18% |
| Buy the bucket named by the preliminary report | 73 | +$4 | +0.5% |

Every 95% interval includes zero. Brier score (lower is better): market **0.037**, pool 0.060.

### The early call: 1,965 days, Aug 2021-Dec 2026
Rules were fixed in advance: bet $10 only when a bucket looks 5c+ mispriced after fees.

| Decision time (EST) | Forecast + price, 5c | Forecast + price, 10c | Forecast alone, 5c | Always the favorite |
|---|---|---|---|---|
| 9 PM night before | +$346 (+7%), 472 bets | +$597 (+31%), 196 bets | -8% | -8% |
| **8 AM (main test)** | **-$174 (-5%), 341 bets** | -$90 (-11%), 85 bets | -8% | -7% |
| 10 AM | +$13 (+1%), 173 bets | +$23 (+5%), 45 bets | -7% | -10% |

- **The main test failed** (95% interval -$565 to +$243).
- **The +31% result is not trusted.** All its profit is from 2021-22; since 2023 it lost $49 on 48
  bets. About two-thirds came from thinly traded buckets, and it is one of 12 variants.
- **Picking the right bucket at 8 AM** (759 days with real quotes): market 58%, blend 59%, model 43%.
- **Log loss per bucket at 8 AM:** model 0.389, market 0.317, blend 0.317.
- **Fitted blend weights:** about 0.2 on the forecast and 1.0 on the market.

### How good is the market?
- Its 8 AM prices are close to calibrated: 14c buckets won 15%, 25c won 24%, 44c won 42%, 54c won
  58%, 75c won 71%.
- It absorbs the 12:51 PM six-hour maximum within about a minute or two of release, in the one case
  watched live.
- Volume in 2026 averages roughly 300-900 contracts per bucket per hour overnight and 1,500-2,500
  from 8 AM to noon EST.

### Official-source reliability (148 days, how often it equals the final high)
- Morning 6-hour maximum: 30%
- Afternoon 6-hour maximum: 79%
- Preliminary climate report: 85% (106 of 125)
- Highest of all same-day 6-hour maximums: 91%

---

## 4. Already tried, and what happened

| Idea | Result |
|---|---|
| Machine learning on top of GFS statistical forecasts, 9 years | NYC 2.29°F vs 2.30°F raw: no gain. More features helped; fancier fitting did not |
| 30-day rolling bias correction | Helps Phoenix and Las Vegas; almost nothing in NYC |
| Other ways to model the spread (EMOS, quantile regression) | Did not beat a simple Gaussian |
| Night-before sea-breeze risk model | Weak: AUC 0.61. Flags riskier days but does not reduce the miss |
| HRRR afternoon shape as a sign of a forecast bust | No skill (AUC 0.37-0.51) |
| Matching today's temperature curve to similar past days | Worse than simple climatology |
| Betting right after the 12:51 PM six-hour maximum | The certain-win version never triggered in 62 days; others were noise |
| Probability recalibration on real prices, 3 cities | Fixed calibration, and the apparent +8% return fell to +1% |
| Remaining-rise model using hour, drop from peak and warming rate | Better forecast in every year tested (about 5% better Brier); not shown to beat the price |
| Predicting the official report number directly, not hourly readings | Large gain: miss 1.06 to 0.73°F for 1-6 PM Eastern decisions |
| Blending that report model with the price | Brier 0.141 vs 0.145 for the market on only 33 days; interval includes zero |
| Different blend weights for rising, falling or stalled days | No better than one weight |
| Shorter rolling windows for the afternoon pool | Worse |

**Pattern so far:** better forecasts keep improving accuracy, and the price keeps already having it.
Large disagreements with the market have usually been our error.

---

## 5. Not yet tested

- **Posting limit orders** instead of paying the ask. Queue position and being filled only when wrong
  are the obvious problems, and historical fill data is limited to trades and hourly quotes.
- **The open-ended buckets** or combinations of buckets as their own strategy.
- **Trading price changes** before settlement, rather than holding to the end.
- **Reaction speed** to a new forecast run or the preliminary report, using minute-level prices.
- **Overnight and morning observations** in the early model: temperature vs forecast, cloud, dew
  point, wind, upwind stations, satellite, weather balloons.
- **Full ensembles** (GEFS, ECMWF, NBM percentiles) and newer AI weather models.
- **One- or five-minute station data** to close the hourly-reading gap.
- **Unusual days:** highs just after midnight or in the evening, fronts, sea breezes, sensor problems.
- **The daily low market**, and other cities at real prices beyond a 68-day, 3-city test.

## 6. Data available

- Kalshi: every NYC high market since Aug 2021 (10,192 buckets), hourly bid/ask from 6 PM EST the
  night before to noon; afternoon prices for 130 days in 2026. One-minute candles and individual
  trades can be downloaded. We have no historical order-book depth.
- Forecasts as issued: NBM, GFS and NAM station forecasts since 2021; HRRR, GFS, GEFS and NBM grids
  from NOAA's public archives.
- Central Park hourly observations since 2019, 6-hour maximums, official reports, and nearby stations.
- Python, free public data and a modest budget. No paid feeds, and no co-located servers.

## 7. Known weaknesses

- Backtests assume a $10 order fills at the hourly closing ask. Real depth is unknown.
- Older prices are much less liquid than 2025-26, so older profits may not have been obtainable.
- The afternoon record is a single season, and several rules have been tried on the same days.
- The pool uses few inputs and small samples.
- The ML model (A) was trained on 184 days and scored against a slightly different official dataset.
- Models A, B and C were never combined into one system tested end to end.

## 8. Standard for accepting a new idea

1. Uses only information available at the decision time, including publication delay.
2. Rule written down before looking at results; every variant tried is counted.
3. Beats the **market price** on log loss or Brier, not just the old model.
4. Profitable after fees at the ask, with a 95% interval (resampled by day) above zero.
5. Still profitable when filled later, and in the liquid 2025-26 period.
6. Then at least 60 days of paper trading before any real money.
