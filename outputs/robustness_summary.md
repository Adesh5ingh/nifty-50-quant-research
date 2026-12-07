# Trend filter robustness results

The parameter grid was fixed before reviewing these results: 20/100, 50/200, and 100/200 sessions. The final 30% of eligible observations is a chronological holdout; it is not used to select a winning pair. Every strategy is compared with buy-and-hold over the same dates.

| Asset | Pair | Period | Portfolio | CAGR | Volatility | Sharpe | Max drawdown |
|---|---:|---|---|---:|---:|---:|---:|
| NIFTY 50 | 20/100 | full_sample | strategy | 5.97% | 10.12% | 0.64 | -21.25% |
| NIFTY 50 | 20/100 | full_sample | buy_and_hold | 10.37% | 16.41% | 0.70 | -38.44% |
| NIFTY 50 | 20/100 | out_of_sample_30pct | strategy | 1.97% | 8.79% | 0.27 | -11.79% |
| NIFTY 50 | 20/100 | out_of_sample_30pct | buy_and_hold | 8.58% | 13.87% | 0.68 | -16.47% |
| NIFTY 50 | 50/200 | full_sample | strategy | 3.21% | 10.45% | 0.36 | -23.04% |
| NIFTY 50 | 50/200 | full_sample | buy_and_hold | 9.39% | 16.46% | 0.64 | -38.44% |
| NIFTY 50 | 50/200 | out_of_sample_30pct | strategy | 0.12% | 9.46% | 0.06 | -15.96% |
| NIFTY 50 | 50/200 | out_of_sample_30pct | buy_and_hold | 8.30% | 13.80% | 0.66 | -15.77% |
| NIFTY 50 | 100/200 | full_sample | strategy | 3.23% | 10.19% | 0.37 | -23.43% |
| NIFTY 50 | 100/200 | full_sample | buy_and_hold | 9.39% | 16.46% | 0.64 | -38.44% |
| NIFTY 50 | 100/200 | out_of_sample_30pct | strategy | -0.50% | 9.13% | -0.01 | -16.69% |
| NIFTY 50 | 100/200 | out_of_sample_30pct | buy_and_hold | 8.30% | 13.80% | 0.66 | -15.77% |
| NIFTY Bank | 20/100 | full_sample | strategy | 6.69% | 14.13% | 0.54 | -31.46% |
| NIFTY Bank | 20/100 | full_sample | buy_and_hold | 12.40% | 22.64% | 0.64 | -47.86% |
| NIFTY Bank | 20/100 | out_of_sample_30pct | strategy | -0.06% | 11.46% | 0.05 | -17.04% |
| NIFTY Bank | 20/100 | out_of_sample_30pct | buy_and_hold | 13.03% | 16.93% | 0.82 | -18.32% |
| NIFTY Bank | 50/200 | full_sample | strategy | 5.32% | 14.43% | 0.44 | -33.67% |
| NIFTY Bank | 50/200 | full_sample | buy_and_hold | 10.77% | 22.75% | 0.57 | -47.86% |
| NIFTY Bank | 50/200 | out_of_sample_30pct | strategy | 3.27% | 12.48% | 0.33 | -14.10% |
| NIFTY Bank | 50/200 | out_of_sample_30pct | buy_and_hold | 10.87% | 16.91% | 0.71 | -18.32% |
| NIFTY Bank | 100/200 | full_sample | strategy | 7.16% | 14.25% | 0.57 | -24.73% |
| NIFTY Bank | 100/200 | full_sample | buy_and_hold | 10.77% | 22.75% | 0.57 | -47.86% |
| NIFTY Bank | 100/200 | out_of_sample_30pct | strategy | 5.22% | 12.39% | 0.48 | -12.84% |
| NIFTY Bank | 100/200 | out_of_sample_30pct | buy_and_hold | 10.87% | 16.91% | 0.71 | -18.32% |

## Interpretation limits

The grid is small and was not optimized. The holdout remains one historical regime, not an independent replication. Index prices are not total-return investable portfolios; dividends, taxes, market impact, and exact execution prices are not modeled. Bank Nifty is a second index, not a fully independent market. Results are descriptive and do not support a claim of persistent alpha.
