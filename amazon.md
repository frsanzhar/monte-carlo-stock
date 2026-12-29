# What a winning year can hide

**Study 03 · Amazon (AMZN) · 100,000 Monte Carlo risk features**

[Read the four-page paper](output/pdf/stock-risk.pdf) · [Editable manuscript](paper.md) · [Feature estimates](results/features.csv) · [Forecast evaluation](results/validation.csv)

Amazon gained **26.38%** in the first 250 trading sessions of 2018. Between its September peak and December trough, it fell **34.10%**. How often could an investor have experienced both a gain of at least 20% over the period and a decline of at least 30% from a running peak?

We fit three return models to Amazon's 2014 to 2017 adjusted closing prices. In **100,000 simulated paths per model**, the two events occurred together 1,758 times under Gaussian returns, 1,574 times under independent historical resampling and 1,757 times under ten-session block resampling. These [joint counts](results/joint.csv) describe a combination selected after observing the historical outcome. They do not establish a trading signal.

![AMZN returns with the simulated Gaussian median and pointwise 90% interval](results/returns.png)

## Three contributions

1. **Risk measurement.** A stock can gain value over a year while losing a third of its peak value. Compare the probabilities of finishing below a threshold, crossing it at any close and declining from a running peak.
2. **Model comparison.** Keeping ten-day sequences intact raises the estimated probability of a 20% drawdown in 20 sessions from 0.54% to 1.45% relative to drawing historical days independently. For a 10% drawdown the estimates are much closer, 15.98% and 16.48%.
3. **Forecast evaluation.** In twelve consecutive 20-session tests, the Gaussian model's Brier score of 0.19494 narrowly beats the historical frequency's 0.19687. Dropping one March observation from scoring reverses the ranking. The small sample leaves the choice of model unresolved.

## What is a feature?

Each row of [features.csv](results/features.csv) represents one event, horizon and threshold. The three model columns estimate the probability of the same event. There are **4 events × 125 horizons × 200 thresholds = 100,000 distinct definitions**. These are correlated summaries of simulated paths. Many nearby definitions give similar or identical values.

| Field | Interpretation |
| --- | --- |
| `event` | `loss` and `gain` compare the final close with entry. `breach` counts a loss from entry at any close. `drawdown` measures the largest fall from a running peak, including the initial close. |
| `days` | Even trading horizons from 2 through 250, measured from 29 December 2017. |
| `threshold_bp` | 20 to 4,000 basis points in increments of 20. A value of 1,000 means 10%. All comparisons include equality. |
| `gaussian`, `iid`, `block10` | Simulated fractions between 0 and 1. A zero means no hits in this run. |
| `observed` | 1 if the event occurred on the corresponding 2018 path, otherwise 0. Exclude this column from any forecast inputs. |

For example, `drawdown,20,1000,0.19323,0.15983,0.16484,0` says that 19,323 Gaussian paths had a drawdown of at least 10% within 20 sessions. The first 20 historical sessions did not.

![All 100,000 Gaussian probabilities by event, threshold and trading horizon](results/atlas.png)

## Reproduce the study

From this directory, with Python 3.14, run the following commands. The checked-in sample allows offline runs once dependencies are installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python study.py
.venv/bin/python -m unittest -v
.venv/bin/python figures.py
.venv/bin/python render.py
```

[study.py](study.py) uses NumPy's default generator with seed 314159 and separate streams by model and validation origin. The first validation window reuses the main simulation's first 20 sessions. The program updates each path's running statistics one session at a time. It bins threshold crossings and accumulates counts, avoiding a matrix of 10 billion indicators per model.

- [summary.json](results/summary.json) contains fitted inputs, an exact normal probability check, a zero log drift sensitivity calculation and validation scores.
- [paths.csv](results/paths.csv) contains **daily summaries** of the simulated return distributions, plus observed cumulative returns and maximum drawdowns. Raw paths are regenerated from the seed.
- [validation.csv](results/validation.csv) records expanding-window forecasts for 10% drawdowns over the next 20 sessions. The final 11 sessions do not form a complete window.
- [test_study.py](test_study.py) checks path accounting, circular ordering, threshold equality, forecast timing, all 100,000 keys, event nesting, joint counts, the analytical benchmark and scoring.
- [figures.py](figures.py) redraws the charts. [render.py](render.py) typesets [paper.md](paper.md). The manuscript discusses the supplied run. Revise its numerical statements if changing the data or simulation settings.

## Data and scope

[amzn.csv](data/amzn.csv) contains 1,258 observations from 2 January 2014 through 31 December 2018. We selected the AMZN rows and retained Date and Adj_Close from the [Rdatasets CSV](https://vincentarelbundock.github.io/Rdatasets/csv/tsibbledata/gafa_stock.csv). The [tsibbledata documentation](https://tsibbledata.tidyverts.org/reference/gafa_stock.html) credits Yahoo Finance. The source package is distributed under [GPL-3](https://github.com/tidyverts/tsibbledata/blob/b0aac10158b87a317dbf31288a74651d5190a9d4/DESCRIPTION). The original data retain their source terms.

To rebuild the extract, run `.venv/bin/python prepare.py` or supply a local copy of the upstream CSV as its argument. The script checks the original file's SHA-256 digest before writing. The archived price scale cancels in the return ratios.

All estimates are conditional on historical inputs. The models ignore intraday lows and do not simulate trading costs or execution. The historical comparison uses a single stock, and the same year supplies both the illustrative path and the shorter validation windows.
