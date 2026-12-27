# Early-call backtest: night before and morning, as far back as Kalshi's prices go

## Rules, fixed 2026-12-27 before any price was compared with any outcome

**Decision times (UTC, target day D).** Prices are the closing bid/ask of the hourly candle.

| name | price candle ends | local | newest forecast allowed |
|---|---|---|---|
| night | D 02:00Z | 9 PM EST / 10 PM EDT the evening before | run time <= D 00:00Z |
| morning (**primary**) | D 13:00Z | 8 AM EST / 9 AM EDT | run time <= D 11:00Z |
| late morning | D 15:00Z | 10 AM EST / 11 AM EDT | run time <= D 13:00Z |

A run counts as available two hours after its run time (three for GFS/NAM MOS).

**Forecasts.** As-issued IEM archive for KNYC: NBM text (NBS daytime maximum `txn` and its spread
`xnd`), GFS MOS and NAM MOS maxima. No observations are used.

**Model.** Official CLI high regressed on the three maxima plus annual sine/cosine; spread from
training residuals scaled by `xnd`; bucket odds from the smoothed empirical standardized
residuals. Fitted only on days before D (expanding from 2021-01-01, refitted monthly).

**Blend (primary probability).** log-odds pooling of model and market, weights fitted only on
earlier Kalshi days (minimum 60), refitted monthly.

**Bets.** $10 per order. YES if p - ask - fee >= 5c; NO if (1-p) - (1-bid) - fee >= 5c. Price
paid between 3c and 97c, bid/ask spread at most 10c. Taker fee 7% x p x (1-p), rounded up.
Outcome is Kalshi's own result.

**Primary test:** morning, blend, 5c. **It passes only if** net P&L is positive with a
day-bootstrap 95% interval above zero **and** it stays positive when every order fills one hour
later at that hour's price. Everything else (other times, model alone, 10c) is secondary; with
this many variants a good-looking one is expected by chance.

# Results (run 2026-12-27)

**The primary test failed. No early-call version tested here is good enough to trade.**

1,965 days with prices, 2021-08-06 to 2026-12-26 (10,192 markets). The first 60 Kalshi days only
train the blend, leaving 1,876 morning days on which it could bet.

## Primary test: morning, blend, 5c

| | bets | days | won-lost | net on $10 bets | 95% interval |
|---|---|---|---|---|---|
| at the 13 UTC price | 341 | 297 | 172-169 | **-$174** (-5.1%) | -$565 to +$243 |
| filled an hour later | 335 | 292 | | **-$302** (-9.0%) | -$719 to +$131 |

By year: 2021 +36, 2022 -63, 2023 +52, 2024 -31, 2025 -75, 2026 -93. Fees were about $123 of the
loss, so before fees it was still about $50 down.

## Secondary versions (12 blend/model variants in all)

| | 5c net | 10c net |
|---|---|---|
| night, blend | +$346 (+7.3%), CI -283 to +1018 | +$597 (+30.5%), CI +147 to +1072 |
| morning, blend | -$174 (-5.1%) | -$90 (-10.5%) |
| late morning, blend | +$13 (+0.8%) | +$23 (+5.2%) |
| night, model alone | -$2,857 (-8.2%) | -$1,417 (-6.9%) |
| morning, model alone | -$2,278 (-7.7%) | -$2,188 (-11.1%) |
| late morning, model alone | -$2,353 (-7.4%) | -$1,331 (-5.8%) |

Always buying the favourite lost at every time: night -7.6%, morning -6.9%, late morning -10.0%.

**Night, blend, 10c is not evidence of a current edge.** All of its profit is from 2021-22
(+$647 on 148 bets). Since 2023 it is -$49 on 48 bets, and 2026 alone is -$81 on 13. A third of the
bets were in buckets with under 25 contracts traded in the previous two candles, and those supplied
$389 of the $597. It is one of 12 variants and was not the primary test.

## Right bucket, by day

Complete ladders with a real quote (spread <= 10c) in every bucket:

| | days | market favourite | blend | forecast model alone |
|---|---|---|---|---|
| night | 876 | 431 (49%) | 434 (50%) | 339 (39%) |
| morning | 759 | 442 (58%) | 450 (59%) | 323 (43%) |
| late morning | 819 | 503 (61%) | 504 (62%) | 346 (42%) |

Log loss per bucket (lower is better), model / market / blend: night .4329 / .3883 / .3877;
morning .3887 / .3170 / .3170; late .3831 / .2925 / .2931. The blend's fitted weights end near 0.2 on
the forecast and 1.0 on the market: public forecasts add almost nothing to the price.

## Checks

- Bucket results agree with the climate report on 10,163 of 10,165 comparable markets.
- The primary P&L recomputed independently from raw candles and climate-report highs: -$174.
- In a simulated world where the market's odds are exactly right, the primary rule loses in all four
  runs, as it should (`backtest.py --selftest N`). Two earlier self-tests were faulty (one shuffled
  outcomes, one forced a winner on partly quoted days) and were replaced; the real results were
  byte-identical throughout.
- A first day count included empty books (0c bid, 100c ask), which look like 50c favourites. It made
  the blend look clearly better than the market; with real quotes only, that disappears.

## Limits

Candles give the best bid/ask, not its size, so $10 fills are assumed. Today's fee formula is
applied to all years. Early years have fewer buckets and wider quotes. The forecast model uses no
overnight observations. This tests public model forecasts against the price, not every possible
early strategy.

Scripts are in `scripts/early_call/`, data in `backtest_datasets/early_call/`.
