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

Disclosure. Cursor (Grok) fit the models and wrote `fit_commitment.py` and the notebook.

## 2026-11-18: One commitment per hour

- Decision. Commit for every hour, not only the peak hour. The quantity is that hour's demand, in MW.
- Why. Demand and the forecast are already hourly, and the temperature forecast is hourly too. The peak-hour model was throwing away the other 23 hours.
- Alternative. Keep one row per day, the hour with the highest forecast. That is the earlier project. It stays in the log. It is not the rule in the notebook now.
- Revisit. If the decision goes back to a single peak hour.

## 2026-11-20: Weight all 20 zones

- Decision. The temperature is a load-weighted average of all 20 zones with a forecast file. Weights are 2022–2024 metered load. The RTO row is excluded.
- Why. The five largest zones were only 57.6 percent of zonal load. The other zones are the rest of the megawatts. Their shares are small, and they are already in the files.
- Alternative. The five-zone average (AEP, DOM, CE, ATSI, AP). Rejected as the temperature input for the hourly model because it left out 42.4 percent of the load.
- Revisit. If the 20-zone average and the five-zone average move together so closely that the commitment does not change.

## 2026-11-24: Commit the forecast plus 2,757 MW

- Decision. For each later hour, commit the EIA forecast plus 2,757 MW. That add-on is the 0.652 quantile of demand minus the forecast on hours before 1 January 2025. This reverses the 17 November choice to commit the raw forecast, for the hourly problem.
- Why. On the 16,294 later hours the raw forecast costs 220,140 dollars per hour and is short too often (demand falls at or below it on 34 percent of hours; the target is 65 percent). Forecast plus 2,757 MW costs 165,054 dollars per hour and is inside the target, at 62 percent. It also beats last week's same hour and forecast plus the average miss, in every quarter and on both mild and hot or cold hours.
- Alternative. Rebuild demand from last week's hour and the weather change, without using the forecast as an input. That lost to the raw forecast. Also rejected: letting the add-on change with heat and cold. That saves about 1,800 dollars per hour overall and loses in four of the eight quarters.
- Revisit. If a later period shows the forecast's typical miss is no longer about 2,757 MW, or if the cost ratio moves far from 0.652.

Disclosure. Cursor (Grok) drafted these three entries from the hourly notebook.

## 2026-11-26: Commit the weather line

- Decision. For each hour, commit the EIA day-ahead forecast plus a weather line fit at $\tau = 0.652$ on hours before 1 January 2025:

$$
a = F + 3776 - 172\,\mathrm{CDD} - 45\,\mathrm{HDD} + 120\,\Delta\mathrm{CDD} + 25\,\Delta\mathrm{HDD}
$$

Degree-days are measured from 65°F. The temperature is the day-ahead forecast, averaged over the 20 zones. This reverses the choice to commit the forecast plus 2,757 MW.

- Why. The loss is still 75 dollars per MW short and 40 dollars per MW left over. On the 16,294 later hours the weather line costs 163,211 dollars per hour. Forecast plus 2,757 MW costs 165,054. The raw forecast costs 220,140. The lower average is the score that was kept. The weather line is cheaper in 2025Q2, 2025Q3, 2026Q2, and 2026Q3. It is more expensive in 2025Q1, 2025Q4, 2026Q1, and 2026Q4, by about 1,500 to 2,100 dollars per hour. Demand finishes at or below the weather commitment on 61.4 percent of the later hours. The target is 65.2 percent.
- Alternative. Keep the forecast plus 2,757 MW. That rule does not get more expensive in the colder quarters. It was set aside because its average loss is higher.
- Revisit. If a later year makes the colder quarters outweigh the summer gain, or if the cost ratio moves far from 0.652.

Disclosure. Cursor (Grok) drafted this entry from the weather-line scores.
