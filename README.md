# A/B Test Analysis: Landing Page Conversion

Statistical analysis of an e-commerce A/B test that compares an old landing page with a new one. The project cleans the experiment data, tests whether the new page changes the conversion rate, checks that the result is not an artefact of timing, measures whether the test was large enough to be trusted, and ends with a launch recommendation.

Stack: Python, pandas, SciPy, statsmodels, matplotlib, Plotly.

## Business question and hypotheses

Question: does the new landing page convert more visitors than the old page, and should it be launched?

- Null hypothesis: the conversion rates of the old and new page are equal.
- Alternative hypothesis: the conversion rates differ (two-sided). A one-sided alternative, that the new page converts better, is also tested.

## Dataset

Kaggle: [A/B Testing](https://www.kaggle.com/datasets/zhangluyuan/ab-testing) (file `ab_data.csv`).

The file has 294,478 rows, one per user visit, with columns `user_id`, `timestamp`, `group` (control or treatment), `landing_page` (old_page or new_page) and `converted` (0 or 1). The visits cover 2 January to 24 January 2017. The dataset has no country field, so no country analysis is included.

The raw data is not committed. See [data/README.md](data/README.md) for download instructions; the file must be saved as `data/raw/ab_data.csv`.

## Approach

1. **Data quality.** Row counts, missing values, mismatched group and page assignments, repeated users, test window, and a sample ratio check (chi-square test of the group sizes against a 50/50 split).
2. **Inference.** Conversion rate per group with 95% Wilson intervals, two-sided and one-sided two-proportion z-tests (statsmodels), absolute and relative lift with 95% intervals, a 10,000 resample bootstrap interval of the difference (fixed seed, vectorised), and a logistic regression with odds ratio.
3. **Time effects.** A logistic regression of conversion on treatment controlling for day of week and test week, a treatment by test week interaction tested with a likelihood ratio test, and a daily conversion trend by group, to look for novelty or primacy effects.
4. **Power analysis.** Sample size needed to detect a 0.5 percentage point lift (alpha 0.05, 80% power), achieved power with the actual sample, minimum detectable effect, and a power curve.
5. **Report.** A self-contained interactive HTML report and a written recommendation.

## Results

| Metric | Value |
|---|---|
| Raw rows | 294,478 |
| Mismatched group and page rows removed | 3,893 |
| Repeated user IDs removed afterwards | 1 |
| Users analysed | 290,584 |
| Missing values | 0 |
| Test window | 2 January 2017 to 24 January 2017 (23 days) |
| Sample ratio check | 145,274 control, 145,310 treatment, chi-square p = 0.947 |
| Old page conversion (95% Wilson CI) | 12.04% (11.87% to 12.21%) |
| New page conversion (95% Wilson CI) | 11.88% (11.72% to 12.05%) |
| Absolute lift (95% CI) | -0.158 points (-0.394 to +0.078) |
| Relative lift (95% CI) | -1.31% (-3.24% to +0.66%) |
| Two-sided z-test | z = -1.311, p = 0.190 |
| One-sided z-test (new page better) | p = 0.905 |
| Bootstrap 95% CI of the difference | -0.397 to +0.078 points |
| Logistic regression odds ratio (95% CI) | 0.985 (0.963 to 1.007), p = 0.190 |
| Odds ratio with day of week and test week controls | 0.985 (0.963 to 1.008), p = 0.192 |
| Treatment by test week interaction | likelihood ratio test p = 0.997 |
| Odds ratio by week (1, 2, 3) | 0.985, 0.984, 0.986 |
| Users needed per arm for a 0.5 point lift | 67,673 |
| Power for a 0.5 point lift with the actual sample | 98.4% |
| Minimum detectable effect at 80% power | 0.34 points (2.8% relative) |

![Conversion by group](reports/figures/conversion_by_group.png)

![Bootstrap distribution of the difference](reports/figures/bootstrap_difference.png)

![Daily conversion trend](reports/figures/daily_trend.png)

![Treatment effect by test week](reports/figures/weekly_effects.png)

![Power curve](reports/figures/power_curve.png)

The interactive version of these charts is in `dashboard/ab_test_report.html`. It is a single self-contained file and opens offline in any browser.

## Recommendation

**Do not launch the new page.**

- The new page converted at 11.88% against 12.04% for the old page. The difference is not statistically significant (two-sided p = 0.190), and the one-sided test for "new page is better" gives p = 0.905.
- The 95% interval for the difference is -0.39 to +0.08 percentage points. The best case supported by the data is an improvement below 0.1 points, and the worst case is a loss of about 0.4 points.
- The test had 98.4% power for a 0.5 point lift and could detect a 0.34 point lift with 80% power, so this is a reliable null result, not an inconclusive one.
- The treatment effect is the same in each test week and does not change after controlling for day of week, so a novelty or primacy effect is not hiding a different long-run result.
- The group sizes match the planned 50/50 split, so the randomisation looks sound.

Keep the old page unless the new page has benefits outside conversion, such as lower maintenance cost. A future redesign test should target a larger change than this one could detect.

Limitations: the test covers 23 days in one month, only a conversion flag is available (no revenue or retention), and there are no segment fields such as country or device.

## Project structure

```
ab-test-landing-page/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md
│   └── raw/                     # not committed, place ab_data.csv here
├── notebooks/
│   └── ab_test_analysis.ipynb   # executed notebook with outputs
├── src/
│   ├── data_prep.py             # loading, cleaning, quality checks
│   ├── stats_tools.py           # intervals, tests, bootstrap, regression, power
│   ├── pipeline.py              # runs the full analysis
│   ├── figures.py               # matplotlib charts for the README
│   ├── make_figures.py          # writes reports/figures/*.png
│   ├── report.py                # Plotly HTML report builder
│   ├── build_report.py          # writes dashboard/ab_test_report.html
│   └── style.py                 # shared colours and fonts
├── reports/
│   └── figures/                 # PNG charts
└── dashboard/
    └── ab_test_report.html      # self-contained interactive report
```

## How to reproduce

Python 3.11 or newer is recommended.

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# place the Kaggle file at data/raw/ab_data.csv (see data/README.md)

jupyter nbconvert --to notebook --execute --inplace notebooks/ab_test_analysis.ipynb
python src/make_figures.py
python src/build_report.py
```

The notebook writes the figures it displays, so the two scripts are only needed to rebuild the figures and the HTML report on their own.
