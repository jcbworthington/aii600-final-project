# Decisions

This file is the history of the project. Append an entry when a choice changes the work: the quantity, the data, the split, the model, the loss, or the action. Leave old entries in place. A later entry can reverse an earlier one. If a result depends on a random draw, record the seed under Why. The split entry records the cutoff date, or the seed and the fraction. The pull request that merges the code names this entry.

## 2026-10-28: Commit the newsvendor quantile for the peak hour

- Decision. Forecast PJM peak-hour demand, in MW, and commit the \(c_u/(c_u+c_o)\) quantile of that predictive distribution the day before. The peak hour is the hour with the highest Demand Forecast. The mean model is a one-week lag plus the change in cooling and heating degree-days, split at about 65°F, and \(T_t\) is a day-ahead forecast for National Airport.
- Why. With \(c_u > c_o\), expected newsvendor loss is minimized at that quantile, above the median. EIA-930 field DF is the day-ahead demand forecast, so Demand Forecast (MW) is the baseline action and Demand (MW) is the outcome. Streamed on 28 October 2026: 99,312 PJM hours, every date from 1 July 2015 through 28 October 2026 (4,138 days), 4,117 of them complete. The prices are assumptions. No model has been fit.
- Alternative. Commit the conditional mean, or commit the EIA forecast as the action. Under this loss a point forecast is the wrong functional of the distribution. Also set aside taking the peak hour to be the ex-post hour of maximum Demand: that hour is not known when the commitment is due.
- Revisit. If \(c_o \ge c_u\), or if the ratio moves enough across days that one assumed quantile is the wrong rule. If load moves with weather the airport does not see, the degree-day terms are the wrong measurement of \(T_t\).

Disclosure. Cursor (Grok) counted the EIA-930 rows and drafted this entry and `PROPOSAL.md`.
