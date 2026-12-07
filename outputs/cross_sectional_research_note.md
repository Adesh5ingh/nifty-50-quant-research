# Cross-sectional momentum: research note

## Question and design

Does a monthly, equal-weight portfolio of the top decile of NIFTY 50 stocks by trailing 12-1 return outperform a NIFTY 50 buy-and-hold benchmark? The tested universe contains 50 downloaded symbols from the 25 Nov 2026 constituent snapshot. Momentum is the close at t-21 sessions divided by the close at t-252 sessions, minus one. Signals are formed at month-end and applied to the next session's return. A 5 bps one-way cost is charged on estimated one-way turnover by default.

## Holdout result

On the chronological holdout (2022-02-28 to 2026-12-07), the portfolio CAGR was 25.46%, annualized volatility 22.89%, Sharpe 1.13, and maximum drawdown -23.44%. The NIFTY 50 buy-and-hold benchmark recorded CAGR 9.64%, volatility 13.46%, Sharpe 0.77, and maximum drawdown -15.77% over the same dates.

## What I learned

The result is a research exercise, not evidence that the signal is investable. The most important design limitation is the fixed current-constituent universe: today's survivors are carried backward through history, so delisted and removed companies are omitted. This creates survivorship and look-ahead bias. The holdout is one historical slice, the universe snapshot is not point-in-time membership, and Yahoo Finance adjusted-price history may be revised. A proper historical estimate needs dated constituent membership, delisted securities, corporate-action validation, and execution/impact assumptions.

All figures come from `outputs/cross_sectional_metrics.csv`; the underlying daily series and selected monthly names are also saved under `outputs/`.
