# Can Monte Carlo predict prices?

## Six US stocks, 432 monthly forecasts and 36 annual forecasts

### Abstract

A Monte Carlo forecast can put the closing price inside a wide interval and still miss it by a substantial amount. We evaluate three models on Amazon, Apple, Nvidia, JPMorgan Chase, Exxon Mobil and Coca-Cola from 2020 through 2025. All three average 6.90% absolute percentage error at a monthly horizon, close to the 6.94% error from carrying the last price forward. At the annual horizon, the Gaussian median beats that benchmark in five of six years yet records a higher pooled error. Losses in 2022 account for the reversal.

![Monthly predictions and actual closing prices](results/monthly.png)

*Figure 1. Each point is a month-end close in 2025. The dashed line connects separate one-month forecasts made at the preceding month-end. Axes use different dollar scales. Shading denotes the Gaussian model's central 90% prediction interval.*

### What does a close fit mean?

The dashed line often follows the actual price with a delay. Each new forecast starts from the latest observed close, so a model can track a rising stock while missing the month in which the rise occurs. In 2025 alone, the Gaussian median's monthly error was 5.32%, against 5.41% for simply repeating the last close. The benchmark measures how much the fitted return process adds to information already in today's price.

---

# From daily returns to price forecasts

### Data and timing

We use 2,514 daily closing prices per company from 4 January 2016 to 31 December 2025 [1]. Prices are in US dollars on a consistent split-adjusted share basis. Cash dividends are excluded. We selected six familiar companies retrospectively, including Amazon from the original drawdown study. This selection favors large survivors and does not represent the full market.

At each month-end and year-end, we estimate the return distribution from the last 1,000 daily log returns, including the return ending on that date. The first origin is 31 December 2019. We simulate 21 sessions for a month and 252 for a year, fixed before scoring. Actual targets are calendar closing dates, so variation in trading-day counts contributes some error.

### What changes across models?

For each stock and origin, we draw 100,000 terminal outcomes per model. We multiply the starting price by the exponential of the simulated cumulative log return. The median gives the price forecast. The 5th and 95th percentiles give the prediction interval.

**Gaussian.** If the fitted daily mean is m and standard deviation is s, the sum over h independent sessions is normal with mean h m and standard deviation s √h [2]. We sample this sum directly. The exact median is the starting price multiplied by exp(h m).

**Independent and block resampling.** The first bootstrap draws individual historical returns with replacement. The second draws ten consecutive returns at a time from random starting positions and wraps around the estimation window [3]. The last block stops at the required horizon. Blocks retain some short-run dependence, but both methods inherit the historical daily mean.

**Benchmark.** We repeat the last close. For interval comparisons we surround it with the exact Gaussian bounds obtained by setting mean log return to zero at the same fitted volatility. This separates the effect of estimating growth from the effect of estimating dispersion.

### How accuracy is measured

For every forecast we divide the absolute dollar error by the actual closing price. Mean absolute percentage error (MAPE) weights each stock and date equally. We also divide the same errors by starting prices as a sensitivity check. Coverage counts closes inside the central interval. The interval score adds 20 times the distance outside the interval to its width and divides by the starting price [4]. A lower score rewards narrow ranges that avoid large misses.

---

# A closer look at December 2025

All six actual year-end prices fell inside the Gaussian 90% intervals. The table compares median forecasts made on 31 December 2024 with actual closing prices one year later. The last column gives absolute percentage error. Calculations use unrounded estimates.

| Stock | Start | Forecast | Actual | Error |
| --- | ---: | ---: | ---: | ---: |
| Amazon | $219.39 | $237.61 | $230.82 | 2.94% |
| Apple | $250.42 | $294.58 | $271.86 | 8.36% |
| Nvidia | $134.29 | $240.88 | $186.50 | 29.16% |
| JPMorgan Chase | $239.71 | $276.61 | $322.22 | 14.16% |
| Exxon Mobil | $107.57 | $133.77 | $120.34 | 11.16% |
| Coca-Cola | $62.26 | $65.40 | $69.91 | 6.45% |

![Year-end price forecasts and Gaussian intervals](results/year-end.png)

*Figure 2. Each segment spans the simulated 5th to 95th percentiles in dollars per share. The distance between the short vertical tick and the dot is the absolute error in dollars.*

### Coverage and precision

The model overestimated Nvidia by $54.38. The range from $102.07 to $567.16 accommodated that error easily. Coca-Cola's interval was only $33.52 wide. Both count as hits, although they offered very different levels of precision.

The average error for the six 2025 forecasts was 12.04%, versus 14.67% for unchanged prices. The Gaussian forecast was closer for only three companies. Across all six years, monthly MAPE ranged from 4.15% for Coca-Cola to 10.91% for Nvidia. At the annual horizon these two stocks again occupied the extremes, at 6.03% and 64.53%. The aggregate result depends on which stocks enter the comparison.

---

# A single year changes the ranking

![Annual error across six stocks by year](results/annual.png)

*Figure 3. Annual MAPE across the same six stocks. Lower bars indicate smaller percentage errors. The gap in 2022 outweighs the Gaussian model's advantages in the other five years.*

In 2022 Nvidia closed at $14.61 against a $44.52 forecast on the same split-adjusted basis. Its 204.63% error illustrates the effect of dividing by a depressed closing price. Omitting 2022 from scoring reduces annual Gaussian MAPE to 21.91%, below the benchmark's 26.64%. Keeping every year but dividing errors by starting prices also reverses the ranking, to 39.29% versus 45.12%.

### Did the intervals cover 90% of closing prices?

| Annual model | MAPE | Coverage | Mean width | Score |
| --- | ---: | ---: | ---: | ---: |
| Unchanged price | 30.70% | 72.22% | 112.97% | 2.417 |
| Gaussian | 33.01% | 77.78% | 144.06% | 2.009 |
| Independent bootstrap | 33.05% | 80.56% | 143.93% | 2.012 |
| Ten-day blocks | 33.14% | 77.78% | 133.86% | 2.167 |

Width is relative to the starting price. All three simulated intervals missed their 90% target. Exact Gaussian quantiles cover 29 of 36 closes, versus 28 for simulation. Amazon's 2023 close lay just five cents beyond the simulated upper limit. Even one borderline case shifts measured annual coverage by 2.78 percentage points.

Monthly results show little advantage over the last close. At longer horizons, the scoring convention and the years selected matter more than the choice among these simulators. Stocks share market shocks, and six annual dates provide limited evidence for generalization.

### References

[1] Yahoo Finance. [Historical prices](https://finance.yahoo.com/quote/AMZN/history/), Close field, 2016 to 2025. See [price adjustments](https://iangow.github.io/notes/published/yahoo-returns.html).

[2] Sigman, K. (2006). [Geometric Brownian motion](https://www.columbia.edu/~ks20/FE-Notes/4700-07-Notes-GBM.pdf). Columbia University.

[3] Politis, D. N. and Romano, J. P. (1991). [A circular block-resampling procedure for stationary data](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data). Stanford University.

[4] Gneiting, T. and Raftery, A. E. (2007). [Strictly proper scoring rules, prediction, and estimation](https://doi.org/10.1198/016214506000001437). JASA, 102, 359-378.
