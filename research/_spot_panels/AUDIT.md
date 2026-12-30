# Independent audit of the spot 5-minute panels (2026-12-26)

Verdict: DEFECTIVE, small and repairable. Time alignment, units, listing dates and holes are right, but 261 bars
(about 30-65 per coin, 0.005%) carry wrong values, and several of them sit in the tail the lab wants to use as hedge risk.
Code and tables: `scratch/audit_spot/` (a1 raw rows, a2 gaps, a3 follow-up, a4 every hour against REST, a5 corrected gaps).

## Must fix
1. **261 bars come from faulty monthly archive files** (222 with a wrong price; close off by >10 bps on 123, >50 on 33,
   >100 on 18). REST 5m differs; the archive's DAILY file agreed with REST on every one of the 42 bad bars tested
   (8 coin-days). The builder lets the monthly file win, even where the daily file is already on disk (2020-12-21).
   List with right values: `scratch/audit_spot/panel_vs_rest_bad_bars.csv`; per day: `panel_vs_rest_by_day.csv`.
   Main days: 2020-12-21 13:15-13:45, 2021-01-11 08:00-08:10, 2021-04-22 02:05-02:20, 2021-04-23 01:40-02:45 (all coins);
   DOGE 2021-12-03 to 12-26. Worst closes: DOGE 2021-04-23 02:15 +401 bps, XRP 2021-01-11 08:05 -301, BTC same bar -272.
   Fix: on those days the daily file (or REST) must win over the monthly file.
2. 2020-12-21 13:50-14:05 (4 bars, 7 coins): no bar at REST; the panel has flat zero-volume bars marked valid 1. Set valid 0.

False gap episodes this creates: 2021-01-11 08:05 (BTC +287, XRP +315, ETH +235, ADA +187, BNB +186),
2021-04-23 02:15 (DOGE -359, XRP -268), 2020-12-21, and SOL's only pre-2026 gaps (max 88 bps, really 0).

## Warnings
- Halts marked valid: 2021-02-11 02:20 (17 bars) and 2023-03-24 11:30 (14 bars) have zero volume in all coins and a frozen
  price; Binance publishes them so, but spot could not be traded. With the holes that follow, spot was shut 2 h 40 min and
  2 h 30 min. False gaps there: ADA +343, XRP +214 (2021-02-11), ETH -265, BTC -209 (2023-03-24). Treat as holes.
- Perp moves while the spot hole is open (hedge leg not tradable): DOGE +1170 bps high 2020-12-21, DOGE +888 / -491
  2021-04-20, ADA +672 2021-08-13, SOL -551 2021-04-20. A gap measure on valid bars misses them (`holes_perp.csv`).
- Perp high/low spikes with no spot counterpart (lab perpetual panels, not checked here): ETH high 323 against spot 119.61
  on 2020-03-13 02:35 (17,004 bps), ADA low 0.02286 against 0.04791 on 2020-02-28 17:15, XRP lows of June-Oct 2020,
  BTC high 48,168.6 against 39,799.97 on 2021-07-26 01:00. They dominate any harsh high/low mark.
- 5m archive bars open at the previous close where the 1h file opens at the first trade: DOGE 860 hourly opens differ
  (2019-20, median 15 bps, max 108). Binance's own convention, not a build error.
- The hourly file `data/ext/prices` has some of the same monthly-file faults (ADA 2021-04-23 01:00 closes 1.10345; REST 1.09952),
  so agreement with it does not prove a bar right.
- DOGE: 13,278 zero-volume bars in 2019-20 (longest run 1 hour). HYPE has 3 months only; its small tail says nothing about a crash.

## Checks
| check | result |
|---|---|
| raw zip rows, every bar (not only a sample) | 5,299,235 rows, 0 differences; millisecond and microsecond files both right |
| sample: 5 per coin and year + 2024-12-31, 2025-01-01, last two days | 390 of 390 identical (HYPE only 10; all its bars compared) |
| REST 5m, 3 days per coin + 2026-12-26 | 0 differences |
| REST 1h, every hour of every coin | flagged the 261 bars above; nothing else but open/high/low conventions |
| official SHA-256, 4 random zips per coin | 32 of 32 match |
| lag -1 / 0 / +1, every coin and year | lag 0 wins everywhere; lowest ETH 2019 0.567 (launch days), then DOGE 2020 0.924; other lags within +-0.145 |
| hourly closes | identical except XRP 2022-04-29 09:00 (3 bps) and DOGE 2021-12-05 06:00 (34 bps): the panel is wrong in both |
| holes asked again at REST | BTC, SOL, DOGE: 0 bars returned |
| OHLC order, prices <= 0, NaN on valid bars, negative volume | none |

## Gap perp / spot - 1 in bps, bad bars corrected and halts left out (`gap_year_corrected.csv` has every year)
| coin | median by year | p99 by year | worst closes |
|---|---|---|---|
| btc | 3.6-5.9 | 6.5-23.5 | 2021-05-19 13:40 -403; 2019-09-08 18:25 -364; 2020-03-13 02:15 -333 |
| eth | 4.1-5.9 | 6.8-33.5 | 2021-05-19 13:05 -1649; 2019-11-27 08:20 -1459 (launch); 2023-08-17 21:40 -384 |
| xrp | 4.7-8.3 | 8.7-43.0 | 2025-10-10 21:15 -1205; 2021-05-19 13:40 -1084; 2020-12-11 23:55 -669 (145 bars over 100) |
| ada | 5.2-7.9 | 11.1-42.3 | 2021-05-19 13:35 -2310; 2020-02-28 17:20 -656; 2021-09-07 15:10 -423 |
| doge | 4.7-10.4 | 8.1-57.3 | 2021-05-19 13:35 -832; 2021-01-29 04:35 -783 (hour mean -535); 2021-01-31 18:50 -712 |
| bnb | 4.5-9.0 | 8.6-49.1 | 2021-05-19 13:05 -1101 and +624 the same day; 2021-09-07 15:05 -461; 2023-08-17 21:40 -339 |
| hype | 4.9 | 11.0 | 2026-10-01 14:45 -24 |

Worst hour (mean gap), 2021-05-19 13:00: ADA -931, ETH -571, XRP -441, BNB -369, DOGE -298, BTC -146.
Largest loss for long spot / short perp (rise of the gap inside one day): ADA 2341, BNB 1725, ETH 1691, XRP 1301, DOGE 1125, BTC 423.

## SOL: spot panel against the lab's perpetual panel
| year | closes identical | median gap | max gap | after correcting the spot bars |
|---|---|---|---|---|
| 2020 | 99.98% | 0 | 51 | 100%, max 0 |
| 2021 | 99.98% | 0 | 88 | 100%, max 0 |
| 2022 | 100.00% | 0 | 1.0 | 100%, max 0 |
| 2023-2025 | 100.00% | 0 | 0 | 100%, max 0 |
| 2026 | 33.95% | 4.09 | 27 | last identical day 2026-04-30 |
| from 2026-05-01 | 0.8% | 5.27 | 27 (p99 9.5) | |

Open, high, low and VOLUME are the spot values too (all five fields equal on 99.97-100% of bars up to 2026-04-30). The panel
starts 2020-08-11, while the first SOL funding is 2020-09-14.
