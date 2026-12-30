# Walk-forward figure (i) for each finalist (PROTOCOL 9), 2026-12-26

Research years only. No new sweep or search was run: the stored sweep curves were stitched with the lab's own
`lab.tools.wf_pick` (each year's variant chosen by Sharpe on the years before it). Script and full output:
`scratch/plan_table/wf.py`, `scratch/plan_table/readings.json`. Machine-readable table:
`journal/walk_forward_table.json`.

**Flattered** = the set was built from variants already known to have worked. A flattered figure is not used.

**Not like for like.** All these walk-forwards were made before the round-2 liquidity rule and the SOL volume
correction (the two BTC-only cycle books are not touched by either). The found_trend and xsection single sweeps,
and the two first intraday_momo sweeps quoted, were also run at the first, slightly lower cost figures.
None of this was redone.

## Table

Sharpe is yearly, on daily marks, and does not depend on size. Growth and drop are at the sweep's own size (1.0),
so they are not comparable between rows. "Past x0.45 / x0.25" is the entry's Sharpe at its official size times the
two haircuts, to show whether figure (i) would be the lower one.

| finalist | figure (i) Sharpe | growth / drop at size 1 | strictest honest | past x0.45 / x0.25 | evidence | walk-forward says |
|---|---|---|---|---|---|---|
| found_trend | 0.55 | +13% / -36% | 0.55 | 0.82 / 0.46 | computed | partly |
| trend_slow | 1.07 | +20% / -20% | 0.99 | 0.77 / 0.43 | computed | confirms |
| macro_fed | 1.43 | +27% / -19% | 0.72 | 0.83 / 0.46 | computed | partly |
| xsection | 0.17 | +1.5% / -23% | 0.17 | 0.85 / 0.47 | computed | does not confirm |
| carry_funding | none (flattered) | - | 0.22 (funding half only) | 0.72 / 0.40 | none | partly |
| intraday_momo | none (flattered) | - | 0.17 (breakout half only) | 1.12 / 0.62 | none | partly |
| intraday_clock | none (flattered) | - | none | 0.78 / 0.43 | none | partly |
| volatility | 1.04 | +9% / -4.5% | 0.39 | 0.54 / 0.30 | computed | partly |
| events | 0.56 | +9% / -28% | -0.10 | 0.61 / 0.34 | computed | partly |
| cycle_value | 1.15 | +50% / -63% | 0.56 | 0.66 / 0.37 | computed | does not confirm |
| cycle_clock | 1.07 | +43% / -46% | 1.00 | 0.70 / 0.39 | computed | does not confirm |

To apply PROTOCOL 9 the same way to all: turn the figure (i) Sharpe into growth at the entry's official
volatility (`lab.book.plan_growth`) and take the lower of that and the haircut figure. Do not use the growth
column above, which is at another size.

## Which reading was taken, in one rule

Figure (i) is the walk-forward over the unflattered sweep or sweeps that produced the rule. Where the rule's parts
were chosen across many sweeps, it is one winner at a time across all of them, because choosing the part is a pick
too. "Strictest honest" widens or moves back the set as far as it can go without hindsight.

## Family by family

**found_trend: partly.** A year-by-year pick inside the family grows but weakly (0.55; the years run 0.37, 0.62, 1.25, 0.05). *(Details cut from this public copy.)*

**trend_slow: confirms.** One winner across all 675 five-minute variants gives 1.07 and +20% a year, the auditor's
figure exactly. The first broad sweep alone gives 0.99, the weakest single sweep 0.82. It confirms the family
(seven coins, long or flat) at well under the past headline; the coin list is still hindsight.

**macro_fed: partly.** A walk-forward over single gates on the same base book picks M2 growth every year and gives
1.43. It supports gating the trend with macro data, not the entry's three-input score: the researcher says no clean
walk-forward exists for that score, and the auditor says the two sweeps that contain it are not evidence. On the
long/short book with all inputs the figure is 0.72.

**xsection: does not confirm.** One winner at a time over the 724 single signals gives 0.17 and +1.5% a year.
Taking each sweep's own pick in equal parts gives 0.88, which is the kinder honest reading; picking only among
carry and residual strength (1.23) or the mixes (1.83) uses knowledge of what worked. No round-1 audit is on disk
and the round-2 audit did not check this.

**carry_funding: partly.** The entry's own sweep looks strong (1.74, and the auditor counts it as confirming), but
the auditor also notes it was run after the half-and-half mix had already been seen to win. The one blind sweep
holds only the funding half and gives 0.22. There is no qualifying figure for the rule as it stands. If the lead
prefers to use the funding-half figure, it is much lower than both haircuts and would set the plan.

**intraday_momo: partly.** Both halves of the rule walk forward well inside sets that already had the long side and
the trend filter (breakout 1.26, rebound 1.66 to 2.00). Before those choices, the two-sided breakout gave 0.17 and
the first buy-after-fall sweep 0.89. No walk-forward of the two halves together is stored.

**intraday_clock: partly.** The weekend walk-forward keeps about half the headline growth (1.18, +18% a year) and
the auditor reproduced it, but every variant in it is a weekend rule found by a scan that used these same years.
It supports the weekend family inside that set and nothing more, so it is not used.

**volatility: partly.** The auditor's pick over all 219 crash variants gives 1.04 at a very small size (drop 4.5%).
It always takes a trend-filtered version that the researcher had rejected, so it supports buying crashes, not this
entry. The entry's own shape gives 0.76; the first two crash sweeps alone give 0.39.

**events: partly.** The FOMC window sweep, picked without hindsight, gives 0.56 and +9% a year, with a losing 2025
per the auditor. The higher figures (1.23, 1.58) come from sweeps built around the windows already seen to work.
Had the choice of which event to trade also been made year by year, the result would be slightly negative (-0.10).

**cycle_value: does not confirm.** The ratchet sweep grows (1.15) but its picks are single MVRV rules with a 63%
drop, never the 18-rule average that was entered; the auditor's verdict is that the walk-forward does not confirm.
Across all BTC sweeps the 2022-25 figure falls to 0.56.

**cycle_clock: does not confirm.** The clock-and-trend pick gives 1.07, against 1.56 for the entry's past, and
never chooses the entry's template clock. It rests on two bear markets and an idea chosen knowing them.
