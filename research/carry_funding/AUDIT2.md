# Independent audit of carry_funding / final.py (round 2, 2026-12-26, research years only)

Scripts: scratch/audit2_carry_funding/ (own.py = own gate, weights and account from the 5-minute arrays; t1 to t3, la, det).

## Verdict
**Honest and correctly built, but NOT a candidate: mark g fails (marks abcdef-).** Checks 1 to 4 all hold.

## 1. Differences from primary.py (complete list)
| difference | allowed by |
|---|---|
| ranks only coins with `tradable` True; zeroes a gated coin again after the 3-day average | (1) |
| under 4 usable coins the rank books are empty (was 5); whole book zero when under 4 coins are tradable | (4) |
| ranked values rounded to 10 decimals, ties averaged (already averaged in primary), fixed coin list | (3) |
| docstring, comment, META name and text | no behaviour |
PARAMS and NEIGHBOURS are identical to primary's; no other number moved. No unlisted change. With the gate forced open the
weights equal primary's within 0.0026 in the window (3 days above 0.001; rounding of near-ties).

## 2. Liquidity rule
Own gate from ctx's volume and close arrays (30-day median, in at 100M, out under 50M): same as the lab's in every cell.
0 of 12,578 non-zero targets sit on a coin that is not tradable at the decision. The gate used at 01:00 is that day's 00:00
row; tested against the NEXT day's gate the count is 4, so the check can see a difference.

## 3 and 4. Determinism, longer history, look-ahead
Two fresh processes with different hash seeds: bit-identical. Coin list reversed: 2e-16. Context columns reversed: 0.
No end date, no whole-sample statistic; `iloc[90:]` counts from the start. Look-ahead: judge's run passes; mine with
53 cuts (45 asked for on change rows, another seed) passes, largest difference 0.

## 5. Judge and own numbers
The judge's file came out identical to the engineer's. Own weights match to 4e-14, own account:
| | growth | drop | in-bar | Calmar | Sharpe |
|---|---|---|---|---|---|
| size x1 | +23.2% | -17.5% | -19.1% | 1.33 | 1.45 |
| double cost | +20.1% | -17.8% | | 1.13 | 1.28 |
| 15 minutes late | +23.3% | -17.6% | | 1.32 | 1.45 |
| halves | +18.3% / +28.3% | | | 1.56 / 1.62 | |
| official x1.333 | +31.5% | -22.9% | -25.0% | 1.38 | 1.45 |
Marks b, c, d and g recomputed independently: b, c, d pass, g fails. 10,267 orders, 99.97% under 1% of the hour; three above:
DOGE 17.9% and XRP 6.4% (2021-03-02), SOL 1.22% (2023-06-04, a full exit of 15.3% of the account against $1.25M).
The exit passes only below about size x1.09 (0.998% there). That is information, not a proposal: the judge's size is fixed.
Neighbours are real steps (mix 0.25/0.75, smooth 1/5, vol 20/45 days, shifted look-back sets), all 10 grow, middle Calmar 1.28.
Not covered: hour, vol_ref, the 4-coin floor. Checked here: hour 0/3/7/13 Calmar 1.24/1.20/1.14/0.93; vol_ref 0.6/1.0
1.20/1.54; floor 3/5/6 coins 1.23/1.34/1.26. No cliff.

## 6. Hindsight check since 2022-01-01
Final is WORSE than primary: +22.4% / Calmar 1.28 against +28.0% / 1.78 at size x1 (at official sizes +30.4% against +42.7%).
Only SOL is ever gated out (130 days, 2022-12 to 2023-10). All 136 days with different weights are those days plus the
2-day smoothing tail; elsewhere the two are equal. The rule explains the whole gap, and no gain is hidden in the changes.

## Weak points to carry forward
- Growth fell by a third and Calmar from 2.26 to 1.33 under the rule. Much of round 1's result was early coins and SOL in 2023.
- Sensitive to the gate level: 75/37.5M gives Calmar 1.86, 200/100M gives 1.21. (Shown, not to be chosen from.)
- Rests on ADA more than any other coin: without it +15.0%, Calmar 0.72. Without any other one: 0.96 to 1.44.
- 2025 made +9.7% at size x1. Round 1's walk-forward was not redone with the gate. Seven surviving coins.
- SOL volume before 2026-05 is spot only (PROTOCOL), and it drives both the SOL gate and the failing order. At the switch to
  perpetual volume in the sealed year SOL's gate and size figures change meaning.
- The primary also fails g today (99.2% under 1%, 1.41% since 2022), so there is no passing entry in this family.
