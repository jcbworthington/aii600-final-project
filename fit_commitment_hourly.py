"""Hourly duplicate of the peak-hour commitment.

Same loss, same cutoff, same day-ahead GFS forecasts. Two changes: every
hour is its own commitment, and the temperature averages every zone that
has both a forecast file and metered load. The RTO total is still excluded.
The daily analysis in fit_commitment.py is left as it was.

EIA hour 1 is the hour ending at 01:00. The GFS timestamp 00:00 is the
matching temperature. Hour h maps to clock hour h-1.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fit_commitment import (
    BASE_F,
    CU,
    CO,
    CUTOFF,
    DATA,
    FIG,
    SEED,
    TAU,
    ImplicitQuantileNet,
    fit_quantile,
    nv_loss,
)

ROOT = Path(__file__).resolve().parent


def zone_weights(zones):
    frames = [
        pd.read_csv(DATA / f"hrl_load_metered_{year}.csv")
        for year in (2022, 2023, 2024)
    ]
    load = pd.concat(frames, ignore_index=True)
    load = load[load["zone"].isin(zones)]
    totals = load.groupby("zone")["mw"].sum()
    return (totals / totals.sum()).reindex(zones)


def hourly_temperature(shares):
    pieces = []
    for zone in shares.index:
        raw = pd.read_csv(DATA / "temps" / f"{zone}.csv")
        raw["temp_f"] = pd.to_numeric(raw["temp_f_previous_day"], errors="coerce")
        stamp = pd.to_datetime(raw["time_local"])
        raw["date"] = stamp.dt.normalize()
        raw["clock_hour"] = stamp.dt.hour
        pieces.append(
            raw[["date", "clock_hour", "temp_f"]].rename(columns={"temp_f": zone})
        )
    wide = pieces[0]
    for piece in pieces[1:]:
        wide = wide.merge(piece, on=["date", "clock_hour"], how="outer")
    wide["temp_f"] = sum(shares[zone] * wide[zone] for zone in shares.index)
    wide["cdd"] = np.maximum(wide["temp_f"] - BASE_F, 0.0)
    wide["hdd"] = np.maximum(BASE_F - wide["temp_f"], 0.0)
    return wide.dropna(subset=["temp_f"])


def hourly_frame(shares):
    raw = pd.read_csv(DATA / "pjm_hourly.csv")
    raw["date"] = pd.to_datetime(raw["data_date"], format="%m/%d/%Y")
    raw["hour"] = raw["hour"].astype(int)
    raw = raw[raw["hour"].between(1, 24)].copy()
    raw["clock_hour"] = raw["hour"] - 1
    raw["demand_mw"] = pd.to_numeric(raw["demand_mw"], errors="coerce")
    raw["forecast_mw"] = pd.to_numeric(raw["forecast_mw"], errors="coerce")
    raw = raw.dropna(subset=["demand_mw", "forecast_mw"])

    lag = raw[["date", "hour", "demand_mw"]].rename(columns={"demand_mw": "lag_mw"})
    lag["date"] = lag["date"] + pd.Timedelta(days=7)
    frame = raw.merge(lag, on=["date", "hour"], how="inner")

    weather = hourly_temperature(shares)
    frame = frame.merge(
        weather[["date", "clock_hour", "temp_f", "cdd", "hdd"]],
        on=["date", "clock_hour"],
        how="inner",
    )
    earlier = weather[["date", "clock_hour", "cdd", "hdd"]].rename(
        columns={"cdd": "cdd_lag", "hdd": "hdd_lag"}
    )
    earlier["date"] = earlier["date"] + pd.Timedelta(days=7)
    frame = frame.merge(earlier, on=["date", "clock_hour"], how="inner")
    frame["d_cdd"] = frame["cdd"] - frame["cdd_lag"]
    frame["d_hdd"] = frame["hdd"] - frame["hdd_lag"]
    return frame.sort_values(["date", "hour"]).reset_index(drop=True)


def run():
    zones = sorted(p.stem for p in (DATA / "temps").glob("*.csv"))
    shares = zone_weights(zones)
    frame = hourly_frame(shares)
    train = frame[frame["date"] < CUTOFF].copy()
    test = frame[frame["date"] >= CUTOFF].copy()

    coefficients, train_q, test_q = fit_quantile(train, test, TAU)
    _, train_med, _ = fit_quantile(train, test, 0.5)

    cols = ["lag_mw", "d_cdd", "d_hdd"]
    x_scale = train[cols].std(ddof=0).to_numpy()
    x_scale = np.where(x_scale == 0, 1.0, x_scale)
    net = ImplicitQuantileNet(
        train[cols].mean().to_numpy(),
        x_scale,
        train["demand_mw"].mean(),
        train["demand_mw"].std(ddof=0),
        seed=SEED,
    )
    net.fit(train[cols].to_numpy(), train["demand_mw"].to_numpy(), epochs=40, batch=512)
    test_net = net.predict_mw(test[cols].to_numpy(), TAU)

    y = test["demand_mw"].to_numpy()
    scores = {
        "eia_forecast": float(nv_loss(y, test["forecast_mw"]).mean()),
        "quantile_regression": float(nv_loss(y, test_q).mean()),
        "implicit_quantile_net": float(nv_loss(y, test_net).mean()),
    }
    kept = min(scores, key=scores.get)
    chosen = {
        "eia_forecast": test["forecast_mw"].to_numpy(),
        "quantile_regression": test_q,
        "implicit_quantile_net": test_net,
    }[kept]

    extremity = train["cdd"].to_numpy() + train["hdd"].to_numpy()
    cushion = train_q - train_med
    edges = np.quantile(extremity, [0, 1 / 3, 2 / 3, 1])
    edges[0] -= 1e-6
    edges[-1] += 1e-6
    cushion_rows = []
    for label, lo, hi in zip(
        ["mild", "middle", "hot or cold"], edges[:-1], edges[1:]
    ):
        mask = (extremity >= lo) & (extremity < hi)
        cushion_rows.append(
            {
                "bin": label,
                "hours": int(mask.sum()),
                "mean_cushion_mw": float(cushion[mask].mean()),
            }
        )

    FIG.mkdir(exist_ok=True)
    week = frame[(frame["date"] >= "2025-07-14") & (frame["date"] < "2025-07-21")]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(week["demand_mw"].to_numpy(), label="Demand")
    ax.plot(week["forecast_mw"].to_numpy(), label="EIA forecast")
    ax.set_title("One July 2025 week, every hour")
    ax.set_ylabel("MW")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "hourly_week.png", dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(
        [row["bin"] for row in cushion_rows],
        [row["mean_cushion_mw"] for row in cushion_rows],
    )
    ax.set_ylabel("Mean cushion, MW")
    ax.set_title("Training hours: commitment minus the median")
    fig.tight_layout()
    fig.savefig(FIG / "hourly_cushion.png", dpi=140)
    plt.close(fig)

    results = {
        "unit": "one hour",
        "zones": list(shares.index),
        "n_zones": int(len(shares)),
        "weights": {zone: float(shares[zone]) for zone in shares.index},
        "tau": TAU,
        "cu": CU,
        "co": CO,
        "n_hours": int(len(frame)),
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "first": str(frame["date"].iloc[0].date()),
        "last": str(frame["date"].iloc[-1].date()),
        "cutoff": str(CUTOFF.date()),
        "coefficients": coefficients,
        "cushion": cushion_rows,
        "scores_dollars_per_hour": scores,
        "kept_by_loss": kept,
        "coverage": {
            "eia_forecast": float(np.mean(y <= test["forecast_mw"].to_numpy())),
            "quantile_regression": float(np.mean(y <= test_q)),
            "implicit_quantile_net": float(np.mean(y <= test_net)),
        },
        "seed": SEED,
    }
    return frame, results


if __name__ == "__main__":
    _, results = run()
    shown = dict(results)
    shown["weights"] = {
        zone: round(weight, 4)
        for zone, weight in sorted(results["weights"].items(), key=lambda kv: -kv[1])
    }
    print(json.dumps(shown, indent=2))
