# Hand-derived risk fixture oracle

This independent derivation records the verification approach accepted in grill round 1, Q6. It uses rational arithmetic and the proposal PDF p4 section 9 conventions, not production risk functions. The owner reviews the derivation during the walkthrough. Source paths are in `_internal/course/sources.md`.

## Prices and returns

Use 61 aligned synthetic daily prices. At indices 0 through 60, A alternates CAD100 and CAD110; B alternates CAD100 and CAD90. Both start and finish at CAD100. Each return pair occurs thirty times:

| Security | First return | Second return | Mean over 60 returns |
| --- | --- | --- | --- |
| A | `1/10` | `-1/11` | `(1/10 - 1/11)/2 = 1/220` |
| B | `-1/10` | `1/9` | `(-1/10 + 1/9)/2 = 1/180` |

Subtracting the means gives alternating centered returns of `+21/220, -21/220` for A and `-19/180, +19/180` for B. Sample variance and covariance divide by 59, so:

| Quantity | Exact value |
| --- | --- |
| Variance A | `(60/59)(21/220)^2 = 1323/142780` |
| Variance B | `(60/59)(19/180)^2 = 361/31860` |
| Covariance A,B | `-(60/59)(21/220)(19/180) = -133/12980` |
| Correlation A,B | `-1` |

These perfectly opposed centered returns make the covariance contribution visible. The fixture is a synthetic arithmetic example, not a market model.

The shared fixture also contains security C at CAD10 on all 61 aligned dates for the concurrency cases accepted in Q12. C has zero observed return and variance and has zero weight in this A/B oracle. The oracle calculations below therefore also apply when C is present in the fixture.

## Current and proposed views

Current holdings are one A and CAD100 cash. At the final prices, total value is CAD200 and weights `(A, B, cash)` are `(1/2, 0, 1/2)`. The proposed trade buys one B at CAD100, leaving zero cash and weights `(1/2, 1/2, 0)`. Total value remains CAD200; cash contributes zero return and variance.

| Metric | Current | Proposed |
| --- | --- | --- |
| Mean | `1/440` | `1/198` |
| Variance | `1323/571120` | `5/192753` |
| Volatility | `(21/440) sqrt(60/59)` | `(1/198) sqrt(60/59)` |
| Mean, decimal | `0.00227272727272727` | `0.00505050505050505` |
| Volatility, decimal | `0.0481300416630992` | `0.00509312610191526` |

For the proposed view, the two portfolio returns are `0` and `1/99`, each occurring thirty times. Their mean is `1/198`, and centered returns are `-1/198` and `+1/198`; hence variance is `(60/59)(1/198)^2`.

All results use daily decimal returns. They are neither percentages nor annualized values. Keep exact fractions as the oracle; compare finite numerical output against their sufficiently precise decimal evaluation. Expected values must never be regenerated through production calculation functions.

## Simplest equivalent calculation

The proposal calls this a fixed-weight historical comparison. For each of the 60 observed days, form `q[t] = sum(w[i] * r[i,t])`. The mean of those values equals `w' mu`, and their sample variance is `sum((q[t] - mean(q))^2)/59 = w' Sigma w`. Thus averaging the weighted return series and taking its sample standard deviation implements the promised formula directly, without a fitted factor model, CAPM, regression or market benchmark. Cash contributes a zero return series. This satisfies the simplicity condition accepted in Q11.

For the numerical verification, require finite daily-decimal outputs and absolute error at most `1e-12` for the two means and volatilities above. Money and paper-trade execution continue to use exact cents independently of these statistical calculations.
