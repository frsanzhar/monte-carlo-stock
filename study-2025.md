# Can Monte Carlo predict stock prices?

[![Research checks](https://github.com/frsanzhar/monte-carlo-stock/actions/workflows/research.yml/badge.svg)](https://github.com/frsanzhar/monte-carlo-stock/actions/workflows/research.yml)

**Six US stocks · January 2020 through December 2025 · 100,000 simulations per forecast**

[Research paper](output/pdf/forecast-accuracy.pdf) · [All forecasts and actual prices](results/forecasts.csv) · [Scores by stock and year](results/scores.csv) · [Original Amazon study](amazon.md)

Across 432 monthly forecasts, the Gaussian model's mean absolute percentage error was **6.90%**, barely below the **6.94%** error from repeating the previous close. Across 36 annual forecasts it did worse, with **33.01%** error against **30.70%**. The annual result depends heavily on 2022.

![Six panels comparing month-end closing prices with forecasts and 90% prediction intervals in 2025](results/monthly.png)

*Each dashed segment connects one-month forecasts updated at the previous month's close. The solid line shows actual closes. Each stock has its own dollar scale.*

## What happened in 2025?

These annual forecasts start on December 31, 2024. Each forecast uses only the preceding 1,000 daily log returns through that close. All prices are in USD per share on a split-adjusted basis. Error is the absolute difference between median forecast and actual close divided by the actual close.

| Stock | Gaussian median | Dec 31, 2025 close | Error | 90% prediction interval |
| --- | ---: | ---: | ---: | ---: |
| Amazon | $237.61 | $230.82 | 2.94% | $133.33 to $425.25 |
| Apple | $294.58 | $271.86 | 8.36% | $190.11 to $456.23 |
| Nvidia | $240.88 | $186.50 | 29.16% | $102.07 to $567.16 |
| JPMorgan Chase | $276.61 | $322.22 | 14.16% | $186.67 to $410.46 |
| Exxon Mobil | $133.77 | $120.34 | 11.16% | $84.41 to $211.95 |
| Coca-Cola | $65.40 | $69.91 | 6.45% | $50.78 to $84.30 |

All six closes fell inside the [annual intervals](results/year-end.png). The model still missed Nvidia by $54.38. The 2025 mean absolute percentage error (MAPE) was **12.04%**, compared with **14.67%** for the unchanged-price benchmark. Each won on three stocks. The 72 shorter monthly forecasts in 2025 averaged 5.32% Gaussian error and 5.41% benchmark error.

## Does the result hold across years?

| Model | Monthly MAPE | Monthly coverage | Annual MAPE | Annual coverage |
| --- | ---: | ---: | ---: | ---: |
| Unchanged price | 6.94% | 91.67% | 30.70% | 72.22% |
| Gaussian | 6.90% | 93.29% | 33.01% | 77.78% |
| Independent bootstrap | 6.90% | 93.29% | 33.05% | 80.56% |
| Ten-session bootstrap | 6.90% | 91.44% | 33.14% | 77.78% |

Coverage is the fraction of actual closes within the model's central 90% interval. In the Gaussian case this means 403 of 432 monthly closes and 28 of 36 annual closes. To evaluate width as well as coverage, [scores.csv](results/scores.csv) includes the 90% interval score, scaled by the starting price. A lower score rewards tighter intervals and smaller misses.

![Annual mean absolute percentage error for the Gaussian median and unchanged-price forecast, 2020 through 2025](results/annual.png)

**Why 2022 matters.** The Gaussian median improved annual MAPE in five of six years. In 2022 it overshot Nvidia's closing price by 204.63% and Amazon's by 152.86%. Removing that year from scoring reverses the full-sample ranking, with 21.91% error against 26.64%. The [sensitivity table](results/sensitivity.csv) repeats this exercise for every year. All years remain in the main comparison.

**Why the denominator matters.** MAPE gives more weight to errors when the actual price falls sharply. Scaling by starting prices instead yields 39.29% annual error for the Gaussian model and 45.12% for unchanged prices. The six selected companies survived the full period and share market shocks. With just six annual dates, this exercise cannot establish a general forecasting advantage.

## Run the project

The published forecasts support an offline replay after installing dependencies. Python 3.14 was used for the study.

```sh
git clone https://github.com/frsanzhar/monte-carlo-stock.git
cd monte-carlo-stock
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python backtest.py
python -m unittest -v
```

The default run regenerates 468 Gaussian forecasts from the archived fitted parameters, checks their quantiles and scores all four methods using the saved forecasts. It prints the 2025 annual comparison. Inspect another year or month with, for example, `python backtest.py --period 2022-12 --model block10`.

To refit every model from daily prices and regenerate the figures and the earlier papers, run

```sh
python backtest.py --full
python comparison.py
python render.py
```

The first full run needs `curl` and network access to Yahoo Finance. [prices.py](prices.py) validates the dates and prices and checks the [panel checksum](data/daily.sha256) before caching the daily file locally. If the provider revises history, the script leaves the candidate in `data/daily.tmp` for inspection. A compatible local `data/daily.csv` can also be used. Its columns are `date,AMZN,AAPL,NVDA,JPM,XOM,KO`, with ISO dates and one positive price per stock per trading day. The manuscript describes the checked-in results and should be revised if inputs change.

## Research design and data

- **Source.** [Yahoo Finance historical prices](https://finance.yahoo.com/quote/AMZN/history/), January 4, 2016 through December 31, 2025. The [Close field](https://iangow.github.io/notes/published/yahoo-returns.html) adjusts for stock splits and excludes cash dividend reinvestment. The panel has 2,514 aligned trading dates. The repository contains derived forecasts, fitted parameters and scoring observations. Daily downloads stay local.
- **Timing.** At each preceding month-end or year-end we fit on the trailing 1,000 daily log returns. We model 21 or 252 sessions respectively to approximate a calendar month or year. Realized session counts vary. The first forecast origin is December 31, 2019. Outcomes are used only for evaluation.
- **Models.** [backtest.py](backtest.py) draws 100,000 terminal log returns under a Gaussian sum, independent daily resampling and circular blocks of ten days. The unchanged-price interval assumes zero log drift and the same Gaussian volatility. Streams use seed 314159 with fixed ticker, horizon, origin and method identifiers. The exact Gaussian annual median yields 33.02% MAPE, close to simulation.
- **Outputs.** Each [forecast row](results/forecasts.csv) contains its origin, target, starting and actual prices, fitted daily moments, model and three price quantiles. Each of 468 forecast cases has four rows. Score ratios are stored as fractions. [The paper](accuracy.md) explains the error metrics, limited sample and historical design.
- **Earlier study.** [What a winning year can hide](output/pdf/stock-risk.pdf) examines 100,000 path-dependent risk features for Amazon in 2018. Its [data source and reproduction instructions](amazon.md) are separate from the six-stock price comparison. The two studies distinguish drawdown risk from terminal price accuracy.
