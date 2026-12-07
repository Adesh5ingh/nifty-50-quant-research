"""Parameter and asset robustness checks for the trend filter."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf

from src.run_all import DATA_DIR, OUTPUT_DIR, fetch_prices, performance_metrics, run_backtest


ASSETS = {"NIFTY 50": "^NSEI", "NIFTY Bank": "^NSEBANK"}
WINDOW_PAIRS = ((20, 100), (50, 200), (100, 200))
TRAIN_FRACTION = 0.70


def fetch_asset_prices(ticker: str, start: str, refresh: bool = False) -> tuple[pd.Series, str]:
    if ticker == "^NSEI":
        return fetch_prices(start, refresh)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / f"{ticker.replace('^', '').lower()}_adjusted_close.csv"
    if cache.exists() and not refresh:
        frame = pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
        prices = frame["Adj Close"].dropna()
        source = "local Yahoo Finance cache"
    else:
        frame = yf.download(ticker, start=start, auto_adjust=True, progress=False, threads=False)
        if frame.empty:
            raise RuntimeError(f"Yahoo Finance returned no data for {ticker}.")
        close = frame["Close"]
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        prices = close.rename("Adj Close").dropna()
        prices.index.name = "Date"
        prices.to_frame().to_csv(cache, float_format="%.8f")
        source = "Yahoo Finance via yfinance; auto_adjust=True"

    prices = prices[~prices.index.duplicated(keep="last")].sort_index()
    prices = prices.loc[pd.Timestamp(start):].astype(float)
    if len(prices) < 300:
        raise RuntimeError(f"Only {len(prices)} observations available for {ticker}.")
    return prices, source


def run_robustness(start: str = "2010-01-01", cost_bps: float = 5.0, refresh: bool = False) -> pd.DataFrame:
    """Evaluate a predeclared parameter grid and chronological holdout."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    oos_series: dict[str, pd.Series] = {}

    for asset_name, ticker in ASSETS.items():
        prices, source = fetch_asset_prices(ticker, start, refresh)
        for fast, slow in WINDOW_PAIRS:
            frame, _ = run_backtest(prices, cost_bps, fast, slow)
            split_at = int(len(frame) * TRAIN_FRACTION)
            if split_at <= 0 or split_at >= len(frame):
                raise RuntimeError(f"Insufficient eligible observations for {asset_name} {fast}/{slow}.")
            periods = {
                "full_sample": frame,
                "train_70pct": frame.iloc[:split_at],
                "out_of_sample_30pct": frame.iloc[split_at:],
            }
            for period_name, sample in periods.items():
                for series_name, column in (
                    ("strategy", "strategy_return"),
                    ("buy_and_hold", "buy_hold_return"),
                ):
                    row: dict[str, object] = {
                        "asset": asset_name,
                        "ticker": ticker,
                        "fast_window": fast,
                        "slow_window": slow,
                        "period": period_name,
                        "portfolio": series_name,
                        "start_date": sample.index.min().date().isoformat(),
                        "end_date": sample.index.max().date().isoformat(),
                        "price_source": source,
                    }
                    row.update(performance_metrics(sample[column]))
                    rows.append(row)
            key = f"{asset_name} {fast}/{slow}"
            oos_series[key] = periods["out_of_sample_30pct"]["strategy_return"]
            if fast == 50 and slow == 200:
                oos_series[f"{asset_name} buy-and-hold"] = periods["out_of_sample_30pct"]["buy_hold_return"]

    results = pd.DataFrame(rows)
    results.to_csv(OUTPUT_DIR / "robustness_metrics.csv", index=False, float_format="%.8f")
    _write_summary(results)
    _plot_oos(oos_series)
    return results


def _write_summary(results: pd.DataFrame) -> None:
    subset = results[results["period"].isin(["full_sample", "out_of_sample_30pct"])]
    lines = [
        "# Trend filter robustness results",
        "",
        "The parameter grid was fixed before reviewing these results: 20/100, 50/200, and 100/200 sessions. The final 30% of eligible observations is a chronological holdout; it is not used to select a winning pair. Every strategy is compared with buy-and-hold over the same dates.",
        "",
        "| Asset | Pair | Period | Portfolio | CAGR | Volatility | Sharpe | Max drawdown |",
        "|---|---:|---|---|---:|---:|---:|---:|",
    ]
    for row in subset.itertuples(index=False):
        lines.append(
            f"| {row.asset} | {row.fast_window}/{row.slow_window} | {row.period} | {row.portfolio} | "
            f"{row.cagr:.2%} | {row.annualized_volatility:.2%} | {row.sharpe_zero_rf:.2f} | {row.max_drawdown:.2%} |"
        )
    lines.extend([
        "",
        "## Interpretation limits",
        "",
        "The grid is small and was not optimized. The holdout remains one historical regime, not an independent replication. Index prices are not total-return investable portfolios; dividends, taxes, market impact, and exact execution prices are not modeled. Bank Nifty is a second index, not a fully independent market. Results are descriptive and do not support a claim of persistent alpha.",
        "",
    ])
    (OUTPUT_DIR / "robustness_summary.md").write_text("\n".join(lines), encoding="utf-8")


def _plot_oos(series: dict[str, pd.Series]) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    for label, returns in series.items():
        wealth = (1 + returns.dropna()).cumprod()
        if len(wealth):
            ax.plot(wealth.index, wealth, linewidth=1.15, label=label)
    ax.set_title("Chronological holdout: trend-filter parameter and asset comparison")
    ax.set_ylabel("Growth of ₹1")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "robustness_oos.svg", format="svg")
    plt.close(fig)
