"""Illustrative 12-1 cross-sectional momentum portfolio on a fixed NIFTY 50 snapshot."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

from src.run_all import DATA_DIR, OUTPUT_DIR, fetch_prices, performance_metrics


UNIVERSE_FILE = Path(__file__).resolve().parents[1] / "config" / "nifty50_members_2026-11-25.csv"
LOOKBACK = 252
SKIP_RECENT = 21
TOP_FRACTION = 0.10
TRAIN_FRACTION = 0.70


def _download_prices(tickers: list[str], start: str, refresh: bool) -> tuple[pd.DataFrame, str]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / "nifty50_constituents_adjusted_close.csv"
    if cache.exists() and not refresh:
        prices = pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
        source = "local Yahoo Finance cache"
        wanted = [ticker for ticker in tickers if ticker in prices.columns]
        prices = prices[wanted]
    else:
        downloaded = yf.download(
            tickers,
            start=start,
            auto_adjust=True,
            group_by="ticker",
            progress=False,
            threads=True,
        )
        if downloaded.empty:
            raise RuntimeError("Yahoo Finance returned no constituent data.")
        if isinstance(downloaded.columns, pd.MultiIndex):
            if "Close" in downloaded.columns.get_level_values(0):
                prices = downloaded.xs("Close", axis=1, level=0)
            elif "Close" in downloaded.columns.get_level_values(1):
                prices = downloaded.xs("Close", axis=1, level=1)
            else:
                raise RuntimeError("Could not locate Close prices in Yahoo Finance response.")
        else:
            prices = downloaded[["Close"]].rename(columns={"Close": tickers[0]})
        prices = prices.reindex(columns=tickers).sort_index()
        prices.index.name = "Date"
        prices.to_csv(cache, float_format="%.8f")
        source = "Yahoo Finance via yfinance; auto_adjust=True"

    prices = prices.loc[pd.Timestamp(start):].apply(pd.to_numeric, errors="coerce")
    prices = prices.dropna(axis=1, how="all")
    if prices.shape[1] < 30:
        raise RuntimeError(f"Only {prices.shape[1]} of the requested constituents returned prices; need at least 30.")
    return prices, source


def _build_portfolio(prices: pd.DataFrame, cost_bps: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    scores = prices.shift(SKIP_RECENT) / prices.shift(LOOKBACK) - 1.0
    periods = prices.index.to_period("M")
    rebalance_dates = prices.index[~periods.duplicated(keep="last")]
    targets = pd.DataFrame(np.nan, index=prices.index, columns=prices.columns)
    holding_rows: list[dict[str, object]] = []

    for date in rebalance_dates:
        row = scores.loc[date].dropna()
        if row.empty:
            continue
        count = max(1, int(np.ceil(len(row) * TOP_FRACTION)))
        selected = row.nlargest(count)
        targets.loc[date] = 0.0
        targets.loc[date, selected.index] = 1.0 / len(selected)
        for ticker, score in selected.items():
            holding_rows.append({
                "signal_date": date.date().isoformat(),
                "ticker": ticker,
                "momentum_12_1": float(score),
                "target_weight": 1.0 / len(selected),
                "eligible_stocks": int(len(row)),
            })

    targets = targets.ffill().fillna(0.0)
    turnover = targets.diff().abs().sum(axis=1) / 2.0
    turnover.iloc[0] = float(targets.iloc[0].abs().sum() / 2.0)
    stock_returns = prices.pct_change(fill_method=None).fillna(0.0)
    portfolio_weights = targets.shift(1).fillna(0.0)
    gross = (portfolio_weights * stock_returns).sum(axis=1)
    traded = turnover.shift(1).fillna(0.0)
    net = gross - traded * cost_bps / 10_000.0

    frame = pd.DataFrame({
        "gross_portfolio_return": gross,
        "turnover_one_way": traded,
        "estimated_cost": traded * cost_bps / 10_000.0,
        "strategy_return": net,
        "eligible_stocks_at_signal": scores.notna().sum(axis=1).shift(1).fillna(0).astype(int),
    })
    holdings = pd.DataFrame(holding_rows)
    return frame, holdings


def run_cross_sectional_momentum(
    start: str = "2010-01-01",
    cost_bps: float = 5.0,
    refresh: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build monthly top-decile 12-1 portfolio, using a fixed current-member snapshot."""
    universe = pd.read_csv(UNIVERSE_FILE)
    tickers = universe["yahoo_ticker"].dropna().astype(str).tolist()
    prices, source = _download_prices(tickers, start, refresh)
    portfolio, holdings = _build_portfolio(prices, cost_bps)
    nifty_prices, _ = fetch_prices(start, refresh)
    benchmark = nifty_prices.pct_change().reindex(portfolio.index)
    portfolio["nifty50_buy_and_hold_return"] = benchmark.fillna(0.0)
    portfolio.index.name = "Date"
    portfolio.to_csv(OUTPUT_DIR / "cross_sectional_daily_returns.csv", float_format="%.10f")
    holdings.to_csv(OUTPUT_DIR / "cross_sectional_holdings.csv", index=False, float_format="%.10f")

    eligible = portfolio[portfolio["eligible_stocks_at_signal"] >= 5]
    split_at = int(len(eligible) * TRAIN_FRACTION)
    split_date = eligible.index[split_at] if 0 < split_at < len(eligible) else eligible.index[-1]
    periods = {
        "full_sample": eligible,
        "train_70pct": eligible.loc[eligible.index < split_date],
        "out_of_sample_30pct": eligible.loc[eligible.index >= split_date],
    }
    rows: list[dict[str, object]] = []
    for period_name, sample in periods.items():
        for label, column in (
            ("12-1 top-decile, equal weight, net of estimated costs", "strategy_return"),
            ("NIFTY 50 buy-and-hold", "nifty50_buy_and_hold_return"),
        ):
            row: dict[str, object] = {
                "period": period_name,
                "portfolio": label,
                "start_date": sample.index.min().date().isoformat(),
                "end_date": sample.index.max().date().isoformat(),
                "universe_size_downloaded": int(prices.shape[1]),
                "cost_bps_per_one_way_turnover": cost_bps,
                "constituent_snapshot": "2026-11-25",
            }
            row.update(performance_metrics(sample[column]))
            rows.append(row)
    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUTPUT_DIR / "cross_sectional_metrics.csv", index=False, float_format="%.8f")
    _write_note(metrics, portfolio, source, int(prices.shape[1]))
    _plot(portfolio.loc[eligible.index.min():])
    metadata = {
        "data_source": source,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_start": start,
        "sample_start": eligible.index.min().date().isoformat(),
        "sample_end": eligible.index.max().date().isoformat(),
        "constituent_snapshot": "2026-11-25",
        "constituent_source": "NIFTY 50 membership snapshot in config/README.md",
        "lookback_sessions": LOOKBACK,
        "skip_recent_sessions": SKIP_RECENT,
        "rebalance_frequency": "monthly, last available session in each calendar month",
        "portfolio_rule": f"equal-weight top {TOP_FRACTION:.0%} of eligible trailing 12-1 returns",
        "execution_timing": "signal at month-end close; weights apply to the next session return",
        "cost_bps_per_one_way_turnover": cost_bps,
        "survivorship_warning": "Fixed current constituents are applied to historical periods; results are survivorship/look-ahead biased and illustrative only.",
        "universe_size_downloaded": int(prices.shape[1]),
    }
    (OUTPUT_DIR / "cross_sectional_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metrics, holdings


def _write_note(metrics: pd.DataFrame, daily: pd.DataFrame, source: str, universe_size: int) -> None:
    test = metrics[metrics["period"] == "out_of_sample_30pct"].set_index("portfolio")
    strat = test.loc["12-1 top-decile, equal weight, net of estimated costs"]
    bench = test.loc["NIFTY 50 buy-and-hold"]
    note = [
        "# Cross-sectional momentum: research note",
        "",
        "## Question and design",
        "",
        f"Does a monthly, equal-weight portfolio of the top decile of NIFTY 50 stocks by trailing 12-1 return outperform a NIFTY 50 buy-and-hold benchmark? The tested universe contains {universe_size} downloaded symbols from the 25 Nov 2026 constituent snapshot. Momentum is the close at t-21 sessions divided by the close at t-252 sessions, minus one. Signals are formed at month-end and applied to the next session's return. A 5 bps one-way cost is charged on estimated one-way turnover by default.",
        "",
        "## Holdout result",
        "",
        f"On the chronological holdout ({strat.start_date} to {strat.end_date}), the portfolio CAGR was {strat.cagr:.2%}, annualized volatility {strat.annualized_volatility:.2%}, Sharpe {strat.sharpe_zero_rf:.2f}, and maximum drawdown {strat.max_drawdown:.2%}. The NIFTY 50 buy-and-hold benchmark recorded CAGR {bench.cagr:.2%}, volatility {bench.annualized_volatility:.2%}, Sharpe {bench.sharpe_zero_rf:.2f}, and maximum drawdown {bench.max_drawdown:.2%} over the same dates.",
        "",
        "## What I learned",
        "",
        "The result is a research exercise, not evidence that the signal is investable. The most important design limitation is the fixed current-constituent universe: today's survivors are carried backward through history, so delisted and removed companies are omitted. This creates survivorship and look-ahead bias. The holdout is one historical slice, the universe snapshot is not point-in-time membership, and Yahoo Finance adjusted-price history may be revised. A proper historical estimate needs dated constituent membership, delisted securities, corporate-action validation, and execution/impact assumptions.",
        "",
        "All figures come from `outputs/cross_sectional_metrics.csv`; the underlying daily series and selected monthly names are also saved under `outputs/`.",
        "",
    ]
    (OUTPUT_DIR / "cross_sectional_research_note.md").write_text("\n".join(note), encoding="utf-8")


def _plot(daily: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    for column, label in (("strategy_return", "12-1 top-decile"), ("nifty50_buy_and_hold_return", "NIFTY 50 buy-and-hold")):
        wealth = (1 + daily[column].fillna(0.0)).cumprod()
        ax.plot(wealth.index, wealth, label=label, linewidth=1.4)
    ax.set_title("Cross-sectional 12-1 momentum: fixed current NIFTY 50 snapshot")
    ax.set_ylabel("Growth of ₹1")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "cross_sectional_momentum.svg", format="svg")
    plt.close(fig)
