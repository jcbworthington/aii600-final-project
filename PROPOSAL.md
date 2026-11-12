# Proposal

## Hypothesis

The day-ahead commitment for PJM's peak hour should be the quantile \(c_u/(c_u+c_o)\) of the predictive distribution of that hour's demand. The quantity is demand in that hour, in MW, for the single peak hour of each operating day.

The peak hour is the hour with the highest Demand Forecast. The mean of the distribution is

\[
Q_t = \beta_0 + \beta_1 Q_{t-7} + \beta_c (\mathrm{CDD}_t - \mathrm{CDD}_{t-7}) + \beta_h (\mathrm{HDD}_t - \mathrm{HDD}_{t-7}) + \varepsilon_t,
\]

with degree-days split at about 65°F. \(\beta_1\) is same-weekday persistence. \(\beta_c\) and \(\beta_h\) are the megawatts tied to a change in cooling or heating degree-days from a week earlier. \(T_t\) in the degree-days is a forecast available the day before, and the quantile is read from \(\varepsilon_t\).

## Data

Source: U.S. Energy Information Administration, Form EIA-930 balance CSVs, `EIA930_BALANCE_YYYY_Jan_Jun.csv` and `EIA930_BALANCE_YYYY_Jul_Dec.csv`, from [eia.gov/electricity/gridmonitor/sixMonthFiles](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/). The current file is `EIA930_BALANCE_2026_Jul_Dec.csv`. The file's unit is one hour for one balancing authority. Filtered to Balancing Authority `PJM`, that is 99,312 hours on every date from 1 July 2015 through 28 October 2026 (4,138 days), counted by streaming the files on 28 October 2026. Of those, 4,117 days have both Demand (MW) and Demand Forecast (MW) in every reported hour. EIA collects the hours from the balancing authority. Demand Forecast is the day-ahead forecast (form field DF). Demand is the outcome.

Each day is then reduced to that one hour. Demand there is the megawatt quantity being committed. Two inputs are absent. \(T_t\) is a day-ahead forecast for Washington National Airport, one station for the whole PJM region, so weather that moves load and misses the airport is bias. \(c_u\) and \(c_o\) are assumed prices. EIA's publications are public domain and may be distributed with an acknowledgment, so the CSVs can go on the `data` release. The temperature file is not in that count. The 2015 January–June URL is not a CSV, and the 2026 July–December file is still open (2,880 hours, 24 with Demand blank).

## Decision affected by the model

A scheduler chooses, the day before, how many MW to commit for that hour. Shortfall costs \(c_u\) per MW, replaced in real time. Leftover commitment costs \(c_o\) per MW, and \(c_u > c_o\):

\[
L(a, Q) = c_u (Q - a)_+ + c_o (a - Q)_+.
\]

Expected loss is minimized at the quantile \(c_u/(c_u+c_o)\), above one half, so the commitment sits above the median. The scheduler commits that quantile. The hour's EIA demand forecast is the baseline action, and held-out days are scored in this loss. The shortfall is the costlier mistake only because the prices say so.
