# Decisions

This file is the history of the project. Append an entry when a choice changes the work: the quantity, the data, the split, the model, the loss, or the action. Leave old entries in place. A later entry can reverse an earlier one. If a result depends on a random draw, record the seed under Why. The split entry records the cutoff date, or the seed and the fraction. The pull request that merges the code names this entry.

## 2026-10-28: Commit the newsvendor quantile for the peak hour

- Decision. Forecast PJM peak-hour demand, in MW, and commit the \(c_u/(c_u+c_o)\) quantile of that predictive distribution the day before. The peak hour is the hour with the highest Demand Forecast. The mean model is a one-week lag plus the change in cooling and heating degree-days, split at about 65°F, and \(T_t\) is a day-ahead forecast for National Airport.
- Why. With \(c_u > c_o\), expected newsvendor loss is minimized at that quantile, above the median. EIA-930 field DF is the day-ahead demand forecast, so Demand Forecast (MW) is the baseline action and Demand (MW) is the outcome. Streamed on 28 October 2026: 99,312 PJM hours, every date from 1 July 2015 through 28 October 2026 (4,138 days), 4,117 of them complete. The prices are assumptions. No model has been fit.
- Alternative. Commit the conditional mean, or commit the EIA forecast as the action. Under this loss a point forecast is the wrong functional of the distribution. Also set aside taking the peak hour to be the ex-post hour of maximum Demand: that hour is not known when the commitment is due.
- Revisit. If \(c_o \ge c_u\), or if the ratio moves enough across days that one assumed quantile is the wrong rule. If load moves with weather the airport does not see, the degree-day terms are the wrong measurement of \(T_t\).

Disclosure. Cursor (Grok) counted the EIA-930 rows and drafted this entry and `PROPOSAL.md`.

## 2026-11-17: Weight five zones by metered load

- Decision. One temperature, the load-weighted average of day-ahead GFS forecasts for AEP, DOM, CE, ATSI, and AP. Shares from metered load in 2022–2024, with the RTO total excluded: 28.2, 25.9, 20.5, 14.6, and 10.7 percent.
- Why. Those five zones are the largest in the PJM files over the years before the score. The RTO row repeats the whole footprint. A single airport misses weather that moves load elsewhere.
- Alternative. National Airport alone, or a separate coefficient for each city. Separate coefficients were rejected because the cities move together and the model asked for one heating change and one cooling change.
- Revisit. If training days show one zone moving the peak while the average hides it.

## 2026-11-17: Costs of 75 and 40 dollars per MW

- Decision. $c_u = 75$ dollars per MW short and $c_o = 40$ dollars per MW left over, so $\tau = 0.652$. No Pareto tail.
- Why. The prices are not in the EIA file. These two sit in the range of an energy price for one hour, with the shortfall more expensive, and 0.652 is not a far-tail quantile.
- Alternative. A scarcity price that pushes $\tau$ near 0.9, which would have added a Pareto tail on the hottest and coldest days.
- Revisit. If the costs are replaced by measured day-ahead and real-time prices, or if the ratio reaches about 0.9.

## 2026-11-17: Score days from 1 January 2025

- Decision. Fit on days before 1 January 2025. Score 1 January 2025 through 16 November 2026. The zone weights use only 2022–2024.
- Why. The commitment is for a later day, so the holdout is a later period. 1,052 days are used to fit and 679 are scored.
- Alternative. A random split of days. That would let a model train on days after the ones it is scored on.
- Revisit. If the forecast has to be scored on a different horizon than one day ahead.

## 2026-11-17: Commit the EIA forecast

- Decision. The commitment is the EIA day-ahead forecast for the peak hour. The network's later-day loss is 318,198 dollars per day and the regression's is 328,641. The forecast's is 126,846. The network beats the regression, and the forecast beats both.
- Why. The scoring rule is this dollar loss. The forecast is also the rule whose share of later days at or below the commitment, 0.649, matches $\tau = 0.652$. Seed 600 for the network.
- Alternative. Commit the network, since its loss is lower than the regression's. Rejected because both lose to the forecast by about 190,000 dollars per day, in every quarter of the holdout.
- Revisit. If a model beats the EIA forecast on later days in this same loss. The training cushion is also smaller on hot and cold days than on mild days, about 2,700 MW against 2,900 MW, so a specification with the level of the degree days is the other reason to refit.

Disclosure. Cursor (Grok) fit the models and wrote `steps.md`, `fit_commitment.py`, and the notebook.
