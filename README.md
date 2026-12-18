# Earnings Announcement Event Study — U.S. Equity Markets

**Capital markets analytics | Financial econometrics | Python | Event-study methodology**

Graduate group research conducted at Ontario Tech University (Financial Econometrics, Group 07), presented in the professional portfolio of **Prabaseelan Vettivelu**, Master of Financial Data Analytics student. This repository is a later, independently checked portfolio adaptation of the collaborative academic work; it is not a claim of sole authorship.

## Research question

Do quarterly earnings announcements made during January–March 2025 by 24 large U.S. firms coincide with systematic abnormal stock returns? Does evidence of an average effect persist beyond the immediate announcement window?

The original study grouped Microsoft, Meta and Tesla (same announcement date), resulting in **22 event groups**. The benchmark is the S&P 500. Here “Q1 2025” refers to the calendar dates of announcements, not necessarily the fiscal quarter covered by each earnings release.

## Methodology

1. Compute daily log returns from adjusted closing prices; use the archived averaged return series for the three-firm group.
2. Estimate a market model by ordinary least squares (OLS) separately for each event, using trading days −50 to −11 (40 observations).
3. Calculate abnormal returns (AR) as actual returns minus model-implied expected returns.
4. Sum AR over each event window to obtain event-level cumulative abnormal return (CAR). Average across event groups to obtain AAR and CAAR.
5. Test the mean event-level CAR against zero using two-sided one-sample t-tests. Use the primary three-day window and two additional windows.
6. Audit announcement timing and test robustness to a consistent trading-day convention and grouping by effective reaction date.

The original implementation used Python, pandas, statsmodels and SciPy. This portfolio implementation uses NumPy least-squares OLS and SciPy, with explicit validation of complete event windows.

## Original results — independently reproduced

| Event window (trading days) | Groups | Mean CAR | t-statistic | p-value |
|---|---:|---:|---:|---:|
| Main [−1,+1] | 22 | −1.4045% | −1.053 | 0.304 |
| Wider [−5,+5] | 22 | −1.2208% | −0.703 | 0.490 |
| Post-event [+2,+5] | 22 | −0.5457% | −0.985 | 0.336 |

All three original tests failed to reject zero mean CAR at the 5% level. Returns are expressed as percentage points of accumulated abnormal log returns, not compounded simple investment returns.

The workbook reproduces all 154 published event-level numerical entries in Tables B1 and C1 (22 events × 7 values) and all three original mean CARs, t-statistics and p-values at published precision.

## Timing audit and updated sensitivity analysis

Five archived event-day labels were inconsistent with the report's stated rule for the recorded after-close releases: **ADBE, CSCO, ORCL, NKE and SBUX**. The new analysis shifts each event to the next observed trading day and re-estimates the market model. The original results are preserved and labeled separately. The recorded announcement timestamps were taken from the archived workbook, not independently verified.

Correcting those five dates leaves insufficient data to evaluate the original terminal day +5 for all 22 events; the original workbook would require an additional trading-day observation for each shifted event. Consequently, the amended wide and post-event sensitivity windows end at +4, and matching archived-label windows are included for like-for-like comparison.

| Sensitivity window | Timing-aligned mean CAR (22 groups) | Nominal p |
|---|---:|---:|
| Main [−1,+1] | −1.2292% | 0.350 |
| Wider [−5,+4] | −1.5666% | 0.331 |
| Post-event [+2,+4] | −0.8417% | 0.074 |

![CAAR under original and timing-aligned event-day labels](figures/caar_timing_sensitivity.png)

Two sets of events also share the same effective market-reaction date. Averaging CAR within reaction dates yields 20 date groups. The main-window result remains insignificant (p = 0.268). In this **exploratory** date-grouped analysis, the shortened post-event window has a nominal p-value of 0.031, but a Holm-adjusted p-value of 0.094 across its three window tests. This isolated result is not robust at 5% after adjustment. Date grouping does not eliminate all dependence from overlapping windows.

![Main-window estimates and nominal 95 percent confidence intervals](figures/main_window_confidence_intervals.png)

## Interpretation

The primary analysis did not detect a statistically significant average abnormal reaction, and that result persists after timing alignment and date grouping. This is consistent with, but does not establish, semi-strong market efficiency. Individual firms can still react materially; the study did not measure the sign or size of earnings surprises, quantify trading costs, or establish an exploitable strategy.

See [Methodology and audit](docs/Methodology_and_Audit.md) for the technical details, limitations and corrected language.

## Reproducibility

| Resource | Contents |
|---|---|
| [Report reference](data/report_reference.csv) | Published Tables B1/C1 values used in the replication check |
| [Event-level output](data/event_level_car.csv) | Derived market-model coefficients, CARs and event dates |
| [Timing audit](data/timing_audit.csv) | Archived versus aligned reaction dates and input validation diagnostics |
| [Daily AAR and CAAR](data/daily_aar_caar.csv) | Derived cross-sectional averages and cumulative series |
| [Window test results](results/window_tests.csv) | Original and sensitivity estimates, nominal confidence intervals, p-values and grouped-family Holm correction |
| [Analysis code](src/event_study.py) | Input cleaning, OLS, AR/CAR, hypothesis tests, figures and validation |
| [Unit tests](tests/test_event_study.py) | Six automated tests |

With Python 3.10+, install dependencies and rerun the tests and figures from the included derived outputs:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python src/event_study.py --output reproduced
```

For a complete OLS re-estimation, the optional `--workbook` argument accepts the original privately held workbook:

```bash
python src/event_study.py --workbook "/path/to/Database used for event study.xlsx" --output reproduced --write-derived
```

The original study reports obtaining adjusted price data from Yahoo Finance. The underlying price/return workbook, private student materials and original report are not redistributed. Included files contain derived research results rather than the source price histories. Full OLS re-estimation requires the authorized original workbook, while statistical results and figures are reproducible from the public derived outputs.

## Attribution

Group 07, *Stock Market Reaction to 2025 Q1 Earnings Announcements: Evidence from Large U.S. Firms*, Ontario Tech University, Financial Econometrics (original report §§ 3–6, Appendices A–E). Group work is credited; original submission is unchanged. The timing audit, reimplementation and sensitivity tests are later portfolio enhancements.

[LinkedIn](https://www.linkedin.com/in/prabaseelan-vettivelu) · [GitHub profile](https://github.com/PrabaseelanV)

Academic research demonstration; not investment recommendations.
