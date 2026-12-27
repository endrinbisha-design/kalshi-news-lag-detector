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
