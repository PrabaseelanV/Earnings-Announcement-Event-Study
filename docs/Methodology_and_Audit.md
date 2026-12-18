# Technical methodology, original replication and timing audit

## Market model

For each announcement event i, fit the model

`r_i,t = alpha_i + beta_i * r_m,t + epsilon_i,t`

over the 40 trading days −50 through −11, using OLS with an intercept. The market benchmark is the S&P 500. Each single-firm return equals the natural log of the ratio of successive adjusted prices. The archived three-firm event uses the provided average return series, not the log change of an average of nominal stock prices. Its individual constituent return series are not present in the workbook, so its aggregation cannot be independently checked; the provided grouped series faithfully reproduces the archived model.

The abnormal return is `AR_i,t = r_i,t - (alpha_i + beta_i * r_m,t)`. CAR is the sum of AR over selected trading days. AAR is the cross-event mean AR on a given day, and CAAR is the cumulative sum of AAR. For balanced windows, CAAR equals mean event-level CAR. Percentages reported are 100 times the accumulated abnormal log return.

Use a two-sided one-sample t-test of mean CAR = 0, with standard error `sd(CAR)/sqrt(N)` and N−1 degrees of freedom. Nominal 95% intervals are the mean ± critical t × standard error. These intervals and p-values rely on the test's independence/variance assumptions.

## Original model replication

The original report's analytical model and calculations are retained, not overwritten. The optional workbook stage uses the cached workbook return inputs, validates the 40-day estimation and all required event-window lengths and dates, and checks log return arithmetic for the individual firms and benchmark. NumPy's least-squares solution independently reproduces the statsmodels OLS coefficients at report precision.

| Original window | Mean CAR | t-stat | p |
|---|---:|---:|---:|
| [−1,+1] | −0.014045 | −1.053 | 0.304 |
| [−5,+5] | −0.012208 | −0.703 | 0.490 |
| [+2,+5] | −0.005457 | −0.985 | 0.336 |

All 154 event-level report values (alpha, beta, R-squared, AR on −1, 0 and +1, and main CAR for 22 events) also match the results to the precision displayed in the original report. See the included [report reference](../data/report_reference.csv).

## Timing discrepancy

The report specifies that announcements at or after 4 PM Eastern time use the next trading day as day 0. Comparing the workbook's recorded timestamps with its archived day-0 rows reveals five discrepancies. This audit uses the dates and times recorded in the workbook, not independent external confirmation of release timestamps.

| Event | Recorded date (after close) | Archived day 0 | Aligned day 0 |
|---|---|---|---|
| ADBE | 2025-03-12 | 2025-03-12 | 2025-03-13 |
| CSCO | 2025-02-12 | 2025-02-12 | 2025-02-13 |
| ORCL | 2025-03-10 | 2025-03-10 | 2025-03-11 |
| NKE | 2025-03-20 | 2025-03-20 | 2025-03-21 |
| SBUX | 2025-01-28 | 2025-01-28 | 2025-01-29 |

Timing alignment shifts each affected event by one observed trading row and re-estimates its OLS using the corresponding 40-day estimation window. It is not simply a relabeling of the original abnormal returns.

All 22 events can support the aligned main window. Because the workbook ends at archived day +5, the five shifted events lack aligned day +5. Instead of imputing returns or dropping those five events, the supplementary analysis uses common windows [−5,+4] and [+2,+4], and evaluates both archived and aligned dates over these same horizons. These are sensitivity tests, not direct replacements for the original 11-day and four-day post-event tests. A fully aligned terminal day +5 analysis would require sourcing the missing day for those five events.

## Date-grouped sensitivity

Grouping by announcement dates reduces some same-announcement-day dependence but does not guarantee independent observations. Two sets share the same **effective reaction date**, even though the announcement dates differ: NFLX and JNJ (January 22), and AAPL and XOM (January 31). Average the aligned event-level CARs within each effective reaction date, resulting in 20 equally weighted date groups.

| Window | Grouped mean CAR | Nominal p | Holm-adjusted p (three grouped tests) |
|---|---:|---:|---:|
| [−1,+1] | −1.4970% | 0.268 | 0.417 |
| [−5,+4] | −2.1645% | 0.208 | 0.417 |
| [+2,+4] | −1.0289% | 0.031 | 0.094 |

The exploratory shortened post-event result is nominally significant but not significant at 5% after Holm correction within the three-test date-grouped family. This adjustment is not a correction across every specification examined. Residual cross-date dependence due to overlapping event windows remains possible and the simple t-test does not explicitly model it. These estimates are illustrative robustness checks rather than definitive inference.

## Corrected interpretation and remaining limitations

The original results and the timing-adjusted main-window tests fail to reject a zero average abnormal return. Failure to reject a null hypothesis does not prove it true, establish market efficiency, or demonstrate that delayed reactions are absent. Substantial opposite-sign firm-level reactions and limited statistical power can obscure an average effect. The exploratory post-event result deserves further investigation, not a claim of a general trading opportunity.

Additional limitations:
- The sample contains 24 selected large U.S. firms and announcements during calendar Q1 2025; it is not a representative sample of the whole market.
- Issuer earnings surprises relative to analyst consensus, confounding news, and individual constituent returns in the grouped event were not independently validated.
- A single-factor market model fitted on 40 daily observations may leave sector or factor exposures in residuals.
- Overlapping windows and common shocks may invalidate naive cross-sectional independence. Larger samples, calendar-time or dependence-robust inference and pre-specified multiple-testing procedures would be useful extensions.
- No transaction costs, liquidity model or trading strategy validation are included.
- All original data were provided in the archived workbook; the market data and release timestamps have not been freshly sourced or verified. The workbook is omitted from public distribution.

The portfolio reimplementation changes the presentation and adds checks. The original academic submission remains unchanged and credited to Group 07.
