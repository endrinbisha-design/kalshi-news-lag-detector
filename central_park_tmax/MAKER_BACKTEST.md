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
