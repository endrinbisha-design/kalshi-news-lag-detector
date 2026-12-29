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

---

# Results (2026-12-29)

**The main test failed.** Condition 1 was not met: the interval includes zero. Conditions 2-4 were met.

| Test | Bets | Won | Average price | Profit on $10 bets | 95% interval |
|---|---|---|---|---|---|
| **Main: surprise days, 3 minutes after the stamp** | 1,441 | 87% | 84c | +$425 (+2.9%) | -$71 to +$967 |
| Paying 1c more | 1,441 | 87% | 85c | +$216 | -$248 to +$719 |
| Same bets filled at 5 minutes | 1,429 | 87% | 85c | +$190 | -$249 to +$654 |
| 2026-07-01 on | 575 | 85% | 84c | +$81 | -$280 to +$527 |
| All DSM days, 3 minutes | 2,840 | 84% | 81c | +$762 (+2.7%) | -$27 to +$1,608 |
| All DSM days, 5 minutes | 2,829 | 83% | 81c | +$842 (+3.0%) | +$22 to +$1,697 |

**By city (99.8% interval):** none of the cities with 30 or more bets is above zero. Newark (3 bets) and Seattle
(3) have intervals just above zero only because every bet won, so they carry no information. San Diego and
Trenton had no bets: the ask was already above 97c or the spread was over 10c.

**By minute, surprise days:** -1 +$8,791; 0 +$8,044; 1 +$6,309; 2 +$686; 3 +$425; 4 +$363; 5 +$441;
10 +$657 (interval +$14 to +$1,538). Prices up to about one minute are mostly from before the message is public.

**Exploratory: who gets the jump?** Every trade for a random 360 surprise messages whose ask was 90c or less two
minutes before. 231 had a burst (50+ contracts bought within 2 seconds), typically starting 60-80 seconds after
the stamp (Minneapolis and San Antonio about 110-130).

| Seconds after the burst began | Contracts | Average price | Profit after fee | 95% interval |
|---|---|---|---|---|
| 0-0.5 | 87,606 | 70c | +$13,836 | +$8,500 to +$19,860 |
| 0.5-2 | 20,234 | 74c | +$2,976 | +$1,269 to +$4,781 |
| 2-10 | 11,450 | 85c | +$192 | -$852 to +$1,115 |
| 10-60 | 34,195 | 65c | -$2,031 | -$15,969 to +$7,316 |

## Reading
- Automated traders react about as fast everywhere: 81% of the first ten seconds' profit goes to the first half
  second, and 99% to the first two seconds. The burst is found from the trades, so these rows describe the
  fastest traders' earnings, not what a newcomer would get.
- A small leftover of 2-3% may exist after three minutes. It is not proven, is about 30c per $10 bet before any
  slippage, and at the current pace would take several more years of bets to confirm. The 5- and 10-minute rows
  that clear zero were not the main test and cannot rescue it.
- Many airports also publish 5-minute readings that were not in the "already public" set, so some "surprises"
  were partly visible to others beforehand.

**Conclusion: closed.** No credible, executable edge from DSM speed in New York or the other 24 cities.

## Every variant looked at
The rows above, the per-city rows, price paths by minute, and the 360-message trade sample. Before scoring, a
first parser that read only messages with a printed header was replaced, because most cities' files lack one.
Checks on made-up results with no edge gave -$356, -$853 and -$892, as expected after fees and spread.
