# Referee: the size rule (PROTOCOL Additions item 21)

Checked on the trial freeze (dry.json, 12:22 UTC), book mix_plan_majors, research years only. Own code in `scratch/referee_size/`.

**Verdict.** The script computes the table item 21 describes. My own table (20,000 paths, other draws) gives the same best size at all 20 shares. At the lead's belief (0.40) the official size wins, in both my replay of the rule and a more exact one. Three statements around the rule are wrong or misleading, and `--apply` is not a safe way to read the answer.

**What is wrong**
1. Item 21 (e) says the official size is best up to 0.65 and the 35% size only from 0.70. The table says the 35% size already wins at **0.65** (+65.3% against +61.9%; mine +64.3% against +61.1%). The .md leaves that row out (`scripts/size_rule.py` line 117). It matters: 0.65 is the highest row the rule can reach, so a new-year Sharpe of 4.34 or more gives the 35% size.
2. `size_rule.py --apply` (lines 126-134) ignores item 21 (d). With a made-up FAILED, NOT VALID, or 35%-size drop beyond 35%, it still names a size; `make_report.py` correctly says "withdrawn" or "official". Same Sharpe alone: same size in both.
3. Nothing stops `size_rule.py` being run again after the year is opened, and the table does not carry a hash of the freeze it came from.
4. Small: the "half" row of the new year in make_report starts at the first midnight, so it misses the first 19 hours. The 35% row is before the spot loan, the official row after it (zero today: spot never passes 1.0).

**The stop correction is too strong.** 35% x 17.2 / 22.7 = 26.5% divides two different events (September 2023 and the crash of 19 May 2021). On redrawn paths the daily drop is typically 0.92 of the 5-minute drop, not 0.76. I redrew whole days with their real 5-minute marks and stopped at a true 35%:

| share | half | official | 35% size | retired: rule's table / exact (official size) |
|---|---|---|---|---|
| 0.30 | +12.6% | **+16.4%** | +9.8% | 77% / 56% |
| 0.40 | +17.6% | **+27.2%** | +19.9% | 60% / 39% |
| 0.50 | +22.8% | **+40.7%** | +35.0% | 41% / 23% |
| 0.65 | +30.9% | +63.9% | **+68.5%** | 17% / 8% |

So the table errs on the careful side for the official size, and the pick stays.

**What turns the answer (shares 0.30 to 0.55)**
- Half wins if the edge is absent in the first year and comes back later (by 6 to 8 points a year; 2.5 to 4.4 with the exact stop). Half also wins on the middle path at 0.30 and 0.35 (by 4 and 1), and over five years at 0.30 and 0.35 (by 2 and 1).
- The 35% size wins over one year (by 1 to 16), if the edge comes first and dies in year three (0.35 up), with no stop correction (0.40 up), and if retired money goes on earning (0.40 up; a tie at 0.40).
- Block length, a stationary bootstrap and the in-bar stop change nothing beyond a tie at the edges.

**Linear scaling is good enough.** Engine against linear: half size +51.4% / +51.0% a year, 35% size +209.6% / +213.4%; worst drops within half a point.

**The rule hardly learns.** Half needs a new-year Sharpe under -0.62; at the book's usual risk that is a loss near 19%, which is already FAILED (withdrawn). In practice the outcomes are: official, withdrawn, or the 35% size after an extraordinary year.

**The believed share.** The quarter weight is defensible. One year measures this book's Sharpe to about +-1.1, or 0.35 of the past; a belief of +-0.25 then gives the year 0.34, and about 0.25 once real year-to-year change is allowed for. The 0.40 is on the high side: the lab's own factors (0.45 and 0.15 to 0.25, by the shares in this mix) average about 0.23 to 0.30, the transfer test is on the same years, and the book's 2025 Sharpe was 1.4 against 3.1. My number: 0.30 +-0.25, weight 0.25 to 0.30. The official size still wins there, by 2 to 4 points a year instead of 6 to 10. With 0.30, half would take over below a new-year Sharpe of about 0.3.

**Say in the report:** at the believed share the official size has roughly a 40 to 60% chance of being retired within three years. It wins because the good paths pay for it.

Not checked: the final freeze (not made yet), the real sealed output, the lead's earlier twelve-finalist table, and the other five books beyond reading their tables.
