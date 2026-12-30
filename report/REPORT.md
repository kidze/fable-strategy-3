# fable-strategy-3: what the lab found

*Public copy of the report. The description of the trend book's exact rule was cut; every figure is as it was. "The trend book" is the strategy that was found; its name was replaced by found_trend.*

26 December 2026. Data up to 26 December 2026, 05:05 UTC. Every figure is after fees, slippage and funding, on one
account marked every 5 minutes. "Past" = the research years, October 2020 to 26 December 2025. "Unseen year" = the
last twelve months, kept out of all research and opened once, today, after every book and size was committed.

Two referees who did not write this report checked it: every figure against the result files, and every claim by
their own recomputation. Their corrections are in (`research/_referee/REPORT_CLAIMS.md`).

Words used here. A **book** = one rule, or a mix of rules, run as one account at a fixed size. **Frozen** =
committed with its size before the unseen year was opened. **The protocol** = the lab's rules, written before any
result (`PROTOCOL.md`). **Sharpe** = growth per unit of swing; 1 is good. **Blind record** = what a rule picked
year by year, without knowing the later years, earned. **Worst drop** = the largest fall from a high, measured on
the worst price inside each 5-minute bar.

## The verdict

**No strategy from this lab is proven to make 30% a year inside the 35% stop. Real money today: no.**

**If one book goes on paper, it is the trend book at size 1.0.** I name it after seeing the unseen year. It was one
of fourteen, my rules did not name it beforehand, and it has no unseen test of its own.

1. **The pick I fixed before the test came out flat.** The seven-rule mix made **+0.7%** in the unseen year (worst
   drop 15.7%). Its past said +124% a year; my cautious plan said +17%. By the letter of my own rule it is still
   the recommendation, at half size, for paper and real money alike, with a plan of about +8% a year. I overrule
   that: 8% a year is not worth the risk. Drop it.
2. **The fourteen picked rules averaged +1.2%.** In the past they averaged +41% a year. Four were confirmed, eight
   were flat, one failed (-39.5%), one was ruled not valid. The six mixes averaged **+7.5%** (past: +117% a year).
   The mix that the protocol named as the test before any result was confirmed: +15.9%, worst drop 14.8%. That is
   an eighth of its past rate, and +7.3% with double costs.
3. **One idea paid: follow the trend and be able to go short.** While Bitcoin fell 45%, all four such books frozen
   before the test were confirmed: the trend book **+37.0%** (worst drop 16.8%), the same idea on 340 coins
   +23.8%, and the two plain yardsticks that were never tuned, +27.8% and +36.8%. Two other rules were confirmed
   and I do not count them as an edge: the Fed-day rule (+20.5% from eight events, with a negative blind record)
   and the day rule (+14.6%, but +4.7% with double costs).
4. **I believe that edge is worth 7 to 15% a year at size 1.0, not 30%.** That is a third to a half of its past
   edge lasting. My cautious plan figure, a quarter lasting, is +6.5%. The trend book is the best of fourteen, and
   with no edge at all the best of fourteen shows a Sharpe that high by luck in two years out of three (a gain of
   +37% or more in about one year out of four). All of its 2026 gain came from its shorts; in the past its longs
   earned nearly everything. What speaks for it: the idea is old and public, the untuned versions worked too, and
   91% of 396 variants of its family grew in the unseen year.

| book | size | past, a year | plan, a year | unseen year | worst drop in the unseen year |
|---|---|---|---|---|---|
| the fixed pick (seven-rule mix) | x1.24, half: the size by the rule | +51% | about +8% | +1.1% | 8.0% |
| the fixed pick | x2.47, standard | +124% | +17% | +0.7% | 15.7% |
| trend book | **x1.0** | +34% | +6.5% | +23.4% | 11.0% |
| trend book | x1.54, standard | +55% | +8.9% | +37.0% | 16.8% |
| trend book | x2.15, large | +82% | +10.5% | +54.0% | 23.0% |
| Bitcoin itself | | | | -44.9% | 57.9% |

"Standard" = the size at which the book's worst past drop is 25%. "Large" = worst past drop 35%. "Plan" = what I
would plan with: the past cut down by the rule fixed before any result (section 6).

![The unseen year](unseen_year.png)

### Where a bold size leads

- **I see one edge here: trend following that can go short.** How much of the past lasted in the unseen year,
  measured by Sharpe (growth per unit of swing): 4% for the fixed pick, 14% across the six mixes, nothing across
  the fourteen rules, 72% for the trend book.
- **Sizing up the trend book means x1.54, and no further.** Typical growth a year over three years with the 35%
  stop applied, and how often the stop ends the book within those three years:

| trend book at | if 30% of its past edge lasts | if 40% | if 50% | if 70% (what the unseen year showed) |
|---|---|---|---|---|
| x1.0 | +7%, stopped 23% | +11%, stopped 15% | +15%, stopped 9% | +22%, stopped 2% |
| x1.54 | +7%, stopped 67% | +12%, stopped 56% | +17%, stopped 44% | +31%, stopped 22% |
| x2.15 | +5%, stopped 94% | +9%, stopped 89% | +15%, stopped 83% | +31%, stopped 62% |

- **x1.54 makes about 30% a year only if about 70% of the past edge keeps lasting**, and even then the stop ends
  the book in 22 of 100 three-year runs. The unseen year did show 72%. But that is the best of fourteen, named
  afterwards, so I do not size on it.
- **My own size rule says x1.54; I take x1.0.** The rule, written before the test and applied to this book the
  same way, sets my belief at 40% and picks x1.54. At 40% the two sizes grow the same within a point (+11% and
  +12% a year), and x1.54 meets the stop in 56 of 100 runs against 15. Growth is a tie, so the second measure,
  growth against drop, decides. The aggressive size is x1.54. x2.15 is not better at any belief
  below 70%.
- **Real money: not today.** The book was chosen with the year's answers in hand, and no bot exists yet. Paper
  tests the running of it and adds blind months; it cannot prove an edge of this size within a year. By a bar
  of 30% a year the book does not qualify. Whether a 7 to 15% book that earned in both long falls (2022 and 2026)
  is worth real money is an open question; if so, the size is x1.0.

## 1. The unseen year, book by book

Bitcoin fell 44.9% in it, with a 57.9% worst drop. Each book ran at the size frozen beforehand.

| book | what it does | size | past, a year | plan, a year | unseen year | worst drop | with double costs | orders a week (past) | mark |
|---|---|---|---|---|---|---|---|---|---|
| found_trend | follows the trend of each of the seven large coins, long and short | x1.54 | +55.4% | +8.9% | **+37.0%** | 16.8% | +29.9% | 51 | CONFIRMED |
| wide_trend | the published trend rule on about 340 coins, long and short | x0.81 | +21.7% | +0.2% | **+23.8%** | 24.3% | +20.1% | 48 | CONFIRMED |
| events | follows Bitcoin's first move after a Fed statement, about 3 days | x1.37 | +25.5% | -3.3% | **+20.5%** | 8.8% | +19.3% | 2 | CONFIRMED |
| intraday_momo | long-only day rules: breakout and rebound | x1.00 | +61.6% | +1.4% | **+14.6%** | 17.9% | +4.7% | 114 | CONFIRMED |
| volatility | buys a crash, holds one day | x0.56 | +18.4% | +3.4% | +2.4% | 8.9% | +1.8% | 17 | not confirmed |
| xsection | coin against coin, market-neutral | x1.76 | +74.5% | +0.3% | -1.1% | 13.3% | -8.4% | 166 | not confirmed |
| macro_fed | long while trend is up and the Fed is not tightening | x1.38 | +47.5% | +8.1% | -1.8% | 12.7% | -2.9% | 10 | not confirmed |
| intraday_clock | weekend hold of rising coins | x1.41 | +39.7% | +7.0% | -2.1% | 20.6% | -6.5% | 20 | not confirmed |
| cycle_clock (seen) | Bitcoin by the halving calendar, with trend | x0.70 | +47.3% | +6.9% | -3.3% | 5.8% | -3.6% | 2 | not confirmed |
| positioning (seen) | against the crowd, coin against coin | x1.19 | +36.0% | +6.1% | -4.2% | 16.1% | -10.0% | 25 | not confirmed |
| trend_slow | slow trend on spot, long or cash | x1.04 | +41.2% | +15.3% | -5.3% | 8.0% | -5.7% | 9 | not confirmed |
| carry_funding | funding and momentum, market-neutral | x1.46 | +40.8% | +2.4% | -7.9% | 14.6% | -12.9% | 39 | not confirmed |
| cycle_value | Bitcoin by on-chain value, long or cash | x0.61 | +26.1% | +4.8% | -15.9% | 25.0% | -16.0% | 2 | NOT VALID |
| wide_xsection | seven published coin-against-coin factors on about 340 coins | x3.45 | +40.2% | +0.6% | **-39.5%** | 41.1% | -41.2% | 77 | **FAILED** |
| **Average of the fourteen** | | | +41.1% | +4.4% | **+1.2%** | | | | |

Confirmed = it grew, its worst drop stayed inside 35%, and growth was at least half the worst drop. Failed = a drop
beyond 35% or a loss beyond 15%. "Seen" = two rules whose idea had already been watched on 2026 data, so their
unseen year proves less.

cycle_value is ruled not valid by the letter of my own check: one decision at 00:05 on the day of the cut exists
only when later data are present. All 4,987 other decisions are identical and that one repeats the previous day's
position, so no position differs. It lost 15.9% either way, which would have been a "failed".

**The mixes** (several rules in one account, equal shares of risk, a rule left out if it moves too closely with one
already taken):

| mix | rules ordered by | which rules | size | past, a year | plan, a year | unseen year | worst drop | with double costs | mark |
|---|---|---|---|---|---|---|---|---|---|
| mix | past result | all fourteen eligible | x2.50 | +128.9% | +11.1% | +15.9% | 14.8% | +7.3% | CONFIRMED |
| mix_majors | past result | only the twelve on the seven large coins | x2.88 | +171.6% | +13.0% | +26.8% | 21.1% | +14.3% | CONFIRMED |
| mix_blind | past result | without the two "seen" rules | x2.17 | +98.9% | +8.5% | +9.9% | 12.8% | +3.9% | NOT VALID (holds cycle_value) |
| mix_plan | plan figure | all fourteen eligible | x2.23 | +102.3% | +13.8% | -2.0% | 11.4% | -8.2% | not confirmed |
| **mix_plan_majors (the fixed pick)** | plan figure | only the twelve on the seven large coins | x2.47 | +123.7% | +16.6% | **+0.7%** | 15.7% | -7.2% | not confirmed |
| mix_plan_blind | plan figure | without the two "seen" rules | x1.93 | +77.4% | +11.0% | -6.3% | 11.7% | -10.7% | not confirmed |
| **Average of the six** | | | | +117.1% | +12.4% | **+7.5%** | | | |

"mix" is the test the protocol named before any result. It was confirmed at +15.9%. I had chosen to recommend a
different mix, the one that takes the rules in the order of their plan figures and only on the seven large coins,
because its own plan figure was the highest. That choice was wrong for this year. I do not move the recommendation
to the mix that happened to win: picking the winner after the test is the mistake this lab was built to avoid. The one thing I do name after the test, the trend book, is labelled as exactly that and gets paper only.
Without the technical point on cycle_value, mix_blind would have been confirmed too.

**The yardsticks** (plain rules frozen as books, never tuned):

| yardstick | size | past, a year | unseen year | worst drop | mark |
|---|---|---|---|---|---|
| plain trend, long and short, seven large coins | x0.40 | +12.3% | +27.8% | 12.5% | CONFIRMED |
| plain trend, long and short, about 340 coins | x0.97 | +18.6% | +36.8% | 20.0% | CONFIRMED |
| Bitcoin held only above its 200-day average | x0.22 | +9.8% | +0.8% | 4.3% | not confirmed |
| Bitcoin held | x0.07 | +8.1% | -3.1% | 4.4% | not confirmed |

![Past, plan and the unseen year for every book](past_plan_sealed.png)

**What the picture says.**
- Two things made the past look too good. One is picking the best of many: for the coin-against-coin and crowd
  rules the average variant had a Sharpe of 0.4 and -0.2, the picked ones 1.9 and 1.5. The other is kind years for
  holding coins: for the trend, Fed and cycle rules even the average variant showed 1.2 to 1.3, and most of those
  picks were flat or down too.
- If the fixed pick's past were true, a year this weak would come once in a hundred years or more.
- The plan figures were right about the level, within the noise (+4.4% planned against +1.2% for the rules, +12.4%
  against +7.5% for the mixes). They were useless for ranking: the order of the rules by plan and their order by
  result had nothing in common (rank correlation -0.2, where 1 would be the same order), and a forecast of zero
  for every rule would have missed by less (13 points against 16).
- What made money in a falling market: rules that follow trend **and can go short** (found_trend, wide_trend, both
  plain yardsticks). The slow rules that are long or in cash (trend_slow, macro_fed, cycle_clock, cycle_value)
  lost 2% to 16%. The long-only rules that hold for a day did better (intraday_momo +14.6%, volatility +2.4%).
  The market-neutral rules on the large coins lost 1% to 8% after costs; the one on 340 coins lost 39.5%.
- Costs decide the fast books. The fixed pick earned 8.6% of the account from prices and paid 8.0% in costs
  (about 137 orders a week in the unseen year). With double costs it loses 7.2%.

## 2. Why the fixed pick was flat

It holds trend_slow, intraday_clock, cycle_clock, positioning, volatility, carry_funding and intraday_momo. In the
unseen year, alone and at their own sizes, they made -5.3%, -2.1%, -3.3%, -4.2%, +2.4%, -7.9% and +14.6%. Six of
seven were flat or down.

The plan order put trend_slow first because it counts as a published rule and keeps 45% of its past Sharpe, where
most of the others keep 25%. But it only buys or sits in cash, so a falling year gives it nothing. Because the
trend book moves closely with it (daily correlation above 0.7), the mix rule then left the trend book out. The
Fed-day rule was out because its plan was negative.

What each rule added, run alone at its weight in the mix (points of the account):

| | trend book | Fed-day rule | intraday_momo | volatility | xsection | intraday_clock | cycle_clock | positioning | trend_slow | carry_funding | the whole mix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| the fixed pick | not held | not held | +5.7 | +1.2 | not held | -0.5 | -0.9 | -1.0 | -1.6 | -3.0 | **+0.7%** |
| the same rules ordered by past result (mix_majors) | +10.7 | +8.8 | +6.0 | +1.3 | +0.5 | -0.6 | -0.9 | -1.1 | not held | not held | **+26.8%** |

(The parts do not add up exactly to the mix: in one account positions net against each other and gains compound.)

So of the 26 points between the two mixes, about 11 are the trend book, about 9 the Fed-day rule (eight events,
which I read as luck), and about 5 the two losers that only the fixed pick holds, trend_slow and carry_funding.
One year cannot say which ordering is better. What it does say: neither mix is close to its past.

## 3. The trend book (found_trend)

**What it does.** It follows the trend of each of the seven large coins (BTC, ETH, SOL, XRP, ADA, DOGE, BNB) on its own, long and short, with perpetuals on Binance: about 40 to 50 orders a week at size 1.0. **Its exact rule is kept private and is not in this repository.**

**Year by year** (calendar years, one continuous account; 2026 runs to 26 December):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (unseen) |
|---|---|---|---|---|---|---|
| Bitcoin | +60% | -64% | +156% | +121% | -6% | -44% |
| trend book, x1.0 | +62% | +11% | +37% | +64% | +4% | +24% |
| trend book, x1.54 | +108% | +17% | +60% | +107% | +4% | +37% |
| its longs alone, x1.54 | +110% | -5% | +56% | +116% | +8% | -1% |
| its shorts alone, x1.54 | -1% | +24% | +2% | -5% | -4% | +37% |

(Years counted on 5-minute marks; `report/tables.md` counts them on daily marks and differs by a point or two.)

It grew in every calendar year (of the fourteen, only wide_trend and the Fed-day rule also did), and in all three
years in which Bitcoin fell. The longs earn the rising years. The shorts earned in the two long falls and roughly
nothing in the other years (between -5% and +2%).

![The trend book and Bitcoin since 2020](trend_since_2020.png)

**How 2026 felt.** After eight months, on 19 August, it was up 2%. It stood below its own high on all but 14 days of
the year; the longest such stretch was 195 days. Five days made the year (21 August +8.4%, 4 December +5.0%,
21 September +4.6%, 20 August +4.5%, 14 November +3.6%, at x1.0). Without them the year is -4.3%. Someone who
switches the bot off in a dull stretch misses those days, and then there is no edge.

**By size.** "With the stop" = typical growth a year over three years when the book is closed for good at 35%
under its highest mark, and how often that happens, if the given share of the past edge lasts.

| size | past, a year | worst past drop | unseen year | unseen worst drop | with the stop, if 30% lasts | if 40% lasts | if 50% lasts | if 70% lasts |
|---|---|---|---|---|---|---|---|---|
| x0.77 | +26.0% | 10.3% | +18.1% | 8.5% | +6%, stopped 7% | +9%, 4% | +12%, 2% | +17%, 0% |
| **x1.0** | +34.2% | 13.5% | +23.4% | 11.0% | +7%, stopped 23% | +11%, 15% | +15%, 9% | +22%, 2% |
| x1.54 (standard) | +55.4% | 20.7% | +37.0% | 16.8% | +7%, stopped 67% | +12%, 56% | +17%, 44% | +31%, 22% |
| x2.15 (large) | +81.7% | 27.9% | +54.0% | 23.0% | +5%, stopped 94% | +9%, 89% | +15%, 83% | +31%, 62% |

(Worst past drop here is on 5-minute closing marks; on the harsher in-bar mark it is 12.6%, 16.1%, 24.9% and 34.3%.)

My size rule applied to this book. The believed share is three quarters of what I believed before the year (30%)
plus one quarter of what the year showed (72%: a Sharpe of 1.31 against 1.83 in the past), which is 40%. Of the
three frozen sizes the standard one, x1.54, grows fastest there: +11.8% a year on average over all the redrawn
runs, with the stop ending 56 of 100 of them. At x1.0 it is +10.8% and 15 of 100, and the run in the middle of
them all is better (+10.3% a year against +7.7%). I take x1.0. The tables assume that a book stopped at 35% is
closed for good and its money then sits in cash.

**How much to believe it.**
- **Against: it is the best of fourteen.** The fourteen averaged nothing in the unseen year. With no edge at all,
  and with the fourteen rules' real swings and correlations, the best of them shows a Sharpe as high as the trend
  book's (1.3) in two years out of three, and +37% or more in about one year out of four.
- **Against: all of the 2026 gain came from the short side.** Its shorts alone made +37.4%, its longs alone -0.5%.
  In the research years it was the other way round: longs +51% a year, shorts +3% a year. The short side has
  earned in two stretches, 2022 and 2026, and about nothing otherwise. That is what it is for, and it is thin
  evidence.
- **Against: 2026 suited it.** Bitcoin fell hard three times (early February, early June, November into
  December) and jumped once (late August), as the first chart shows. In 2025 the same book made +4%.
- **For: the idea, not my tuning.** The plain yardsticks made +27.8% and +36.8% without any tuning, and the plain
  one on the same seven coins did better for its risk than my tuned book (Sharpe 1.59 against 1.31). The idea is
  old and public. These trend books move largely together, so count them as about one piece of evidence, not four.
- **For: the whole family.** Of 396 variants taken evenly from the
  1,977 that were tried on these years, 91% grew in the unseen year and the middle one made +31% at its own
  standard size. The
  picked rule beat 64% of them (at equal size only 40%). So the year paid the idea, not one lucky setting. The
  same sample's middle result by year: 2021 +73%, 2022 +6%, 2023 +33%, 2024 +45%, 2025 -1%, 2026 +31%. These
  variants are near-twins on the same coins in the same year: one test seen many ways, not 396.
- **For, weakly: older history.** On daily spot prices before the research window, a plain trend rule made +26% a year on the seven coins in
  2018 to 2020 (Sharpe 1.4). On Bitcoin alone from 2012 to 2020 its Sharpe was above 2. These are runs by the researcher, without funding costs and not audited, so I count them lightly.
- **Blind record inside the research years:** a pick made each year within this family, without knowing the later
  years, earned a Sharpe of 0.55 (1 is good; the past's 1.8 is flattering).
- **What I plan with:** +6.5% a year at size 1.0 and +8.9% at the standard size (a quarter of the past edge, the
  factor for a rule chosen here). With the kinder factor measured for published rules (45%): +13% and +20%.
  The plain yardstick's own past is modest: +12% a year at its standard size, and with the 45% factor a plan of
  about +5%.
- **What it is good for.** It is less tied to the coins than holding them, and in long falls it can earn (2022
  +17%, 2026 +37% at the standard size). It is no insurance: in the 27 research months in which Bitcoin fell it
  averaged +0.4% at x1.0 and grew in only 10 of them. In the months Bitcoin rose it averaged +4.6%.

## 4. Size: why sizing up does not rescue a weak edge

Before opening the year I fixed a size rule (PROTOCOL, items 21 and 22). It replays the book on redrawn past days,
closes it for good when a 5-minute mark sits 35% under the highest mark so far (the rule of this lab), and asks which size
grows fastest over three years if only a share of the past edge lasts.

For the fixed pick (typical growth a year, and how often the stop ends the book within three years):

| share of the past edge that lasts | half (x1.24) | standard (x2.47) | large (x3.58) | best |
|---|---|---|---|---|
| 10% | +3%, 20% | +2%, 85% | 0%, 99% | half |
| 20% | +8%, 9% | +8%, 73% | +4%, 97% | half |
| 30% | +13%, 3% | +16%, 57% | +10%, 93% | standard |
| 40% | +18%, 1% | +27%, 39% | +20%, 85% | standard |
| 50% | +23%, 0% | +41%, 23% | +35%, 72% | standard |
| 65% | +31%, 0% | +64%, 8% | +67%, 50% | large |
| 100% (the past repeats) | +52%, 0% | +126%, 0% | +195%, 10% | large |

The rule set my belief at 30% before the year and moved it a quarter of the way toward what the year showed. The
year showed a Sharpe of 0.12 against 3.10 in the past, so the believed share fell to 23%, and the rule gives
**half size**. So sizing up from half to standard pays from about a quarter of the past edge lasting; the large
size pays only from about two thirds.

![Growth by size with the stop applied](size_growth.png)

![Chance that the stop ends the book](size_retired.png)

The lesson is wider than this book. To make 30% a year with a 35% stop, an edge must really last at a Sharpe of
about 1.3 or more, and even then the stop ends a fifth to two fifths of three-year runs. The blind records in this
lab run from -0.4 to 1.3, most of them between 0.1 and 1.0, and the unseen year came in below them (the fourteen
rules averaged a Sharpe of -0.1, the six mixes 0.45). Sizing up a weaker edge adds little growth and many more
stops.

## 5. Everything that was tried

About 22,500 variants in seventeen families. "Blind walk-forward" = what a year-by-year pick inside the family,
made without knowing the later years, earned.

| family | variants | of them growing | average Sharpe of the variants | the picked rule's Sharpe | blind walk-forward Sharpe | unseen year of the pick |
|---|---|---|---|---|---|---|
| found_trend | 1,983 | 98% | 1.31 | 1.83 | 0.55 | +37.0% |
| trend_slow | 967 | 96% | 1.29 | 1.72 | 0.99 | -5.3% |
| macro_fed (Fed, rates, dollar liquidity) | 1,178 | 99% | 1.29 | 1.85 | 0.72 | -1.8% |
| cycle_value (on-chain value) | 3,072 | 99% | 1.30 | 1.43 | 0.56 | -15.9% |
| cycle_clock (halving calendar) | 735 | 100% | 1.24 | 1.52 | 1.00 | -3.3% |
| events (Fed days) | 570 | 92% | 1.02 | 1.35 | -0.10 | +20.5% |
| xsection (coin against coin) | 944 | 68% | 0.36 | 1.90 | 0.17 | -1.1% |
| carry_funding | 776 | 73% | 2.71 | 1.61 | 0.22 | -7.9% |
| positioning (crowd) | 2,088 | 32% | -0.20 | 1.51 | 1.26 | -4.2% |
| intraday_momo | 1,756 | 73% | 0.54 | 2.49 | 0.17 | +14.6% |
| intraday_clock | 3,716 | 91% | 0.86 | 1.72 | n/a | -2.1% |
| volatility | 524 | 89% | 0.71 | 1.19 | 0.39 | +2.4% |
| wide_trend (340 coins) | 1,252 | 95% | 0.78 | 0.87 | 0.14 | +23.8% |
| wide_xsection (340 coins) | 1,230 | 77% | 0.56 | 1.44 | 0.15 | -39.5% |
| wide_shock (340 coins) | 458 | 31% | -0.09 | no finalist | 0.20 | not run |
| ml_combo (a learned mix of all signals) | 1,179 | 62% | 0.16 | no finalist | -0.35 | not run |
| wide_transfer (the rules above, unchanged, on 340 coins) | 28 | 100% | 1.40 | a report figure only | n/a | not run |

(The average is pulled up by a few extreme variants in some families: for carry_funding the middle variant has
1.16, not 2.71.)

- **Cycle, Fed, rates, expectations.** All were tried as inputs. macro_fed, cycle_value and cycle_clock looked
  strong on the past (Sharpe 1.4 to 1.9) and gave -2%, -16% and -3% in the unseen year. They are long-or-cash rules:
  at best they step aside in a fall. The Fed-day rule made +20.5% from eight events; its blind record was negative,
  so I read that as luck until it repeats.
- **Positioning and funding.** Fading the crowd and collecting funding both lost a little after costs.
- **More coins.** On about 340 coins that were tradable at the time (delisted ones included), more coins helped
  trend following this year (+23.8%, and +36.8% for the plain version) and ruined the factor book (-39.5%). Their
  blind records were thin (0.14 to 0.20).
- **Machine learning.** A learned combination of all signals did not beat a plain average of the same signals.
- **A buy-the-crash rule on small coins** passed the checks only after its first version failed and was swapped,
  so it was not admitted.
- **Not run:** intraday rules on the wide universe (heaviest to compute, least promising).

**Do the rules depend on the seven coins?** The same rules, unchanged, were run on all tradable coins. On coins
outside the nine in the raw store (the seven plus HYPE and FARTCOIN) they kept between a third and nine tenths of
their Sharpe (research years):

| rule | Sharpe, seven large coins | Sharpe, coins outside the nine | share kept |
|---|---|---|---|
| intraday_momo | 2.49 | 1.77 | 0.71 |
| xsection | 1.89 | 1.29 | 0.68 |
| intraday_clock | 1.72 | 1.14 | 0.66 |
| carry_funding | 1.61 | 1.06 | 0.66 |
| volatility | 1.19 | 1.03 | 0.87 |
| macro_fed | 1.85 | 0.87 | 0.47 |
| found_trend | 1.83 | 0.84 | 0.46 |
| trend_slow | 1.72 | 0.62 | 0.36 |

An independent audit recomputed this table with its own code and every figure agrees
(`research/wide_transfer/AUDIT.md`). For the day rule its full run of the seven checks was stopped as too heavy
for the machine: four of the seven were confirmed by the audit's own account, and the look-ahead check, the
neighbouring-settings check and the small-account check on that row rest on the researcher's run. The audit also
shows that the table proves less than it seems. These are the same years, so the other coins mostly made the same
market moves again: once you subtract what the same rule earned on the seven large coins on the same days, six of
the eight rules have nothing left on the other coins, found_trend among them. Only the two coin-against-coin
rules add something of their own there; they are close to one experiment, and most of it is 2021 (since 2022
their Sharpe on those coins is about 0.5).

So the table rules out one worry, that the rules only work on seven hand-picked coins. It does not show a second,
independent edge. What failed to carry over in this lab was time, not coins.

## 6. How it was tested

1. **Rules written before any result** (`PROTOCOL.md`): costs, timing, the seven checks, how a size is set, what
   counts as confirmed. Later changes are dated additions with a reason; nothing was edited.
2. **One account, marked every 5 minutes.** An order fills at the open of the next 5-minute bar after the decision.
   Every fill pays the fee plus slippage (perpetuals 6 to 9 basis points on the seven coins, spot 11 to 14).
   Positions pay or receive Binance's real funding. The worst drop uses the harsher in-bar mark.
3. **No use of later data.** Every rule was re-run with the data cut at up to 25 past moments; every earlier
   decision had to come out identical. Outside data (Fed, liquidity, on-chain, crowd figures) enters only at its
   publication time.
4. **Seven checks for every candidate**: no look-ahead; survives double costs; keeps 70% of its growth with orders
   15 minutes late; both halves of the window grow; most calendar years grow, also without the best one;
   neighbouring settings also work; orders are small against the market and work from 2,000 dollars.
5. **Every family was researched by one agent and audited by another** that did not write it.
6. **Size.** Each book is scaled so that its worst past drop is 25% ("standard"). Half and the 35% size are shown
   beside it. Which of the three to use was fixed by the size rule of section 4, before the year was opened.
7. **Past and plan.** The plan figure is the LOWER of (a) what a blind year-by-year pick inside the family earned
   and (b) the past Sharpe cut to 45% (a published rule applied plainly) or 25% (a rule chosen here), turned back
   into growth. The 45% was measured in earlier labs for published signals. For rules written by an AI on
   years it knew, those labs measured 15%; this lab used the kinder 25%. The unseen year sides with the harsher
   figure.
8. **The pick was fixed first.** Which mix to recommend, at which size, and what each outcome of the unseen year
   would do to it were written and committed before the year was opened. Two referees who did not write the rules
   recomputed the freeze table and the size table; their corrections went in before opening.
9. **The unseen year** was opened once, on all 24 frozen books (commit `7c84e23`). It is a check of consistency,
   not a fully blind exam: everyone involved knew roughly that 2026 was a falling market. Only the time from now on
   is blind.
10. **Where this report leaves my own rules.** Two places, both said in the verdict: the rules still recommend the
    fixed pick at half size and I drop it; and the trend book and its size of 1.0 were chosen after the test.
    Nothing else was changed after the year was opened: no size, share, member or plan figure of any frozen book.

## 7. Running it through exchange APIs

**The trend book.** Its run sheet is private, like its rule. An independent check replayed the account with its own code and every figure it tested matches.
- At x1.0: 41 orders a week in the past, 50 in the unseen year. A typical order was 1.3% of the account; total positions averaged 0.24 times the account, at most 1.1.
- **Late orders barely matter** (x1.0): in the research years 97% of growth kept with every order 1 hour late, 95% at 4 hours, 87% at a full day. In the unseen year: +24.5% with every order an hour late, +19.4% with double costs.
- **The danger is a bot that stops while positions are open.** Left untouched from the worst past moment, the book at x1.0 lost 11% in a day (16% at the worst prices inside the bars; March 2024) and 22% in three days (November 2022, the FTX week).
- When this report was written no live or paper bot existed. A version of the rule has run on paper since 27 December 2026.

**The fixed pick** has its own full spec: [EXECUTION.md](EXECUTION.md) (what runs when, from which API, three
sizes, smallest and largest account, lateness, a frozen bot, margin, the stop, costs, a checklist). An independent
check recomputed its figures and they match; its corrections to the build instructions are written in. One person
can run it, from 5,000 dollars up to about 350,000 on Binance, but it needs seven rules, several data feeds and
about 159 orders a week (research years; 137 in the unseen year), and costs take most of what it earns. I do not
recommend building it.

**All books:** market orders on a timer through the public API are enough; nothing needs speed under minutes.
Costs assumed here are mostly harsher than Binance's order books on a quiet day, but nothing was measured in a
fast market.

## 8. What can be wrong

- **One year is one year.** It can rule out the past figures; it cannot prove a small edge. A book with a true
  Sharpe of 0.7 has a flat year about one time in four. For the same reason a year on paper will mostly test the
  running of the book (fills, uptime, funding), not its edge.
- **The trend book is named after the test.** It has no unseen test left. Only time on paper can give it one.
- **The unseen year was not blind to direction.** Everyone knew 2026 was a falling market. Rules that can go short
  were written before the year was opened, but not by people who knew nothing.
- **Seven coins chosen today.** They are the survivors. The test on about 340 other coins answers part of that.
- **Two rules are "seen"**: cycle_clock and positioning. Each mix is shown with and without them.
- **Shorts can be squeezed.** The trend book's largest single short was 26% of the account at the standard size,
  17% at x1.0 (BNB); if that coin doubled overnight the account would lose that much.
- **Data.** About 35 five-minute bars on four days (2023 to 2025) carry stale prices for XRP, ADA, DOGE and BNB in
  the exchange's own archive. The store of the 340 coins was repaired once and not audited again; it ends five
  hours before the main data, so wide books were paid out five hours early.
- **Not modelled**: exchange failure, a stablecoin break, forced deleveraging of a winning short in a crash.
- **The size tables** redraw past days in 20-day blocks and assume a stopped book never restarts. A referee found
  that the best size flips if the first year brings nothing (then half), or on a one-year view (then large). They
  are a guide to the odds, not a forecast. The tables for the trend book were made after the year was opened, from
  research years only.

## 9. Files

- `PROTOCOL.md`: the rules of the lab and the dated additions.
- `books/`: the 24 frozen books. `results/freeze/`: the freeze table and the size table made before opening.
- `results/sealed/`: the unseen year of every book, with `ATTEMPTS.jsonl` (every run that touched it).
- `report/tables.md`: all tables in full. `report/EXECUTION.md`: how to run the fixed pick.
- `research/<family>/REPORT.md` and `AUDIT.md`: each family's research and its audit.
- `research/_referee/`: the referees' pages (`REPORT_CLAIMS.md` is the check of this report).
