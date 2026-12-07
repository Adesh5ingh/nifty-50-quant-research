# NIFTY 50 Quant Research: Trend Following and Return Dependence

Two reproducible studies using daily NIFTY 50 index data from Yahoo Finance (`^NSEI`). The first compares a long-only 50/200-day moving-average strategy with buy-and-hold. The second tests daily-return autocorrelation and variance ratios for evidence of short-horizon momentum or mean reversion.

## Research questions

1. Did a simple 50/200-day trend filter improve risk-adjusted performance versus holding the index?
2. Are NIFTY 50 daily returns serially dependent at 1, 5, or 20 trading-day horizons, and do variance ratios differ from a random walk?

These are descriptive historical studies, not investment advice. Results depend on data vendor, sample dates, execution assumptions, and index construction. The index series is not a tradable total-return portfolio; dividends, taxes, slippage, and market impact are not modeled.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m src.run_all --start 2010-01-01
```

Data are downloaded at runtime and cached under `data/raw/`. Outputs are written to `outputs/`: CSV tables, a JSON summary, and figures. Use `--refresh` to redownload. Yahoo Finance availability and terms can change; the script records the retrieval date and data range.

## Project 1 — moving-average backtest

- Signal: long the index when its adjusted close is above its 200-day simple moving average and the 50-day average is above the 200-day average; otherwise hold cash.
- Timing: signal at close *t*, position applied to close-to-close return from *t* to *t+1* (one-row shift), avoiding same-close look-ahead.
- Benchmark: buy-and-hold over the identical evaluation dates.
- Metrics: cumulative return, annualized geometric return, annualized volatility, Sharpe ratio (zero risk-free rate), and maximum drawdown.
- Trading friction: configurable one-way basis-point cost charged on absolute position changes; default 5 bps. Cash earns zero.

Warm-up observations needed to calculate moving averages are excluded from the evaluation period. Sharpe uses daily excess returns and 252 sessions per year. The CAGR uses elapsed calendar years.

## Project 2 — statistical study

- Daily log returns are tested at lags 1, 5, and 20 using OLS with Newey–West/HAC standard errors (bandwidth 20).
- Variance ratios compare the variance of q-day returns with q times daily variance, for q = 5, 10, 20. Ratios above one are consistent with persistence; below one with reversal. A heteroskedasticity-robust Lo–MacKinlay-style statistic and two-sided normal p-value are reported.
- Inference is descriptive and the tests are not independent across horizons. Statistical significance does not establish a profitable trading rule.

## Latest run

Run on 2026-12-07 using Yahoo Finance data from 2010-01-04 through 2026-12-07 (3,958 evaluated daily returns after the 200-day warm-up). The trend strategy returned 66.42% cumulative / 3.21% CAGR, with 10.45% annualized volatility, 0.36 Sharpe, and -23.04% max drawdown. Buy-and-hold returned 325.42% cumulative / 9.39% CAGR, with 16.46% annualized volatility, 0.64 Sharpe, and -38.44% max drawdown. Thus the tested trend filter reduced realized volatility and drawdown but underperformed on return and Sharpe in this sample.

The autocorrelation tests were not statistically significant (HAC p-values: 0.877, 0.220, and 0.896 at lags 1, 5, and 20). Variance ratios were 1.020, 1.052, and 1.086 at horizons 5, 10, and 20 (robust p-values: 0.784, 0.649, and 0.600). This sample does not provide evidence against the random-walk null at the tested horizons. These results are a point-in-time snapshot; rerunning later can produce different figures and metrics.

![Backtest equity curve](outputs/backtest_equity_curve.svg)

![Statistical study charts](outputs/statistical_study.svg)

## Reproducibility and caveats

Python and package versions are pinned in `requirements.txt`. The download script uses adjusted close and saves the retrieved series as CSV, so subsequent analysis can be rerun without another download. Inspect `outputs/run_metadata.json` for the actual sample and run details. Yahoo Finance data are third-party, can be revised, and are provided without a guarantee of completeness. Past performance does not predict future results.

## Resume bullet (edit to match your verified results)

> Built a reproducible Python research pipeline to backtest a cost-aware NIFTY 50 trend filter against buy-and-hold and test return autocorrelation/variance ratios with HAC-robust inference; reported annualized return, volatility, Sharpe, drawdown, and statistical significance.

Replace this with quantified results only after running the analysis and reviewing the data and assumptions.
