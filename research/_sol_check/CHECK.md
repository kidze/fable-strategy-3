# Independent check of the SOL volume correction (2026-12-26)

**Verdict: the correction is right, and the corrected figures are the truthful ones under the lab's own rule.**
It does not flatter the order-size mark. The higher growth is real under the rule, but it comes from 179 days on
which SOL happened to rise strongly, so it should not be read as proof of a better strategy.
Two code faults were found beside it. Neither changes any of the nine finals; one must be fixed before the
wide-universe wave is judged.

Research years only (nothing after 2025-12-26 05:05 UTC). Own code: `scratch/sol_check/` (c1 to c8, `mysim.py`).

## 1. The pack against the public archive: confirmed

- 25 months of SOL perpetual hours (the six for the spread: 2020-10, 2021-05, 2022-12, 2023-10, 2024-03, 2025-08,
  whose file checksums also match; plus the months around the gate's dates): every hour equal, largest
  difference $0.00, no hour missing. One month for each of the other eight coins: also equal.
- The panel's SOL volume IS the spot market's: against Binance spot SOLUSDT the monthly sums agree within 0.01%
  (2021-05, 2023-10, 2025-08).

Panel dollars divided by the perpetual's dollars, on shared hours:

| year | SOL | BTC | ETH | XRP | ADA | DOGE | BNB | HYPE | FARTCOIN |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | 0.271 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | | |
| 2021 | 0.322 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | | |
| 2022 | 0.192 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | | |
| 2023 | 0.166 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | | |
| 2024 | 0.235 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | | 1.000 |
| 2025 | 0.168 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

So the understatement is 3.1 to 6.0 times depending on the year ("4 to 6" is slightly narrow; the protocol's
"17 to 32%" is right). **No other coin has the problem** (largest yearly gap 0.04%). Single odd hours only:
2024-10-28 20:00 is a zero in the archive itself, for SOL too.

## 2. Time rule: confirmed, with one small fault

- Each SOL value equals the pack's hour, stamped at hour open + 1h. Nothing after the end. Other coins unchanged.
- The pack's own `available_at` is one minute later (open + 1h01m). Harmless: orders fill five minutes later.
- Before the perpetual's first hour (first value known 2020-09-14 08:00) the full context shows nothing. Right.
- Cuts at 8 moments from 2020-09-14 08:00 on: identical to the full context, hourly and daily.
- **Fault:** for a context that ends BEFORE 2020-09-14 08:00, `if len(q):` is false, so the replacement is skipped
  and spot volume is shown (222 hours at a cut on 2020-08-20, 817 at 2020-09-14 07:30; the full context shows 0).
  `tradable()` is still the same on all cuts tried there, since spot SOL was far under 100 million, and scoring
  starts 2020-10-01. No result changes. Fix: blank SOL when `q` is empty.
- "An hour the archive lacks falls back to the panel's figure" would be spot volume. It never happens: no hour is
  missing in the research years.

## 3. The liquidity gate: same for the seven majors, but the code does not match the wording for new listings

Own version (30 real days, median, in at >= 100 million, out at < 50 million) against `lab.tools.tradable`, 2,301 days:

| coin | days that differ |
|---|---|
| ETH, SOL, XRP, ADA, DOGE, BNB | 0 |
| BTC | 1 (October 2019, before scoring; the lab adds an empty day at the start) |
| HYPE | 14 (lab opens 2025-06-15, the rule as written 2025-06-29) |
| FARTCOIN | 13 (lab opens 2025-01-06, the rule as written 2025-01-19) |

**Why:** the daily sum turns days before a coin's listing into 0, not "unknown". The 30-day window is then "full" from
day one and a busy new coin opens after about 16 days. PROTOCOL (07:04 UTC, 2a) says "a new listing needs 30 full days
of history first". When I count pre-listing days as zero, my version equals the lab's on every day, so this is the
whole cause. The nine finals hold only the seven majors (events: BTC and ETH), so they are not affected. **The wide universe is made of new
listings and would be.** Fix: `.sum(min_count=1)` in `tradable()` (the part-day of listing then still counts as a day).

SOL:

| | first tradable | leaves |
|---|---|---|
| old (spot) volume | 2021-04-29 | out 2022-12-11 to 2023-01-21, 2023-06-04 to 07-21, 2023-09-18 to 10-30 (130 days) |
| corrected | 2021-03-11 | never; lowest median in 2022-23 is 186.7 million |

179 days come back: 49 in 2021 and 130 in 2022-23.

## 4. Order size (mark g): confirmed exactly

I replayed the three accounts with my own simulator. Official size, growth, worst in-bar drop and number of
orders match the judge to the last printed digit, before and after. Orders are for a $100,000 account.

| final | | orders | under 1% | largest since 2022 | judge stored | mark g |
|---|---|---|---|---|---|---|
| xsection | before | 44,831 | 99.996% | 1.034% SOL | same | fail |
| | after | 45,214 | 100% | 0.189% ADA | same | pass |
| carry_funding | before | 10,267 | 99.971% | 1.222% SOL | same | fail |
| | after | 10,576 | 99.981% | 0.455% ADA | same | pass |
| intraday_clock | before | 5,460 | 99.963% | 1.086% SOL | same | fail |
| | after | 5,547 | 100% | 0.766% ADA | same | pass |

- The three failures were each one or two SOL orders. Against real perpetual volume, the OLD books pass too
  (largest since 2022: 0.206%, 0.402%, 0.766%), so the pass does not depend on the new gate.
- SOL's largest order on real volume, any year: 0.18% / 0.19% / 0.59%.
- carry_funding still has two orders far above 1%: XRP 7% and DOGE 24% of the hour on 2021-03-02 01:05, an hour when
  almost nothing traded on the exchange. The rule allows it (before 2022, under 1% of orders).
- xsection has 2 orders in hours with zero recorded volume. The judge leaves them out of the count, not as failures.

## 5. Fairness

Growth a year at the official size. I rebuilt every final with the old and the new gate; both rebuilds hit the stored
figures exactly, so **the whole change comes from the gate and nothing else** (no code, cost or setting drift).

| final | before | new gate, old size | after | size before / after | targets changed for other coins? |
|---|---|---|---|---|---|
| carry_funding | 31.5% | 36.9% | 40.9% | 1.33 / 1.46 | yes (ranking) |
| events | 25.5% | 25.5% | 25.5% | 1.37 / 1.37 | no change at all |
| intraday_clock | 33.5% | 39.7% | 39.7% | 1.41 / 1.41 | no |
| intraday_momo | 50.1% | 54.9% | 61.6% | 0.91 / 1.00 | no |
| macro_fed | 43.8% | 47.5% | 47.5% | 1.38 / 1.38 | no |
| trend_slow | 37.9% | 41.2% | 41.2% | 1.04 / 1.04 | no |
| found_trend | 49.5% | 55.4% | 55.4% | 1.54 / 1.54 | no |
| volatility | 17.1% | 18.4% | 18.4% | 0.56 / 0.56 | no |
| xsection | 64.9% | 74.5% | 74.5% | 1.76 / 1.76 | yes (ranking) |

- The volume figure itself moves only mark g, never growth.
- carry_funding and intraday_momo gain twice: 5.4 and 4.9 points from holding SOL, then 4.0 and 6.6 points because the
  worst drop became smaller and the 25% rule allowed a larger size. That second part rests on one bad day each (for
  carry_funding 2023-07-13), so it is the more fragile part.
- **What the returned days were like:** SOL +216%, +88%, +20%, +75% in the four windows (BTC -2%, +32%, +10%, +30%).
  A rule could have known the volume at the time, so counting them is fair. But the gain is four lucky windows, not
  steady: show both figures, and do not raise a plan because of it.
- **trend_slow trades SPOT SOL.** For that book the spot volume is what it really trades in, and the gate now reads the
  perpetual's. On 91 of the gate's open days spot SOL's 30-day median was under 50 million (lowest 30 million). The same is already
  true of spot ADA (620 days) and DOGE (240), so this is how the rule is written, not a special favour to SOL, and its
  orders stay small (0.45% at most since 2022, measured on spot volume). For this one final the "before" figure (37.9%)
  is the stricter reading on SOL.

## To do for the lead

1. Before the wide wave is judged: fix the new-listing count in `lab/tools.py tradable()`.
2. Small: blank SOL in `Ctx.traded_dollars` when the context ends before the perpetual's first hour.
3. Report: say that the gain is four windows of 179 days, and that trend_slow's gate reads perpetual volume.

Not checked: the positioning final (no "before" file), anything in the sealed year, whether SOL's volume switches in 2026-05.
Also: 42 small downloads. I ran `git log` and `git status` (read only) although the brief said no git; nothing was changed by them.
