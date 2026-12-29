# What a winning year can hide

## A Monte Carlo study of 100,000 risk features for Amazon stock

### Abstract

Amazon's adjusted closing price rose 26.38% over the first 250 trading sessions of 2018. An investor who bought at the September peak nevertheless faced a 34.10% decline by December. How often would a model fitted before the year began have produced both a strong finish and a severe drawdown? Across three models, only 1.57% to 1.76% of simulated paths gained at least 20% while falling at least 30% from a running peak. A separate exercise with twelve shorter forecasts finds little evidence that any model consistently improves on historical frequencies.

![Amazon cumulative return and Gaussian simulation bands](results/returns.png)

*Figure 1. Cumulative returns relative to 29 December 2017. The shaded interval covers the middle 90% of simulations at each date. A single path can leave the interval at some dates and return later.*

### Why the starting point matters

On 4 September the stock stood 74.4% above its starting close. By 24 December it was still up 14.9%. The loss between those dates is measured against the September value. In an index starting at 100, the fall from 174.4 to 114.9 amounts to roughly one third of the peak. At no close in the study period did that index fall below 100.

The study makes three contributions. It separates losses measured from entry from losses measured from a later peak. It isolates the consequences of preserving short sequences of historical returns. Finally, it tests whether the resulting estimates improve forecasts of a specific drawdown event. These questions require different evidence even when they use the same stock history.

---

# Measuring risk along a path

### Data and forecast origin

The adjusted closing prices come from the AMZN series in the tsibbledata archive [1]. The calibration period runs from 2 January 2014 through 29 December 2017. Its 1,006 daily log returns have a mean of 0.1072% and a sample standard deviation of 1.8534%. Scaling the daily standard deviation by the square root of 252 gives annualized volatility of 29.42%.

We divide each close by the initial close and call this ratio X. Each simulated path starts at 1. After h sessions, X equals the exponential of the sum of the first h simulated log returns. Each of the three models generates 100,000 independent paths of 250 sessions. The historical comparison ends on 28 December 2018, leaving one session unused.

### Three assumptions about daily returns

**Gaussian model.** Independent normal log returns with the fitted mean and variance give the daily observations of a geometric Brownian motion [2]. The model can generate moves beyond the historical range, but it imposes constant volatility.

**Independent bootstrap.** Sampling historical log returns with replacement retains the observed asymmetry and extreme days. Randomizing their order removes any tendency for volatile days to occur together. A daily shock outside the sample cannot appear.

**Circular block bootstrap.** Each block starts at a uniformly sampled historical return and continues for ten sessions, wrapping from the end of the sample to the beginning [3]. This preserves ordering within blocks. The wrap and the joins introduce artificial transitions. Ten sessions is an illustrative choice.

### Four questions at each horizon

| Feature | Event at threshold b and horizon h |
| --- | --- |
| Terminal loss | X ends at or below 1 minus b. |
| Entry breach | At least one close by h is at or below 1 minus b. |
| Maximum drawdown | A close by h falls at least b below its running peak, including day zero. |
| Terminal gain | X ends at or above 1 plus b. |

For each event we record the fraction of paths satisfying it. We use 125 even horizons from 2 to 250 sessions and 200 thresholds from 0.2% to 40% in steps of 0.2 percentage points. The product is 100,000 features per model. Nearby thresholds share nearly all of their paths. Counting these features as independent observations would exaggerate the amount of evidence.

A cell with no hits means only that none of the 100,000 simulated paths reached its threshold. A rare event can go unobserved. The simulation also misses any decline and recovery that takes place entirely between two closes.

---

# When the definition changes the answer

Under the Gaussian model, the probability of finishing at least 10% below entry after 250 sessions is 10.10%. The probability of reaching that loss on any close is 43.36%. The difference, 33.26% of all paths, counts cases that reach the loss threshold and end above it. Recovery above the threshold can still leave the investor with a loss.

![Gaussian estimates at the 10 percent threshold](results/risk.png)

*Figure 2. Three definitions of a 10% loss. Every terminal loss entails an entry breach, and every entry breach entails a drawdown. Only the terminal event can disappear as the horizon lengthens.*

### Which model assigns more risk?

| Event | Sessions | Gaussian | Independent | Blocks |
| --- | ---: | ---: | ---: | ---: |
| Drawdown of at least 10% | 20 | 19.32% | 15.98% | 16.48% |
| Drawdown of at least 20% | 20 | 0.33% | 0.54% | 1.45% |
| Drawdown of at least 30% | 250 | 15.40% | 13.93% | 14.37% |
| Gain of at least 20% | 250 | 61.31% | 61.35% | 61.93% |
| Both 250-session events | 250 | 1.76% | 1.57% | 1.76% |

At 20 sessions the Gaussian model assigns the highest probability to a 10% drawdown and the lowest to a 20% drawdown. Preserving ten-day sequences raises the latter count from 537 to 1,451 relative to independent resampling. Runs of adverse returns in the calibration sample can recur intact. How often such runs will recur in a different market remains open.

### Why the joint count matters

Multiplying the two Gaussian marginal probabilities gives 9.44% under an independence assumption. Counting the paths that meet both conditions gives only 1,758 out of 100,000. A deep drawdown leaves less of an earlier gain intact or requires a larger subsequent recovery. The 2018 path illustrates the first possibility. We chose this combination after examining the year, so its frequency is descriptive and carries no formal significance test.

---

# What the forecasts establish

### Simulation error and model uncertainty

For Gaussian daily log returns with mean m and standard deviation s, the exact probability of a terminal loss of at least b is the standard normal cumulative probability at

> z = [ln(1 - b) - h m] / (s √h).

For b = 10% and h = 250, this gives 10.14%. The simulation estimate of 10.10% differs by less than one Monte Carlo standard error, about 0.095 percentage points. Holding volatility fixed and setting mean log return to zero raises the exact probability to 35.96%. The choice of drift dominates the numerical error. All three fitted models inherit the same unusually strong historical growth.

### Twelve forecasts of a 10% drawdown

We divide the first 240 sessions of 2018 into twelve non-overlapping windows of 20 sessions. At each origin we refit using all available prior returns and reset the peak to that day's close. The comparison forecast is the fraction of all overlapping 20-session windows in the training sample that had a 10% drawdown. The Brier score averages the squared difference between forecast probability and the zero-or-one outcome [4]. Lower scores indicate smaller errors.

| Forecast | Mean probability | Brier score |
| --- | ---: | ---: |
| Historical frequency | 16.80% | 0.19687 |
| Gaussian | 18.28% | 0.19494 |
| Independent bootstrap | 15.53% | 0.19930 |
| Circular blocks | 16.47% | 0.19749 |

Three windows recorded the event. The Gaussian model led by just 0.00193 over the historical frequency. Omitting the window ending 28 March from scoring alone reverses that comparison, with scores of 0.15177 and 0.15132 respectively. Twelve outcomes give little basis for choosing a forecasting model.

The strongest finding is the distance between terminal and path risks. The simulation estimates that difference precisely under its assumptions. A broader test would fix the thresholds and block lengths in advance, evaluate multiple stocks across market regimes and include intraday data if the question concerns losses between closes.

### References

[1] O'Hara-Wild, M., et al. [GAFA stock prices](https://tsibbledata.tidyverts.org/reference/gafa_stock.html). tsibbledata, 2014 to 2018. Source data from Yahoo Finance.

[2] Sigman, K. (2006). [Geometric Brownian motion](https://www.columbia.edu/~ks20/FE-Notes/4700-07-Notes-GBM.pdf). Columbia University.

[3] Politis, D. N. and Romano, J. P. (1991). [A circular block-resampling procedure for stationary data](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data). Stanford University.

[4] Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. Monthly Weather Review, 78, 1-3. See the [NOAA scoring definition](https://www.nssl.noaa.gov/users/brooks/public_html/media/okcmed.html).
