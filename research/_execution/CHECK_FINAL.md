# Independent check of report\EXECUTION.md (mix_plan_majors), 2026-12-26

**Verdict: the numbers are right, the build instructions are not ready.** I rebuilt the account with my own code and
every figure I tested came out the same. But a bot built exactly as section 1 says would trade the wrong amounts, and
two of the seven rules would send nothing. Fix points 1 to 3 before anyone writes the bot.

## Must be fixed

**1. The "shares" are not the weights to trade (section 1: table and netting rule 2).** The document lists each rule's
share of *risk* and then says "add them with their shares, times the size". The book uses other numbers, the `alloc`
values in `books\mix_plan_majors.json`. They appear nowhere in the document.

| Rule | Printed share | Weight to use |
|---|---|---|
| trend_slow | 13.9% | **0.1443** |
| intraday_clock | 14.4% | **0.2037** |
| cycle_clock | 10.6% | **0.0742** |
| positioning | 13.6% | **0.1617** |
| volatility | 19.7% | **0.1107** |
| carry_funding | 13.0% | **0.1896** |
| intraday_momo | 14.8% | **0.1483** |

What the mistake would have done in the research years:

| Size | Worst drop, right weights (in-bar / closes) | Worst drop, printed shares |
|---|---|---|
| Official | 25.0% / 22.7% | **32.7% / 29.9%** |
| Large | 35.0% / 32.0% | **45.3% / 41.6%: the 35% stop fires** |

**2. The history listed is too short (section 1, data table).** I fed the rule files exactly what the table says.

| Rule | Table says | What happens | Needed |
|---|---|---|---|
| carry_funding | 90 daily bars, 14 days of funding | No target at all: the file drops its first 90 days. With 100 bars but 14 days of funding, one coin is off by up to 4% of the rule's money | 100 daily bars, 20 days of funding |
| intraday_momo | 5-minute bars, 14 days | Never trades: the file builds its daily closes from the 5-minute bars | 5-minute bars, 95 days at least; take 120 |

**3. The ratio history has a bad stretch in it right now (positioning).** The data pack marks 27 October to 15 November
2026 as re-stamped by Binance, and the rule blanks marked hours. That stretch is inside the 190 days a bot needs today.
The document does not say to blank it. A bot that does not will compute other targets than the lab.

## Smaller points

- **Section 3, "if BTC doubles, its minimum doubles": wrong.** The minimum is 50 dollars rounded up to whole 0.001 BTC:
  two steps (98 dollars) today, one step (98 dollars) at double the price. The *step* doubles. A 5,000 account would
  then lose about 1 point a year instead of 0. The advice (5,000) stands.
- **Section 1 never says when to send:** 5 minutes after the decision, as the backtest does. The book is also trimmed at
  00:05, with trend_slow.
- **Step 6, "stale data: send nothing for that rule":** timed exits (volatility, intraday_momo, the Sunday sale) need no
  fresh data and should still go out.
- **Step 3 against step 7:** a "trade only" key probably cannot move cash between wallets; Binance has a separate
  transfer permission (my own knowledge, not checked).
- **Not said:** positions are sized on the money in both wallets together; which of the three sizes to start with; whether
  to take the full position on day one or let it build (untested).
- **positioning has no position before 26 June 2022.** Before that the book was six rules.

## What I recomputed (official size)

| Figure | Document | Mine |
|---|---|---|
| Growth a year / worst in-bar drop | +124% / 25.0% | +123.7% / 25.0% |
| Orders a week | 159 | 158.6 |
| Largest total position | 1.74 | 1.74 (10 Oct 2025) |
| Largest single-coin short | 0.27 XRP | 0.27 XRP (10 Oct 2025) |
| Frozen 1 hour / 72 hours | -16.2% / -18.2% | -16.2% / -18.2% |
| Rounding loss, 5,000 on Binance | 0.0 points, drift 0.4% | 0.0 points, drift 0.4% |
| Nearest to liquidation | 36 to 40% | 36 to 40% |
| Growth kept, 1 hour late | 94% | 94% |
| Largest account (1% of the hour) | 360,000 (ADA) | 360,000 (ADA) |
| Large size at 5x | up to 107%, 242 marks | 107%, 242 marks, same four days |

The half and large columns, the other venues' small accounts, lateness by rule, the exit table, costs doubled and
tripled, and spot moved to perps also match.

**Rules against their files:** decision times, exchanges and spot or perp are right for all seven.

**Sealed year:** nothing from it is in the document. The latest market date used is 10 October 2025, and the replay ends
2025-12-26 05:05. Only the exchange snapshot of 26 December 2026 is newer (steps, fees, spreads, and that day's volume).

**Not checked:** venue slippage tables, the "spot counts as margin" row, endpoint names, the 30-day limit of the ratio
API, and anything live.

Code: `scratch\execution2_check\` (acct.py, main.py, more.py, cap2.py, hist.py).
