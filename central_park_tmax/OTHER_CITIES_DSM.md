# DSM reaction speed in other cities: rules (written before any price was downloaded)

Written 2026-12-29. In New York, automated traders take nearly all the profit within half a second of the
Daily Summary Message (DSM) becoming public. This asks whether other cities react more slowly.

**Seen when this was written:** which cities Kalshi lists, their stations and DSM schedules. No price or
result for these messages.

## Cities (24, all US, settling on the same kind of climate report)
Atlanta, Austin, Boston, Chicago Midway, Dallas DFW, Denver, Houston Hobby, Las Vegas, Los Angeles,
Louisville, Miami, Minneapolis, New Orleans, Newark, Oklahoma City, Orlando, Philadelphia, Phoenix,
San Antonio, San Diego, San Francisco, Seattle, Trenton, Washington DCA. Dates: 2025-01-01 to 2026-12-27,
from each market's start.

## Which messages
Same-day DSMs with an "as of" time from noon to 7 PM local standard time, stamped within 45 minutes after it.
**Surprise:** the DSM maximum is higher than every hourly, special and 6-hour maximum already public for that
climate day at the stamp time. The bet is on the bucket holding the DSM maximum. At most one bet per city per
bucket per day, on the first such message.

## Main test (one): all cities together
Buy YES at the ask at the close of the one-minute candle ending **3 minutes after the stamp** (in New York the
message was public after 72-76 seconds on the day we timed it, and trading bursts came by about 136 seconds).
Ask 3-97c, spread at most 10c, quote at most 30 minutes old, $10 per bet, taker fee, held to settlement.

It passes only if all hold: (1) profit with a 95% interval above zero, resampling whole dates across cities
together; (2) profit when paying 1c more; (3) profit when filled 5 minutes after the stamp; (4) profit in
2026-07-01 to 2026-12-27 alone.

## Reported alongside (cannot rescue the main test)
- Each city alone. With 24 cities, one counts only if its **99.8%** interval is above zero.
- All DSM days rather than only surprise days, all cities together.
- The same bet 1, 2 and 10 minutes after the stamp. One and two minutes may be before the message is public,
  so they show speed, not a strategy.

A pass would lead to live recording of arrival times and sizes, not to trading.
