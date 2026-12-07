from __future__ import annotations

import argparse
import html
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import statsmodels
import yfinance as yf
from statsmodels.regression.linear_model import OLS
from statsmodels.tools import add_constant

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "outputs"
TICKER = "^NSEI"
TRADING_DAYS = 252


def fetch_prices(start: str, refresh: bool = False) -> tuple[pd.Series, str]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / "nifty50_adjusted_close.csv"
    if cache.exists() and not refresh:
        frame = pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
        series = frame["Adj Close"].dropna()
        source = "local Yahoo Finance cache"
    else:
        frame = yf.download(TICKER, start=start, auto_adjust=True, progress=False, threads=False)
        if frame.empty:
            raise RuntimeError("Yahoo Finance returned no data. Check network access, ticker availability, or start date.")
        close = frame["Close"]
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        series = close.rename("Adj Close").dropna()
        series.index.name = "Date"
        series.to_frame().to_csv(cache, float_format="%.8f")
        source = "Yahoo Finance via yfinance; auto_adjust=True"
    series = series[~series.index.duplicated(keep="last")].sort_index()
    series = series.loc[pd.Timestamp(start):]
    if len(series) < 300:
        raise RuntimeError(f"Only {len(series)} observations available; need at least 300 for this study.")
    return series.astype(float), source


def performance_metrics(returns: pd.Series) -> dict[str, float]:
    r = returns.dropna().astype(float)
    if r.empty:
        raise ValueError("Cannot calculate metrics for an empty return series.")
    wealth = (1 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25
    cagr = float(wealth.iloc[-1] ** (1 / years) - 1) if years > 0 and wealth.iloc[-1] > 0 else float("nan")
    vol = float(r.std(ddof=1) * np.sqrt(TRADING_DAYS))
    sharpe = float(r.mean() / r.std(ddof=1) * np.sqrt(TRADING_DAYS)) if r.std(ddof=1) > 0 else float("nan")
    drawdown = wealth / wealth.cummax() - 1
    return {
        "total_return": float(wealth.iloc[-1] - 1),
        "cagr": cagr,
        "annualized_volatility": vol,
        "sharpe_zero_rf": sharpe,
        "max_drawdown": float(drawdown.min()),
        "observations": int(len(r)),
    }


def run_backtest(
    prices: pd.Series,
    cost_bps: float = 5.0,
    fast_window: int = 50,
    slow_window: int = 200,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if fast_window <= 0 or slow_window <= 0 or fast_window >= slow_window:
        raise ValueError("Moving-average windows must satisfy 0 < fast_window < slow_window.")
    frame = pd.DataFrame({"price": prices})
    frame["return"] = frame["price"].pct_change()
    frame[f"sma_{fast_window}"] = frame["price"].rolling(fast_window, min_periods=fast_window).mean()
    frame[f"sma_{slow_window}"] = frame["price"].rolling(slow_window, min_periods=slow_window).mean()
    signal = (
        (frame["price"] > frame[f"sma_{slow_window}"])
        & (frame[f"sma_{fast_window}"] > frame[f"sma_{slow_window}"])
    ).astype(float)
    frame["position"] = signal.shift(1).fillna(0.0)
    frame["turnover"] = frame["position"].diff().abs().fillna(frame["position"].abs())
    frame["strategy_return"] = frame["position"] * frame["return"] - frame["turnover"] * cost_bps / 10_000
    frame["buy_hold_return"] = frame["return"]
    frame = frame.dropna(subset=[f"sma_{slow_window}", "return"]).copy()
    metrics = pd.DataFrame({
        "Moving-average strategy": performance_metrics(frame["strategy_return"]),
        "Buy and hold": performance_metrics(frame["buy_hold_return"]),
    }).T
    return frame, metrics


def variance_ratio_test(returns: pd.Series, q: int) -> dict[str, float | int]:
    """Lo–MacKinlay variance ratio with heteroskedasticity-robust asymptotic variance."""
    r = returns.dropna().to_numpy(dtype=float)
    n = len(r)
    if n <= q + 2:
        raise ValueError(f"Need more than q+2 observations for q={q}.")
    mu = r.mean()
    demeaned = r - mu
    gamma0 = float(np.dot(demeaned, demeaned) / n)
    q_sum = sum(float(np.dot(demeaned[k:], demeaned[:-k]) / n) for k in range(1, q))
    vr = 1.0 + 2.0 * q_sum / gamma0
    theta = sum((2 * (q - k) / q) ** 2 * float(np.mean(demeaned[k:] ** 2 * demeaned[:-k] ** 2) / (n * gamma0**2)) for k in range(1, q))
    z = float((vr - 1) / np.sqrt(theta)) if theta > 0 else float("nan")
    p = float(2 * scipy.stats.norm.sf(abs(z))) if np.isfinite(z) else float("nan")
    return {"horizon": q, "variance_ratio": float(vr), "z_heteroskedasticity_robust": z, "p_value_two_sided": p, "observations": n}


def run_statistical_study(prices: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    log_returns = np.log(prices).diff().dropna()
    autocorr_rows = []
    max_lag = 20
    for lag in (1, 5, 20):
        sample = pd.DataFrame({"r_t": log_returns, "lagged_return": log_returns.shift(lag)}).dropna()
        fit = OLS(sample["r_t"], add_constant(sample["lagged_return"])).fit(cov_type="HAC", cov_kwds={"maxlags": max_lag})
        beta = float(fit.params["lagged_return"])
        autocorr_rows.append({
            "lag_days": lag,
            "autocorrelation": float(sample["r_t"].corr(sample["lagged_return"])),
            "hac_t_stat": float(fit.tvalues["lagged_return"]),
            "hac_p_value_two_sided": float(fit.pvalues["lagged_return"]),
            "observations": int(len(sample)),
        })
    vr_rows = [variance_ratio_test(log_returns, q) for q in (5, 10, 20)]
    return pd.DataFrame(autocorr_rows), pd.DataFrame(vr_rows)


def make_figures(backtest: pd.DataFrame, auto: pd.DataFrame, vr: pd.DataFrame) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wealth = pd.DataFrame({
        "Moving-average strategy": (1 + backtest["strategy_return"]).cumprod(),
        "Buy and hold": (1 + backtest["buy_hold_return"]).cumprod(),
    })
    ax = wealth.plot(figsize=(10, 5), linewidth=1.6, title="NIFTY 50: strategy vs buy-and-hold")
    ax.set_ylabel("Growth of ₹1 (before taxes)")
    ax.set_xlabel("")
    ax.grid(alpha=0.25)
    ax.figure.tight_layout()
    ax.figure.savefig(OUTPUT_DIR / "backtest_equity_curve.png", dpi=160)
    plt.close(ax.figure)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].bar(auto["lag_days"].astype(str), auto["autocorrelation"], color="#2463a6")
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set(title="Daily return autocorrelation", xlabel="Lag (sessions)", ylabel="Correlation")
    axes[1].bar(vr["horizon"].astype(str), vr["variance_ratio"], color="#d2782f")
    axes[1].axhline(1, color="black", linewidth=0.8, linestyle="--")
    axes[1].set(title="Variance ratio", xlabel="Horizon (sessions)", ylabel="VR; random walk = 1")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "statistical_study.png", dpi=160)
    plt.close(fig)

    def svg_text(x: int, y: int, text: str, size: int = 14, anchor: str = "start") -> str:
        return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" text-anchor="{anchor}" fill="#243247">{html.escape(text)}</text>'

    equity = wealth.to_numpy(dtype=float)
    sample_idx = np.linspace(0, len(equity) - 1, min(300, len(equity)), dtype=int)
    selected = equity[sample_idx]
    ymax = float(np.nanmax(selected))
    chart_left, chart_top, chart_width, chart_height = 80, 65, 850, 335
    colors = ("#2463a6", "#d2782f")
    paths = []
    for col, name, color in zip(range(2), wealth.columns, colors):
        points = []
        for x_i, value in zip(sample_idx, selected[:, col]):
            x = chart_left + x_i / max(1, len(equity) - 1) * chart_width
            y = chart_top + chart_height - value / ymax * chart_height
            points.append(f"{x:.1f},{y:.1f}")
        paths.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{" ".join(points)}"/>')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="500" viewBox="0 0 1000 500">', '<rect width="100%" height="100%" fill="white"/>', svg_text(500, 34, "NIFTY 50: strategy vs buy-and-hold", 21, "middle")]
    for frac in (0, .25, .5, .75, 1):
        y = chart_top + chart_height * (1 - frac)
        svg.append(f'<line x1="{chart_left}" y1="{y:.1f}" x2="{chart_left+chart_width}" y2="{y:.1f}" stroke="#d9e0e8"/>')
        svg.append(svg_text(chart_left - 12, int(y + 5), f"{ymax * frac:.1f}", 12, "end"))
    svg.extend(paths)
    svg.extend([svg_text(500, 445, "Trading sessions", 14, "middle"), svg_text(22, 240, "Growth of ₹1", 14), svg_text(80, 475, wealth.index[0].strftime("%Y-%m-%d"), 12), svg_text(930, 475, wealth.index[-1].strftime("%Y-%m-%d"), 12, "end")])
    for j, (name, color) in enumerate(zip(wealth.columns, colors)):
        y = 465 + j * 20
        svg.append(f'<line x1="{340+j*220}" y1="{y}" x2="{370+j*220}" y2="{y}" stroke="{color}" stroke-width="3"/>')
        svg.append(svg_text(378+j*220, y+5, name, 12))
    svg.append('</svg>')
    (OUTPUT_DIR / "backtest_equity_curve.svg").write_text("\n".join(svg), encoding="utf-8")

    bars = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="440" viewBox="0 0 1000 440">', '<rect width="100%" height="100%" fill="white"/>']
    bars.append(svg_text(250, 30, "Daily return autocorrelation", 18, "middle"))
    bars.append(svg_text(750, 30, "Variance ratio (random walk = 1)", 18, "middle"))
    # Autocorrelation panel.
    left, top, width, height = 90, 70, 350, 285
    extent = max(0.1, float(auto["autocorrelation"].abs().max()) * 1.2)
    zero_y = top + height / 2
    bars.append(f'<line x1="{left}" y1="{zero_y}" x2="{left+width}" y2="{zero_y}" stroke="#333"/>')
    for i, row in auto.reset_index(drop=True).iterrows():
        cx = left + (i + .5) * width / len(auto)
        val_h = row.autocorrelation / extent * height / 2
        y = zero_y - val_h
        bars.append(f'<rect x="{cx-25:.1f}" y="{min(y,zero_y):.1f}" width="50" height="{abs(val_h):.1f}" fill="#2463a6"/>')
        bars.append(svg_text(int(cx), 380, str(int(row.lag_days)), 13, "middle"))
    bars.extend([svg_text(265, 410, "Lag (sessions)", 13, "middle"), svg_text(85, 385, "0", 11)])
    # Variance ratio panel.
    left, top, width, height = 560, 70, 350, 285
    vr_min, vr_max = 0.5, max(1.5, float(vr["variance_ratio"].max()) * 1.15)
    y_one = top + height - (1 - vr_min) / (vr_max - vr_min) * height
    bars.append(f'<line x1="{left}" y1="{y_one:.1f}" x2="{left+width}" y2="{y_one:.1f}" stroke="#333" stroke-dasharray="5,4"/>')
    for i, row in vr.reset_index(drop=True).iterrows():
        cx = left + (i + .5) * width / len(vr)
        y = top + height - (row.variance_ratio - vr_min) / (vr_max - vr_min) * height
        bars.append(f'<rect x="{cx-25:.1f}" y="{y:.1f}" width="50" height="{top+height-y:.1f}" fill="#d2782f"/>')
        bars.append(svg_text(int(cx), 380, str(int(row.horizon)), 13, "middle"))
    bars.extend([svg_text(735, 410, "Horizon (sessions)", 13, "middle"), svg_text(555, int(y_one-8), "1.0", 11)])
    bars.append('</svg>')
    (OUTPUT_DIR / "statistical_study.svg").write_text("\n".join(bars), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NIFTY 50 backtest and return-dependence studies.")
    parser.add_argument("--start", default="2010-01-01", help="Inclusive data start date (YYYY-MM-DD).")
    parser.add_argument("--cost-bps", type=float, default=5.0, help="One-way trading cost in basis points.")
    parser.add_argument("--refresh", action="store_true", help="Redownload instead of using cached data.")
    args = parser.parse_args()
    if args.cost_bps < 0:
        parser.error("--cost-bps must be nonnegative")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    prices, source = fetch_prices(args.start, args.refresh)
    backtest, metrics = run_backtest(prices, args.cost_bps)
    auto, vr = run_statistical_study(prices.loc[backtest.index[0]:])
    backtest[["price", "sma_50", "sma_200", "position", "return", "strategy_return", "buy_hold_return"]].to_csv(OUTPUT_DIR / "backtest_daily.csv", float_format="%.10f")
    metrics.to_csv(OUTPUT_DIR / "backtest_metrics.csv", float_format="%.8f")
    auto.to_csv(OUTPUT_DIR / "autocorrelation_tests.csv", index=False, float_format="%.10f")
    vr.to_csv(OUTPUT_DIR / "variance_ratio_tests.csv", index=False, float_format="%.10f")
    make_figures(backtest, auto, vr)
    metadata = {
        "ticker": TICKER,
        "source": source,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested_start": args.start,
        "sample_start": str(prices.index.min().date()),
        "sample_end": str(prices.index.max().date()),
        "price_observations": int(len(prices)),
        "strategy_cost_bps_one_way": args.cost_bps,
        "annualization_sessions": TRADING_DAYS,
        "risk_free_rate": 0,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "statsmodels": statsmodels.__version__,
        "yfinance": yf.__version__,
    }
    (OUTPUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("\nBacktest metrics\n", metrics.to_string(float_format=lambda x: f"{x:.4f}"))
    print("\nAutocorrelation tests\n", auto.to_string(index=False, float_format=lambda x: f"{x:.5f}"))
    print("\nVariance-ratio tests\n", vr.to_string(index=False, float_format=lambda x: f"{x:.5f}"))
    from src.robustness import run_robustness
    from src.cross_sectional_momentum import run_cross_sectional_momentum

    run_robustness(args.start, args.cost_bps, args.refresh)
    run_cross_sectional_momentum(args.start, args.cost_bps, args.refresh)
    print(f"\nOutputs written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
