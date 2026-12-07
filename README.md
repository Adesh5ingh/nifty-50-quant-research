# Quant Research: Trend, Return Dependence, and 12-1 Momentum

Reproducible Python research on Indian equities. The repository contains two core studies and one exploratory cross-sectional extension:

1. A moving-average trend filter compared with buy-and-hold, expanded across parameter pairs and NIFTY 50 / NIFTY Bank, with a chronological holdout.
2. NIFTY 50 daily-return autocorrelation and variance-ratio tests.
3. An exploratory monthly 12-1 momentum portfolio across a fixed NIFTY 50 constituent snapshot. Its historical results are explicitly flagged as survivorship/look-ahead biased.

The goal is to make assumptions inspectable and show how conclusions change across assets, parameters, and time periods. This is historical research, not investment advice.

## Run it

Python 3.11+ is recommended. The run downloads adjusted daily closes with `yfinance`, caches them under `data/raw/`, and writes tables and figures under `outputs/`.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m src.run_all --start 2010-01-01
```

Useful options:

```bash
python -m src.run_all --start 2010-01-01 --cost-bps 10
python -m src.run_all --start 2010-01-01 --refresh
```

`--refresh` redownloads data instead of using local caches. Yahoo Finance availability and historical adjustments can change, so each run writes data-source, date-range, and package metadata.

## Study 1: moving-average backtest and robustness

The strategy is long when the close is above its slow simple moving average and its fast average is above the slow average. The signal formed at close *t* applies to the next close-to-close return via a one-row shift. This avoids same-close look-ahead. A configurable one-way fee is charged on position changes; cash earns zero. The benchmark holds the index over the same evaluation dates.

The predeclared pairs are **20/100, 50/200, and 100/200 sessions**, tested on **NIFTY 50 (`^NSEI`) and NIFTY Bank (`^NSEBANK`)**. For each pair and asset, the eligible history is split chronologically: first 70% for training, final 30% as a holdout. The grid is not optimized on the holdout. Metrics include cumulative return, CAGR, annualized volatility, zero-risk-free Sharpe, and maximum drawdown.

See the published metrics table at `outputs/robustness_metrics.csv` and the interpretation at `outputs/robustness_summary.md`. The runner also generates an out-of-sample chart locally. This holdout is a single historical regime, not independent evidence of persistent performance. A stronger next step would use multiple walk-forward windows and preserve a final untouched period.

## Study 2: return dependence

Daily log returns are regressed on lagged returns at 1, 5, and 20 sessions with Newey–West/HAC standard errors (bandwidth 20). The variance-ratio study compares the variance of q-session returns with q times daily variance at q = 5, 10, and 20. Ratios above one are consistent with positive serial dependence; below one are consistent with reversal. The output includes robust test statistics and two-sided p-values.

These are descriptive tests. A non-significant p-value does not prove the absence of predictability, and tests across lags are not independent. See `outputs/autocorrelation_tests.csv` and `outputs/variance_ratio_tests.csv`.

## Exploratory extension: cross-sectional 12-1 momentum

At each month's final available session, the score is `close[t-21] / close[t-252] - 1`: approximately a 12-month return with the most recent month skipped. The portfolio holds the equal-weight top 10% of eligible names. Month-end signals are applied to the next session's return. Costs are charged on one-way portfolio turnover. The benchmark is NIFTY 50 buy-and-hold.

**Critical limitation:** `config/nifty50_members_2026-11-25.csv` is today's (snapshot-date) member list applied backward. This omits historical removals and failures and can include companies before they joined. It creates survivorship and look-ahead bias. The stock-level return is **illustrative only** and must not be presented as a valid historical index strategy. A defensible study needs point-in-time constituent membership, delisted securities, validated corporate actions, and more realistic execution costs.

See the published metrics table at `outputs/cross_sectional_metrics.csv` and the interpretation at `outputs/cross_sectional_research_note.md`. The runner generates the selected holdings and portfolio chart locally.

## Observed results (run dated 2026-12-07)

The 50/200 NIFTY 50 rule's final 30% holdout (2022-02-11 to 2026-12-07) produced 0.12% CAGR, 9.46% volatility, 0.06 Sharpe, and -15.96% max drawdown; buy-and-hold over those same dates produced 8.30% CAGR, 13.80% volatility, 0.66 Sharpe, and -15.77% max drawdown. Across all three predeclared pairs on both indices, the trend rule had lower holdout CAGR and Sharpe than buy-and-hold. Drawdown effects varied by asset and pair. This supports the original underperformance conclusion while showing that a lower volatility does not necessarily mean a better risk-adjusted result.

The fixed-snapshot cross-sectional portfolio recorded 25.46% holdout CAGR, 22.89% volatility, 1.13 Sharpe, and -23.44% max drawdown, versus 9.64%, 13.46%, 0.77, and -15.77% for NIFTY 50 buy-and-hold. **Do not present this apparent outperformance as evidence of alpha:** the fixed current-constituent universe introduces survivorship and look-ahead bias. Results and sample details are in the output CSVs and metadata.

## Design and caveats

- Price-based index backtests are not total-return portfolios; dividends, taxes, financing, market impact, and tracking error are not modeled.
- Adjusted stock prices come from a third-party data vendor and may be revised. Results can vary with data availability and constituent snapshot date.
- Parameter sensitivity and one holdout reduce the risk of relying on one pair, but do not eliminate multiple-testing, regime, or implementation risks.
- Cross-sectional historical returns use a fixed current universe and are biased as described above.
- Historical results do not predict future performance.

## Results and learning notes

Each run updates compact CSV summaries, SVG charts, run metadata, and the research note under `outputs/`. The notes report the actual sample dates and results rather than hard-coding old numbers. Interview explanations and resume wording are in [`docs/quant_interview_prep.md`](docs/quant_interview_prep.md) and [`docs/resume_notes.md`](docs/resume_notes.md). Replace course and CGPA placeholders only with facts from your transcript.

## Tools

Python · pandas · NumPy · SciPy · statsmodels · yfinance · matplotlib · Git
