# fable-strategy-3

> **Status: finished in December 2026. Research only: no real money.**
>
> **Found: 1 promising strategy.**
>
> The pick chosen in advance, a mix of seven rules, came out flat: +0.7% with a worst drop of 15.7%. Its past had said +124% a year.

## What this was
A search for the best crypto trading rules with any free data: prices, cycles, the Fed, interest rates, on-chain values, funding, the long/short crowd. About 22,500 variants in seventeen families of ideas were tried on October 2020 to December 2025.
Every family was researched by one instance of Claude and audited by another. Rules, sizes and the pick were frozen, then the last twelve months were opened once.

- **Market:** seven big coins, as Binance perpetuals and on the spot market; some families on about 340 coins, dead ones included.
- **Costs:** fees and slippage on every order, plus every funding payment. Worst drops use the worst price inside each five-minute bar.
- **Size:** every rule was sized to a 25% worst drop on the years it was built on.

## Result on the unseen year: 26 December 2025 to 26 December 2026
Calmar = growth a year divided by the worst drop.

| Rule | Past, a year | Unseen year | Worst drop | Calmar | Mark |
|---|---|---|---|---|---|
| **the strategy found** | +55.4% | **+37.0%** | 16.8% | **2.2** | confirmed |
| the published trend rule on about 340 coins | +21.7% | +23.8% | 24.3% | 1.0 | confirmed |
| Fed days | +25.5% | +20.5% | 8.8% | 2.3 | confirmed, but only eight events |
| long-only day rules | +61.6% | +14.6% | 17.9% | 0.8 | confirmed, +4.7% at double costs |
| buying crashes for one day | +18.4% | +2.4% | 8.9% | 0.3 | not confirmed |
| coin against coin | +74.5% | -1.1% | 13.3% | -0.1 | not confirmed |
| trend filtered by the Fed | +47.5% | -1.8% | 12.7% | -0.1 | not confirmed |
| weekend hold | +39.7% | -2.1% | 20.6% | -0.1 | not confirmed |
| halving calendar | +47.3% | -3.3% | 5.8% | -0.6 | not confirmed |
| against the crowd, coin against coin | +36.0% | -4.2% | 16.1% | -0.3 | not confirmed |
| slow trend, long or cash | +41.2% | -5.3% | 8.0% | -0.7 | not confirmed |
| funding and momentum | +40.8% | -7.9% | 14.6% | -0.5 | not confirmed |
| Bitcoin by on-chain value | +26.1% | -15.9% | 25.0% | -0.6 | not valid |
| seven published factors on about 340 coins | +40.2% | -39.5% | 41.1% | -1.0 | failed |
| **average of the fourteen** | +41.1% | **+1.2%** | | | |
| **the pick chosen in advance** (mix of seven) | +123.7% | **+0.7%** | 15.7% | 0.0 | not confirmed |
| plain trend, never tuned, seven coins | +12.3% | +27.8% | 12.5% | 2.2 | yardstick |
| Bitcoin held | | -44.9% | 57.9% | | |

**Promising, not proven:** the strategy found was the best of fourteen rules and was named after the results were in, so luck flatters the number.

**What to plan with:** at the calmer size of 1.0 it made +34% a year in the past and +23.4% in the unseen year; the cautious plan is about +6.5% a year, and 7 to 15% is what we believe.
All of its 2026 gain came from bets on falling prices. The rule was changed after the unseen year was known, so its latest version has no unseen test of its own.

![Past, plan and the unseen year for every rule](report/past_plan_sealed.png)

## What we learned
- **Picking the best of many does not last.** Fourteen picked rules went from +41% a year to +1%.
- **One idea paid: follow the trend and be able to go short.** Even the plain version that nobody tuned made +27.8%.
- **Cycle, Fed-policy and on-chain rules that are long or in cash looked strong on the past and were flat or down.** At best they step aside in a fall.
- **More size does not rescue a weak edge.** It adds little growth and many more hits of a 35% stop.
- **It was not perfectly blind.** Everyone involved knew roughly that 2026 was a falling market. Only the time from now on is blind.

## What is where

| Path | Content |
|---|---|
| [report/REPORT.md](report/REPORT.md) | the full report, with what speaks against the result |
| [PROTOCOL.md](PROTOCOL.md) | the test rules, written first, and the dated additions |
| `lab/`, `tests/` | account engine, data views, look-ahead check, the seven checks, and their tests |
| `research/` | every family's research and its audit; reviews of the engine, the freeze and leaks |
| `strategies/`, `books/` | the other rules and the frozen books |
| `results/` | marks, freeze tables and the unseen year of every book |
| `scripts/` | downloaders and reports |

This is a cleaned copy with a fresh history: the code, the settings and the studies of the strategy found were taken out and its name was replaced by `found_trend`, so some files name others that are not here. The daily curves of the 22,500 variants (about 250 MB) were left out too; their score tables are in `research/<family>/sweeps/`.

## Data
The data is not in this repository, so tests that read it do not run without it. It comes from Binance's free public archive and the sources in `scripts/ext/`. The code expects to live in `C:\fable-strategy-3`.

Nothing here is investment advice.
