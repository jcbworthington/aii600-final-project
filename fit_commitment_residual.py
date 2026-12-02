"""Separate test: adjust the EIA forecast instead of replacing it.

The commitment is the day-ahead forecast plus the tau quantile of
demand minus forecast. That quantile can be a constant, or it can depend
on the hour's heating and cooling level and on the change from last week.
Same hours, zones, costs, and cutoff as fit_commitment_hourly.py.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.regression.quantile_regression import QuantReg

from fit_commitment import CUTOFF, TAU, nv_loss
from fit_commitment_hourly import hourly_frame, zone_weights
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
WEATHER = ["cdd", "hdd", "d_cdd", "d_hdd"]


def design(df, cols):
    return sm.add_constant(df[cols], has_constant="add")


def score(y, commitment):
    return {
        "dollars_per_hour": float(nv_loss(y, commitment).mean()),
        "share_at_or_below": float(np.mean(y <= commitment)),
    }


def fit_adjustment(train, test, cols):
    residual = (train["demand_mw"] - train["forecast_mw"]) / 1000.0
    fit = QuantReg(residual, design(train, cols)).fit(q=TAU, max_iter=2000)
    added = fit.predict(design(test, cols)).to_numpy() * 1000.0
    names = ["const", *cols]
    scale = {name: 1000.0 for name in names}
    coefficients = {
        name: {
            "estimate": float(fit.params[name] * scale[name]),
            "std_err": float(fit.bse[name] * scale[name]),
        }
        for name in names
    }
    return coefficients, test["forecast_mw"].to_numpy() + added


def main():
    zones = sorted(path.stem for path in (DATA / "temps").glob("*.csv"))
    frame = hourly_frame(zone_weights(zones))
    train = frame[frame["date"] < CUTOFF]
    test = frame[frame["date"] >= CUTOFF]
    y = test["demand_mw"].to_numpy()
    forecast = test["forecast_mw"].to_numpy()

    train_gap = train["demand_mw"].to_numpy() - train["forecast_mw"].to_numpy()
    constant = float(np.quantile(train_gap, TAU))
    constant_commitment = forecast + constant

    coefficients, weather_commitment = fit_adjustment(train, test, WEATHER)

    results = {
        "tau": TAU,
        "constant_add_mw": constant,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "eia_forecast": score(y, forecast),
        "forecast_plus_constant": score(y, constant_commitment),
        "forecast_plus_weather": score(y, weather_commitment),
        "coefficients_mw": coefficients,
    }
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    main()
