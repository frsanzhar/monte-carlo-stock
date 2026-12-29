# Does pooling help stock forecasts?

## A 2026 test of Monte Carlo prices for six US companies

### Abstract

Estimating a stock's expected return partly from its peers reduced mean absolute percentage error from 6.896% to 6.696% across 66 one-month forecasts. The selected model improved on the original Gaussian simulation in eight of eleven months. Simply carrying forward the previous closing price achieved 6.673%. Nvidia accounted for about three quarters of the improvement over Gaussian forecasts. Pooling reduced the cost of extrapolating one company's exceptional past growth. Its advantage over the simpler benchmark remains uncertain.

![Six panels of predicted and actual closing prices](results/prices-2026.png)

*Figure 1. Each forecast uses information through the preceding month-end. Dots show actual closing prices in US dollars from January to November 2026. Shading spans the 5th and 95th simulated percentiles. The panels have separate price scales.*

### A smaller miss can still point the wrong way

Nvidia closed October at $204.64. The Gaussian model projected $216.56 for November. Combining Nvidia's historical growth with the six-stock average lowered the forecast to $213.02. The stock closed at $152.55, below both models' 90% intervals. Pooling reduced the error by $3.54 per share while both models predicted an increase.

This example motivates two separate questions. Does the model place the center of the forecast closer to the outcome? Does it also give a credible range for the possible closing prices? The 2026 evidence gives different answers.

---

# Separating growth from volatility

### Research design

The study uses split-adjusted US dollar closing prices from Yahoo Finance [1]. The panel covers 2,762 trading dates from 4 January 2016 through 28 December 2026. Cash dividends are excluded. At each month-end we estimate the next month's price distribution using data through that close. As in the earlier study, we use 21 simulated trading sessions and score the next calendar month-end. Actual session counts vary.

We compared four candidates on 432 rolling stock-month forecasts from 2020 through 2025. The lowest mean absolute percentage error (MAPE) determined the selection. We recorded the decision and code before downloading the 2026 panel [2]. This retrospective exercise reconstructs forecasts from historical data. We did not issue live forecasts.

| Candidate | 2020 to 2025 MAPE | 2026 MAPE |
| --- | ---: | ---: |
| Pooled GARCH | 6.874% | 6.696% |
| Filtered historical simulation | 6.884% | 6.686% |
| Trend GARCH | 6.920% | 6.654% |
| Ridge GARCH | 6.932% | 6.602% |

### The forecast center

The pooled model gives equal weight to a stock's mean log return over the previous 1,000 sessions and the average of those estimates across all six stocks. This pulls extreme estimates toward a common value. The trend model gives 75% weight to the pooled estimate and 25% to growth over the 231 sessions ending 21 sessions ago. A pooled ridge regression instead uses recent returns, longer trends, relative performance and volatility to estimate growth.

### The forecast range

The GARCH models update variance on each simulated day. New variance equals a constant plus a weight on the last squared shock and a weight on the previous variance. We select these weights from nine pairs by conditional likelihood. Student t shocks with seven degrees of freedom allow more extreme innovations than normal draws [3].

Each simulated shock sequence has a sign-reversed partner, giving 100,000 outcomes from 50,000 pairs. The two paths share their variance sequence because variance depends on squared shocks. Consequently the log-price median depends on drift alone. Changing the variance dynamics changes the interval. Filtered simulation resamples standardized shocks and updates variance with declining weights [4].

---

# How reliable was the improvement?

For each stock and month we divide the absolute difference between the simulated median and closing price by the actual closing price. We average those errors equally. Pooled GARCH was closer than Gaussian simulation in 41 of 66 cases. Its mean dollar error fell from $14.36 to $13.99, though a dollar has different significance across stocks.

![Monthly reduction in mean absolute percentage error against the original Gaussian forecast](results/monthly-gains.png)

*Figure 2. Monthly Gaussian error minus pooled GARCH error, in percentage points. Positive bars favor pooling. Leaving out any one month gives an average improvement between 0.166 and 0.256 percentage points.*

### A test of the mechanism

| Model | MAPE | 90% hits | Width | Score |
| --- | ---: | ---: | ---: | ---: |
| Unchanged close | 6.673% | 56 / 66 | 28.41% | 0.3685 |
| Gaussian | 6.896% | 59 / 66 | 29.09% | 0.3727 |
| Historical drift GARCH | 6.902% | 58 / 66 | 27.48% | 0.3828 |
| Pooled GARCH | 6.696% | 57 / 66 | 27.43% | 0.3718 |
| Ridge GARCH | 6.602% | 57 / 66 | 27.36% | 0.3647 |

The control retains each stock's historical drift. Its error is almost identical to the Gaussian result. Changing drift accounts for the improvement. Pooling produced narrower intervals and two fewer hits. Width is relative to the starting close. The interval score adds 20 times the distance outside the range to its width, then divides by the starting close. Lower is better. The unchanged forecast uses Gaussian bounds with zero log drift.

Resampling the eleven months 50,000 times, keeping all six stocks together, gives a descriptive 95% range of 0.035 to 0.354 percentage points for the improvement over Gaussian simulation. Against the last close the range runs from a loss of 0.448 points to a gain of 0.395 points. This procedure assumes independent months. Eleven dates provide little evidence about persistence, and the ridge model's favorable ranking emerged only after we examined the test results.

---

# The longer horizon

We simulated 248 sessions from 31 December 2025 through 28 December 2026 with no intervening updates. These year-to-date prices in dollars test the monthly model at a longer horizon. December was still incomplete.

| Stock | Gaussian | Pooled | Actual | Pooled error |
| --- | ---: | ---: | ---: | ---: |
| Amazon | $250.71 | $262.02 | $274.04 | 4.39% |
| Apple | $303.07 | $312.51 | $343.76 | 9.09% |
| Nvidia | $299.26 | $257.24 | $141.85 | 81.34% |
| JPMorgan Chase | $380.82 | $381.39 | $311.42 | 22.47% |
| Exxon Mobil | $139.16 | $140.90 | $161.40 | 12.70% |
| Coca-Cola | $72.39 | $77.42 | $94.86 | 18.39% |

Pooled GARCH reduced year-to-date MAPE from 31.844% to 24.729%. The unchanged forecast scored 20.562%. Dropping Nvidia from scoring alone produces 16.02%, 13.41% and 18.38% respectively. This reverses the ranking.

### Where the monthly gains came from

![Average monthly errors by stock](results/by-stock.png)

*Figure 3. January to November MAPE. Gain is the reduction in percentage points. Excluding Nvidia from scoring reduces the monthly improvement from 0.200 to 0.061 points. All six stocks remain in the fits.*

The separate 19-session December comparison gives 4.751% for pooling, 4.768% for Gaussian simulation and 3.467% for the previous close. Testing ridge on new dates and companies would help assess its advantage.

### References

[1] Yahoo Finance. [Historical prices](https://finance.yahoo.com/quote/AMZN/history/). Close field for AMZN, AAPL, NVDA, JPM, XOM and KO.

[2] [Evaluation protocol and model selection](https://github.com/frsanzhar/monte-carlo-stock/blob/6532370/protocol.md). Source repository, commit 6532370.

[3] Ardia, D. and Hoogerheide, L. (2010). [GARCH models with Student t innovations](https://journal.r-project.org/articles/RJ-2010-014/). The R Journal, 2(2).

[4] Bank of England (2015). [Filtered historical simulation Value-at-Risk models and their competitors](https://www.bankofengland.co.uk/working-paper/2015/filtered-historical-simulation-value-at-risk-models-and-their-competitors). Working Paper 525.
