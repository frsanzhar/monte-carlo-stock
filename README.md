# Can Monte Carlo predict stock prices?

[![Research checks](https://github.com/frsanzhar/monte-carlo-stock/actions/workflows/research.yml/badge.svg)](https://github.com/frsanzhar/monte-carlo-stock/actions/workflows/research.yml)

**Six US stocks · 100,000 simulated outcomes per forecast · Actual prices through December 28, 2026**

[2026 paper](output/pdf/forecast-2026.pdf) · [Evaluation plan](protocol.md) · [Forecasts and actual prices](results/holdout.csv) · [Scores](results/holdout_scores.csv) · [2020–2025 comparison](study-2025.md) · [Original Amazon study](amazon.md)

The model selected using 2020–2025 data lowered monthly mean absolute percentage error (MAPE) from **6.896% to 6.696%** against Gaussian Monte Carlo. Carrying the previous close forward scored **6.673%**. Most of the improvement over Gaussian simulation came from Nvidia. The test includes 66 forecasts per model across the eleven completed months of 2026.

![Month-end forecasts, actual prices and 90% prediction intervals for all six stocks](results/prices-2026.png)

*Each dot is a 2026 closing price. The dashed line connects separate one-month forecasts from the preceding close. Each panel uses its own dollar scale. Shading shows the central 90% of outcomes under the selected model.*

## How did the advanced models perform?

We chose pooled Student-t GARCH by monthly MAPE on [432 historical cases per candidate](results/development.csv). We [committed the selection](https://github.com/frsanzhar/monte-carlo-stock/commit/6532370) before downloading the 2026 panel. This is a retrospective walk-forward test. Earlier realized months enter later fits. The model choice stays fixed.

| Forecast method | Jan–Nov 2026 MAPE | 90% coverage | Mean interval width | Interval score |
| --- | ---: | ---: | ---: | ---: |
| Unchanged price | 6.673% | 84.85% | 28.41% | 0.3685 |
| Gaussian Monte Carlo | 6.896% | 89.39% | 29.09% | 0.3727 |
| Independent bootstrap | 6.887% | 87.88% | 29.01% | 0.3749 |
| Ten-session bootstrap | 6.946% | 84.85% | 27.56% | 0.3863 |
| GARCH with historical drift | 6.902% | 87.88% | 27.48% | 0.3828 |
| **Pooled GARCH (selected)** | **6.696%** | **86.36%** | **27.43%** | **0.3718** |
| Trend GARCH | 6.654% | 87.88% | 27.42% | 0.3696 |
| Ridge GARCH | 6.602% | 86.36% | 27.36% | 0.3647 |
| Filtered historical simulation | 6.686% | 78.79% | 25.37% | 0.4015 |

**What improved?** Pooling gives equal weight to each stock's historical growth and the average across all six. It reduced absolute percentage error against Gaussian simulation in 41 of 66 cases, or eight of eleven months on average across stocks. Using GARCH alone with the historical drift left point errors almost unchanged. Ridge ranked first in 2026, but that comparison is exploratory. Its apparent advantage needs a fresh sample.

![Monthly error reduction from the Gaussian model to pooled GARCH, in percentage points](results/monthly-gains.png)

*Positive values indicate lower pooled GARCH error, measured in percentage points. The [paired comparison](results/paired.json) stores selected minus benchmark error, so the plot reverses its sign to show gains.*

**How sensitive is the result?** Dropping one month at a time leaves an improvement of 0.166 to 0.256 percentage points over Gaussian simulation. Removing Nvidia from scoring shrinks the improvement from 0.200 to 0.061 points. The [stock exclusions](results/omit_stock.csv) keep the original fits. A 50,000-draw bootstrap samples whole months with replacement to preserve cross-stock dependence. Its descriptive 95% range for the improvement is 0.035 to 0.354 points against Gaussian and −0.448 to +0.395 points against the previous close. Only eleven months are available, and the bootstrap assumes independence across months.

**What about uncertainty?** The selected model's intervals covered 57 of 66 closing prices, two fewer than the Gaussian intervals. MAPE averages absolute errors divided by actual closes. Width and the [interval score](https://scoringrules.readthedocs.io/en/latest/generated/scoringrules.interval_score.html) use the starting price as denominator. The score adds 20 times the distance outside the interval to the width before scaling. Lower scores are better. The unchanged-price interval uses the original Gaussian volatility with zero log drift.

## Forecasts from December 31, 2025 through December 28, 2026

These USD projections use only data available at the starting close and remain fixed for 248 trading sessions. The last three trading days of December fall after the study cutoff.

| Stock | Gaussian | Pooled GARCH | Actual close | Pooled error |
| --- | ---: | ---: | ---: | ---: |
| Amazon | $250.71 | $262.02 | $274.04 | 4.39% |
| Apple | $303.07 | $312.51 | $343.76 | 9.09% |
| Nvidia | $299.26 | $257.24 | $141.85 | 81.34% |
| JPMorgan Chase | $380.82 | $381.39 | $311.42 | 22.47% |
| Exxon Mobil | $139.16 | $140.90 | $161.40 | 12.70% |
| Coca-Cola | $72.39 | $77.42 | $94.86 | 18.39% |

Year-to-date MAPE was **24.729%** for pooling, **31.844%** for Gaussian simulation and **20.562%** for the starting close. Excluding Nvidia reverses the ranking. The separate 19-session forecast from November 30 through December 28 scored 4.751%, 4.768% and 3.467% respectively. Neither partial period enters the monthly evaluation.

## Run and inspect the results

The archived replay runs offline after installation. It regenerates the selected model's 78 forecast distributions from saved parameters and checks the quantiles, then scores all nine methods using the saved rows. Python 3.14 was used for the study.

```sh
git clone https://github.com/frsanzhar/monte-carlo-stock.git
cd monte-carlo-stock
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python holdout.py
python holdout.py --period 2026-11 --model ridge_t
python -m unittest -v
```

The default table uses the selected model and the year-to-date horizon. Choose `--period 2026-MM` for an individual month or `--period ytd`. December is partial. See `python holdout.py --help` for model names.

To regenerate the 2026 analysis from daily closes, run the following commands. The first and third commands require network access and `curl` on a fresh clone.

```sh
python prices.py
python validate_models.py
python holdout.py --full
python holdout_figures.py
python render.py
```

[Yahoo Finance](https://finance.yahoo.com/quote/AMZN/history/) provides the split-adjusted Close field, excluding dividend reinvestment. The daily panel runs from January 4, 2016 through December 28, 2026. [prices.py](prices.py) and [prices_2026.py](prices_2026.py) cache daily prices locally. The scripts check the two published SHA-256 digests, the extension's session calendar and continuity at the 2025 close. Provider revisions require inspection before changing the frozen sample. Forecast rows include actual prices for scoring only. The papers describe this specific run.

## Model details

- [Forecast models](models.py) use the last 1,000 daily log returns to estimate drift and volatility for each stock. GARCH uses seven-degree-of-freedom Student t innovations standardized to variance one. A conditional likelihood search compares three shock weights and three persistence values. Variance targeting sets the long-run variance to the sample variance. Each shock sequence has a sign-reversed partner, giving 100,000 simulated outcomes from 50,000 pairs. Symmetry makes the median depend on drift alone.
- The trend alternative blends the pooled estimate with the 231-session trend ending 21 sessions ago. The ridge alternative fits a pooled regression to non-overlapping 21-session returns using prior return, relative trend and volatility features, with penalty 100. It uses expanding history and caps the fitted shift at three log percentage points. Filtered simulation resamples standardized residuals using exponentially weighted variance with decay 0.94.
- [Evaluation](holdout.py) retains the earlier 21-session approximation for calendar months. Actual month lengths differ. The six companies were chosen retrospectively, share common shocks and survived throughout the study. These forecasts do not establish trading profitability.
- The [earlier price study](study-2025.md) and [original drawdown experiment](amazon.md) include separate reproduction instructions for their published tables. All three papers are available in [output/pdf](output/pdf/).
