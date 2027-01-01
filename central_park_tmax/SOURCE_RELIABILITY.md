# Which source actually tells you the settlement, and when

Measured over the 58 consecutive logged KNYC days, 2026-08-01 → 09-27
(`track_record/call_log.jsonl`). **Every number below is produced by
`scripts/source_reliability.py`** — re-derived from the METAR archive on each run, never
incremented by hand. Re-run it after adding a day and paste the output; do not edit the
figures in place. As of 2026-09-17 that includes the bucket *prices* and the net P&L, which
had been typed in by hand and were wrong; the script now pulls each 17:00 candle itself and
imports `kalshi_taker_fee` rather than restating the formula.

Figures quoted **as of a particular day** — the 09-15 and 09-16 gap distributions in the
quantisation section — are deliberately frozen at what was known when the call was made,
and should not be refreshed. Everything else tracks the latest run.

This document exists because on 09-11 I claimed the preliminary CLI had beaten the
six-hour group and that "the ordering is reversed." **Tested across all 153 days, that is
wrong.** The groups are settlement-grade and the preliminary is not.

## Clock labels after DST ends (2026-11-01)

Every time label in this document and in `scripts/source_reliability.py` is **EDT-equivalent
(UTC−4) by construction**, and stays that way after the switch to EST. That is deliberate:

* The six-hour groups are fixed in UTC (ending 06, 12, 18, 00 Z). Their keys `"02"`, `"08"`,
  `"14"` and the snapshot key `"15:51"` (= 19:51 Z) are UTC-fixed; relabelling them in EST
  would shift every key by an hour and break every pool built since 08-01.
* The CLI day is LST, which is UTC−5 all year. `date(UTC−4 − 1 h)` *is* `date(UTC−5)`, so
  the LST-day assignment is already correct in both seasons.

What does change in November: the "15:51" read is **2:51 PM EST** on the wall clock, the
pools' 3:51 PM advance call therefore happens at the 2:51 PM EST ob, and the preliminary's
"as of 4 PM" cutoff moves from 20 Z to **21 Z**, one hour later relative to the groups. A
post-cutoff maximum (the source of every +2 preliminary miss) needs an hour longer to slip
past it, so the preliminary's error distribution may tighten in winter; treat Nov+ as a new
sample before pooling it.

## The scoreboard

| source | available | matches settlement |
|---|---|---|
| morning group (8 AM–2 PM) | 1:51 PM | 49/153 — **32 %** |
| preliminary CLI | ~4:31–5:14 PM ‡ | 111/130 — **85 %** |
| afternoon group (2 PM–8 PM) | 7:51 PM | 122/153 — **80 %** † |
| **max of ALL same-day groups** | **7:51 PM** | **140/153 — 92 %** |

‡ **Not always.** On 2026-09-28 the preliminary was issued at **9:41 PM**, absent from
both api.weather.gov and IEM AFOS through 5:47 PM — a real absence, not a feed miss. It
still carried "VALID TODAY AS OF 0400 PM" and still counts as a preliminary. Anything that
assumes the preliminary is in hand by ~5:15 PM now has one counterexample in 46; 09-29's was back at 4:43 PM.

† **That 84 % is partly a free ride — see "The afternoon group is not always an
independent measurement" below.** On the 21 days where it repeats the morning group it
scores 19/21; on the other 74 it scores 60/74 = 81 %. **The partition behind those two
numbers is itself known to be wrong in at least one case, so treat 78 % as indicative
rather than measured.**

**That last row says "all same-day groups" for a reason, and the wording is a correction.**
It originally read "max of both groups" and was computed from the morning and afternoon
groups only. 2026-09-14 broke it: an overnight-max day settling at 75, where morning
(73.04) and afternoon (73.94) both round to 74, while the **2 AM–8 AM group reads 75.02**
and was never consulted. Across the 153 days, daytime-only would miss **seventeen** — 08-27, 09-14, 10-13, 10-17,
10-27, 11-06 (the 02-08 group alone read the 70 set at 1:06 AM LST), 11-13 (see below), 11-22 (a late-evening high, see below) and 11-24 (a first-LST-hour 51 in no group) 11-26 (a late-evening 52, see below) 11-27 (a pre-sunrise 57 in the 02-08 group only) 12-06 (a late-evening 53 at 11:59 PM LST, the preliminary 50 superseded) 12-14 (a late-evening 65 at 11:41 PM LST, the preliminary 62 superseded) 12-15 (a pre-sunrise 65 at 3:03 AM LST in the 02-08 group only) and 12-16 (a first-LST-hour 57 in no group) and 12-20 (a 9:26 PM LST 44, the preliminary 43 superseded) and 12-25 (a 12:00 AM LST 55 in no group, 20 F above the afternoon) — where all-same-day-groups misses twelve. 10-13's maximum is in the 20-02 group, which spans
midnight local and is excluded by construction (see the 10-13 section). 10-17's is in **no group at all**:
it was set at 12:08 AM LST, in the minutes before the 02-08 window opens (see the 10-17 section). 10-27's is the same family: 61 at 12:27 AM LST, in no group (see the 10-27 section). The 98 % was under-specified, not wrong; two
of three available groups were going in, and no earlier day in the run stressed it.

Read the timing column before the accuracy column; these are not competing at the same
hour.

* **At 4:40 PM the preliminary is the best thing available** — 78 % against the morning
  group's 41 %. That much of the 09-11 observation survives.
* **Waiting until 7:51 PM beats it decisively.** Max of all same-day groups is 98 %. The claim that
  the preliminary supersedes the group was generalised from a single favourable day and
  does not hold.
* The one failure of max-of-all-same-day-groups is **2026-08-27**, the sensor-contamination day
  where a 9-minute spike during heavy rain entered the group and the CLI's QC rejected it
  (group 81, settled 77). That remains the only day in 69 where a group was wrong and the
  CLI right — so it is one exception, not a pattern, but it is the reason the 98 % is not
  100 %.

## The preliminary's error was a two-point distribution until 2026-09-20

**This section's headline claim is now falsified, and the falsification is the most
important thing in this document.** For twenty-seven consecutive days the error was +0 or
+1 with *nothing* elsewhere, and this section said so in bold: "Never negative. Never +2."
Day twenty-eight was a +2.

| settled − preliminary | days | share |
|---|---|---|
| **+0 °F** | 60 | **83 %** |
| **+1 °F** | 9 | **12 %** |
| **+2 °F** | **3** | **4 %** |
| negative | **0** | **0 %** |

The nine misses are 08-03, 08-17, 08-25, 08-30, 09-01, 09-03, 09-06, 09-13 (all +1),
**09-20 (+2)**, **10-13 (+2)** and **10-16 (+2)**. All three +2s are maxima set after the preliminary's 4 PM cutoff (7:23 PM, 9:50 PM, 5:57 PM). The never-negative direction still holds at 72/72 — **but see the minimum
section below, which shows what that record does and does not protect against.**

**The +2 is a different mechanism, not a bigger version of the +1.** On 09-20 the
preliminary read 67 at 2:59 PM and the day settled at 69 **with the maximum at 7:23 PM** —
three hours and twenty-three minutes past the 4 PM validity cutoff. It was a wet, overcast
evening with rain clearing and the trace sat flat at 68.0 °F from 5:51 PM to 9:51 PM. The
eight +1 days were all cases of a max slightly exceeding a pre-cutoff value; this was the
preliminary measuring a different part of the day altogether. **Rain-clearing evenings with
warm advection are their own mode, and autumn produces more of them, not fewer.**

The split has read 63/37, 65/35, 62/38, 64/36, 65/35, 67/33, 68/32, 69/31, 70/30, 68/29/4
then **69/28/3** across eleven successive days, and has since drifted to **78/20/2** (46 preliminaries, through 10-08). Quote it from the script, never from memory — and
note that the thing which had "held across all nine" was exactly the thing that broke.

**Read this as a lesson about the shape of the claim, not just the numbers.** A
zero-mass-elsewhere result on a few dozen days is a statement that something is
*impossible*, which is far stronger than the data can carry. The honest-limits section
below predicted this in writing before it happened. The prediction was right and the
headline was still stated in bold. Distributions with hard walls should be written as
"not observed in n days" and never as "never".

So the preliminary gives a **one-sided distribution over the preliminary and the two
integers above it**, known at ~4:40 PM:

```
P(settle = preliminary)     ≈ 0.80
P(settle = preliminary + 1) ≈ 0.15
P(settle = preliminary + 2) ≈ 0.05     <- 3 days in 72 (09-20, 10-13, 10-16), all post-cutoff maxima
P(settle < preliminary)     ≈ 0        (0/72, but see the caveat below)
```

The never-below half rests on a mechanism — the preliminary can only be *beaten* by what
happens after its cutoff — so it is better supported than the upper tail, whose shape is
one observation deep beyond +1. **That mechanism is about the weather, and it does not
cover the instrument**; 09-22 showed the minimum going the forbidden way purely because the
final's QC removed a bad reading. The same could happen to a maximum. See below.

**This is still worth more than the rules built on top of it.** `SEASONAL_TRANSITION.md` documents
two rules (trace shape, 72 %; the mechanism, whose tally is now withdrawn as unmeasured —
it was scored on the snapshot feed, which cannot see the excursion it asks about) that try
to predict *which* of these two outcomes occurs, and an agreement band quoted at 84 % on
19 days. (Neither rule reasons about
anything but the afternoon, so on an overnight-max day like 09-14 both are simply mute.)
All three are attempts to
collapse a distribution that is already sharp into a point call — and all three are worse
than 100 %, so collapsing it loses information rather than adding any. For a market quoted
in whole-degree buckets the split had an obvious reading — when both integers sit inside one
bucket the bucket looked ~certain, and when they straddle a boundary the split *is* the
price. **The +2 damages the first half of that structurally, not marginally**; the next
section works out why, and what the market charges anyway.

## "Directly usable": the count was wrong, the conclusion survives

**Corrected 2026-09-16, and the error was mine.** This section previously reported that
only 4 days in 22 gave a genuine narrow-bucket certainty, and concluded that the split is
worthless because "the cases where it delivers certainty are mostly cases that were already
certain." Both the number and the reason were wrong.

The cause: `scripts/source_reliability.py` hardcoded **August's** strike ladder (`<=81` …
`>=90`) and applied it to every day. **The KXHIGHNY ladder re-centres daily.** On a cool
September day the open-ended bucket is `<=69`, not `<=81`, so a preliminary of 72–79 sat in
a normal 2-wide bucket while the script filed it under the wide one. That misclassified
**11 of 23 days** and inflated the open-ended count from 7 to 16. The script also assumed
2-wide buckets always pair `[even, even+1]`; the real ladders include `83-84` and `78-79`,
so even the parity was wrong. The script now looks the ladder up per day.

Against real ladders:

| | days | result |
|---|---|---|
| both integers in one bucket | 41/72 (57 %) | bucket correct **40/41** — first miss 10-13 |
| …of which the open-ended bucket | **12** | certainty is nearly free |
| …**genuine 2-wide bucket** | **29** | **29/29 correct** |
| integers straddle a boundary | 31/72 (43 %) | majority side won **29/31** |

So the split flags a genuine narrow-bucket on **29 days in 72 — not 4 — and was right on
all twenty-nine.** The straddle days went 29/31 to the majority side, not 2/4.

**But "near-certainty" was the wrong word, and 09-20's +2 shows why it was structurally
wrong rather than just optimistic.** A 2-wide bucket `[lo, lo+1]` can only contain both
`prelim` and `prelim+1` if `prelim == lo`. That forces `prelim+2 == lo+2`, which is
**always outside the bucket**. So a +2 error breaks *every* genuine-2-wide day, without
exception — the 14/14 record held only because no +2 had yet occurred. The right way to
state it is:

```
P(narrow bucket correct) ≈ 1 − P(+2) ≈ 0.97     (not "~certain")
```

against a market that charges 98.9 ¢. **That inverts the conclusion of this section from
"a real edge too small to trade" to "no edge at all, and possibly negative."** The 14/14 is
still 14/14; it is the forward-looking claim that changes, and it changes from
marginally-positive to marginally-negative. 09-20's own preliminary sat in the open-ended
`<=70` bucket, where +2 is harmless, which is the only reason the record is intact.

**And it is still not tradeable, for the other reason.** Pricing those twenty-six buckets from
the 17:00 candle on the day (now derived by the script, see below):

```
08-01  86-87  100c     08-21  79-80  100c     08-22  77-78   97c
08-23  80-81   96c     09-03  83-84   96c     09-04  84-85  100c
09-06  75-76   98c     09-11  79-80  100c     09-13  78-79   97c
09-15  72-73  100c     09-16  77-78  100c     09-17  82-83  100c
09-18  80-81  100c     09-19  69-70   99c     09-21  72-73  100c
09-23  67-68  100c     09-24  66-67   98c     09-25  69-70  100c
10-02  83-84   98c     10-03  70-71   99c     10-05  68-69  100c
10-15  64-65  100c     10-17  62-63  100c     10-19  62-63   99c
10-20  67-68   99c     10-22  67-68  100c     10-23  59-60   99c
10-25  64-65   99c     11-03  68-69  100c
11-04  72-73  100c     11-07  61-62  100c
11-11  63-64  100c     11-12  61-62  100c
11-13  52-53   97c (WRONG)
11-14  46-47   60c     11-15  49-50   97c
11-17  57-58  100c   11-18  64-65  100c
11-20  68-69  100c   11-24  51-52   99c
11-27  57-58  100c
```

40/41 correct (09-27's preliminary sat in an open-ended bucket, so it is not in this list; the one miss is 11-13, whose preliminary read 52 but whose final CLI read 47, and Kalshi has not settled that market, so it flips to correct if Kalshi settles on 52),
mean ask **98.2 ¢**, twenty-four of them at exactly 100 ¢. Net **−0.2 % per bet**,
−$0.84 on forty-one $10 stakes, before any slippage or depth check. That is `EDGE_DECAY.md`
again — the same wall `PRELIM_FALLING` hit at exactly $1.00, a whisker below zero
instead of on it (the 11-13 miss alone takes the +2.5 % to −0.2 %).

**Corrected 2026-09-17: this block used to be typed in by hand, and the net was wrong.**
It read "+1.1 %, +$1.13 on ten $10 stakes". Recomputed with the canonical
`kalshi_taker_fee`, those same ten days give **+$1.52** — 09-16, bought at 100 ¢,
contributes exactly nothing — so the hand figure understated the (still negligible) edge by
a third. Both the prices and the net are now produced by
`scripts/source_reliability.py`, which imports the fee function rather than retyping it —
the first draft of that code reimplemented the formula from memory, ceiled per contract
instead of per order and divided by 100 once too often, understating the fee about
thirtyfold. Sixth instance in this project of a number that was written down instead of
computed.

**And computed is not the same as correct — 2026-10-03.** The script's candle fetch caught
every exception and reported it as "no 17:00 candle", so on one run Kalshi's HTTP 429 rate
limit quietly removed 09-16 and 09-17 from the sample (n = 18 instead of 20) while the
output looked perfectly normal. The candles exist and price at 100 ¢. The fetch now retries,
pauses between calls, and raises if a non-404 error persists, so a failed fetch stops the
run instead of shrinking the denominator.

**And Kalshi forgets — 2026-10-08.** The settled-markets endpoint serves only about two
months of KXHIGHNY history: on 10-08 the 08-01 event returned no markets at all, and the
script reported "1 days skipped: real Kalshi ladder unavailable" — true, but it meant every
ladder- and price-based tally here had quietly become a rolling window losing its oldest
day daily. Ladders and 17:00 asks are now cached in `track_record/kalshi_ladders.json` and
`track_record/kalshi_ask_1700.json`; the cache only adds days. 08-01 was reconstructed from
this script's own earlier output (bucket 86-87 at 100 ¢) and is a *partial* ladder — only
the preliminary's bucket is known.

The honest summary: the two-point distribution is real, sharper than previously credited,
and identifies a single-bucket outcome on 71 % of days, of which 14 are genuine 2-wide. The
market charges 98.9 ¢ and the forward-looking hit rate is about 1 − P(+2) ≈ 97 %, so the
trade is not merely too small — it is **negative in expectation**. The measurement is sound;
the edge was an artefact of a wall that has since fallen.

## The afternoon group is not always an independent measurement

**Found 2026-09-17, by being wrong about something small.** The advance note that day
predicted the 2 PM–8 PM group would come in near 80–81, well under the morning group's
82.04. It came in at **exactly 82.04** — while every `:51` snapshot inside its own window
read 78.98 or lower, on a trace that fell monotonically from a 12:55 PM peak. No reading in
the window can produce that number.

It is not a one-off. Across the 49 days:

| | days |
|---|---|
| afternoon group **exactly equals** the morning group | **39/153** — upper bound |
| …and also exceeds every snapshot inside its own window | **16** |

Twelve exact ties, each landing precisely on the morning maximum, looked far more
consistent with **a value being carried forward** than with twelve independent brief
excursions that each recover the morning peak to the tenth of a degree.

### That inference was too quick, and 09-18 falsified it within a day

**Exact equality is not sufficient, because a double-topped day produces both symptoms
honestly.** On 09-18 the afternoon group read 26.7 °C, exactly the morning group, and
exceeded every snapshot in its own window (max 26.1 °C) — so the detector above flagged it
as carried forward. It was not: **the CLI times the peak at 2:16 PM, inside the 2 PM–8 PM
window.** The day genuinely touched 26.7 twice.

The discriminator is therefore the **CLI peak time**, not the equality:

| day | morning grp | afternoon grp | CLI peak | verdict |
|---|---|---|---|---|
| 09-17 | 27.8 | 27.8 | **12:55 PM** — outside the window | carried forward |
| 09-18 | 26.7 | 26.7 | **2:16 PM** — inside the window | genuine double top |

Consequences, stated plainly:

* **14/49 is an upper bound on carry-forward, not a measurement of it.** At least one of
  those days is genuine.
* **The 13/13 vs 27/35 split rests on that wrong partition**, so 77 % is indicative only.
* The repair works **forward only**. `actual_high_time_lst` exists from 09-16; the NWS CLI
  archive retains about a week, so August and early September can never be classified. The
  script now reports the three-way split (carried / genuine / unknown) rather than a single
  count, and it currently reads **2 / 2 / 10** after the 2026-11-01 LST correction below (10-01 added a carried-forward case whose CLI peak time, 1:03 PM, agrees with the obs).

**Corrected 2026-09-27.** That three-way split was originally computed over *all* days where
the afternoon group equals the morning group. It should only cover the days that show the
symptom needing explanation — the group exceeding every snapshot in its own window. A day
whose afternoon group equals the morning group *and* equals a snapshot inside the afternoon
window is a benign coincidence: the maximum simply sits on the 2 PM boundary, as on 09-26,
where the 2:51 PM snapshot is itself 60.98. Classifying those inflated the carried-forward
count. The split now runs over the 12 suspicious days only, and of those exactly two have a
recorded peak time, because `actual_high_time_lst` begins on 09-16.

This possibility was written down on 09-18 *before* the evening data arrived, which is the
only reason it was tested rather than quietly absorbed into the duplicate count.

### Correction, 2026-11-01: the "wrong peak times" were my unit error — CLI times are LST

**The CLI reports peak times in local *standard* time (UTC−5 all year). Every snapshot and
six-hour-window label in this project is UTC−4, so a CLI time must be moved forward one hour
before it is compared with them.** The comparisons in the "strikes" below did not do that: a
CLI "2:51 PM" was set against the 2:51 PM ob, when it is the 3:51 PM ob (the :51 METAR in
LST is the :51 METAR an hour later in the labels). The test that settles it, run on every
logged day with a recorded peak time and a testable window (`actual_high_time_lst` + 1 h
falls in the 02-08, 08-14 or 14-20 window, and that window's group rounds to the settled
high):

| assumption | testable days | consistent |
|---|---|---|
| CLI time used as-is (what the strikes did) | 43 | 40 (93 %) — misses 09-21, 10-10, 10-23 |
| CLI time + 1 h (LST → label) | 42 | **42 (100 %)** |

So: 09-21 (both products "1:00 PM") is 2:00 PM in labels, the start of the afternoon window
whose group read 72; 10-08 (both "2:51 PM") is the **3:51 PM ob, which read 73**; 10-10 ("1:58
PM") is 2:58 PM, inside the window whose group read 69; 10-02's preliminary "1:49 PM" is
2:49 PM and its final "4:14 PM" is 5:14 PM, both inside the 83 group's window. None was
impossible. **What survives:** on eleven days the preliminary and final give *different*
times for an unchanged value (09-19, 10-02, 10-09, 10-18 to 10-21, 10-24, 10-25, 10-29,
10-31); with the plateaus that mark these days (the same value at several consecutive obs) the
likely explanation is that the two products choose different readings among ties, not that
either is wrong. The carried-forward / genuine-double-top classifier in
`scripts/source_reliability.py` now applies the +1 h and reads **2 carried / 2 genuine / 10
unknown**. The sweeping claim two paragraphs down, that "every field in the CLI except the max
and min values has proved unreliable", is withdrawn for the peak time (issuance time and the
preliminary's occasional +2 miss stand).

The original text follows, kept for the record. Read its "impossible" verdicts through this
correction.

**[RETRACTED] The discriminator is downgraded to suggestive, because the CLI peak time is not just
imprecise — it can be flatly wrong.** Five strikes by 10-10:

* **09-19**: the time moved from 2:11 PM to 3:24 PM between the preliminary and the final —
  73 minutes — while the value stayed 69.
* **09-21**: *both* products report **1:00 PM**, and that is impossible on their own
  evidence. 1:00 PM lies inside the morning group's window, where the maximum was
  21.7 °C = 71.06 °F, a full degree below the 72 the same product reports. The afternoon
  group read 22.2 °C, so the real peak fell after 2 PM. The CLI mis-timed its own maximum
  by more than an hour, consistently, in both products.
* **10-02**: the preliminary timed the 83 at **1:49 PM**, inside the 8 AM–2 PM window whose
  group read 81 (27.2 °C) — impossible. The final moved it to **4:14 PM**, which the
  2–8 PM group (83) supports. Value right, time wrong by nearly two and a half hours.
* **10-08**: *both* products time the 73 at **2:51 PM**, when the 2:51 PM hourly ob read
  71 (21.7 °C). The only 73 on file is the 3:51 PM ob. Impossible on their own evidence.
* **10-09** (not impossible, but inconsistent): the preliminary timed the 70 at **2:59 PM**,
  the final at **3:30 PM**. Both are possible on the hourly evidence (14:51 = 70,
  15:51 = 69), but they cannot both be right.
* **10-18** (inconsistent, like 10-09): the preliminary timed the 57 at **2:59 PM** and the
  final at **4:00 PM**. Both are possible (56 at 14:51 and 15:51, 55 at 16:51).
* **10-19**: the preliminary timed the 62 at **2:57 PM**, when the 2:51 PM ob read 61, and
  the final at **3:43 PM**. That is the third disagreement in eleven days.
* **10-20**: 2:55 PM (preliminary) vs **3:12 PM** (final). That makes four in twelve days.
* **10-21**: 2:50 PM (preliminary) vs **3:15 PM** (final). Five.
* **10-24**: 2:55 PM (preliminary) vs **3:56 PM** (final), an hour apart; both possible
  (60 at 14:51, 15:51 and 16:51). Six.
* **10-25**: 2:59 PM (preliminary) vs **3:19 PM** (final). Seven.
* **10-10**: *both* products time the 69 at **1:58 PM**, inside the 8 AM–2 PM window whose
  group read 68 (20.0 °C). The 69 is the 2–8 PM group (20.6 °C). Impossible on their own
  evidence.

**A field that can be wrong by over an hour cannot decide which side of a 2 PM boundary a
peak fell on**, which is exactly what the carried-forward-versus-double-top test asks of it.
So the carried / genuine / unknown split the script prints is *indicative only* and must not
be quoted as a measurement. Reading it from the final product does not help when both
products carry the same wrong time.

The broader observation, worth stating once: **every field in the CLI except the max and min
values has now proved unreliable** — issuance time varies over 4:31–5:14 PM (and once, 09-28, 9:41 PM), peak time can
be wrong by hours, and the preliminary's own value can miss by up to +2. The values settle
the market and are the only part that has earned trust.

**What this does and does not damage:**

* **`max of ALL same-day groups` is unaffected.** A carried-forward value is still a true
  maximum for that day, so feeding it in cannot push the estimate above the real max. The
  98 % stands exactly as measured.
* **The afternoon group's standalone 83 % is partly a free ride.** On the 13 duplicate days
  it scores **13/13** — unsurprising, since it is repeating a figure that was already the
  day's max. On the other 35 days it scores **27/35 = 77 %**. Quote 77 % when asking how
  good the afternoon group is *as a measurement*.
* **Anything inferring afternoon *behaviour* from the afternoon group is contaminated** —
  including the gap distribution behind the 09-16 call. That was checked rather than
  assumed. Excluding duplicates the distribution is **34/35 = 97 %** and the
  0.0-to-+0.5 °C wall is intact, and the nine shape-matched days behind the 09-16 call
  contain **zero** duplicates. The call survives; the statistic needed the audit regardless.

The general lesson is the one this project keeps relearning in new costume: **three
six-hour groups were being treated as three independent measurements when on roughly a
quarter of days two of them are one measurement reported twice.** `scripts/source_reliability.py`
now prints the duplicate share on every run.

## The minimum is NOT simply the mirror image — falsified 2026-09-22

**This section used to say the preliminary minimum is "never positive, but as far as
−4 °F". On 09-22 it was +4.** Preliminary 55 at 4:25 AM; final **59** at 5:00 AM.

**And it was not the weather.** The hourly stream sits flat at 59.0 °F from 3:51 AM
straight through 8:51 AM — nothing in it supports a 55. The preliminary carried a spurious
sub-hourly reading four degrees below a flat trace, and the final's QC removed it. That is
the **second documented QC rejection**, after 08-27 where a rain-driven nine-minute spike
inflated a six-hour group and the CLI threw it out.

### Why this matters for the maximum, which is the number that settles the market

Both one-sided claims in this document rest on the same mechanism: *a preliminary can only
be beaten by what happens after its cutoff*, so a max can only be too low and a min only
too high. **That argument is about meteorology. QC rejection is a separate channel, and it
runs in either direction.**

| channel | affects max | affects min | covered by the mechanism argument? |
|---|---|---|---|
| late warming / cooling after the 4 PM cutoff | too low | too high | **yes** |
| QC removing a spurious reading between products | **could go either way** | **did, +4 on 09-22** | **no** |

So the maximum's 30/30 never-negative record is protected by physics against late warming
and by **nothing at all** against a spurious high being deleted between the preliminary and
the final. 08-27 establishes that spurious highs occur at this station. The record is real;
the *guarantee* people would read into it is not. Quote it as "not observed in 30 days".

The rest of this section — the magnitudes, the radiational-cooling mode — still stands for
the weather channel, and is retained below.

## The minimum's weather channel: still the mirror image, and far worse

Every cutoff finding in this project has been about the maximum. The 4 PM validity cutoff
truncates the **minimum** window identically, so the same mechanism should apply with the
sign flipped. Measured on the nine days where both products were captured while still in
the NWS archive (it retains about a week, so this is all that can be checked):

| | error (final − preliminary) | bound |
|---|---|---|
| **maximum** | +0 on 9 days, +1 on 1 | not yet observed negative; worst **+1 °F** |
| **minimum** | 0 on 6 days, −3 on 1, −4 on 2, **+4 on 1** | **no longer one-sided** |

The weather channel is one-sided in the direction the cutoff predicts — the preliminary can only be
*beaten* by what happens after 4 PM, so its max can only be too low and its min only too
high. **But the magnitudes are not comparable.** A late max can exceed the 4 PM value by a
fraction of a degree; a clear evening can drop several degrees below the morning minimum.
Both miss days did exactly that:

```
09-11   min 70 at 10:27 AM  →  67 at 11:59 PM   (−3)
09-14   min 67 at  7:36 AM  →  63 at 11:20 PM   (−4)
09-18   min 73 at  8:04 AM  →  69 at 11:59 PM   (−4)
```

On all three, the true minimum arrived within an hour of midnight. **The fourth miss,
09-22, is not in this list because it is not a weather event** — it is the QC rejection
described at the top of this section, and it went the other way (+4). So the preliminary minimum is
**materially less trustworthy than the preliminary maximum**, and the two-point
distribution above does *not* transfer to it — a min needs a wider, one-sided spread of at
least four degrees.

**09-18 added a third miss, and it went to the −4 °F bound again.** A clear, calm evening
after a 26.7 °C afternoon: the preliminary's 73 at 8:04 AM was beaten by 69 at 11:59 PM.
That is consistent with the mechanism rather than reassuring about it — a preliminary
minimum only breaks when the sky is clear and radiational cooling runs past 11 PM, so most
days read zero and the failures are large when they come. A mean error is a useless summary
of a distribution shaped like that. Three misses in nineteen days, all in September, is
also the first direct evidence for the autumn projection below rather than an argument for
it.

This should get worse, not better, through autumn: the failure mode is hard radiational
cooling after dark, which is exactly what shorter days and drier air produce.

### 09-19: I forecast a fourth miss, said it would break the −4 bound, and was wrong

Worth recording in full because the prediction was explicit, staked in advance, and failed.
At 4:56 PM on 09-19, with the preliminary minimum at 63 °F and the 3:51 PM observation
reading 20.0 °C under CLR/FEW045, light winds, dewpoint 11.7 °C and rising pressure, I
called the final minimum at **58 °F (range 56–61), set near midnight** — and noted that at
−5 this would break the −4 °F bound in the table above.

**The final minimum was 63 °F at 7:51 AM. Error zero. The bound survives untouched.**

The cause is identifiable and it is not subtle: **cloud arrived within the hour and shut
the cooling down.**

```
15:51  FEW045   <- the observation the call was based on
16:51  OVC037
18:51  BKN035
22:51  OVC120
23:51  FEW045 SCT070 OVC110      temperature bottomed at 64.94 °F, never near 63
```

All three recorded misses had clear skies **through the night**. I substituted a 4 PM sky
for an overnight sky, which is a forecast this project has no instrument for.

**The generalisable point is the boundary of the method.** The maximum calls work because
they are claims about a *quantised, already-banked measurement* — the day's max is largely
in the bag by 4 PM and the remaining uncertainty is lattice arithmetic. This was a claim
about the weather eight hours out, dressed in the same confident format. The 09-16 entry
warns about exactly this in the opposite direction, where a correct answer arrived with a
false story attached; here the story and the answer failed together. **The preliminary
minimum's reliability is conditional on overnight cloud cover, and that condition is not
observable at 4 PM.** Until there is a cloud forecast in the pipeline, the honest position
on any given night's minimum is no position. Relevant if a
low-temperature market is ever priced from a preliminary CLI.

**n = 10, and six of those ten are not reproducible.** This table is the one place in
this document that is *not* script-derived. `prelim_low_f` only started being recorded on
09-15, so the log can independently confirm **three** days — 09-15 and 09-16 at zero error,
**09-18 at −4** and **09-22 at +4** — the two most consequential rows in the table are both
log-derived, which is the whole reason the field was added. The other six come
from a one-off reading of the NWS archive, which has since rolled over; those products are
gone and no re-derivation is possible. So the older half of this table remains a
**hand-carried counter**, the precise failure mode the rest of this document exists to
eliminate, retained only because the evidence is unrecoverable rather than merely
uncomputed. Treat the six old days as an anecdote with a direction; the three logged days
are real. The direction is unambiguous and the
magnitudes are large enough to matter, but eight days cannot pin the spread. Going forward, `prelim_low_f` should be recorded
alongside `prelim_high_f` so this can be re-derived rather than re-discovered — the
evidence expires in about a week. That field is now recorded daily, and from 09-16 the
peak and trough *times* are recorded too (`prelim_high_time_lst`, `actual_high_time_lst`),
which is what the minimum question actually turns on — both misses above were identified by
their timestamps, not their values. A year from now this table should be entirely
log-derived; today it is four-tenths so, and the logged rows are already the ones
carrying the findings.

## Quantisation beats modelling near a rounding boundary

> **Corrected 2026-09-30 — the "lattice" is whole degrees Fahrenheit, and the wall below
> was never a finding.** All **1591** KNYC hourly snapshots and six-hour groups from 08-01
> to 09-29 lie within 0.1 °F of a whole degree. The ASOS reports temperature in whole °F;
> the METAR's tenths-of-°C `T` group is that integer converted, which is why every value
> looks like 71.96 or 73.04. So:
>
> * "Nothing between 0.00 and 0.90 °F" / "nothing between +0.0 and +0.5 °C" is the step
>   from +0 °F to +1 °F. +0.5/+0.6 °C is +1 °F, +1.1/+1.2 is +2 °F, +1.6/+1.7 is +3 °F.
>   It is a property of the instrument and **cannot** be falsified by any afternoon.
> * From 09-15 to 09-29 this document and the daily calls named "a group landing in the
>   gap" as a falsifier and counted each non-occurrence as a survival. **Those eight
>   survivals carry no evidential weight** and should not be cited.
> * The rounding-boundary arithmetic ("0.44 °F below 71.5") was ceremony: the reported
>   value already is the integer that settles, barring CLI QC.
>
> What is **not** affected: every excess distribution below (they are just integer-°F
> steps), the equal/below/above conditioning, and max-of-groups. Those were always counts
> of whole-degree outcomes. The section is left as written, because the reasoning that
> got here is part of the record, but read every "lattice" as "whole °F".

The single most useful result of the run, from 2026-09-15. Three consecutive `:51`
snapshots read 71.06 °F and the day looked finished; the banked value sat **0.44 °F** below
the 71.5 rounding boundary. The gap cannot take an arbitrary value — observations are
reported in 0.1 °C, so it lands on multiples of 0.18 °F, and across the 46 days logged
**as of that morning** the afternoon-group gap distribution was:

```
0.00 ×6    0.90 ×15    1.08 ×10    1.98 ×12    2.16 ×1    3.96 ×1
```

**Nothing exists between 0.00 and 0.90.** So the outcome was strictly binary — gap 0 →
settle 71, gap ≥ 0.90 → settle 72 — with no third possibility, and 39 of 45 prior days sat
on the favourable side. Called **72 at 87 %**; the afternoon group arrived at 71.96, a gap
of exactly **+0.90**, the modal value.

Two other methods were tried first on that day and both failed:

| method | call | outcome |
|---|---|---|
| `models/post_peak` | 70–71 at 75 % raw, 55 % calibrated | wrong |
| base rate on "rising through 13:51" | 74+ at 24 % | wrong — vanished once conditioned on the flat 14:51 |
| **gap quantisation** | **72 at 87 %** | **right** |

The lesson is not that the model is bad but that **the two failures were attempts to fit
the atmosphere while the winner was a statement about the instrument.** Whenever the banked
max lands within 0.44 °F of a `.5` boundary, the meteorology is nearly irrelevant: the
question reduces to whether the gap is zero, which is a 13 % event. That is checkable in
one line and does not decay with the season.

The market held 72–73 at 80–85 ¢ (~82 %) throughout, against the 87 % above — fairly
priced, and no trade was warranted.

### 2026-09-16 repeated it, against a market that was not fairly priced

The next day gave the same setup a cleaner test. At 3:51 PM the morning group and the
3:51 snapshot were *exactly equal* at 75.92 °F (24.4 °C) — 0.58 °F below the 76.5 boundary,
so 24.5, 24.6 and 24.7 all settle 76 and only 24.8 reaches 77. Conditioning on the 3:51
snapshot rather than the final one (the statistic the 4 PM decision actually needs), the
afternoon group's excess over it across 46 days ran:

```
+0.0 ×1   +0.5 ×13   +0.6 ×7   +1.1 ×10   +1.2 ×3
+1.6 ×1   +1.7 ×6    +2.2 ×2   +2.3 ×2    +2.8 ×1     (°C)
```

Again nothing between 0.0 and +0.5, so P(≥ +0.4 °C) = **45/46**. The single exception
(09-10) is a day where the 3:51 snapshot was already *above* the morning group and was
itself the window max — structurally not the 09-16 case. On the nine days whose shape
matched (3:51 exactly equal to the morning group), the excess ran +0.5 ×5, +0.6 ×2,
+1.1 ×2, and **all nine map into the 77-78 bucket**. Called **77-78 at 82 %**.

Settled 77. The afternoon group read 25.0 °C = 77.00 °F, an excess of +0.6 °C — the second
most common value in the matched subset.

**The market was a coin flip on exactly that lattice question** and it was wrong: the 3:00
PM candle had 75-76 at 47 ¢ against 77-78 at 51 ¢, every other strike at a penny. By 4:00
PM, 77-78 was 86/92 and 75-76 had collapsed to 7/8. So unlike 09-15, the 82 % was *not*
already in the price — the board was reading the whole-degree value of the visible snapshot
("76 is banked, coin flip on one more") while the quantised sub-hourly gap made ≥ 24.8 °C
near-certain. **Two for two, and the one instance where the method disagreed with the
market, the method was right.**

**But the reasoning attached to it was wrong, and that is the part to remember.** The
advance note described the trace as still rising with the peak likely 3–4 PM, and asked
whether the afternoon *would* add ≥ 0.4 °C. It already had — the peak was **2:32 PM at 77**,
eighty minutes earlier, and it appeared in **no `:51` snapshot at all**, sitting 1.1 °C
above the 2:51 PM reading. The statistic does not care where inside the window the
excursion falls, so the 82 % stands untouched; the narrative was simply false. A story that
rides along with a correct answer is the easiest thing in this project to promote by
accident into a finding. See `SEASONAL_TRANSITION.md` for the consequence — the mechanism
rule asks a question about the continuous trace and is answered with the snapshot lattice,
so its tally is withdrawn as unmeasured rather than 77 %.

## Do not score a 4 PM call against a 3 PM quote — found 2026-09-24

**Every market comparison recorded in this project between 09-22 and 09-24 was measured
across an information gap that flattered me, and the first honest measurement reversed the
verdict.**

Kalshi's candlestick `end_period_ts` is the **end** of the period. So at 3:54 PM the newest
*complete* 60-minute candle is the one ending **15:00 local** — covering 2 PM to 3 PM. The
3:51 observation reaches the wire around 3:53 PM. **No complete candle at call time contains
it.** An advance call built on the 3:51 reading is therefore being compared against a market
that has not seen the 3:51 reading.

09-24 demonstrates the size of the effect. The same three strikes, an hour apart:

| strike | candle ending 3 PM | candle ending 4 PM | my 3:57 PM call |
|---|---|---|---|
| 65 or below | 19 / 21 | **0 / 1** | 0 % |
| 66-67 | 74 / 75 | **86 / 87** | 66 % |
| 68-69 | 4 / 6 | **12 / 13** | 33 % |

`65 or below` collapses from 19 ¢ to 0 ¢ across exactly the boundary where the 3:51
observation lands. That quote was never a mispricing; it was a price that had not yet seen
the datum which killed it.

**And on the fair comparison the market won.** Against the stale candle, 33 % on 68-69
looked like a 27-point edge over 6 ¢. Against the candle sharing my information it is 33 %
against 12–13 %, and the day settled 66. That was not an edge in the tail, it was
overweighting the tail.

**What this retires.** The 09-19 entry claimed "two for two on divergences". Re-scored
honestly, only two days had a genuine same-information disagreement: **09-16, where the
morning group was public at 1:51 PM and inside the 2–3 PM candle and the market still
priced 51 ¢ against my 82 % — that one stands** — and **09-24, which I lost.** One for two
on n = 2, which is the nothing it always was. The 09-22 and 09-23 "divergences" hinged on
the 3:51 snapshot and are latency artifacts.

Every decision not to trade was still correct. But the reason given at the time — that the
confidence intervals overlapped — was the wrong reason. The right one is that there was no
basis for believing the market wrong at all.

**Rule.** Score a 3:5x PM call against the candle **ending 16:00 local**, and label it as
incomplete at call time. Better still, do not read an advance call's edge off any candle:
by construction the market has one observation less than the call does.

**09-29, scored under that rule: lost, and the first loss from the low-probability side.**
I put 71-72 at ~15 % against the 16:00-ending candle's 5/6 ¢ (the 15:00 candle was 5/7, so
the 3:51 ob barely moved it — a genuine same-information disagreement). Settled 70. The
15 % came from a below-and-falling pool whose every hit was an August day, carried into a
late-September overcast afternoon at more than half strength because the September 0/4
was "too small to use". It was too small to use as a number; it was not too small to say
the August mass was the wrong reference class. When a pool's positive mass sits entirely
in one month, split it by month *before* shading, and let a same-season zero pull toward
the market rather than splitting the difference.

**09-30: lost again, from the other side, on the largest divergence of the run.** Equal
shape, three hourly reads of 72 from 1:51 to 3:51 PM on a clear, dry, calm afternoon. The
equal subset (consistent across August and September, so no reference-class problem this
time) put 72-73 at ~87 % and 74-75 at ~13 %; the 16:00 candle, which had the third 72, sat
at 65/67 ¢ and 32/33 ¢. **Settled 74.** The continuous trace reached 73 at 2:45 PM and 74
at 3:31 PM while the 2:51 and 3:51 obs both read 72, and the 4:51 ob read 73 — the
"plateau" was the hourly feed sampling the dips of a trace still rising after a morning
that climbed 2 °F an hour. I also declined to shade the +2 tail up on the grounds that
wet days carry the fatter tail; this was a dry day.

**The same-information record is now two wins, three losses** — 09-16 W, 09-24 L, 09-25 W,
09-29 L, 09-30 L — with the last two lost from opposite sides. The conditional pools have
been good at point estimates on quiet days. They have **not** shown that they beat the
market when the market disagrees. Until that record turns, a divergence is a reason to
doubt the pool, not an edge.

**10-07: lost again, from the high-tail side, and this time the disagreement should not
have been called one.** Above-and-flat day; the same-season pool put 66-67 at ~25-33 %,
shading halfway toward the market gave ~21 %, the 16:00 candle had 13/14 ¢. Settled 65 —
the pool's mode, so the point estimate was exact — but on the bucket that split us the
market's weight was the better one. **Record: 09-16 W, 09-24 L, 09-25 W, 09-29 L, 09-30 L,
10-07 L — two wins, four losses.** In every loss the market's *tail* weight beat mine,
from both directions. The shading rule is the wrong instrument: with pools of n = 9-18 the
sampling error on a tail share is ±10-15 points, so a 7-point gap like 10-07's is inside
the pool's own noise. **Revised rule: on tail buckets, take the market's number unless the
pool disagrees by more than its own standard error; only that counts as a divergence.**
Under that rule 10-07 would have been recorded as agreement.

**10-08: lost again — the largest gap yet, and the decisive one.** A +2 °F jump into the
3:51 PM ob (71 → 73) under 18-20 kt gusts, after a trace flat at 71-72 since noon. The
"rising at 3:51" pool said a +0 finish was only ~13-25 % likely and put 74-75 at ~72 %; the
16:00 candle, which had the jump, still held 72-73 at ~80 %. Settled 73: the 3:51 read was
the afternoon peak, a gust-mixed spike. The pool defines "rising" as 15:51 > 14:51 and
cannot tell a spike from a trend; the market evidently could.

**Record: 2 wins, 5 losses**, with the market right from both sides at every gap size from 7
to 60 points. **Change of practice from 10-09:** the bucket probabilities in each advance
call are the market's own (16:00 candle mid) unless there is a specific piece of evidence
the market demonstrably has not priced — a SPECI or six-hour group that has not yet
reached the board. Pool-based disagreements are still recorded, for the record, but are no
longer scored as calls. The pools keep their real job: point estimates and the shape of the
outcome distribution, where they have been exact on most quiet days.

**10-09, the first day under the new practice:** the 15:00 candle put 71-72 at ~63 % while
the pool (below and falling, 14:51 already at the morning group's 70) put 69-70 at ~70 %.
That candle predated the 3:51 ob. Once the 3:51 drop to 69 reached the board, the 16:00
candle flipped to 69-70 at ~66 %, which is within a few points of the pool. That makes it
agreement, not a divergence. Settled 70. The point estimate was exact and the record is
unchanged. This is the 09-24 rule doing its job: a quote from before the ob is not the same
information.

**10-10:** the same shape again, one degree lower (morning group 68, 14:51 = 68,
15:51 = 67). The market and the pool agreed on 68-69 at ~95-99 %. It settled 69: the
afternoon group came in at +1, so the point estimate (68) was off by one while the bucket
was right. The exact-analog pool goes from 6/6 to **6/7 at +0**. Like the claims that
broke on 09-20 and 09-27, "never" becomes "rarely".

**10-12:** the same shape a third time in four days (morning group 69, 14:51 = 69,
15:51 = 68). Again the 15:00 candle (71-72 at ~33 %) came before the 3:51 ob, and the
16:00 candle moved to the pool's view (69-70 at ~91 %). It settled 70, +1 again.
**Exact analog: 6/8 at +0, and both +1s came in the last three days.** For a point
estimate on this shape, carry +0/+1 at about 70/30 rather than treating +0 as certain.
The 2-wide bucket has held both outcomes every time.

## 10-13: the maximum came at 9:50 PM, and nothing at 3:51 PM pointed to it

The same below-and-falling shape a fourth time (morning group 69, 14:51 = 69,
15:51 = 68). The pool and the 16:00 candle agreed on "70 or below" at ~90 %. The
preliminary said 69. **It settled 71, at 9:50 PM.**

After cooling to 66 by 7:51 PM on a clear, calm evening, the trace climbed 4–5 °F *after
dark* on a freshening SW wind (VRB04G19KT by 01:51 EDT): warm advection and mixing, not
diurnal heating. The 20:00–02:00 EDT six-hour group read 21.7 °C = 71.

* **The CLI day ends at 01:00 EDT** (midnight LST). So 8 PM to 1 AM is live for
  settlement on every day, and the 00:51 EDT ob belongs to the *previous* calendar day.
* **The afternoon-shape pools cannot see this.** They model what happens to the afternoon
  peak, and this maximum was not an afternoon peak.
* **The scoreboard's "max of all same-day groups" excludes the 20–02 group by
  construction**, because it spans midnight local. 10-13 is therefore a scoreboard miss
  alongside 08-27 and 09-14.
* **Every +2 preliminary miss (09-20, 10-13, and 10-16 since) is a maximum set after the
  4 PM cutoff.** No maximum set before the cutoff has ever beaten the preliminary by more than +1.
* **First miss in the "both integers in one bucket" row: 31/32.** The open-ended bucket
  `70 or below` held both 69 and 70 and still lost, because the outcome was neither.
* **Tooling gap:** the routine trace printed only to 19:51 local (a UTC-day bound), so the
  evening rise was invisible until the morning log. The trace must cover the full LST day.

The market was wrong too (~90 % on 70 or below). That is the point: it is the same
information blind spot for both, not a pricing error.

**10-15: right number, wrong reason.** A post-frontal day with four hourly reads in a row at
62 from 1:51 to 4:51 PM. I called 64 from a supposed 01:00 EDT carryover: the 00:51 EDT ob
was 64 on a falling trace, nine minutes before the CLI day began. Instead, both CLI products
and the 2–8 PM group (17.8 °C) put the 64 at **2:05 PM**, a +2 excursion between flat
hourly reads on a calm, clear afternoon. Equal-and-flat Sep/Oct days are now +2 on 3 of 10.
The carryover mechanism is real but went unverified (one-minute data was unavailable). It
should not have been given as the reason.

**10-17: the LST-midnight carryover, confirmed.** A cold post-frontal day, flat at 50–52.
The 00:51 EDT ob read 63 and was falling about 5 °F an hour (01:51 = 58). The CLI day
begins at 01:00 EDT. Both CLI products put the maximum at **62, 12:08 AM LST** (01:08 EDT),
eight minutes into the day. **No hourly ob and no six-hour group in the calendar day reads
62.** The 02–08 group opens an hour too late, and the 20–02 group belongs mostly to the
previous day. The settlement lived only in the continuous record at the very start of the
day. That is a fourth scoreboard miss, by a new mechanism.
**Rule:** when the 00:51 EDT ob is above every later reading in the LST day, the call is the
interpolated 01:00–01:05 EDT value, not the banked max. The market priced exactly this:
~89 % on 62–63.

**Disagreements since the 10-09 change of practice** (recorded, not scored):

| date | pool | market (16:00) | settled | right |
|---|---|---|---|---|
| 10-14 | 78-79 ~28 % | ~13 % | 77 | market |
| 10-19 | 64-65 ~25 % | ~3 % | 62 | market |
| 10-21 | 63-64 ~27 % | ~7 % | 62 | market |
| 10-22 | 67-68 ~78 % | ~38 % | 67 | **pool** |
| 10-26 | 70-71 ~25 % | ~12 % | 69 | market |
| 10-28 | 62-63 ~73 % | ~36 % | 61 | market |
| 10-29 | 67-68 ~69 % | ~44 % | 66 | market |
| 11-02 | 67-68 ~25 % | ~5 % | 66 | market |
| 11-03 | 66-67 ~38 % | ~7.5 % | 68 | market |
| 11-04 | 72-73 ~32 % | ~19 % | 72 | **pool** |
| 11-05 | 72-73 ~23 % | ~13.5 % | 72 | **pool** |
| 11-06 | 69-70 ~63 % | ~90 % | 70 | market |
| 11-08 | 60- ~78 % | ~92 % | 60 | market |
| 11-09 | 57-58 ~68 % | ~90 % | 58 | market |
| 11-10 | 63-64 ~65 % | ~18.5 % | 62 | market |
| 11-11 | 63-64 ~78 % | ~89.5 % | 63 | market |
| 11-15 | 49-50 ~75 % | ~88 % | 49 | market |
| 11-17 | 57-58 ~62 % | ~75 % | 57 | market |
| 11-18 | 64-65 ~67 % | ~92.5 % | 64 | market |
| 11-19 | 63-64 ~29.5 % | ~71.5 % | 64 | market |
| 11-20 | 68-69 ~73.5 % | ~98 % | 68 | market |
| 11-21 | 64-65 ~69 % | ~90 % | 65 | market |
| 11-23 | 68-69 ~70 % | ~96.5 % | 69 | market |
| 11-24 | 51-52 ~27 % | ~68.5 % | 51 | market |
| 11-27 | 57-58 ~87 % | ~99.5 % | 57 | market |
| 11-30 | 57-58 ~84 % | ~96 % | 58 | market |
| 12-01 | 48-49 ~35 % | ~81 % | 49 | market |
| 12-02 | 48-49 ~35 % | ~87.5 % | 49 | market |
| 12-03 | 56-57 ~73-80 % | ~97 % | 57 | market |
| 12-04 | 58-59 ~32-60 % | ~91.5 % | 59 | market |
| 12-08 | 49-50 ~74-80 % | ~97.5 % | 49 | market |
| 12-09 | 52-53 ~80 % | 50-51 ~94 % | 51 | market |
| 12-10 | 51-52 ~77 % | 49-50 ~95 % | 50 | market |
| 12-12 | 48-49 ~78 % | ~98.5 % | 48 | market |
| 12-13 | 55-56 ~83 % | ~97 % | 56 | market |
| 12-14 | 61-62 ~80 % | ~18 % (63+ ~79 %) | 65 | market's side (mode missed; not counted) |
| 12-21 | 51-52 ~17 % | ~87.5 % | 52 | market |
| 12-22 | 45-46 ~33 % | ~83 % | 47 | pool (bucket 47-48 ~64 % vs the market ~16 %) |
| 12-27 | 46-47 ~35 % | ~91 % | 47 | market |

Five of the eight market wins (the pool has four wins, 10-22, 11-04, 11-05 and 12-22; 11-06, 11-08, 11-09, 11-10, 11-11, 11-15, 11-17, 11-18, 11-19, 11-20, 11-21, 11-23, 11-24, 11-27, 11-30, 12-01, 12-02, 12-03, 12-04, 12-08, 12-09, 12-10, 12-12, 12-13, 12-21 and 12-27 made it thirty-four market wins) were cases of the pool putting too much weight on a **+2 tail**; the other three (10-28, 10-29, 11-03) were on the +0 / +1 side.
The pool's first win was the market putting too little weight on the **ordinary +1
excursion** between flat hourly reads on a clear, calm afternoon (10-15, 10-18, 10-21 and
10-22 all did it). Those are different claims and are tracked separately. The practice
stands.

10-23 (above & flat, clear, banked 58) is not in the table: pool and market both put ~80 %
on 59-60, and it settled 59 — the +1 excursion again (afternoon group 15.0 C). The market
priced the +1 correctly one day after under-weighting it.

10-24 (above & flat, clear, calm, banked 60) is not in the table either, but it is the
first **+0** on a dry, flat October afternoon: pool ~80 % and market ~90 % on 61-62,
settled 60 (afternoon group 15.6 C = the snapshots). Three equal hourly reads in a row
(14:51, 15:51, 16:51) under dead-calm wind — a plateau, not a peak hidden between
snapshots. One case; worth checking whether a three-snapshot plateau is the +0 signature.

10-25 (above & flat, banked 63, two equal snapshots then 62 at 16:51) went back to +1
(afternoon group 17.8 C = 64), consistent with that idea. The 15:00 candle carried a ~17 %
+3 tail that collapsed to ~2.5 % once 15:51 printed 63, so the 16:00 candle remains the
one to record.

10-26 (above & **rising**, banked 68) was the fourth market win: the pool leaned on the
October rising mode and put ~25 % on 70-71, the market ~12 %, and it settled 69. October
rising shapes are now n=7 {+0 x3, +1 x3, +2 x1}, so the +2 tail there is ~14 % — the 25 %
came from pooling August and September. Trim the +2 for late October on rising shapes as
already done for flat ones. `CALL_STRATEGY_BACKTEST.md` makes the same point from prices:
the shape-only pool is worse than the market on Brier and log-loss.

**10-27: the first LST hour hid a +1, for the second time.** I called 60 (bucket 60-61, priced
97.5 %); it settled **61 at 12:27 AM LST** — 1:27 AM EDT, the first hour of the LST day. No
hourly ob or six-hour group records that hour: the 02-08 group starts at 02:00 EDT and the
20-02 group's max (64) was the 10-26 evening. The hourly neighbours were 60 (00:51 EDT, which
belongs to 10-26) and 59 (01:51), so the :51 feed implied a floor of 60 and the true value
was 61. The bucket was right; the point estimate missed by one for a reason only the
5-minute data can see. This is the second case after 10-17 (62 at 12:08 AM LST), and it is the
reason **max of all same-day groups fell to 84/88 = 95 % on 10-27 (85/89 = 96 % after 10-28)**, with four misses: 08-27 (sensor
spike, group too high), 10-13 (20-02 group excluded), 10-17 and 10-27 (first LST hour).
Working rule: on a cool-down day that starts warm, treat the floor as "the larger of the
00:51 and 01:51 obs, possibly +1". I also mis-read the 00:51 ob (60) as 61 in the advance
note; read the day's first trace lines directly rather than from memory.

**10-28: the market won on the +0 / +1 side, and a pattern worth testing.** Above & flat,
banked 61, a sharp warm-up (59 at 13:51 → 61 at 14:51 → 61 at 15:51). The pool, built from
seven earlier above-and-flat days {+0 ×2, +1 ×5}, put ~73 % on 62-63; the market put ~64 % on
60-61; it settled **61 (+0)**. Until now the market's wins were the pool over-weighting a +2
tail and the pool's one win was the market under-weighting +1; 10-28 breaks that, so the
asymmetry is not a rule. The above-and-flat pool is now n=8 {+0 ×3, +1 ×5}.

*Hypothesis, n=4, not a rule:* after a **≥2 °F jump into the 14:51 ob followed by a flat
15:51**, the day settles +0 more often (10-06 +0, 10-24 +0, 10-28 +0, 10-22 +1) than after a
0–1 °F rise into 14:51 (+0 in 5 of 20, Sep+Oct). The jump may already have spent the
afternoon's remaining rise. It is recorded here so the next jump-then-flat day is a clean
forward test; until then the pool does not use it.

**10-29: a second +0 / +1 loss in a row, and a tested non-fix.** Above & rising, banked 66.
Pool ~69 % on 67-68, market ~44 %; settled **66 (+0)**. The jump-then-flat hypothesis did not
apply (no ≥2 °F jump into 14:51), so it is neither confirmed nor refuted. Since 10-24 the
non-artifact afternoons went +0, +1, +1, +0, +0 against a pool that expects ~+1, which looks
like seasonal drift. The obvious fix, a **rolling** pool, was tested on 2026-10-30 and is
worse, not better (Brier 0.060 / 0.064 / 0.063 for 30 / 21 / 14 days against 0.057 expanding
and 0.036 for the market; see `CALL_STRATEGY_BACKTEST.md`). No change to the daily pool.

**10-30: a morning-peak day, and the cleanest rule in the file.** The 08-14 group read
21.1 C = 70 F, a degree above every hourly read (69), and the afternoon only cooled (65 at
15:51). Pool ~97 %, market ~99.5 %, settled **70 (+0)**, peak 12:04 PM in both products. The
rule "morning group ≥ 3 °F above the 15:51 read on a falling afternoon → settles at the
banked value" is now **13 of 13** on valid days (two July rows with bad data excluded). On
such days the call is mechanical from the 1:51 PM group; the real work is afternoon-peak days.

**10-31: the third +0 in four afternoon-peak days on this shape.** Above & flat, banked 58;
pool 59-60 ~65 %, market (16:00 candle) 59-60 ~55.5 %, settled **58 (+0)**. Afternoon-peak
days since 10-24 (excluding 10-27 first-hour and 10-30 morning-peak): +0, +1, +1, +0, +0, +0
— four of six at +0 against a pool that expects ~30 %. Above & flat is n=9 {+0 ×4, +1 ×5}.
The 15:00 candle was again stale (priced before the 15:51 print); only the 16:00 candle is a
valid comparison. The final's peak time (4:51 PM LST) is the 17:51-label ob — the unit point
in the 2026-11-01 correction above.

**11-01: the first day after DST ended, and the pre-registered jump-then-flat test failed.**
Above & flat, banked 58, with a ≥2 °F jump into 14:51 (56 → 58) then flat — exactly the setup
of the 10-28 hypothesis, which I wrote down *before* the outcome as "expect +0". It settled
**59 (+1)**. The hypothesis is now n=5, {+0 ×3, +1 ×2}: 3 of 5, no better than the
above-and-flat base rate (+0 in 4 of 10). It is shelved, not a rule. The bucket call was still
right (59-or-below, priced ~91.5 %) because +0 and +1 share a bucket on that ladder. DST
notes from the first EST day: the preliminary was issued at **21:42 UTC** (4:42 PM EST), an
hour later in UTC than the 20:3x it used to land; its max (59 at 2:30 PM LST) already equalled
the final. The 15:00-label candle was again stale (60-61 at 20.5 %, halved to 6.5 % once
15:51 printed). November onward is a new sample for the preliminary's error distribution.

**11-02: a true advance call, an exact point estimate, and the market's fifth +2-tail win.**
Equal & flat, banked 65; the 19:51 UTC firing arrived on time, so this was a genuine advance
call. Pool ~25 % on 67-68, market ~5 %; settled **66 (+1)** -> 65-66, my point estimate
exactly. Equal & flat is n=13 {+0 ×2, +1 ×8, +2 ×3}, and none of the last three equal-and-flat
days (10-18, 10-21, 11-02) went +2. The preliminary landed at 21:32 UTC (4:32 PM EST) with the
final value already in it. The minimum was 43 at 12:54 AM LST, in the first hour of the day and
below the 45 on the 01:51 hourly: the first-LST-hour blind spot hides minima as well as maxima.

**11-03: the market was right in the direction the pool did not expect.** Above & flat, banked
67 at the *top* of the 66-67 bucket, so the ladder boundary split +0 (66-67) from +1/+2
(68-69). The pool, built from ten above-and-flat days {+0 ×4, +1 ×6}, put ~60 % on 68-69; the
market ~89 %; it settled **68 (+1)**, my point estimate exactly. On 10-28, 10-29 and 10-31 the
market said +0 where the pool said +1 and won; today it said +1 harder than the pool and won
again. The market is simply the sharper estimator in both directions, as the 71-day backtest
said (Brier 0.036 vs 0.057); the pool's value is the point estimate, which was exact on 8 of
the last 14 days. Above & flat is now n=11 {+0 ×4, +1 ×7} with no +2.


**11-04: a between-obs peak, and the pool's second win.** Below & falling, banked 71 at the *top* of
the 70-71 bucket (13:51 label), 69 at 15:51. The pool, from ~27 below-and-falling days {+0 ×18,
+1 ×7, +2 ×1}, put ~32 % on 72-73; the market ~19 %. It settled **72**, one above my point
estimate of 71: the CLI peak was **1:24 PM LST = 14:24 label**, between the 13:51 (71) and 14:51
(70) obs, so the hourly feed never printed it; the 7:51 PM group (22.2 C = 71.96 F) did. The
preliminary (issued 4:41 PM EST) already said 72 at 1:24 PM. One day does not undo the backtest
(market Brier 0.036 vs pool 0.057) but it is the second time the market under-weighted a +1 on a
falling afternoon. Hypothesis, not a rule: a 1 °F slide into 14:51 off a banked top-of-bucket
value may mean the peak sat between obs. Below & falling is now n=28 {+0 ×18, +1 ×8, +2 ×1}.

**11-05: the same +1 again, and a late peak the preliminary could not see.** Below & flat, banked 71
(the 11:20 SPECI; hourly max 70) at the *top* of the 70-71 bucket. The below&flat pool (n=11 {+0 ×9,
+1 ×2}) put ~23 % on 72-73, the market ~13.5 %; the broader all-flat pool (n=39) ~61 %. It settled
**72** at **6:15 PM LST = 19:15 label**, between the 18:51 (71) and 19:51 (70) obs, hours after the
4:35 PM preliminary (71 at 3:06 PM) — the preliminary missed by +1, the 7:51 PM group (22.2 C =
71.96 F) did not. Two days running (11-04, 11-05) a banked 71 at the top of 70-71 became 72; the pool
beat the market on both. Two days is not a rule. Below & flat is now n=12 {+0 ×9, +1 ×3}.

**11-06: a wet, falling afternoon cannot add anything — and the 02-08 group alone saw the high.** Banked
70 (the 02-08 group, 21.1 C) at the *top* of 69-70, with 15:51 at 62 and falling in steady rain. The plain
below&falling pool said ~63 % on 69-70 (it is built on days that can still climb); the market ~90 %; my
judgement ~90 %. It settled **70 at 1:06 AM LST = 02:06 label**, between the 01:51 ob (69) and the 02:31
SPECI (67): the hourly feed's best was 69, the afternoon group 66, the 8 AM-2 PM group 68 — only the
02-08 group got it. Point estimate exact. The first-LST-hour check (00:51 = 68, 01:51 = 69) was right to flag
the 20-02 group's 71 and right that it did not bite. Gap-to-bank >= 5 with a falling shape is now n=8
{-1 ×1, +0 ×6, +4 ×1 (10-17)}: a candidate, not adopted.

**11-07: a front day, a free boundary, and everyone agreed.** Cold front behind NW gusts to 22 kt; the
day's high was its own 11:51 label ob (61, 16.1 C), with 15:51 at 56 and falling. Banked 61 sat at the
*bottom* of 61-62, so +0 and +1 both landed in the bucket — the opposite of 11-04/05/06. Market ~97.5 %,
below&flat pool ~93 %, my judgement ~95 %: no disagreement. Settled **61 at 10:52 AM LST**, point estimate
exact. The preliminary's minimum (54 at 6:56 AM) was not final: the evening kept cooling to 49 at 11:51 PM
LST. Gap-to-bank >= 5 with a flat/falling afternoon is now n=9 {-1 ×1, +0 ×7, +4 ×1}.

**11-08: the open-ended bucket absorbed the +1, and the market was surer.** Equal & flat, banked 59 (three
straight 15.0 C obs), ladder 60- | 61-62: +0 and +1 both landed in "60 or below". The equal&flat pool
(n=16 {+0 ×2, +1 ×11, +2 ×3}) said ~78 % on 60-, the market ~92 %; it settled **60 at 1:48 PM LST = 14:48
label**, minutes before the 14:51 ob (59), and the 7:51 PM group (15.6 C = 60.08 F) is the only source that saw
it. Point estimate exact. A fourth between-obs peak in five days (11-04, 11-05, 11-06, 11-08), each
caught by a six-hour group and none by the hourly feed. Equal & flat is now n=17 {+0 ×2, +1 ×12, +2 ×3}.

**11-09: the falling 15:51 was the cleaner signal.** Banked 58 (14.4 C, a reading between obs inside the
08-14 group) at the *top* of 57-58, 15:51 at 57 and falling. Below&falling pool (n=28) ~68 % on 57-58, market
~90 % (it firmed ~10 points once the 15:51 ob printed); settled **58 at 2:22 PM LST = 15:22 label**, point
estimate exact — the top-of-bucket boundary that cost a bucket on 11-04/05/06 did not bite. Below&falling is
now n=29 {-1 ×1, +0 ×20, +1 ×7, +2 ×1}.

**11-10: the biggest disagreement, and the market won it.** Above & rising: 60 at 13:51 and 14:51, then a late +2 to
62 (16.7 C) at 15:51 — a new high, banked 62 at the *top* of 61-62. The above&rising pool (n=18 {-3 ×1, +0 ×5, +1 ×8,
+2 ×4}) put ~65 % on 63-64 and ~28 % on 61-62; the 16:00-label market ~18.5 % and ~81.5 % — a ~53-point gap. It settled
**62**, one under my pool-mode point estimate of 63. (The 15:00-label candle ended at 19:00 UTC, before the 15:51 ob,
and priced the old banked 60 — stale, not a comparison of record.) The preliminary also said 62 (3:42 PM LST); the final
time is the later 4:51 PM LST, a tie at 62. Hypothesis, not a rule: the pool's above&rising counts come mostly from
July-October afternoons with more sun left, and a November climb into the last hour before sunset (~4:40 PM EST) has
little room to continue; the 10-30 windowed-pool test found shorter windows no better, so this is a seasonal-sun idea to
watch, not to adopt. Above & rising is now n=19 {-3 ×1, +0 ×6, +1 ×8, +2 ×4}.

**11-11: the same banked 62 and the same ladder as 11-10, the other answer.** Equal & rising, banked 62 (16.7 C at
13:51, again at 15:51 after a 61 at 14:51) at the *top* of 61-62. The equal pool (n=25) put ~78 % on 63-64, the 16:00
market ~89.5 %; it settled **63 at 3:16 PM LST = 16:16 label**, between the 15:51 (62) and 16:51 (62) obs — only the
7:51 PM group (17.2 C = 62.96 F) saw it. Point estimate exact. Yesterday's identical banked value and ladder ended at
62; the hourly state (a flat plateau after a +2 jump vs a re-test of the high after a 1 F dip) did not separate the two
days. A fifth between-obs peak in eight days (11-04, 11-05, 11-06, 11-08, 11-11). Equal is now n=26 {+0 ×5, +1 ×18, +2 ×3}.

**11-12: a rainy afternoon cannot add anything, and the 08-14 group alone saw the high.** Banked 61 (the 08-14
group's 16.1 C = 60.98 F; the hourly max was 60) at the *bottom* of 61-62, so +0 and +1 both land in the bucket
— a free boundary, like 11-07. 15:51 at 53, 8 F under the bank, in steady rain. The market (~99.5 %), the
below&flat pool (~93 %) and my judgement (~92 %) agreed; settled **61 at 10:14 AM LST = 11:14 label**, between
the 10:51 ob (60) and the 11:18 SPECI (60). Point estimate exact. The ~5 % -1 risk I priced (a group read of
16.1 C on the 60.98 F rounding edge) did not bite. The preliminary's minimum (52) was superseded by 47 at
8:43 PM LST (evening rain), the second time in six days the preliminary low was not final (11-07, 11-12). A sixth
between-obs peak in nine days. Below & flat is now n=14 {+0 ×11, +1 ×3}.

**11-13: the preliminary and the final CLI disagreed by 5 F, the first time the preliminary was ABOVE the final.**
A cold, rainy day (41-42 F by afternoon, NWS hourly 38-41 F) whose only possible high was in the first LST hour.
The 20-02 six-hour group (excluded by construction, it spans days) read 11.1 C = 51.98 F, between the 23:51 and
01:51 label obs (10.0, 10.6, then 8.9 C after a cold-front drop). The advance call recorded the mechanism and a
judgement (52-53 ~50 %, 50-51 ~40 %, 49- ~10 %); the market priced 52-53 at ~80.5 %, 49- ~18.5 %, 50-51 ~3.5 %.
The 16-day base rate (the 20-02 group beat the feed-banked value on 16 days since 08-02, the settled high was
below it on all 16, above the feed-banked value on 2: 10-17, 10-27) said the settled high was almost never the
group's value. The **preliminary** (4:33 PM EST) said **52 at 12:11 AM LST** — the 01:11-label peak, inside the
Nov 13 day, exactly what the market priced. The **final** (1:25 AM EST Nov 14) said **47 at 1:11 AM LST**, *below*
the feed's own 48.02 F ob at 12:51 AM LST and the 02-08 group's 8.9 C = 48.02 F: it behaves as if the first ~70
minutes of the LST day had been removed. Minimum 38 at 9:23 AM in both; average 45 -> 43. Kalshi's KXHIGHNY-26NOV13
was 'closed' with no result at 6:52 AM EST. The log holds the final CLI's 47 (the standing convention); if Kalshi
settles on the preliminary's 52 or a corrected CLI, the entry must be revised. Consequences: (1) the preliminary is
**not** a lower bound on the final; (2) on a first-LST-hour day the six-hour groups and the market read the
preliminary's way and the final went the other way; (3) the 49-or-below bucket was the winner at ~18.5 %.

**11-14: the pool's +1 tail beat the market's, and the preliminary's bucket was priced at 60 ¢.** Cold, overcast
(38-44 F). Banked 45 (the 08-14 group's 7.2 C = 44.96 F; hourly max 44) at the *top* of the open-ended "45 or below"
bucket; 15:51 at 44, flat. The below&flat pool (n=14) put ~25 % on 46-47, the 16:00 market ~16.5 %; it settled **46 at
3:40 PM LST = 16:40 label**, between the 15:51 (44) and 16:51 (45) obs — only the 7:51 PM group (7.8 C = 46.04 F)
saw it; the preliminary already said 46. Point estimate 45, off by one. Same top-of-bucket boundary as 11-04/05/06/09/10/11:
across the seven such days since 11-04 the bank crossed into the next bucket on four (11-04, 11-05, 11-11, 11-14) and
held on three (11-06, 11-09, 11-10) — close to a coin flip. In the narrow-bucket price list the 17:00-label ask on
46-47 was **60 ¢**, the lowest entry by far (next lowest 96 ¢): that bucket was a genuine open question until the
preliminary. Below & flat is now n=15 {+0 ×11, +1 ×4}.

**11-15: the bucket was free, the point estimate was not.** Mild, partly sunny: four straight 9.4 C obs (12:51-15:51) at
49, the 08-14 and 14-20 groups both 49; banked 49 at the *bottom* of 49-50, so +0 and +1 both land in the bucket (as
on 11-07 and 11-12). Equal & flat pool (n=18): 49-50 ~75 %, 51-52 ~20 %; the 16:00 market 49-50 ~88 %. It settled **49 at
3:35 PM LST = 16:35 label** (+0): bucket right, point estimate (pool mode +1 = 50) off by one. The preliminary
(4:44 PM EST) already said 49. Equal & flat is now n=19 {-1 ×1, +0 ×3, +1 ×12, +2 ×3}: the +1 mode is real but not
reliable when the plateau is long (four flat 9.4 C obs) and the next ob (16:51) falls. Kalshi's KXHIGHNY-26NOV13 was still
'closed' with no result on the morning of 11-16, three days after the close.

**11-16: a free boundary, the +1 mode came, and a between-obs peak again.** Clear, calm, warming: 54 (12.2 C) at 14:51
and 15:51, the 08-14 group 53, banked 54 at the *bottom* of 54-55 so +0 and +1 both land in the bucket. Above&flat
pool (n=12) 54-55 ~86 %, the 16:00 market ~88.5 %: no disagreement. It settled **55 at 2:25 PM LST = 15:25 label**,
between the 14:51 and 15:51 obs (both 54) — only the 7:51 PM group (12.8 C = 55.04 F) saw it; the preliminary already
said 55. Point estimate (pool mode +1 = 55) exact. An eighth between-obs peak in thirteen days (11-04, 05, 06, 08, 11,
12, 14, 16). Above&flat is now n=13 {+0 ×4, +1 ×8, +2 ×1}. Kalshi's KXHIGHNY-26NOV13 was still 'closed' with no result
on the morning of 11-17, four days after the close.

**11-17: a gentle +1 rise, the pool's mode, and the market firmed onto it.** Clear, calm: 53.96, 55.04, 55.94 F at 13:51,
14:51 and 15:51 (a decelerating +1.1, +0.9 F per hour), banked 56 at the *top* of 55-56, above the morning group (54).
The above&rising pool (n=19) put ~62 % on 57-58, the 16:00 market ~75 % (the 15:00 candle ended before the 15:51 ob
and priced banked 55: stale, 68.5 / 29.5). It settled **57 at 3:55 PM LST = 16:55 label**, four minutes after the
16:51 ob (56): point estimate exact, and only the 7:51 PM group (13.9 C = 57.02 F) saw it; the preliminary already
said 57. The top-of-bucket boundary has now crossed on 5 of 8 days since 11-04 (crossed: 11-04, 05, 11, 14, 17;
held: 11-06, 09, 10). The 11-10 worry (a late +2 jump, the market beating the pool by ~53 points) did not repeat on
this gentler rise. A ninth between-obs peak in fifteen days. Above & rising is now n=20 {-3 ×1, +0 ×6, +1 ×9, +2 ×4}.
Kalshi's KXHIGHNY-26NOV13 was still 'closed' with no result on the morning of 11-18, five days after the close.


**11-18: a warm +1 on a 63 plateau, the market far surer than the pool and right.** Warm, calm W winds: 61 (16.1 C) at
13:51, then 63 (17.2 C) at 14:51 and again at 15:51, banked 63 at the *top* of 62-63, shape above & flat. The
above&flat pool (n=13) put ~67 % on 64-65 and ~30 % on 62-63; the 16:00 market priced 64-65 at ~92.5 % and 62-63 at
~2.5 % (the 15:00 candle already had 63, ~84 %). It settled **64 at 2:48 PM LST = 15:48 label**, three minutes before the
15:51 ob (63): point estimate exact, seen only by the 7:51 PM group (17.8 C = 64.04 F); the preliminary already said 64
(+0, same time). The top-of-bucket boundary has now crossed on 6 of 9 days since 11-04 (crossed: 11-04, 05, 11, 14, 17,
18; held: 11-06, 09, 10). A tenth between-obs peak in seventeen days. Above & flat is now n=14 {+0 ×4, +1 ×9, +2 ×1}.
Kalshi's KXHIGHNY-26NOV13 was still 'closed' with no result on the morning of 11-19, six days after the close.

**11-19: a one-degree step into the top of 63-64, and the market put the +0 first.** Calm, dry: 62.06, 62.96, 64.04 F at
13:51, 14:51 and 15:51 (a +0.9, +1.1 F step after a long climb), banked 64 at the *top* of 63-64 (an odd-start ladder
today: 63-64 | 65-66), above the morning group (62), rising. The above&rising pool (n=20) put ~63.5 % on 65-66 and ~29.5 %
on 63-64; the 16:00 market put ~71.5 % on 63-64 (the 15:00 candle, before the 15:51 ob, ~84 %). It settled **64 at 3:02 PM
LST = the 16:02 label**, +0: the point estimate (65) missed by one, falsifier 1 hit, and the market won by ~42 points, the
mirror of 11-18's ~25-point win on the +1 side. The 16:02 peak sat between the 15:51 and 16:51 obs but no higher than the
15:51 value, so it is not a between-obs peak (still ten in eighteen days); the preliminary already said 64. The
top-of-bucket boundary held: 6 of 10 days since 11-04 crossed (held: 11-06, 09, 10, 19). Above & rising is now n=21
{-3 ×1, +0 ×7, +1 ×9, +2 ×4}. Kalshi's KXHIGHNY-26NOV13 was still 'closed' with no result on the morning of 11-20, seven
days after the close.

**11-20: a free-boundary +0 on a one-degree step, the market sure and right.** Warm, calm: 66.02, 66.92, 68.00 F at 13:51,
14:51 and 15:51 (a +0.9, +1.1 F step), banked 68 at the *bottom* of 68-69 (even-start ladder: 66-67 | 68-69 | 70+), above
the morning group (67), rising. The above&rising pool (n=21) put ~73.5 % on 68-69 and ~21.5 % on 70+; the 16:00 market put
~98 % on 68-69 (the 15:00 candle, before the 15:51 ob, ~93 %). It settled **68 at 3:10 PM LST = the 16:10 label**, +0: the
point estimate (69) missed by one, the bucket held on the free boundary (11-07, 12, 15, 16, now 20), and the market won by
~24 points. The 16:10 peak sat between the 15:51 and 16:51 obs but no higher than the 15:51 value, so it is not a
between-obs peak (still ten in nineteen days); the preliminary already said 68. Above & rising is now n=22
{-3 ×1, +0 ×8, +1 ×9, +2 ×4}: +0 on both 11-19 and 11-20. Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of
11-21, eight days after the close. This run's narrow-bucket price list picked up 11-13's 17:00 ask (97 c, first
available today) and counts it as a miss against the logged final of 47.

**11-21: a banked 65 that stood, and the market sure of it.** Mild, hazy: 64.04, 64.94, then a 65 SPECI at 15:31 and a 64
SPECI at 15:39, 64.04 F at 15:51; banked 65 (the 14:51 ob and the 15:31 SPECI) at the *top* of 64-65, below the morning group
(65) and falling. The below&falling pool (n=29, one corrupt row excluded) put ~69 % on 64-65 and ~31 % on 66+; the 16:00
market put ~90 % on 64-65 (the 15:00 candle ~79.5 %). It settled **65 at 2:47 PM LST = the 15:47 label**, +0: point estimate
exact, the preliminary already said 65, the top-of-bucket boundary held (6 of 11 days since 11-04 crossed; held: 11-06, 09, 10,
19, 21), and the market won by ~21 points. The 2:47 PM value equals the 14:51 / 15:31 value, so it is not a between-obs peak.
The afternoon group (18.3 C) exactly equals the morning group, so the duplicate count is now 24 of 113. Below & falling is
now n=30 {-1 ×1, +0 ×21, +1 ×7, +2 ×1}. Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of 11-22, nine days
after the close.

**11-22: an evening high on a cool overcast day, and the preliminary superseded by a later high.** Overcast, damp, 58 from 12:51
to 15:51 label (a 59 SPECI at 15:07), banked 59 below the morning group (59 at 15:51 = 58), flat. The below&flat pool (n=15) put
~94 % on 60- and ~6 % on 61-62; the 16:00 market ~83.5 % and ~14.5 %. It settled **61 at 8:55 PM LST = the 21:55 label** (+2):
after a quiet 59 plateau (19:21 to 20:51) the air warmed, a 60 SPECI at 21:44 and 61.0 F at the 21:51 ob. The preliminary
(issued 4:39 PM EST, 59 at 3:59 PM) was **superseded by a later high** -- previously preliminary lows were superseded and 11-13
had the preliminary above the final; this is the first late high. The 61 is in the 20-02 label group (16.1 C read at 01:51
label of the next day), which spans days and is excluded from the same-day groups by construction, so morning (59),
afternoon (59) and max-of-same-day (59) all missed it: the same blind spot as the first-LST-hour cases at the other end of
the day. Point estimate off by 2, falsifier 1 hit, the market (14.5 %) closer than the pool (6 %) but ~10 points apart is
not a table row. Below & flat is now n=16 {+0 ×11, +1 ×4, +2 ×1}. Preliminary error +2 now seen on 4 days. Kalshi's
KXHIGHNY-26NOV13 still has no result on the morning of 11-23, ten days after the close.

**11-23: a cold front after a plateau, the banked group value stood.** Warm, then gusty NW at 15:51 label: 68, 68, 66.02 F at
13:51, 14:51 and 15:51 (falling 2 F), banked 69 from the 08-14 group (20.6 C = 69.08 F, above the hourly max 68) at the *top*
of 68-69, below the morning group by 3 F and falling. The broad below&falling pool (n=30) put ~70 % on 68-69 and ~28 % on 70-71
(the gap>=3 F subset, n=10, ~87 %); the 16:00 market ~96.5 %. It settled **69 at 1:39 PM LST = the 14:39 label**, +0: point
estimate exact, the preliminary already said 69, the top-of-bucket boundary held (6 of 12 days since 11-04 crossed; held:
11-06, 09, 10, 19, 21, 23), and the market won by ~26 points over the broad pool. The 14:39 peak sat between the 13:51 and
14:51 obs (both 68) and was seen only by the six-hour groups, but the 08-14 group had already banked it at call time, so it
adds nothing to the between-obs count. The afternoon group (20.6 C) exactly equals the morning group (duplicate, 26 of 115)
and exceeds every hourly snapshot in its own window (15 days). The preliminary LOW (58 at 7:34 AM LST) was superseded by a
later low, final 50 at 11:59 PM LST. Below & falling is now n=31 {-1 ×1, +0 ×22, +1 ×7, +2 ×1}; the gap>=3 subset n=11
{-1 ×1, +0 ×10}. Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of 11-24, eleven days after the close.

**11-24: a first-LST-hour 51 on a cold day, and the market had it while the public trace did not.** Cold, sunny, breezy after the
11-23 front: 50 at the 01:51 label ob, then falling to 43, back to 49 at 12:51 and 14:51, 47 at 15:51. Banked 50 at the *top* of
49-50, below the morning group (49) and falling. The below&falling pool (n=31) put ~71 % on 49-50 and ~27 % on 51-52 (the
banked-minus-15:51>=3 F subset ~89 % / ~7 %); the 16:00 market put ~68.5 % on **51-52** (74 % at 15:00), on a thin book, with
nothing on the public feed (raw 0551Z METAR, six-hour groups, the NWS hourly forecast) to explain it. It settled **51 at 12:38 AM
LST = the 01:38 label**: the first LST hour, between the 00:51 and 01:51 label obs (both 10.0 C = 50), in no ob, SPECI or group;
the preliminary already said 51. The fourth first-LST-hour case (10-17, 10-27, 11-13, 11-24) and the first where the market
priced it correctly ahead of the data I use. Point estimate off by one, falsifier 1 hit, the market won by ~42 points over the
broad pool. The preliminary LOW (42 at 8:22 AM LST) was superseded by a later low, final 39 at 11:59 PM LST. The narrow-bucket
price list now includes 11-24 (51-52 at 99 c, correct). Below & falling is now n=32 {-1 ×1, +0 ×22, +1 ×8, +2 ×1}. Kalshi's
KXHIGHNY-26NOV13 still has no result on the morning of 11-25, twelve days after the close.

**11-25: a cold flat 43, a +1 seen only by the afternoon group, and the open bucket held.** Cold, gusty, flat 42.98 F at 13:51,
14:51 and 15:51 (and through 21:51), banked 44 from the 08-14 group (6.7 C = 44.06 F, above the hourly max 43), below the
morning group by 1 F and flat. The below&flat pool (n=16) put ~97 % on 46- and ~3 % on 47-48; the 16:00 market ~92 % and ~4.5 %
(a 5-point gap: agreement, no table row). It settled **45 at 1:14 PM LST = the 14:14 label**, +1 over the banked 44: point
estimate off by one, bucket (46-) right either way, the preliminary already said 45. The peak sat between the 13:51 and 14:51
obs (both 42.98 F) and was seen only by the 14-20 group (7.2 C = 44.96 F): the eleventh between-obs peak since 11-04. The
NWS hourly forecast said 47 F for 14:00-18:00 EST against 43 observed, 4 F warm (the day topped at 45). Below & flat is now
n=17 {+0 ×11, +1 ×5, +2 ×1}. Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of 11-26, thirteen days after the
close.

**11-26: a wet warm-sector evening, the bucket held and the point estimate missed by 8.** Cold, wet, NE 6-18 G42 KT, a flat 43
from 03 to 15 label (rain from 10:51), banked 44 below the morning group (44) and rising 1 F. Every pool outcome (+0 to +3)
lands in the 55- bucket, ~99 %; the 16:00 market put ~94.5 % on 55- and ~5.5 % on 56-57, pricing a warm front; the NWS
hourly forecast rose 43 -> 56 (23h EST) through the evening. It settled **52 at 11:59 PM LST = the 00:59 label of 11-27, the last
minute of the day**: 43 at 15:51 label to 51.98 F at the 00:51 label ob, nine hours of a rising warm-sector surge under
E/NE winds. Point estimate 44 off by **8** (the largest in the log), the bucket right (52 <= 55), no trade made. The
preliminary (4:48 PM EST, 44 at 11:47 AM) was superseded by a later high: **+8, the largest preliminary error in the log**.
The 14-20 group was 7.8 C = 46 F; the 52 is in the 20-02 label group (spans days, excluded), so morning (44), afternoon
(46) and max-of-same-day (46) all missed it: the second evening-high case after 11-22 (+2). The forecast was right in kind
and 4 F warm in size (56 vs 52, after 47 vs 43 on 11-25). Below & rising is now n=11 {+0 ×5, +1 ×4, +4 ×1, +8 ×1}. On a wet
E-wind warm-sector day the 'banked stands' estimate is a lower bound, not a point estimate. Kalshi's KXHIGHNY-26NOV13 still
has no result on the morning of 11-27, fourteen days after the close.

**11-27: a pre-sunrise 57 the warm night left, and the banked value stood.** Mild, damp, a front's surge in the small hours: 52 at
01 label to 57.02 F at the 05:51 ob (SPECIs 05:40, 06:25 = 57), then 53-55 through the day and 49 at 15:51 (rain, SW). Banked
57 at the *bottom* of 57-58 (free boundary), 7 F above the 15:51 ob and falling. The below&falling banked-minus-15:51>=3 F
subset (n=13) put ~87 % on 57-58 (tails 56- ~7%, 59-60 ~6%); the 15:00 and 16:00 market both ~99.5 %. It settled **57 at
5:32 AM LST = the 06:32 label**: +0, point estimate exact, the preliminary already said 57, and the 06:25 SPECI plus the 02-08
group carried it, so it is not a between-obs peak. The 02-08 group alone caught the day's high; the 08-14 (56) and 14-20 (54)
groups were wrong, so daytime-only groups would have missed it. The preliminary LOW (48 at 3:59 PM LST) was superseded by a
later low, final 45 at 11:35 PM LST. No evening warm-up this time (the NWS hourly said 48 falling to 47). The subset is now
n=14 {-1 ×1, +0 ×12, +1 ×1}. The narrow-bucket price list now includes 11-27 (57-58 at 100 c, correct). Kalshi's
KXHIGHNY-26NOV13 still has no result on the morning of 11-28, fifteen days after the close.

**11-28: a flat 51 that simply held, and pool and market both on the +1 side.** Mild, dry, W wind: a steady climb to 51.08 F at
13:51, 14:51 and 15:51, banked 51 at the *top* of 51-, equal to the morning group and flat. The equal&flat pool (n=19, +0 only 3)
put ~76 % on 52-53 and ~22 % on 51-; the 16:00 market ~77.5 % and ~19.5 % (the 15:00 candle, a thin book, had ~46 / ~51 and
swung to the pool's side once the third flat 51 printed). It settled **51 at 4:45 PM LST = the 17:45 label**: +0, point
estimate 52 off by one, the plateau held to the 16:51 ob (51.08 F) and cooled after sunset, the preliminary already said 51.
Pool and market agreed (so no table row) and both lost the bucket. The afternoon group (10.6 C) exactly equals the morning
group (duplicate, 28 of 120). Equal & flat is now n=20 {-1 ×1, +0 ×4, +1 ×12, +2 ×3}. A 60 % mode still loses 40 % of the time.
Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of 11-29, sixteen days after the close.

**11-29: a falling 56 after a 57 plateau, and +1 on the free boundary.** Mild, sunny, a south-wind climb: 57.02 F at 13:51 and
14:51, 55.94 F at 15:51, banked 57 at the *bottom* of 57-58 (free boundary), below the morning group by 1 F and falling. The
below&falling pool (n=33) put ~91 % on 57-58 (the gap<=2 subset, n=19, ~90.5 %); the 16:00 market ~97 % (the 15:00 candle, a
thin book, ~86.5 %). It settled **58 at 2:05 PM LST = the 15:05 label**, +1: point estimate 57 off by one, the bucket
(57-58) right on the free boundary (11-07, 12, 15, 16, 20, 29), the preliminary already said 58. The peak sat between the
14:51 and 15:51 obs and was seen only by the 14-20 group (14.4 C = 57.92 F): the twelfth between-obs peak since 11-04. No
evening warm-up. Below & falling is now n=34 {-1 ×1, +0 ×23, +1 ×9, +2 ×1}. Kalshi's KXHIGHNY-26NOV13 still has no result
on the morning of 11-30, seventeen days after the close.

**11-30: a cold front clearing, the banked 58 stood to the end.** Mild, rainy overnight and morning, then NW gusts to 32 KT: 57.92 F
at the 13:43 SPECI and the 13:51 ob, 57.02 F at 14:51, 55.04 F at 15:51, banked 58 at the *top* of 57-58, below the morning
group by 3 F and falling. The banked-minus-15:51>=3 F subset (n=14) put ~84 % on 57-58 (the broad below&falling pool, n=34,
~68 %); the 16:00 market ~96 % (the 15:00 candle ~93 %). It settled **58 at 1:24 PM LST = the 14:24 label**: +0, point estimate
exact, the preliminary already said 58, and the top-of-bucket boundary held (7 of 14 days since 11-04 crossed; this count now
includes 11-24, banked 50 at the top of 49-50 and crossed by the first-LST-hour 51, which the earlier running count had
omitted; held: 11-06, 09, 10, 19, 21, 23, 30). The market won by ~12 points over the subset. The afternoon group exactly equals
the morning group (duplicate, 29 of 122). The preliminary LOW (51 at 4:06 AM LST) was superseded by a later low, final 44 at
11:59 PM LST. The subset is now n=15 {-1 ×1, +0 ×13, +1 ×1}; broad n=35 {-1 ×1, +0 ×24, +1 ×9, +2 ×1}. Kalshi's
KXHIGHNY-26NOV13 still has no result on the morning of 12-1, eighteen days after the close.

**12-01: a cool, clouded afternoon, +0 over the banked 49, and the market far surer than both pools.** A slow steady climb from 42 at
07 label to 47.0, 48.0, 48.9 F at 13:51, 14:51 and 15:51, banked 49 at the *top* of 48-49, above the morning group (48) and
rising. The above&rising pool (n=22) put ~35 % on 48-49 and ~58 % on 50-51 (the subset 15:51-minus-morning==1 F, n=12, ~46 % /
~50 %); the 16:00 market ~81 % on 48-49 (88.5 % at 15:00), with the NWS hourly peak (48) already below the banked value. It
settled **49 at 2:59 PM LST = the 15:59 label**, +0: point estimate 50 off by one, the preliminary already said 49, the
top-of-bucket boundary held (8 of 15 days since 11-04 held), and the market won by ~46 points. The +1 mode failed for the second
time in two weeks on this shape (11-20, 12-01), when the market sits at 80 % or more on the +0 bucket and the NWS hourly peak
is below the banked value. Above & rising is now n=23 {-3 ×1, +0 ×9, +1 ×9, +2 ×4}. The preliminary LOW (42 at 8:06 AM LST)
was superseded by a later low, final 41 at 11:59 PM LST. Kalshi's KXHIGHNY-26NOV13 still has no result on the morning of
12-2, nineteen days after the close.

**12-02: a sunny cool day, +0 over the banked 49 again, the market ~87.5 % and right; point estimate 49 hit.** A steady sunny climb from 38 at 05 label to 48.0 and 48.9 F at 13:51 and 14:51 (49 again at 15:51), banked 49 at the *top* of 48-49, above the morning group (48) and rising: the same pool shape as 12-01 (above&rising n=22, ~35 % on 48-49, ~58 % on 50-51). The NWS hourly peak (49) equalled the banked value with ~1.5 h of light left, so the point estimate was 49, not the pool's +1 mode; the 16:00 market priced 48-49 at ~87.5 % (~71 % in the partial early 15:00 book). It settled **49 at 3:42 PM LST**, +0: error 0, the preliminary (high 49, low 37) equals the final, the top-of-bucket boundary held (9 of 16 since 11-04), and the market won by ~45 points (twenty-fifth). Above & rising is now n=24 {-3 ×1, +0 ×10, +1 ×9, +2 ×4}: the third miss of the +1 mode in two weeks (11-20, 12-01, 12-02).

**12-03: a mild sunny day, a between-obs peak of 57 over the banked 56, and the market ~97 % and right; point estimate 57 hit.** A strong warm-up from 44 at 07 label to 54 (12), 56 (13:51, 14:51 and 15:51), banked 56 at the *bottom* of 56-57 (a free boundary: +0 and +1 both stay), equal to the morning group (56) and flat. The equal&flat pool (n=20; subset banked == 15:51, n=17) put the mode at +1 (~54 %) and ~73-80 % on 56-57; the 16:00 market ~97 % (95.5 % at 15:00). NWS hourly peaked at 54, 2 F below the banked value. It settled **57 at 1:18 PM LST**, between the 12:51 and 13:51 LST obs (the 14-20 label group, 13.9 C = 57.02 F, caught it): a between-obs peak above the banked 56, the thirteenth since 11-04. Point estimate 57, error 0; the preliminary (high 57, low 44) equals the final; the market won by ~17-24 points (twenty-sixth). Equal & flat is now n=21 {-1 ×1, +0 ×4, +1 ×13, +2 ×3}: the +1 mode held here after missing on above&rising (11-20, 12-01, 12-02).

**12-04: a mild day, banked 59 by the morning group before the hourly feed showed it, +0 at the top of 58-59, and the market ~91.5-97.5 % and right; point estimate 59 hit.** A warm night (52 at 01 label) and a climb to 58 (12, 13:51, 14:51), with the 08-14 label group (15.0 C = 59.0 F) above the hourly max (58): banked 59 at the *top* of 58-59, below-flat (15:51 ob 58 < group 59, 58 = 58). The below&flat pool (n=17) ~60 % on +0 and the gap-1 subset (n=9) ~32 % (+1 ~50 %) disagreed; the 15:00 market ~97.5 %, the 16:00 market ~91.5 % on 58-59, and the NWS hourly peak (57) was below the banked value. It settled **59 at 3:54 PM LST**, +0: error 0, the preliminary (high 59, low 48) equals the final, the top-of-bucket boundary held (10 of 17 since 11-04), and the market won by 32-60 points (twenty-seventh). Below&flat is now n=18 {+0 ×12, +1 ×5, +2 ×1}.

**12-05: a warm clearing day after a rainy night, a between-obs peak of 66 over the banked 65, point estimate 66 hit.** Rain to late morning, then 59 (12), 62 (13), 64 (14, the 08-14 group 17.8 C = 64.04 F) and 65 (15:51 label, 18.3 C = 64.94 F): banked 65 at the *bottom* of 65-66 (a free boundary), above the morning group (64) and rising. The above&rising pool (n=23; subset gap-1 n=13) put 65-66 at ~76-83 %, the mode a tie between +0 and +1; the 16:00 market ~89 % (95.5 % at 15:00), NWS hourly peak 63, 2 F below the banked value. It settled **66 at 3:23 PM LST**, between the 14:51 and 15:51 LST obs (64.94 and 66.02 F), +1: point estimate 66 (the pool mean +0.65) error 0; the preliminary high (66) equals the final; the market was surer by only ~6-13 points and right, so recorded but not a table row; the fourteenth between-obs peak since 11-04 (the 15:51 LST ob caught it right after the call). The preliminary LOW (54 at 8:17 AM LST) was superseded by a later low, final 50 at 11:59 PM LST. Above & rising is now n=24 {-3 ×1, +0 ×9, +1 ×10, +2 ×4}.

**12-06: a front day, the point estimate 53 right for the wrong reason, a third evening-high supersession.** A warm start (Dec 5's 54 at 23:51 LST, 51 at 00:51 LST), then a cold overcast day (41 at 07:51 LST, 47 at 14:51 LST) with the NWS hourly forecast climbing through the evening (49 at 14h to 53 at 19h EST, light rain). I interpolated the first-LST-hour value at ~53 and called 53; the preliminary CLI said **50 at 12:14 AM LST** (the front had dropped temperatures faster than my linear 3 F/hr), and the final said **53 at 11:59 PM LST**, an evening surge ahead of rain (51.98 at 23:51 LST, 53.06 at the 00:25 LST SPECI of Dec 7). Point estimate 53 off by 0, the preliminary high superseded by **+3** (the third evening-high supersession after 11-22 +2 and 11-26 +8), and the first +3 in the preliminary error table. The 16:00 market (53- ~50.5 %, 54-55 ~43.5 %) was on the right side and within ~5 points of my bucket view: recorded, no table row. Max-of-groups (49) misses by 4 F: the 20-02 label group of Dec 7 holds the high, a blind spot like 11-22 and 11-26.

**12-07: a warm-sector morning high, a cold front, and +0 over the banked 67; point estimate 67 hit.** Rain and warm air overnight, then 63 (06:51 LST), 66 (09:51), 67 (10:40-11:51 LST, 19.4 C = 66.92 F, gusts to 32 KT) and a front: 64 (12:51), 59 (14:51), 41 by 23:51. Banked 67 at the *top* of 66-67, below-and-falling by 8 F (15:51 label ob 59 vs the 08-14 group 67). The below&falling pools (n=35; gap≥3 n=15 ~88-93 % on 66-67) and the 16:00 market (~99.5 %) agreed on the side; the NWS hourly cooled all evening. It settled **67 at 11:00 AM LST**, +0: error 0, the preliminary high (67) equals the final, the top-of-bucket boundary held (11 of 18 since 11-04), and the market was surer by ~6-12 points and right: recorded, not a table row. The 08-14 group (19.4 C) is the max of the day, the afternoon group (63) is not: a clean 'morning high' day. The preliminary LOW (53 at 12:02 AM LST, a first-hour value) was superseded by a later low, final **41 at 11:07 PM LST** (-12 F), the largest low supersession in the log. Below & falling is now n=36 {-1 ×1, +0 ×25, +1 ×9, +2 ×1}.

**12-08: a cool clear plateau, a between-obs peak of 49 over the banked 48, point estimate 49 hit.** After the Dec 7 front, a steady sunny climb from 41 (06:51-08:51 LST) to 48.0 at 13:51 and 14:51 LST: banked 48 at the *top* of 47-48, equal to the morning group (48) and flat. The equal&flat pool (n=22; subset banked == 15:51, n=18 {+0 ×3, +1 ×12, +2 ×3}) put 49-50 at ~74-80 % (mode +1 ~62 %); the 16:00 market ~97.5 % (93 % at 15:00); NWS hourly peaked at 48 = the banked value. It settled **49 at 3:43 PM LST**, between the 14:51 and 15:51 LST obs (48.02 and 48.92 F), +1 (the 15:51 LST ob, printed right after the call, caught it): the fifteenth between-obs peak since 11-04. Point estimate 49 error 0; the preliminary high (49) equals the final; the top-of-bucket boundary CROSSED (11 of 19 since 11-04 held); the market won by ~18-24 points (twenty-eighth). The preliminary LOW (41 at 8:17 AM LST) was superseded by 40 at 11:43 PM LST. Equal & flat is now n=23 {-1 ×1, +0 ×4, +1 ×14, +2 ×3, +5 ×1}.

**12-09: a cool clear plateau, +0 at the top of 50-51, the market on the other side of the pool and right; point estimate 52 missed by one.** A steady sunny climb from 39 (07:51 LST) to 49 (12:51) and 51.08 F at 13:51, 14:51 and 15:51 LST: banked 51 at the *top* of 50-51, equal to the morning group (51) and flat. The equal&flat pool (n=23; subset banked == 15:51, n=19 {+0 ×3, +1 ×13, +2 ×3}) put 52-53 at ~80 % (mode +1); the 15:00 market was the OPPOSITE side, ~77.5 % on 50-51, rising to ~94 % at 16:00 after a third flat ob (on 12-03 and 12-08, same shape, the 15:00 books were ~95-97 % on the +1 bucket); NWS hourly peaked at 50, 1 F below the banked value. It settled **51 at 3:37 PM LST**, +0: point estimate 52 missed by one, the preliminary (high 51, low 38) equals the final, the top-of-bucket boundary held (12 of 20 since 11-04), and the market was surer than the pool by ~77 points and right (twenty-ninth). Equal & flat is now n=24 {-1 ×1, +0 ×5, +1 ×14, +2 ×3, +5 ×1}. On equal&flat days the 15:00 market is the tie-breaker: it prices the NWS forecast and the trend (the +1 mode hit on 12-03 and 12-08, when the 15:00 books agreed with it, and missed on 12-09, when they did not).

**12-10: a cool cloudy plateau, +0 at the top of 49-50, the market ~95 % on the +0 side and right; point estimate 50 hit.** A steady climb from 40 (06:51-07:51 LST) to 48 (11:51), 49 (12:51) and 50.00 F at 13:51 and 14:51 LST under a high overcast: banked 50 at the *top* of 49-50, equal to the morning group (50) and flat. The equal&flat pool (n=24; subset banked == 15:51, n=20 {+0 ×4, +1 ×13, +2 ×3}) put 51-52 at ~77 % (mode +1); the 15:00 market was ~95 % on 49-50 (94.5 % at 16:00), the other side again as on 12-09; the NWS hourly peaked at 51, 1 F above the banked value. It settled **50 at 2:45 PM LST**, +0: point estimate 50 (the market's side) error 0, the preliminary (high 50, low 39) equals the final, the top-of-bucket boundary held (13 of 21 since 11-04), and the market was surer than the pool by ~75 points (thirtieth). Equal & flat is now n=25 {-1 ×1, +0 ×6, +1 ×14, +2 ×3, +5 ×1}. On equal&flat plateau days since 12-03 the 15:00 market has been right four for four (12-03, 12-08 on the +1 side, 12-09, 12-10 on the +0 side).

**12-11: a cool cloudy day, below-and-falling by 1 F, +0 at the top of 49-50; point estimate 50 hit.** A slow climb from 42 (07:51 LST) to 50.00 F at 13:51 LST (the 08-14 group 10.0 C), a dip to 48.92 at 14:51 LST and back to 50.00 at 15:51 LST: banked 50 at the *top* of 49-50, below-and-falling by 1 F at call time. The below&falling pool (n=37; gap == 1, n=14 {+0 ×9, +1 ×4, +2 ×1}) put 49-50 at ~59-70 % (mode +0); the 15:00 market ~92 %, then ~69.5 % at 16:00 (a 22-point drift toward +1 on the 14:51 LST dip), NWS hourly peak 50 = banked. It settled **50 at 3:18 PM LST**, +0: point estimate 50 error 0, the preliminary (high 50, low 42) equals the final, the top-of-bucket boundary held (14 of 22 since 11-04); the 16:00 market was level with the pool, so no table row. Below & falling is now n=38 {-1 ×1, +0 ×27, +1 ×9, +2 ×1}.

**12-12: a late, steep warm-up that peaked at 48, +0 at the bottom of 48-49, the market ~98.5 % and right; point estimate 49 missed by one.** A clear, breezy day: 41 (07:51-09:51 LST), 45 (12:51 and 13:51 LST), then 48.02 F at 14:51 LST (+3 F in an hour; the CLI high of 48 was at 1:52 PM LST, the 5-minute data ahead of the hourly ob) and a fall to 46.94 at 15:51 LST. Banked 48 at the *bottom* of 48-49 (a free boundary), above the morning group (46) and rising. The above&rising pool (n=25; 15:51-minus-group == 2, n=6) put 48-49 at ~78 % with the +0 and +1 modes tied; the 16:00 market ~98.5 % (93 % in the thin 15:00 book); NWS hourly unavailable on this call (three failed fetches). It settled **48 at 1:52 PM LST**, +0: point estimate 49 (the pool mean) missed by one, the bucket was right either way, the preliminary (high 48, low 40) equals the final, and the market was surer than the pool by ~20 points (thirty-first). Above & rising is now n=26 {-3 ×1, +0 ×12, +1 ×9, +2 ×4}.

**12-13: a mild sunny plateau, a between-obs peak of 56 that no hourly ob printed, +1 over the banked 55; point estimate 56 hit.** A clear climb from 42 (08:51 LST) to 54 (12:51) and 55.04 F at 13:51, 14:51 and 15:51 LST: banked 55 at the *bottom* of 55-56 (a free boundary), equal to the morning group (55) and flat. The equal&flat pool (n=25; subset banked == 15:51, n=21 {+0 ×5, +1 ×13, +2 ×3}) put 55-56 at ~83 % (mode +1), the 15:00 and 16:00 markets ~96.5-97 % on the same side; NWS hourly peaked at 55 = banked. It settled **56 at 2:24 PM LST**, +1: a between-obs peak that none of the hourly obs (55.04 F three times) or the 08-14 group showed, only the 14-20 label group (13.3 C = 55.94 F) and the 5-minute data, the sixteenth since 11-04. Point estimate 56 error 0 (the bucket was right for +0 and +1 alike), the preliminary (high 56, low 41) equals the final, and the market was surer by ~14 points (thirty-second). Equal & flat is now n=26 {-1 ×1, +0 ×6, +1 ×15, +2 ×3, +5 ×1}; on this shape the CLI high is a 5-minute reading ~1 F above the hourly ob in ~65 % of cases (12-03, 12-08, 12-13).

## Process correction, 2026-12-14: the advance calls of 12-02 to 12-13 used a one-hour-stale ob

The advance call is meant to be made on the **15:51-label ob (19:51 UTC)** and compared with the 14:51-label ob, the same inputs `call_strategy_backtest.features()` uses for the pools. From 12-02 to 12-13 I polled the helper trace for the line `14:51L` and so made each call on the **14:51-label ob (18:51 UTC)** vs the 13:51 one, one hour early, and then named it "the 15:51 ob" in the entries. The 19:51 UTC ob lands in the IEM feed a few minutes after the firing, so a poll for the 14:51 line returned at once. Effects, from an audit of the twelve calls (shape = the relation of the last ob to the 08-14 group, and its direction):

| Day | Shape used at call time | Shape on the true 15:51 / 14:51 obs |
|---|---|---|
| 12-02, 12-04, 12-08, 12-10, 12-11, 12-12 | differs (six days) | e.g. 12-08 equal&flat vs true above&rising; 12-10 equal&flat vs true below&falling; 12-12 above&rising vs true above&falling |
| 12-03, 12-05, 12-06, 12-07, 12-09, 12-13 | same | same |

The logged estimates, errors and market comparisons stand as recorded (the 16:00 candle in each entry is correct: it holds the 19:51 UTC ob). What they are **not** is a clean test of the pools: on six of the twelve days the pool I quoted was for a shape the day did not have at 19:51 UTC, and the "banked" value could also differ (12-05: banked 65 at the call, 66 on the true ob). The pool results in the notes since 12-02 should be read with that in mind. From 12-14 the call waits for the 15:51-label line.

**12-14: a warm, wet frontal day; the evening high of 65 supersedes the preliminary 62; point estimate 63 missed by two, the market's side right and the daytime pool wrong.** The first call on the true 15:51-label ob (the correction of 12-14). Overnight and morning climbed to 62.06 F at 11:51 label (the 08-14 group 16.7 C), then rain: 59 for four hours, banked 62 at the *top* of 61-62, below-and-flat (59, gap 3). The below&flat pools (gap ≥ 3, n=6 {+0 ×6}; n=24 {+0 ×21, ...}) put 61-62 at ~80 %; the 15:00 and 16:00 markets put only ~18-22 % there and ~77-79 % on 63+, with 65-66 at ~26.5 %; NWS hourly peaked at 61 and showed no evening rise. It settled **65 at 11:41 PM LST**, a surge ahead of a warm front (62.96 at 23:39 LST, 64.04 at the 23:51 LST ob, a 5-minute 65 above every hourly ob): the preliminary (62 at 10:54 AM LST, issued 4:44 PM EST) was **superseded by +3**, the second +3 and the fourth evening-high supersession (11-22 +2, 11-26 +8, 12-06 +3, 12-14 +3). Point estimate 63 (the market's median; the pool said 62) missed by 2; the market's mode 63-64 (~52.5 %) missed too, but its 65-66 (~26.5 %) vs the pool's ~5 % was the right side, so the row is recorded and not counted as a market win. Max-of-groups (62) misses by 3. The pools since 10-15 are daytime-shape pools and contain no warm-front evening-surge day with falling pressure: on a wet day with PRESFR and a dew point within ~3 C of the temperature, treat the banked value as a floor and follow the 15:00 market.

**12-15: a warm foggy day whose high, 65, was already banked at 3:03 AM LST; point estimate 65 hit.** Day two of the warm sector: 64.04 F at the 02:58 and 07:51 label obs, the 02-08 label group 18.3 C = 64.94 F = 65 above every hourly ob, a trough of 61 in the morning rain, 64.04 again at 14:51-17:51 label. Banked 65 (the group) at the *top* of 64-65, equal to the 08-14 group (64) and flat, 1 F above the last ob; no usable shape pool (equal&flat with banked > the last ob, n=4, contaminated by 12-06). The 16:00 market ~96.5 % on 64-65 and the NWS hourly cooling from 62 agreed on the +0 side. It settled **65 at 3:03 AM LST**, +0: point estimate 65 error 0, the preliminary high (65) equals the final, the top-of-bucket boundary held (15 of 23 since 11-04), and the market and the pool-free call agreed (no table row). The preliminary LOW (61 at 12:36 PM LST) was superseded by 53 at 10:14 PM LST (-8 F). Only the 02-08 group carries the high, so daytime-only groups (afternoon + 08-14) miss it by 1 F, the fourteenth such day; max-of-groups is right. On 12-14 the 15:00 market priced the evening surge and was right; on 12-15 it priced none and none came: the market was the better guide on both wet warm-front days.

**12-16: a first-LST-hour cold-front day; point estimate 57 hit.** Dec 15's evening 56 (23:51 LST), then a SPECI of 13.9 C = 57.02 F at 00:11 LST (the 01:11 label), 55.04 at 00:51 LST, and a front: 46 (06:51 LST), 39 (09:51), 37.94 F at 10:00-11:21 LST, 40 for the afternoon. Banked 57 from the first-hour SPECI (a lower bound), at the *bottom* of 57-58 (a free boundary); no daytime shape or pool applies (the afternoon, 40 F, was 17 F below); NWS hourly peaked at 41; the 16:00 market ~86.5 % on 57-58 and ~15 % on 56 or below (the doubt about 57.02 F rounding). It settled **57 at 12:11 AM LST**, +0: point estimate 57 error 0, the preliminary (high 57, low 37) equals the final. The 20-02 label group of Dec 15 (13.9 C) is excluded by construction and the 08-14/afternoon groups read 46/41, so max-of-groups (55) misses by 2: the fifth first-LST-hour day (10-17, 10-27, 11-13, 11-24, 12-16), the fifteenth daytime-only miss. On a front day, read the first LST hour's SPECIs (label hour 01:xx): they are inside the new day.

## Session gap and catch-up, 2026-12-17 evening to 2026-12-21

The session was offline from the evening of 12-17 to the morning of 12-21 (a new container, no running session): the 19:51 UTC firings of 12-18, 12-19 and 12-20 were not answered, so **no advance call exists for those three days**. Their settled outcomes were logged on 12-21 from the final CLI products, flagged `no_advance_call_session_offline` with `model_error_f` null (not scored): 12-18 high 47 at 3:06 PM LST (a between-obs reading, +1 over the highest hourly ob), 12-19 high 41 at 2:39 PM (+1 over every hourly ob; the preliminary low 35 superseded by 33 at 11:59 PM), 12-20 high **44 at 9:26 PM LST** (the preliminary 43 at 3:59 PM superseded by +1, the fifth evening-high supersession). 12-17 (call 44, settled 44 at 2:47 PM LST, a between-obs peak, error 0, market ~97.5 % on 43-44, the preliminary equals the final) was logged normally. The Kalshi afternoon candles for all four days were archived retroactively. The call series, the pool counts and the 15:00-market statistics above therefore have a three-day hole: do not read the day counts as a count of calls.

**12-21: a clear, dry cold-air plateau, +0 at the top of 51-52, the market ~87.5 % and right; point estimate 52 hit.** The first call on the true 15:51-label ob since 12-14 (the IEM feed timed out, so the KNYC reports were read from aviationweather.gov). A steady climb from 43 to 51.98 F (11.1 C) at 17:51Z, 18:51Z and 19:51Z: banked 52 at the *top* of 51-52, equal to the 08-14 group and flat. The equal&flat pool (n=22 {+0 ×5, +1 ×14, +2 ×3}) put 53-54 at ~78 %; the 16:00 market ~87.5 % on 51-52 and the NWS hourly peak (51) below the banked value took the +0 side (the 12-09 and 12-10 lesson). It settled **52 at 3:14 PM LST**, +0: error 0, the preliminary (high 52, low 41) equals the final, the top-of-bucket boundary held (16 of 24 since 11-04), and the market was surer by ~70 points (thirty-third). On equal&flat plateaus the market plus an NWS peak below the banked value has beaten the pool's +1 mode on 12-09, 12-10 and 12-21; the +1 mode won on 12-03, 12-08 and 12-13 when the market agreed with it.

**12-22: a clear, calm cold plateau, a between-obs peak of 47 over the banked 46; the market wrong, the pool right; point estimate 46 missed by one.** A late climb from 39 at 12:51Z to 46.04 F (7.8 C) at 18:51Z and 19:51Z: banked 46 at the *top* of 45-46, above the 08-14 group (45) and flat. The above&flat pool (n=15, not refreshed since 12-13: {+0 ×5, +1 ×9, +2 ×1}) put 47-48 at ~64 %; the 16:00 market ~83 % on 45-46 and the NWS hourly peak (46, equal to the banked value, cooling after 15h) took the +0 side, which I followed. It settled **47 at 3:40 PM LST**, between the 19:51Z and 20:51Z obs (46.04 F twice): +1, the eighteenth between-obs peak since 11-04; the top-of-bucket boundary crossed (16 of 25 since 11-04 held). The preliminary (high 47, low 37) equals the final. First pool win in the disagreement table since 11-05, and it breaks the 'follow the market on equal/above&flat plateaus' rule of 12-09/12-10/12-21: the market's +0 side has now won 3 of 4 on this shape (the +1 mode won on 12-03, 12-08, 12-13 when the market agreed with it); treat the 15:00 market as a prior, not a tie-breaker.

**12-23: a wet warm front, the high banked at 62 by 15:00 and never beaten; pool and market agreed and were right; point estimate 62 hit.** Rain in the morning, falling pressure, gusts and a dew point near the temperature (the 12-14 warning signs), yet the 18:51Z ob (16.7 C = 62.06 F) stood: banked 62 at the *bottom* of 62-63 (free boundary), shape falling (61 vs 62), 08-14 group 61. The falling pool (n=43 {+0 31, +1 10, +2 1, +4+ 1}) put 62-63 at ~92 %, the 16:00 market ~92.5 %, the NWS hourly peak (60) sat below: agreement, no row in the disagreement table. It settled **62** (+0; preliminary 62 at 1:54 PM LST, final re-tied at 11:59 PM LST; low 43 at 12:45 AM in both): error 0. The evening surge of 12-14 did not recur inside the LST day: the warm-front rise to 63 came at 00:51 LST on 12-24, inside the next day (check the first-LST-hour obs of 12-24).

**12-24: a wet warm sector, banked 64 at 19:51Z, +1 as a between-obs 5-minute peak to 65; pool and market agreed and were right; point estimate 65 hit.** Steady rain, a dew point equal to the temperature, gusts to 35 kt; the warm-front rise to 63 had already come at 00:51 LST (inside the LST day, banked via the 05:51Z hourly ob) and 17.8 C (64.04 F) at 19:51Z took banked to 64 at the *bottom* of 64-65 (free boundary), above the 08-14 group (62) and rising. The rising gap-0 pool (n=33 {+0 14, +1 15, +2 4}) put 64-65 at ~84 %, the 16:00 market ~95 %, the NWS hourly peak (62) missed the frontal timing by 3 F and was ignored (no disagreement-table row). It settled **65 at 2:32 PM LST** (19:32Z, between the 18:51Z and 19:51Z obs): +1, error 0, the preliminary high equals the final, and the preliminary LOW (59 at 4:43 AM) was superseded by **55 at 11:59 PM LST** (the cold front behind the warm sector, -4). The evening surge of 12-14 again did not recur: two wet warm-front days in a row (12-23, 12-24) settled within +0/+1 of the 15:00 banked value.

**12-25: a cold front passing at 23:58 LST; the high is a 12:00 AM LST 5-minute value, 55, in no hourly ob and no group; point estimate 55 hit.** The Dec 24 warm sector ended at 04:58Z (12.8 C = 55.04 F, the Dec 24 low); the new LST day opened with SPECIs of 12.2 C (54) at 05:11Z, 53, 52, then 10.6 C (51) at 05:51Z and a steady fall to 35. The pipeline's banked value was 51 (the 05:51Z ob and the 02-08 group), the true floor 54 (the 05:11Z SPECI) and, interpolating 12.8 C at 04:58Z to 12.2 C at 05:11Z, ~55 at 05:00Z. The 16:00 market (55-56 ~91 %) priced exactly that, the NWS hourly (37-39) and any daytime pool were beside the point. It settled **55 at 12:00 AM LST**: error 0, the preliminary high equals the final, and the preliminary LOW (36 at 11:16 AM) was superseded by **35 at 11:59 PM LST** (-1). The sixth first-LST-hour day (10-17, 10-27, 11-13, 11-24, 12-16, 12-25): max-of-groups misses it by 4, the largest such miss, which lowers the max-of-groups accuracy to 134/147 (91 %).

**12-26: a clear cold-air climb, banked 46 at 19:51Z, a between-obs 47; pool, market and NWS agreed on 46-47 and were right; point estimate 46 off by one (same bucket).** A steady sunny climb from 34 to 46.04 F (7.8 C) at 19:51Z: banked 46 at the *bottom* of 46-47 (free boundary), above the 08-14 group (44) and rising. The rising gap-0 pool (n=33 {+0 14, +1 15, +2 4}) put 46-47 at ~85 %, the 16:00 market ~94.5 %, the NWS hourly peak 46: all one bucket, no disagreement-table row. It settled **47**: a 5-minute 47 at 3:07 PM LST in the preliminary, re-timed to 7:19 PM LST in the final, and the afternoon (14-20 label) group 10083 (8.3 C = 47) caught it. Error +1 on the point estimate: the recent-subset mode (+0, 10 of 15 since 10-15) lost to the full-pool +1 (15 of 33), so the point estimate should not be tuned on a 15-day subset. Preliminary equals final for the high and the low (34 at 8:09 AM).

**Corrections, 2026-12-27.** (1) Kalshi *did* finalize KXHIGHNY-26NOV13, at **47** (49-or-below YES), the same value as the logged final CLI. The daily "still returns no markets" remarks (12-03 to 12-27) were false: the check read the top-level `markets` field, which is empty when markets are nested under `event`. They have been removed. All 159 dates' Kalshi settlement values are now in `track_record/kalshi_settlements.json`. (2) `precip_in` had been carried forward from the previous entry on 16 days since 11-05 (e.g. 12-24 logged 0.00 in, actual 3.03 in); it is now the CLI value, and those days' `regime` reads wet. Highs, lows, estimates and prices were not affected.

**Scoring the logged point estimates, 2026-09-16 to 2026-12-26** (`scripts/my_call_backtest.py`, 99 days): exact 61, within 1 F 93, right bucket 78, wrong bucket 21. A flat $10 YES on the called bucket at the 20:00 UTC ask, 91 tradeable days: 70-21, **-$124.07 on $875 (-14.2 %)**, day-bootstrap 95 % CI [-219, -31]. The market favourite on the same days: 77-14, -$39.80 (-4.6 %), CI [-120, +35]. Where the call and the favourite differed (9 days) the call went 1-8. Fills at the quoted ask are assumed.

**12-27: a clear, calm plateau of 46, banked 47 from the 17:51Z group; the market beat a thin pool; point estimate 47 hit.** Four equal readings (16:51Z-19:51Z) under the 08-14 group's 47, flat, gap 1. The flat gap-1 pool (n=12) gave 46-47 only ~35 %, the 20 UTC market ~91 % (90/91), the NWS hourly peak 47. It settled **47 at 2:42 PM LST**; the 20:15Z DSM had already said so. Preliminary equals final for the high and the low (35 at 6:48 AM). Another disagreement won by the market.

**12-28: a rain day with NE wind, banked 46 from the groups; pool, market and forecast agreed; point estimate 46 hit.** Flat at 45 from 15:51Z through 21:51Z, gap 1. The flat gap-1 pool (n=13) gave 47-or-below ~85 %, the 20 UTC market ~93.5 % (93/94), the NWS hourly peak 46. It settled **46 at 1:39 PM LST**, as both afternoon DSMs said. Preliminary equals final for the high; the low was revised from 43 to 40 (10:02 PM). 1.98 in of rain, a record for the date.

**12-29: an overcast, falling afternoon; banked 45 from the groups; point estimate 45 hit.** 45 at 17:51Z and 18:51Z, 44 at 19:51Z, gap 1. The falling gap-1 pool (n=21) gave 45-or-below ~61 %, the 20 UTC market ~80 % (79/80); the NWS hourly forecast ran 2-3 F warm. It settled **45 at 2:37 PM LST**, as both afternoon DSMs said. Preliminary equals final for the high; the low was revised from 40 to 37 (11:15 PM).

**12-30: early snow, then clear and dry with a NW wind; banked 44 from the groups; point estimate 45 missed by one, same bucket.** Flat at 44 at 18:51Z and 19:51Z, gap 0. The flat gap-0 pool (n=40) gave 44-45 ~88 % with a +1 mode, the 20 UTC market ~97.5 % (97/98). It settled **44 at 3:27 PM LST**; no further rise. Preliminary equals final for the high and the low (32 at 4:31 AM).

**12-31: a clear, calm climb; banked 46 at 19:51Z, still rising; point estimate 47 hit.** Gap 0, rising. The rising gap-0 pool (n=35) gave 46-47 ~87 % with a +1 mode, the 20 UTC market ~98.5 % (98/99). It settled **47 at 3:40 PM LST**, between hourly readings. Preliminary equals final for the high and the low (33 at 5:01 AM).

## A second zero-mass claim fell, for the same reason as the first — 2026-09-27

On 09-20 the two-point distribution's "never +2" broke. On 09-27 a second absolute claim
broke: the **equal subset had never shown a +0.0 excess** in 13 days, and day 14 was one.

The subset is days whose 3:51 PM snapshot exactly equals the morning six-hour group. Those
days had *always* gone on to exceed the group by at least +0.5 °C, and three consecutive
correct point estimates (09-22, 09-23, 09-25) rested on it. 09-27 came in at exactly +0.0.

**It is not dead, it is no longer absolute, and the difference is quantitative.** The
overall +0.0 rate is 22/58 ≈ 38 %. Zero in thirteen against that base rate has probability
0.62¹³ ≈ 0.2 %, so the effect was real and strong. One in fourteen ≈ 7 % is still far below
38 %. The correct edit is **"never" → "rarely, roughly 1 in 14"** — the identical repair the
two-point section needed a week earlier.

**Two absolute claims, one week apart, both predicted in this document's own limits
section, both stated in bold anyway.** The rule that keeps being relearned: a
zero-observation count is not zero probability. Write "not observed in n days" and carry
the interval.

### The specific error it caused, which is worth more than the tally

On 09-27 I used `0/13` as *literally zero* when forming the point estimate — and in the
same write-up, for the market comparison, used its Wilson upper bound of 24 % to argue no
edge existed. **Interval discipline applied to the market question and not to my own
forecast.** The point estimate would still have been 64, but P(63) would have been ~7 %
rather than unmentioned, and the call would not have listed `P(67+) 1 %` while omitting a
more likely outcome on the other side. State the interval on both sides or on neither.

## "Banked" means every reading, not every hourly reading — 2026-09-28

The 3:51 PM call treats the day's maximum so far as banked and asks how much more the
afternoon will add. On 09-28 the banked figure was taken as 16.1 °C, the morning group and
the 15:51 hourly snapshot. **A SPECI at 3:38 PM had already read 16.7 °C = 62.06 °F**, in
the same aviationweather response the hourly obs came from. The trace pull kept only the
`:51` rows.

So the call asked "will the day add +0.5 °C?" about something that had already happened.
It was still right — point estimate 62, settled 62, and the afternoon group came in at
exactly 16.7 °C (+0.6, on the lattice, the gap's seventh named test survived) — but it was
right about the future when the answer was already in the past. That is the 09-16 lesson
again, and this time the evidence was in a response I had fetched and not read.

Two consequences:

* **Banked = max(hourly, SPECI, groups) at call time.** SPECIs are irregular but they are
  real observations of the continuous trace.
* **The SPECI fed the six-hour group.** The group read 16.7 °C while every hourly
  snapshot in its window read 16.1. That is direct confirmation that the group reads the
  continuous trace rather than the hourly lattice, and it is how the SPECIs should be
  thought of: partial, early sightings of the value the group will report.

The conditional statistic (afternoon group minus 15:51 snapshot) is still correctly defined
on the hourly ob and is not changed by this. What changes is the question put to it: it is
the distribution of *what exceeds the 15:51 ob*, and when a SPECI has already exceeded it,
part of that distribution has been realised and must be conditioned out.

## Honest limits

* **n = 28 for the preliminary**, not 51. Twenty-three of the logged days never recorded a
  preliminary-versus-final comparison, and the NWS CLI archive retains only about a week,
  so that evidence is permanently gone. The split rests on twenty-eight days.
* ~~A two-point distribution with zero mass elsewhere on n = 27 is exactly the kind of
  clean result that gets ragged with more data.~~ **It got ragged on day 28 — see the
  section above.** This limit was written before 09-20 and called the outcome correctly,
  which is the one encouraging thing about the episode. The direction (never high) still
  holds at 28/28.
* One station, one warm season. Nothing checked at KPHX or KLAS.
* The 98 % for max-of-all-same-day-groups is what makes the 204/204 settlement reconstruction
  credible, but it is measured on the same kind of days that reconstruction used. 08-27
  shows the failure mode is sensor contamination, which autumn frontal precipitation should
  make *more* common, not less.
* **Spanning evening groups stay excluded, and 09-14 confirms that is right.** The
  8 PM 09-13 – 2 AM 09-14 group reads 75.92 °F, which rounds to 76 and exceeds the
  settlement of 75 — because that 75.92 is Sep 13's evening warmth (18:51 read 75.92),
  not Sep 14's 12:52 AM peak. The window straddles both days and belongs to neither. A
  naive "just include the evening group" fix would have returned 76 and been wrong.
* Evening groups spanning two local days are excluded throughout, per
  `six_hour_group_covers_local_day()`.
