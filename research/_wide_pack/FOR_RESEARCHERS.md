# The wide store: what a researcher needs to know

Written by the lead from the builder's notes and the independent audit, research years only. This is the only
file of this folder a researcher reads (the others hold listings and remarks that reach past the research years).

## What it is

- `w = ctx.widen()`: 346 coins = the lab's 9 first, then 337 other Binance USDT perpetuals (lower-case symbol
  without USDT, e.g. `link`, `1000pepe`), every one whose 30-day median daily dollars ever reached 100 million.
  56 of them were delisted or migrated: their columns end (NaN, valid 0) on their last bar.
- Same 5-minute grid and meaning as the main store. The archive starts 2020-01-01.
- Checked independently: every bar of all 337 coins equals the exchange's public archive files; all 1.65 million
  funding settlements (time and rate) equal the archive; 99 coins change their funding interval over time.
- About 40 to 60 coins are tradable on a typical day from 2021 on (5 to 10 in late 2020), by `tradable(w)`.

## Traps

1. **Halts look like flat bars.** During an exchange halt a coin keeps its last price with valid = 1 and
   volume 0. Long ones: icp 2022-06-10..2022-09-27, tlm 2022-06-09..2023-03-30. Short market-wide ones (minutes):
   2021-03-02 01:05-01:55, 2022-05-01 22:30, 2022-05-28 16:40, 2023-09-12 08:35, 2024-10-28 16:25,
   2025-08-29 06:20. Never open or change a position in an hour without traded dollars: the order-size mark
   (g) fails on it, rightly. The liquidity rule drops a halted coin only after about two weeks.
2. **Four stretches where the exchange's archive is wrong** (flat or short bars while trades took place):
   2023-11-14 11:35, 2024-10-28 19:55-21:10, 2025-01-14 13:30 and 15:00, 2025-01-29 01:20-02:40. For the 337
   new coins these bars were rebuilt from the trade record and are right. The lab's own xrp, ada, doge and bnb
   (and fartcoin on the last day) still carry them: 14 flat bars on 2024-10-28 20:00-21:05 and 2 on 2025-01-29,
   prices stale by under 1%. A result that hangs on those bars is wrong; say so if you see it.
3. **Funding**: every settlement the exchange records is in the store, with its real time and interval (1, 2,
   4 or 8 hours, changing over time for 99 coins). One exception: `bnx_presplit` has no funding record before
   February 2023 and reads as zero there: keep a funding-based rule out of it. During a halt there are no
   settlements.
4. **bnx is two columns**, `bnx_presplit` (ends early 2023) and `bnx`: the unit changed about 1:100.
5. **Moves above 30% in five minutes are real prints** (586 of them on 267 coins): not errors, and exactly
   what a short position must survive. Report the worst single-coin day of any book with shorts.
6. **A column exists if the coin EVER qualified.** The list of names is hindsight; only `tradable(w)`, read at
   the decision time, may decide what is held. Never rank, filter or size by anything computed over a coin's
   whole history.
7. A position in a coin whose data ends is paid out at its last close, with costs. A long in a coin that
   collapses loses, a short wins: both are in the data.
