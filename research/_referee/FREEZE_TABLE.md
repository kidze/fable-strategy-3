# Referee: the freeze table of the trial freeze (research years only)

2026-12-26. Checked: `results/freeze/dry.json` (made 12:22 UTC), its curves, the trial books, the console log.
Own code: `scratch/referee_freeze/` (check.py, diag.py, flip.py). The freeze was not rerun.

**Verdict: the table is right. All checks passed; no fault found.**

| check | result |
|---|---|
| Plan of the 14 finalists (lower of walk-forward and haircut x past Sharpe; growth at own volatility) | exact; walk-forward figures match WALK_FORWARD.md and, for the two wide books, the audits |
| Six mix orders, the 0.7 rule, inverse-volatility shares, allocations | exact; stored correlations match to rounding |
| Blind mixes hold no "seen" book; majors mixes hold no wide book | yes |
| Majors mixes equal the earlier mixes of twelve (`results/tmp/freeze_trial3.txt`) | identical: size, growth, Sharpe, shares, plan |
| Mix plan Sharpe (item 7) | recomputed exactly from the parts' curves |
| Official size | 14 finalists 24.5 to 25.0%, mixes 24.7 to 25.0%, never above the judge's size; base_btc_200d 19.5% (judge's cap). 20% and 35% sizes present |
| 24 books against dry.json; part file, lab and judge hashes against the files now | agree |
| Console log against dry.json | 30 lines, no difference |

**Recommended book (item 20 c): `mix_plan_majors`.** Plan growth 16.6% a year against 13.8% for `mix_plan`, a
gap of 2.8 points, so the one-point tie rule does not apply. `size_rule.recommended()` returns the same.

## Close decisions

- `cycle_clock` against `trend_slow` correlates 0.690 (limit 0.7), so it is taken in both plan mixes. Had it been
  skipped, `cycle_value` would take its place: plan about 13.9% and 16.5%. The recommendation would not change.
- `macro_fed` against `cycle_clock` is 0.701. It decides nothing: `macro_fed` is already out in every mix
  (0.83 with `found_trend`, 0.92 with `trend_slow`).

## For the report to know (not faults)

- Item 7 uses the parts added up. The netted account is not quite that: with wide books its daily results
  correlate 0.97 with the sum of the parts (majors only: 0.99), and it earns 96 to 98% as much in the two plan
  mixes, the shortfall mostly in 2025. Cutting the account's own average instead of the parts' gives plan
  10.8% for `mix_plan` (stated 13.8%) and 14.5% for `mix_plan_majors` (stated 16.6%). The order does not change.
  The cause of the shortfall was not traced.
- About half of the 2.8-point gap is Sharpe (0.70 against 0.66); the rest is that the majors mix has more
  volatility (27% against 24%) at the same past worst drop.
- `results/freeze/freeze.json` (07:11 UTC, 11 finalists) is an old file at the official path. The real freeze
  overwrites it; `size_rule.py` without `--trial` should not be run before that.

## Not checked

The engine's own figures (past growth, drops, sizes) were not re-simulated; the books' target hashes
(`weights_sha`) were not rebuilt; strategy files were not re-reviewed. Nothing of the sealed year was opened.
