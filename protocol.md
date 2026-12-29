# Evaluation plan for the 2026 extension

Use the same six stocks and the split-adjusted Close field as in the previous study. Restrict model selection to the 432 monthly cases from January 2020 through December 2025. This is a retrospective study. Earlier history is available at each fit, and later realized months can enter subsequent fits. Keep candidate definitions, scoring and selection fixed for 2026.

1. Compare four new candidates. Three use Student t innovations with seven degrees of freedom and variance-targeted GARCH(1,1). Their drift estimates use equal shrinkage toward the six-stock mean, a blend of that estimate with prior 12-to-1 month momentum, or a pooled ridge regression. The fourth uses the pooled drift with filtered historical simulation and EWMA volatility. Include a historical-drift GARCH control to distinguish the effect of changing volatility from changing drift.
2. Select the candidate with lowest unrounded monthly MAPE over 2020 to 2025. Also report all competitors and the original Gaussian, unchanged-price, independent bootstrap and block bootstrap benchmarks. Keep the selection unchanged for the longer horizon as an exploratory check.
3. Evaluate January through November 2026 at month ends using 21 simulated sessions per month as before. Use 100,000 terminal outcomes per model and origin, with antithetic pairs for GARCH. Compare matched absolute percentage errors and bootstrap whole calendar months jointly across stocks for a descriptive 95% interval on the difference versus Gaussian. Report interval coverage, width, normalized Winkler score, dollar errors and sensitivity to omitting one month.
4. Separate the incomplete December period through December 28 and the year-to-date forecast from December 31, 2025 through December 28, 2026. Use their scheduled session counts. Neither enters monthly selection or the main score. Never label either as a completed annual forecast.

## Selection based on the existing data through 2025

The selected model is **pooled_t**. Its development MAPE was 6.8736%, followed by filtered historical simulation at 6.8839%, the trend model at 6.9198% and ridge at 6.9323%. The reference Gaussian model had 6.9039% error. These differences are small. The next evaluation uses this choice regardless of which model performs best in 2026.

Run `python prices.py` if the local daily panel has not been built, then `python validate_models.py` to regenerate [the five development series](results/development.csv). The final column set records the three quantiles, fitted drift and, where applicable, GARCH inputs. The code and this decision were committed before downloading the 2026 panel for the extension.
