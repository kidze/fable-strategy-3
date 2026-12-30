# events: scheduled events (FOMC, CPI, jobs report, monthly expiry)

Research scope only (to 2025-12-26). Discovery = 2020-10..2022-12, confirmation = 2023-01..2025-12-25. Costs v2 plus
real funding. Scripts s1..s11 and common.py in this folder; tables in scratch/events/; sweeps in sweeps/ and the ledger.

## Verdict
Two event effects survive costs: (1) after an FOMC statement Bitcoin keeps going the way of its first 15-30 minutes
for one to four days; (2) Bitcoin and Ether fall in the four hours before the monthly expiry. CPI and jobs-report
rules: nothing. Both survivors are rare (8 and 12 events a year), were found by searching, and are NOT visible in
2017-09..2020-09. Treat them as candidates, not as proof.

## Ideas in the order tried
| # | idea | variants | result | verdict |
|---|------|----------|--------|---------|
| 1 | drift before / on / after FOMC, CPI, NFP, expiry (BTC, ETH, basket; 1h..7d) | 378 windows | 19 with same sign both periods and t>=1.5 in discovery | about what luck gives |
| 2 | expiry placebos (other days, weeks, hours, coins) | about 60 | only the last Friday, 04-08 UTC, falls in both periods | kept |
| 3 | first move after a release, continue or fade (event study) | 150 | FOMC 30 min continues; CPI/NFP mixed | FOMC kept |
| 4 | rate surprise (2-year yield on the day, traded once published) | 24 | signs flip between periods | nothing |
| 5 | FOMC by outcome (hike / hold / cut) | 9 | 6 cuts, 11 hikes; no t above 1.7 | nothing |
| 6 | funding settlements | - | done by intraday_clock (nothing), not repeated | - |
| 7 | volatility around events | 48 cells | BTC 1h move 2-2.6x normal in the first hour after FOMC/CPI (NFP 1.4-1.7x), normal again after 4h; before events about normal | no rule |

## Event-study numbers (bps per event; t; before the account)
| rule | 2020-22 | 2023-25 | 2017-09..2020-09 (spot hourly) |
|---|---|---|---|
| BTC follow FOMC first 30 min, exit +72h, net 12 bps | +433, n=18 | +179, n=24 (all 42: +288, t 4.0, hit 76%) | first 1h: -171, t -1.3, n=24: SIGN FLIPS |
| same, exit +48h | +253 | +139 (all: +188, t 3.0) | -213, t -1.8 |
| BTC 4h into monthly expiry (gross, long side) | -70, t -2.1, n=27 | -38, t -3.2, n=35 | +3, t 0.1, n=37: ABSENT |
| basket 12h into FOMC (excess over same clock) | +101, t 1.5, n=18 | +62, t 1.5, n=24 | BTC raw +68, t 1.1 |
| BTC 12h into CPI (excess) | +73, t 1.6, n=27 | +34, t 1.9, n=35 | -21, t -0.4: dropped |
| basket first hour after FOMC (long) | +130, t 3.4 | +25, t 0.8 | - |

Placebos for the FOMC rule: 4000 random sets of 8 non-meeting days a year at 18:00 UTC reach the BTC +72h mean in
0.1-0.2% of draws; in the account, 300 random calendars reach the primary's Sharpe in 0.3-0.7% (median Sharpe
0.2-0.3, p95 0.9-1.0). Same calendar shifted by -3..+3 weeks: Sharpe 0.0 to 0.84 against 1.35. These p-values do
not pay for the search (first-move window, hold and coins were chosen after looking).
Expiry short moved to other days (-21..+7 from the last Friday): only day 0 is positive (Sharpe 1.11; rest -1.5..0.2).

## Sweeps (full account, gross 1; all in the ledger with curves)
| sweep | n | median CAGR / Calmar / Sharpe | share growing | walk-forward CAGR / Calmar / Sharpe |
|---|---|---|---|---|
| fomc_reaction (window x hold x coins) | 60 | +11% / 0.46 / 0.73 | 95% | +9% / 0.34 / 0.56 |
| fomc_ensemble (3 windows x 3 holds) | 72 | +16% / 0.68 / 0.98 | 100% | +17% / 1.51 / 1.23 |
| pre_expiry_short | 24 | +3% / 0.37 / 0.71 | 92% | +2% / 0.40 / 0.62 |
| pre_fomc_long | 18 | +3% / 0.18 / 0.36 | 89% | +2% / 0.19 / 0.34 |
| cpi_reaction (follow and fade) | 32 | -3% / -0.07 / -0.07 | 44% | +6% / 0.24 / 0.39 |
| nfp_reaction (follow and fade) | 32 | -2% / -0.09 / -0.16 | 28% | -5% / -0.13 / -0.24 |
| event_book (sleeve sizes, hours, coins) | 324 | +31% / 1.69 / 1.35 | 100% | +25% / 2.21 / 1.58 |

## Entries (2020-10..2025-12-26; all pass the seven marks)
- primary.py: FOMC reaction. BTC+ETH half each, BTC's direction over 15/30/60 min, closed after 48/72/96h.
- alt1.py: expiry short. BTC+ETH short from 04:00 to 08:00 UTC on the last Friday.
- alt2.py: event book = primary (gross 1) + expiry short (gross 2) + long BTC+ETH 12h into FOMC (gross 0.5).

| entry | CAGR / drop / Calmar / Sharpe (size 1) | double cost | 1h late | size for 25% drop: CAGR (since 2022) |
|---|---|---|---|---|
| primary | +18.3% / -17.5% / 1.05 / 1.35 | +17.3% | +17.4% | x1.37: +25.5% (+20.9%) |
| alt1 | +4.9% / -4.4% / 1.12 / 1.11 | +3.5% | +2.1% (Calmar 0.22) | gross cap 3 reached, drop 13%: +15.0% (+9.9%) |
| alt2 | +32.9% / -12.9% / 2.55 / 1.77 | +27.4% | +27.2% | x1.81: +60.2% (+46.8%) |

By year at size 1, primary: 20:+13 21:+22 22:+13 23:+2 24:+32 25:+15. alt2: +19 +49 +31 -2 +53 +27.
An independent holding-by-holding replay on 5-minute opens (s10) agrees with the engine (alt2 34.0% vs 32.9%).
Daily correlation with the plain trend book and with BTC: about 0.0 (the three sleeves with each other 0.0 to 0.2).

Past and plan (PROTOCOL 9; plan = lower of walk-forward and past Sharpe x 0.25, at the official size):
| entry | past | plan |
|---|---|---|
| primary | +25%/yr | about +5%/yr |
| alt1 | +15%/yr | about +3%/yr |
| alt2 | +60%/yr | about +9%/yr |

## Why it should keep working
- FOMC: since 2020 crypto trades as a rate-sensitive asset; a statement is read over days (press conference,
  notes, funds that rebalance slowly, Asia and Europe the next day), so the first move is often too small. The
  other side: traders fading the announcement spike. Breaks if crypto stops reacting to the Fed, or if the
  first move starts to overshoot (as it did, sign-wise, before 2020).
- Expiry: the last Friday is when the large option and dated-futures positions settle (08:00 UTC on Deribit);
  holders roll or close and dealers unwind hedges into the fix. The other side: people who must trade before
  the fix. It is a known pattern that anyone can trade, so it may fade; it did not exist before these markets
  were large.

## Weak points
1. Few events: 42 meetings. Best 3 removed, the BTC +72h mean falls from +288 to +212 bps; the 4-coin-plus basket
   is carried by a handful of 2021 moves, which is why the entries use BTC and ETH only (chosen after seeing that).
2. The first-move window matters: 15 and 30 min work, 60 min is weak (placebo p 0.2), 2-4h is nothing.
3. 2017-09..2020-09 shows the opposite sign for FOMC (n=24) and nothing for expiry. This is a "since 2020" effect.
4. 2023 is flat or negative in all three.
5. Selection: about 400 drift windows and 500 account variants. The expiry hour was picked from the scan.
6. alt1 loses most of its edge when orders are one hour late (15 min late: 88% kept). It needs a working
   scheduler; a missed exit is a real risk.
7. The FOMC date list in _core.py must be extended by hand each year for the pre-statement long (the reaction
   sleeve takes its dates from the data pack and needs no list).
8. At the official size alt2 spends 10% of the time in the market with up to 3x gross: a gap on a single event is
   the main risk (worst past day -13.5%).

## Lab notes
- capacity(): an earlier version failed alt1 on mark g because it did not apply the gross cap; the current
  judge reads real orders and passes it.
- A book like alt1 cannot reach a 25% drop under the gross cap of 3; official_scale then reports a meaningless
  "x29.79" (the figures themselves are right, the cap applies).

## Next tests
1. FOMC minutes (19:00 UTC, three weeks later), ECB and BoJ decisions: same follow-the-first-move rule, no tuning.
2. The same FOMC rule on stock-index or gold intraday history since 2015 as an outside check of the mechanism.
3. Expiry: split by size of open interest into the expiry and by max-pain distance (needs Deribit data).
4. Use the events as an overlay on the trend book (position in the event window only), not as a separate account.

## Round 2: final entry (strategies/events/final.py, 2026-12-26)

primary.py plus the lab's liquidity rule; same settings, PARAMS and NEIGHBOURS. All seven marks pass. Checks:
scratch/events/final_checks.py (2020-10-01 to 2025-12-25, size 1 unless said), in the ledger as final_round2_checks.
BTC and ETH pass the rule on all 1,914 day ends, so the targets equal primary's exactly (253 rows). With ETH made
untradable by hand in a test, its held target went to 0 at that day end and BTC was unchanged.

| allowed change, on its own | growth/yr | worst in-bar drop | Calmar | Sharpe |
|---|---|---|---|---|
| audited entry (primary) | +18.3% | -18.6% | 1.05 | 1.35 |
| 1 liquidity rule | +18.3% | -18.6% | 1.05 | 1.35 |
| 2 settings, 3 fixed output, 4 family notes (no target changes) | +18.3% | -18.6% | 1.05 | 1.35 |
| reference only: alt2, with the two dropped sleeves | +32.9% | -14.1% | 2.55 | 1.77 |

| by year | 2020 (Oct on) | 2021 | 2022 | 2023 | 2024 | 2025 (to 12-25) |
|---|---|---|---|---|---|---|
| audited entry and final (identical) | +13.0% | +21.9% | +13.4% | +1.7% | +32.4% | +14.6% |
| final at official size x1.37 | +18.1% | +30.6% | +18.2% | +2.3% | +46.1% | +20.4% |

From 2022-01-01 both are +15.1%/yr, Calmar 1.09, Sharpe 1.17 (no gap). Official size: +25.5%/yr, in-bar drop -24.9%,
since 2022 +20.9%/yr. Plan (PROTOCOL 9, Sharpe x 0.25): about +5%/yr. First holding: 2020-11-05 19:15 UTC.

| final | growth/yr | in-bar drop | Calmar | Sharpe | at x1.37: growth, drop |
|---|---|---|---|---|---|
| as it is | +18.3% | -18.6% | 1.05 | 1.35 | +25.5%, -24.9% |
| without its best 3 meetings | +12.0% | -18.6% | 0.69 | 0.99 | +16.5%, -24.9% |
| without its best 5 meetings | +8.6% | -18.6% | 0.49 | 0.75 | +11.6%, -24.9% |
| orders 15 minutes late | +18.9% | -13.5% | 1.41 | 1.40 | +26.3%, -18.1% |
| orders 60 minutes late | +17.4% | -13.9% | 1.28 | 1.36 | +24.2%, -18.3% |

42 meetings, 27 up; the best five are 51% of the whole result. Survivorship: the book trades only BTC and ETH, so
limiting it to BTC, ETH, XRP, ADA, BNB changes nothing. Information only (not a candidate): the same rule spread over
those five made +19.3%/yr, drop -16.2%, Calmar 1.22 (from 2022: +15.0%/yr).
Mark f (growth / Calmar): windows 10-15-30 +18.0% / 0.87; 30-60-120 +12.8% / 0.60; hold 48h +14.8% / 0.91; hold 96h
+22.5% / 1.33; middle 0.89 (0.52 needed). These step the blend; single windows are far less even (audit), still true.
Before the sealed run: meetings come from ctx.ext("macro", "fomc_events"), not the date list in _core.py. If that pack
has no 2026 rows the book holds nothing in the sealed year. Not checked here (sealed).
