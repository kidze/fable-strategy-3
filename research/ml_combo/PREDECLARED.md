# ml_combo: fixed BEFORE any result of this family (2026-12-26)

Universe A (wide, daily, decisions 00:00 UTC): tradable(ctx.widen()) coins with a price and traded dollars that day.
Features: each cross-sectionally ranked over that day's tradable coins into [-0.5, 0.5] (missing = 0),
the Gu-Kelly-Xiu recipe. Groups: reversal, trend, risk, highs, liquidity, funding, market (beta + BTC-state
interactions). Label: next h days' return, cross-sectionally ranked (or demeaned / own vol, clipped).
Walk-forward: refit each calendar quarter from 2021 Q1; a row enters the training set only if its date is at least
2h days before the quarter starts (label known plus an embargo of h days).

Book: dollar neutral (half long, half short), weight ~ score / 30-day vol, CAP 5% of the account per coin at size 1,
at least 10 coins (majors view: cap 25%, at least 4), book = average of the last k daily books, gate on held targets.

BLIND GRID (sweep 1): learner {ridge k = .01, .1, 1 (alpha = k*rows/12); random forest (depth 3, leaf 1%),
(depth 6, leaf .25%)} x h {1, 7, 28} x label {rank, vol-scaled} x training window {expanding, 730 days}
x book {rank-weighted, top/bottom fifth} x tranches {1, 5, 14}. 360 variants.

PRIMARY ENTRY, named before any result: the average of the forecasts of ridge (k = .1) and random forest
(depth 4, leaf .5%), h = 7, rank label, expanding window, rank-weighted book, 5 tranches.

No-learning twin (b): mean of the ranked features times these signs (literature priors, set here):
r1 -1, r3 -1, r7 +1, r14 +1, r30 +1, r90 +1, r180 +1, r365 +1, vol30 -1, max30 -1, high90 +1, high365 +1,
logdv -1, amihud +1, f3 -1, f30 -1, fchg -1, beta -1; all others 0.

Comparisons only (never picked): gradient boosting, lasso.

Universe B (seven majors, daily): features per coin scaled by trailing 365-day statistics; label next h days'
return / own vol (not demeaned); pooled panel; same quarterly walk-forward; cap 20% of the account a coin.
Grid: the same five learners x h {1, 7, 28} x {long-short, long-flat} x tranches {1, 5, 14}. 90 variants.
