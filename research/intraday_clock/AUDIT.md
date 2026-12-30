# Independent audit: intraday_clock (2026-12-26)

Research years only (to 2025-12-26 05:05 UTC). Audit code: scratch/audit_intraday_clock/ (core, a1..a5).
None of the family's files, the ledger or results/ were changed.

## Verdict
Neither entry is a candidate today: both fail mark g by the lab's own judge. The other marks pass.
The numbers are real (reproduced, and matched by a separately written replay), but alt1 has a second problem:
the exact rule lost money in the years just before the discovery window.

## Marks (a to e and g from lab.marks, written to my folder; f computed here, the files expose no NEIGHBOURS)
| | primary | alt1 |
|---|---|---|
| base CAGR / DD / in-bar DD / Calmar / Sharpe | 37.3 / -18.2 / -18.3 / 2.05 / 1.87 | 36.9 / -22.8 / -25.7 / 1.62 / 1.51 |
| my own replay, total multiple (engine) | 5.2537 (5.2537) | 5.1726 (5.1726) |
| a look-ahead | pass | pass |
| b double cost, CAGR / Calmar | 32.5 / 1.62 pass | 31.8 / 1.40 pass |
| c 15 min late, share of growth (1 h late) | 98% (94%) pass | 99% (95%) pass |
| d halves, Calmar | 5.03 / 0.78 pass | 2.41 / 1.32 pass |
| e years up; growth without 2021 | 5 of 6; 26.3% pass | 6 of 6; 29.6% pass |
| f neighbours growing; middle Calmar | 19 of 19; 2.01 pass | 12 of 12; 1.51 pass |
| g orders under 1% of the hour (needs 99%); largest | 98.6%; 31% **FAIL** | 96.4%; 56% **FAIL** |
| g $2,000 account, real Binance steps and minimums | 37.2%, 115 orders skipped, fine | 36.9%, fine |

- Mark g: the oversized orders are SOL and DOGE in thin early books. primary: 63 in 2020, 16 in 2021, none after
  2021-04-02. alt1: 31 in 2020, 20 in 2021, 6 in 2022, 13 in 2023, 1 in 2024 (71 in all).
- Skipping, on Friday, any coin whose last closed hour cannot take a full slice under 1%: primary 32.5% / Calmar 1.78,
  99.9% of orders under 1%; alt1 32.9% / 1.45, 99.2%. That is a new version: it must be written, scored and judged.
- From 2021-07 (all books liquid): primary 23.5% / 1.29, alt1 24.7% / 1.49. The headline 37% leans on late 2020 and early 2021.

## Test the family did not run: the exact hours before the discovery window
Binance spot hourly bars (prices pack), 2018-01 to 2020-09, coins listed at least 60 days, perp costs, no funding.
The same code on 2020-10 onward lands near the engine (primary 71 / 20%, alt1 63 / 27% for the two periods).
| rule | mean per traded weekend | CAGR | worst weekly drop | Sharpe |
|---|---|---|---|---|
| primary | +37 bps (t 1.6) | +17.7% | -25% | 0.99 (without 5 best weekends +4.8% a year) |
| alt1 | -25 bps (t -0.5) | **-9.3%** | **-47%** | -0.30 (2018 +2.5, 2019 -11.6, 2020 to Sep -15.5) |
| hold every weekend, no signal | +42 bps (t 1.1) | +17.8% | -34% | 0.67 |
In those years the Thursday start was the best day for both rules (alt1 form +57%, primary form +42%); Friday was not special.

## Hindsight the look-ahead test cannot see
1. 2023-25 was part of the choice. The top 5 windows of the scan by discovery t lost 14 bps net later. alt1's window was
   9th by t and 4th by net of 92; it was kept because it repeated.
2. alt1 is 121st of 340 by discovery Calmar and 85th by discovery Sharpe, but 11th by 2023-25 Calmar. "alt1 ranks above
   primary" rests on the later period. No walk-forward pick ever chose it.
3. Friday 21:00 itself. Shuffling the days inside each week, some day matches Friday's discovery t in 8% of draws; one day
   matches Friday in both periods in 0.2%. So it is unusual in 2020-25, but not present in 2018-20.
4. The coins carry it: BTC and ETH alone make 10% (Calmar 0.56) with primary and 4% (0.18) with alt1.
5. Holding every weekend with no signal made 32% a year here (Calmar 0.71). The up-day condition mainly cuts the drop
   (up against down weekends: t 2.1 in 2020-22, 1.8 later).

## Honesty of the report
- Good: loss of strength, few big weekends, weak daily history, altcoin dependence and the +9% plan are all stated.
- Walk-forward reproduced exactly: 18.3% / 1.36 (by Sharpe), average of all 340 variants 14.7% / 1.10. On the same
  2022-25 years primary made 21.8% / 1.20 and alt1 24.9% / 1.56. It supports the weekend family, at about half the
  headline growth. Median of the 340 over the full window: 25.6% / 0.87.
- Mark g is described but not called a failure. "Under 2% of cases since 2021" holds for primary (0.3%), not for alt1
  (2.1%), and leaves out 2020, which is inside the scored window.
- "54 neighbouring settings, median Calmar 1.63" has no script, log or ledger line; my smaller set agrees with it.
- The walk-forward of weekend_rule is only in a log: the sweep was logged without curves, so the ledger lacks it.
- alt1's tail is missing from the report: worst weekend -10.3% (the -6% quoted is primary's), and without its 10 best
  weekends its total falls from +417% to +57%.

## What I would do
Drop alt1. If the lab wants this idea, submit primary with a liquidity rule on Fridays and NEIGHBOURS exposed, re-judge it,
and plan with the +9% a year, not 37%.
