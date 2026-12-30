# AUDIT of wide_transfer (independent; research years only, to 2025-12-26)

## Verdict
The measurement is sound: every size-1 and official figure I recomputed agrees. No entry is a candidate: PROTOCOL
(Additions 07:04, 2e) bars twins, and five of the eight also miss a mark or a check.
What it shows is weaker than the report's headline "every sign carries over":
- **The six long-biased books show no edge of their own on fresh coins.** With beta to the majors version taken out,
  the outside-9 return is zero or negative. They earned the same market move again.
- **Only the two rank books add something, and they are one experiment, not two** (outside-9 correlation 0.83).
  Most of it is 2021: since 2022 their outside Sharpe is 0.48 and 0.56 (t about 1).

## 1. Judge
Seven twins re-run: every field equals the researcher's files (only run time ignored). Look-ahead passed on all seven.
**intraday_momo is NOT judged.** My run was ended after about 70 minutes; its log then held a line saying the lead had
stopped it as too heavy (I cannot verify the author; I did not restart it). Marks a, f and the small-account half of g are
therefore open. The researcher's 3 cuts were identical; I ran no cut of my own.

| twin | marks | official size | growth there | since 2022 |
|---|---|---|---|---|
| trend_slow | abcdefg | x1.39 | +22.0 | +4.3 |
| found_trend | abcdefg | x2.46 | +44.6 | +26.6 |
| macro_fed | abcdefg | x1.83 | +32.0 | +13.6 |
| xsection | abcdef- (order 1.01% of its hour) | x1.33 | +34.9 | +14.0 |
| carry_funding | abcdef- (1.09%) | x1.39 | +17.2 | +12.3 |
| volatility | abcdefg | x0.53 | +17.9 | +10.3 |
| intraday_clock | abc-efg (second half Calmar 0.18) | x0.78 | +17.0 | +11.3 |
| intraday_momo | b c d e by my account; a f g open | x1.14 | +37.4 | +20.1 |

## 2 to 4. Code, gate, universe
- Restricted to the 7, all eight equal their finals bit for bit. Two processes: identical. Shuffled coin order: at most
  8e-17 (momentum not shuffled: it is computed coin by coin).
- My own 100/50 million rule equals the lab's on every coin-day; the coin list from 5 cut contexts is identical.
- No target is WRITTEN on an untradable coin. STANDING ones exist:
  - intraday_clock gates only its Friday/Sunday rows: 114 cases, 59 of them held 36 hours after the coin dropped out
    (GUIDE, "gate the targets you HOLD"). Repaired, outside Sharpe goes 1.14 -> 1.15: a rule breach, no money effect.
  - The "no order in a halted hour" rule also blocks exits. icp stood about 99 days from 2022-06-20 (found_trend, xsection,
    carry_funding) and aia from 2025-12-13 to the end (these and volatility), at most 3.5% of the account at size 1.
    No one could have sold in a halt, but volatility and momentum write only changes, so a blocked exit is never re-sent.
- 41 coins end before the research end; the account pays them out at the last close; none is opened when dead.
- macro_fed's Fed series are read by ctx.ext_on at publication time. No other outside series.

## Outside the lab's 9, my own account (the figures to quote)
| twin | size 1 growth / Sharpe | since 2022 Sharpe (t) | without best year | official growth, since 2022 | beta-free Sharpe |
|---|---|---|---|---|---|
| intraday_momo | +25.6 / 1.77 | 1.19 (2.4) | +16.9 | +26.5, +15.2 | +0.09 |
| xsection | +21.5 / 1.29 | 0.48 (1.0) | +9.6 | +23.8, +6.5 | +1.04 (since 2022 +0.24) |
| intraday_clock | +21.3 / 1.14 | 0.97 (1.9) | +16.0 | +14.6, +9.9 | -0.03 |
| carry_funding | +8.7 / 1.06 | 0.56 (1.1) | +5.2 | +17.8, +5.8 | +0.80 (since 2022 +0.25) |
| volatility | +38.5 / 1.03 | 0.69 (1.4) | +24.6 | +19.3, +9.6 | +0.05 |
| macro_fed | +10.3 / 0.87 | 0.61 (1.2) | +5.8 | +16.4, +8.8 | -0.84 |
| found_trend | +9.7 / 0.84 | 0.73 (1.5) | +5.5 | +24.8, +19.5 | -0.56 |
| trend_slow | +8.3 / 0.62 | 0.27 (0.5) | +3.7 | +9.2, +2.2 | -0.92 |

"Beta-free" = daily return minus beta x the same rule on the 7 majors, whole-sample beta (a description, not a book).
On outside coins alone found_trend fails mark e (3 of 6 years up) and intraday_clock fails d (0.15). The judge's marks
are for "all coins", where the majors help.

## Single-coin risk at the official size (exact, from my account)
- Largest short actually HELD: carry_funding 36% (yfi, 2020-11-07), xsection 34% (yfi, 2020-11-05). The report's 22% and
  26% are targets before drift. That short doubling in a day costs more than the whole 25% drop budget.
- These come from the thin 2020 months. Since 2022 the largest shorts are 7% (xsection) and 12% (carry_funding).
- Worst coin-day: xsection -7.8%, carry_funding -6.8% (yfi, 2020-11-06).

## 5. Hindsight the look-ahead test cannot see
- Nothing was tuned here. All settings come from finals chosen on these same years: fresh coins, not fresh time.
- volatility hangs on single evenings: filled 15 minutes later it makes +44% a year instead of +33%, nearly all of it from
  2025-10-10. Ten days carry about 80% of its growth. Its "late" mark is luck, not sturdiness.
- Official sizes rest on a window that starts with 5 to 10 tradable coins (2020-10 to 12).
- That the forced choices were written before any result cannot be proven from the files.

## 6 to 8. Marks, honesty, plan
- b, c, d, e recomputed by my account for all eight: same answers as the judge for its seven. My account works between events, not
  bar by bar; growth agrees within 0.02 points a year. NEIGHBOURS are the finals' own, real steps, and the twins use them.
- The report is honest: it names the missing momentum judge, 2022 and 2025, the 0.68-0.85 correlations and the g failures.
  Corrections: the rank books are one experiment; the trend books' residual is negative; the short sizes above.
- Independent bets: about 4 (eigenvalue count 3.9): one trend cluster (0.83-0.86), one rank pair, momentum, clock, volatility.
- **No blind sweep: wf_sharpe_blind = null.** The one logged table is rule x universe with rules already known to work. Its
  walk-forward (1.90; 0.75 on the outside rows alone) is flattered and does not count.

Scripts and logs: scratch/audit_wide_transfer/.
