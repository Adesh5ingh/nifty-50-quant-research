# Quant interview preparation notes

Use these as explanations to understand and defend the implementation, not as memorized claims. The core project has two pieces: a daily time-series study on NIFTY 50 returns, and a cross-sectional monthly 12-1 momentum portfolio using a fixed current-member snapshot.

## Explain the backtest

**Why is the signal shifted by one row?** The moving averages and close at date *t* are only known after that close. Applying the signal to the close-to-close return that ended at *t* would use information from the end of the return period. Shifting the position makes the signal formed at *t* apply to the next close-to-close return. This is a simple way to avoid same-close look-ahead; a fully executable simulation would model order timing, auction prices, and market impact.

**What does 20/100 vs 50/200 mean?** The first average is a faster trend estimate and the second is a slower estimate. A position is long when price is above the slow average and the fast average is above the slow average. The three pairs were chosen as a small predeclared sensitivity grid, not searched for the best historical outcome.

**What is the chronological holdout?** The first 70% of eligible observations are the training period and the final 30% are the holdout. There is no parameter selection on the holdout. It is still only one historical period, and trying many rules then reporting the best would create selection bias. A stronger evaluation would use walk-forward splits and a genuinely untouched final period.

**What assumptions make the backtest optimistic or incomplete?** The index is not a total-return instrument here; the index proxy omits dividends, futures basis, financing, taxes, slippage, and market impact. The fixed 5 bps fee is only a simple sensitivity assumption. Yahoo adjusted prices are third-party data and can be revised. These constraints limit claims about tradability.

## Probability and statistics

**Conditional probability:** `P(A | B) = P(A ∩ B) / P(B)` for `P(B) > 0`. For independent events, `P(A | B) = P(A)`. A common interview follow-up is Bayes' rule: `P(A | B) = P(B | A)P(A) / P(B)`.

**Expected value:** For a discrete variable, `E[X] = Σ x p(x)`; for a continuous variable, it is the integral of `x f(x)`. Expectation is linear even without independence. Variance is `E[(X - E[X])²]`; for independent variables variances add.

**What is a p-value?** Under the null model and its assumptions, it is the probability of observing a statistic at least as extreme as the one calculated. It is not the probability that the null is true, and statistical significance does not establish an economically useful effect. Multiple horizons/tests also raise multiple-testing concerns.

**What is HAC/Newey–West doing here?** OLS estimates the slope of current return on a lagged return. The usual OLS standard error can be wrong when residuals are heteroskedastic or serially correlated. HAC adjusts the estimated covariance matrix; it does not fix a misspecified mean equation, remove bias, or guarantee valid inference with a short sample. This script uses bandwidth 20 sessions as a stated sensitivity choice.

**What does a variance ratio measure?** For q-period returns, `VR(q) = Var(r_t + ... + r_(t-q+1)) / (q Var(r_t))`. Under uncorrelated increments it is near 1. Above 1 is consistent with positive serial dependence; below 1 is consistent with reversal. Its sampling distribution and robust standard error matter; a ratio alone is not a test result.

**What does Sharpe ratio tell you?** With a zero risk-free assumption in this project, it is annualized mean daily return divided by daily return standard deviation, scaled by `sqrt(252)`. It summarizes return per unit of volatility under that convention. It is not a probability of profit and can be misleading with skew, fat tails, serial correlation, changing regimes, or estimated returns.

## Cross-sectional 12-1 design

At a monthly rebalance, each stock's score is `P_(t-21) / P_(t-252) - 1`. That approximates a 12-month return while skipping the most recent month. The equal-weight top 10% are selected from names with enough history. A month's signal is applied to the next session's return, and costs are charged against one-way turnover.

**What is the important bias?** The universe file is a snapshot of current constituents applied backward. It omits historical removals and failures and can include newer constituents before they joined. That is survivorship and look-ahead bias. The output is explicitly exploratory, not a valid estimate of a historical NIFTY portfolio. A defensible study needs dated point-in-time membership, delisted securities, and corporate-action-aware prices.

## Questions to practice aloud

1. Why did the moving-average strategy reduce drawdown in the original sample yet underperform buy-and-hold?
2. How would you design a walk-forward evaluation without optimizing on the final holdout?
3. What happens to a 12-1 strategy when a stock has less than a year of history or is removed from the index?
4. How would you estimate turnover, bid-ask costs, and market impact for an Indian cash-equity portfolio?
5. Why does a p-value of 0.22 not mean there is a 22% chance of momentum?
6. What would change if returns were autocorrelated when interpreting a conventional Sharpe ratio?
7. How would you get point-in-time constituents and account for delisted names?

## Coursework and skills on a resume

Only list coursework confirmed by your transcript (for example probability, statistics, linear algebra, and algorithms/data structures if you actually took them). Add your exact CGPA only after checking the transcript/application instructions. Project-used tools supported by the code are Python, pandas, NumPy, SciPy, statsmodels, yfinance, matplotlib, and Git. Add SQL or Excel only if you can answer practical questions about them.
