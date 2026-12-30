# Audit of data/panels_wide (2026-12-26): verdict FIX

Own code in `scratch/audit_wide/` (s1..s18), nothing reused from the builder. Store read as built at 08:12:52 UTC.
The store is a faithful copy of the archive's 5m files, except bnx_presplit. The archive itself is wrong on a few
market-wide bars, which the builder's checks could not see (its daily, monthly, 1m and mostly 1d files agree).

## Must fix

1. **bnx_presplit is cut 2,928 bars short.** The store ends 2023-01-31 23:55. Real bars run to 2023-02-11 03:55
   (last close 119.93). The monthly 2023-02 file lacks them; the daily files 2023-02-01..11 of BNXUSDT have them,
   and BNXUSDTSETTLED agrees. Cause: a segment's tail is not searched for daily files.
2. **2024-10-28 19:55..21:10 UTC, 16 bars, 210 coins.** 20:00..21:05 are flat zero-volume fillers, 19:55 and 21:10
   partial (about 0.55 and 0.05 of the volume). Trades exist for all of them. Close-to-real price error: median about 0.7%,
   up to 1.65% in 22 sampled coins. The archive's 1d file has the same hole.
3. **2025-01-29, 237 coins.** 01:25 and 01:30 are flat fillers with zero volume; 01:20 and 02:40 hold about 0.53 and
   0.16 of the volume; 01:35 is short for some coins. Price error up to 2.4% (spell 01:30).
4. **2025-01-14 13:30 and 15:00, 231 coins.** About 0.87 and 0.36 of the real volume; prices up to 0.28% off.
5. **2023-11-14 11:35, 160 coins.** About 0.81 of the real volume; prices up to 0.37% off.
   Right source for 2-5: `daily/aggTrades/<SYMBOL>/` (first/max/min/last price, sum of quantity per 5 minutes). It
   reproduced ordinary days, and the 1d volume on 2025-01-29 and 2023-11-14. List: `scratch/audit_wide/faulty_coin_days.csv`.
6. **Funding for December 2026 is absent for 282 columns** (funding = 0, fundset = 0). Source: the monthly 2026-12
   funding files once published. Until then no run may read December as zero funding.
7. **Funding has no archive file, yet reads as zero:** icp 2021-05..2022-08, tlm 2021-07..2023-02, bnx_presplit whole
   life, jup 2024-01, qtum 2020-02. Mark these spans in meta and keep strategies out of them, or fill from a real source.
8. **31 columns end 2026-12-24 23:55, not 12-25 as BUILD.md says** (tlm and turbo..zrx in column order, plus the three
   Chinese names). Their 2026-12-25 daily files are in the archive now: rebuild online.

## Checked

| # | check | result |
|---|---|---|
| 1 | ts.npy sha256; 9 main columns, 8 fields; float64, C order, column order | identical / pass |
| 2 | universe from the 1d files of all 947 USDT perpetual names; archive listing taken again (1,121 names) | 336 symbols in, none wrongly in. The 31 passing names left out: 30 stocks, funds, oil, metals or PAXG, plus ANT (2026 relisting, weekend volume 0.11 of weekdays) |
| 2 | delisted included | 56, e.g. luna 2022-05-12 15:30, srm 2022-11-15 04:30, ftm 2025-01-06 09:00, eos 2025-05-21 08:55 |
| 3 | every bar of all 337 coins against the zips (not only 25 pairs) | identical, except item 1 |
| 4 | all 1,647,731 settlements, time and rate, 336 coins; 99 coins change interval | identical |
| 5 | 3,972 suspicious, 1d-disagreeing and random coin-days against the daily file | 1,137,884 bars, 0 different |
| 5 | random ordinary coin-days against raw trades | no fault; stray one-tick differences |
| 6 | first and last bar, NaN inside, values outside | pass, except item 1 |
| 7 | ETHUSDT against the main column | 734,688 shared bars, 99.997% identical closes: the builder's figures repeat |

On 2023-08-16 the 1d file is wrong, not the 5m bars: the builder's worry about that day can be dropped.

## Warnings

- **The main store has the same faulty bars.** Zero volume at 2024-10-28 20:00 in xrp, ada, doge, bnb and at
  2025-01-29 01:25 in those plus fartcoin, while trades exist. 2025-01-14 and 2023-11-14 are short there too.
- Smaller faults: 60 more coin-days where the 5m volume is below the 1d volume (up to 0.9% of the day), mostly one bar each.
- mina lacks 13 traded bars of 2023-02-06 (the contract was settled and relisted a day later); bch lacks 2019-12-31.
- Real exchange halts, correctly flat: 2021-03-02 01:05-01:55, 2022-05-01 22:30, 2022-05-28 16:40, 2023-09-12 08:35,
  2024-10-28 16:25, 2025-08-29 06:20. Long halts: icp, tlm, aia. All have valid = 1, so use a volume filter.
- The missing 04:00 settlement on 2026-06-24 (185 coins) is also absent for hype and fartcoin in the main store: treated as real.
- Checking 2-5 used samples of 12 to 22 coins per day; the coin counts are the coins alive then.
