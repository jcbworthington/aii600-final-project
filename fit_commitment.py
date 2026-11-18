"""Day-ahead peak-hour commitment for PJM.

The outcome is demand in the hour with the highest day-ahead forecast.
The temperature input is a load-weighted average of GFS forecasts from
24 hours earlier, for five zones. The commitment is a quantile of that
demand. See steps.md for the rationale.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.regression.quantile_regression import QuantReg

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIG = ROOT / "fig"

ZONES = ["AEP", "DOM", "CE", "ATSI", "AP"]
CU = 75.0
CO = 40.0
TAU = CU / (CU + CO)
PARETO_TAU = 0.90
CUTOFF = pd.Timestamp("2025-01-01")
BASE_F = 65.0
SEED = 600
MIN_TEMP_HOURS = 20


def nv_loss(y, a, cu=CU, co=CO):
    y = np.asarray(y, dtype=float)
    a = np.asarray(a, dtype=float)
    return cu * np.maximum(y - a, 0.0) + co * np.maximum(a - y, 0.0)


def zone_weights():
    frames = [
        pd.read_csv(DATA / f"hrl_load_metered_{year}.csv")
        for year in (2022, 2023, 2024)
    ]
    load = pd.concat(frames, ignore_index=True)
    load = load[load["zone"].isin(ZONES)]
    totals = load.groupby("zone")["mw"].sum()
    shares = totals / totals.sum()
    return shares.reindex(ZONES)


def daily_temperature(shares):
    pieces = []
    for zone in ZONES:
        raw = pd.read_csv(DATA / "temps" / f"{zone}.csv")
        raw["temp_f"] = pd.to_numeric(raw["temp_f_previous_day"], errors="coerce")
        raw["date"] = pd.to_datetime(raw["time_local"]).dt.normalize()
        daily = raw.groupby("date")["temp_f"].agg(["mean", "count"])
        daily = daily.rename(columns={"mean": zone, "count": f"{zone}_n"})
        pieces.append(daily)
    wide = pieces[0]
    for piece in pieces[1:]:
        wide = wide.join(piece, how="outer")
    enough = np.ones(len(wide), dtype=bool)
    for zone in ZONES:
        enough &= wide[f"{zone}_n"].fillna(0).to_numpy() >= MIN_TEMP_HOURS
    wide = wide.loc[enough].copy()
    wide["temp_f"] = sum(shares[zone] * wide[zone] for zone in ZONES)
    wide["cdd"] = np.maximum(wide["temp_f"] - BASE_F, 0.0)
    wide["hdd"] = np.maximum(BASE_F - wide["temp_f"], 0.0)
    return wide


def daily_peak():
    raw = pd.read_csv(DATA / "pjm_hourly.csv")
    raw["date"] = pd.to_datetime(raw["data_date"], format="%m/%d/%Y")
    raw["hour"] = raw["hour"].astype(int)
    raw["demand_mw"] = pd.to_numeric(raw["demand_mw"], errors="coerce")
    raw["forecast_mw"] = pd.to_numeric(raw["forecast_mw"], errors="coerce")
    known = raw.dropna(subset=["forecast_mw"]).sort_values(["date", "hour"])
    peak_idx = known.groupby("date")["forecast_mw"].idxmax()
    peak = known.loc[peak_idx, ["date", "hour", "demand_mw", "forecast_mw"]].copy()
    peak = peak.dropna(subset=["demand_mw"])
    hourly = raw.dropna(subset=["demand_mw"])[["date", "hour", "demand_mw"]]
    lag = hourly.rename(columns={"demand_mw": "lag_mw"})
    lag["date"] = lag["date"] + pd.Timedelta(days=7)
    peak = peak.merge(lag, on=["date", "hour"], how="left")
    return peak


def modeling_frame(shares):
    peak = daily_peak()
    weather = daily_temperature(shares)
    frame = peak.join(weather[["temp_f", "cdd", "hdd"]], on="date", how="inner")
    earlier = weather[["cdd", "hdd"]].copy()
    earlier.index = earlier.index + pd.Timedelta(days=7)
    earlier = earlier.rename(columns={"cdd": "cdd_lag", "hdd": "hdd_lag"})
    frame = frame.join(earlier, on="date", how="left")
    frame["d_cdd"] = frame["cdd"] - frame["cdd_lag"]
    frame["d_hdd"] = frame["hdd"] - frame["hdd_lag"]
    frame = frame.dropna(subset=["lag_mw", "d_cdd", "d_hdd"]).sort_values("date")
    return frame.reset_index(drop=True)


def _design(df):
    # Lag is in thousands of MW so the solver converges. Predictions are
    # multiplied back to MW. The lag coefficient itself is MW per MW.
    x = df[["lag_mw", "d_cdd", "d_hdd"]].copy()
    x["lag_mw"] = x["lag_mw"] / 1000.0
    return sm.add_constant(x, has_constant="add")


def fit_quantile(train, test, tau):
    fit = QuantReg(train["demand_mw"] / 1000.0, _design(train)).fit(q=tau, max_iter=2000)
    train_q = fit.predict(_design(train)).to_numpy() * 1000.0
    test_q = fit.predict(_design(test)).to_numpy() * 1000.0
    names = ["const", "lag_mw", "d_cdd", "d_hdd"]
    scale = {"const": 1000.0, "lag_mw": 1.0, "d_cdd": 1000.0, "d_hdd": 1000.0}
    coefficients = {
        name: {
            "estimate": float(fit.params[name] * scale[name]),
            "std_err": float(fit.bse[name] * scale[name]),
        }
        for name in names
    }
    return coefficients, train_q, test_q


def cosine_tau(tau, n=8):
    tau = np.asarray(tau, dtype=float).reshape(-1, 1)
    freqs = np.arange(1, n + 1)
    return np.cos(np.pi * tau * freqs)


class ImplicitQuantileNet:
    def __init__(self, x_mean, x_scale, y_mean, y_scale, seed=SEED):
        self.x_mean = np.asarray(x_mean, dtype=float)
        self.x_scale = np.asarray(x_scale, dtype=float)
        self.y_mean = float(y_mean)
        self.y_scale = float(y_scale)
        self.rng = np.random.default_rng(seed)
        d_in = 3 + 8
        h = 32
        self.params = {
            "W1": self.rng.normal(0, np.sqrt(2 / d_in), size=(d_in, h)),
            "b1": np.zeros(h),
            "W2": self.rng.normal(0, np.sqrt(2 / h), size=(h, h)),
            "b2": np.zeros(h),
            "W3": self.rng.normal(0, np.sqrt(2 / h), size=(h, 1)),
            "b3": np.zeros(1),
        }
        self.mom = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.vel = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.step = 0

    def _features(self, x, tau):
        xs = (np.asarray(x, dtype=float) - self.x_mean) / self.x_scale
        if np.ndim(tau) == 0:
            tau = np.full(len(xs), float(tau))
        return np.hstack([xs, cosine_tau(tau)])

    def _forward(self, feats):
        z1 = feats @ self.params["W1"] + self.params["b1"]
        a1 = np.maximum(z1, 0.0)
        z2 = a1 @ self.params["W2"] + self.params["b2"]
        a2 = np.maximum(z2, 0.0)
        q = (a2 @ self.params["W3"] + self.params["b3"]).ravel()
        return q, (feats, z1, a1, z2, a2)

    def predict_mw(self, x, tau):
        q, _ = self._forward(self._features(x, tau))
        return q * self.y_scale + self.y_mean

    def fit(self, x, y, epochs=120, batch=256, lr=0.02):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        y_s = (y - self.y_mean) / self.y_scale
        n = len(y)
        for _ in range(epochs):
            order = self.rng.permutation(n)
            for start in range(0, n, batch):
                idx = order[start : start + batch]
                tau = self.rng.uniform(0.05, 0.95, size=len(idx))
                feats = self._features(x[idx], tau)
                q, cache = self._forward(feats)
                resid = y_s[idx] - q
                grad_q = np.where(resid < 0.0, 1.0 - tau, -tau) / len(idx)
                self._adam(cache, grad_q[:, None], lr)

    def _adam(self, cache, grad_q, lr, b1=0.9, b2=0.999, eps=1e-8):
        feats, z1, a1, z2, a2 = cache
        grads = {}
        grads["W3"] = a2.T @ grad_q
        grads["b3"] = grad_q.sum(axis=0)
        da2 = grad_q @ self.params["W3"].T
        dz2 = da2 * (z2 > 0.0)
        grads["W2"] = a1.T @ dz2
        grads["b2"] = dz2.sum(axis=0)
        da1 = dz2 @ self.params["W2"].T
        dz1 = da1 * (z1 > 0.0)
        grads["W1"] = feats.T @ dz1
        grads["b1"] = dz1.sum(axis=0)
        self.step += 1
        for key, grad in grads.items():
            self.mom[key] = b1 * self.mom[key] + (1 - b1) * grad
            self.vel[key] = b2 * self.vel[key] + (1 - b2) * grad**2
            mhat = self.mom[key] / (1 - b1**self.step)
            vhat = self.vel[key] / (1 - b2**self.step)
            self.params[key] -= lr * mhat / (np.sqrt(vhat) + eps)


def cushion_by_extremity(train, commitment, median):
    extremity = train["cdd"].to_numpy() + train["hdd"].to_numpy()
    cushion = commitment - median
    edges = np.quantile(extremity, [0, 1 / 3, 2 / 3, 1])
    edges[0] -= 1e-6
    edges[-1] += 1e-6
    labels = ["mild", "middle", "hot or cold"]
    rows = []
    for i, label in enumerate(labels):
        mask = (extremity >= edges[i]) & (extremity < edges[i + 1])
        rows.append(
            {
                "bin": label,
                "days": int(mask.sum()),
                "mean_cushion_mw": float(cushion[mask].mean()),
                "mean_degree_days": float(extremity[mask].mean()),
            }
        )
    return rows


def save_layers():
    FIG.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 2.2))
    ax.set_axis_off()
    boxes = [
        (0.02, "EIA demand\nand day-ahead forecast"),
        (0.27, "Five-zone\nGFS forecast, 24h earlier"),
        (0.52, "Quantile regression\nat the cost quantile"),
        (0.77, "Megawatts committed\nfor the peak hour"),
    ]
    for x, text in boxes:
        ax.add_patch(
            plt.Rectangle((x, 0.25), 0.20, 0.5, fill=False, linewidth=1.2)
        )
        ax.text(x + 0.10, 0.50, text, ha="center", va="center", fontsize=9)
    for x in (0.22, 0.47, 0.72):
        ax.annotate("", xy=(x + 0.05, 0.50), xytext=(x, 0.50), arrowprops={"arrowstyle": "->"})
    fig.tight_layout()
    fig.savefig(FIG / "layers.png", dpi=140)
    plt.close(fig)


def run():
    FIG.mkdir(exist_ok=True)
    shares = zone_weights()
    frame = modeling_frame(shares)
    train = frame[frame["date"] < CUTOFF].copy()
    test = frame[frame["date"] >= CUTOFF].copy()
    cols = ["lag_mw", "d_cdd", "d_hdd"]

    coefficients, train_q, test_q = fit_quantile(train, test, TAU)
    _, train_med, _ = fit_quantile(train, test, 0.5)
    cushion_rows = cushion_by_extremity(train, train_q, train_med)

    x_mean = train[cols].mean().to_numpy()
    x_scale = train[cols].std(ddof=0).to_numpy()
    x_scale = np.where(x_scale == 0, 1.0, x_scale)
    net = ImplicitQuantileNet(
        x_mean,
        x_scale,
        train["demand_mw"].mean(),
        train["demand_mw"].std(ddof=0),
        seed=SEED,
    )
    net.fit(train[cols].to_numpy(), train["demand_mw"].to_numpy())
    test_net = net.predict_mw(test[cols].to_numpy(), TAU)

    y = test["demand_mw"].to_numpy()
    scores = {
        "eia_forecast": float(nv_loss(y, test["forecast_mw"]).mean()),
        "quantile_regression": float(nv_loss(y, test_q).mean()),
        "implicit_quantile_net": float(nv_loss(y, test_net).mean()),
    }
    keep = (
        "quantile_regression"
        if scores["implicit_quantile_net"] >= scores["quantile_regression"]
        else "implicit_quantile_net"
    )
    chosen = test_q if keep == "quantile_regression" else test_net

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["demand_mw"], label="Demand in the peak hour", linewidth=0.8)
    ax.plot(frame["date"], frame["forecast_mw"], label="EIA day-ahead forecast", linewidth=0.8)
    ax.axvline(CUTOFF, color="black", linewidth=0.8, linestyle="--")
    ax.set_ylabel("MW")
    ax.set_title("PJM peak-hour demand and the day-ahead forecast")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "raw_peak.png", dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    bins = [row["bin"] for row in cushion_rows]
    ax.bar(bins, [row["mean_cushion_mw"] for row in cushion_rows])
    ax.set_ylabel("Mean cushion, MW")
    ax.set_title("Training days: commitment minus the median")
    fig.tight_layout()
    fig.savefig(FIG / "cushion.png", dpi=140)
    plt.close(fig)

    resid = y - chosen
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.plot(test["date"], resid, linewidth=0.7)
    ax.set_ylabel("Demand minus commitment, MW")
    ax.set_title("Later days: residual of the commitment that was kept")
    fig.tight_layout()
    fig.savefig(FIG / "residuals.png", dpi=140)
    plt.close(fig)
    save_layers()

    summary = frame[["demand_mw", "forecast_mw", "lag_mw", "temp_f", "d_cdd", "d_hdd"]].describe().round(1)
    test = test.copy()
    test["quarter"] = test["date"].dt.to_period("Q").astype(str)
    by_quarter = []
    eia_by_quarter = []
    for quarter, part in test.groupby("quarter"):
        yy = part["demand_mw"].to_numpy()
        mask = test["quarter"].to_numpy() == quarter
        by_quarter.append(
            {
                "quarter": quarter,
                "days": int(len(part)),
                "mean_loss_dollars": float(nv_loss(yy, chosen[mask]).mean()),
            }
        )
        eia_by_quarter.append(
            {
                "quarter": quarter,
                "days": int(len(part)),
                "mean_loss_dollars": float(nv_loss(yy, part["forecast_mw"]).mean()),
            }
        )

    results = {
        "tau": TAU,
        "cu": CU,
        "co": CO,
        "pareto": TAU >= PARETO_TAU,
        "weights": {zone: float(shares[zone]) for zone in ZONES},
        "n_model_days": int(len(frame)),
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "first_date": str(frame["date"].iloc[0].date()),
        "last_date": str(frame["date"].iloc[-1].date()),
        "cutoff": str(CUTOFF.date()),
        "coefficients": coefficients,
        "test_fraction_at_or_below": {
            "eia_forecast": float(np.mean(y <= test["forecast_mw"].to_numpy())),
            "quantile_regression": float(np.mean(y <= test_q)),
            "implicit_quantile_net": float(np.mean(y <= test_net)),
        },
        "cushion": cushion_rows,
        "scores_dollars_per_day": scores,
        "kept": keep,
        "test_fraction_at_or_below_commitment": float(np.mean(y <= chosen)),
        "mean_test_demand_mw": float(y.mean()),
        "mean_test_commitment_mw": float(chosen.mean()),
        "loss_by_quarter": by_quarter,
        "eia_loss_by_quarter": eia_by_quarter,
        "summary": summary.to_dict(),
        "seed": SEED,
    }
    return frame, train, test, results


if __name__ == "__main__":
    _, _, _, results = run()
    print(json.dumps({k: v for k, v in results.items() if k != "summary"}, indent=2))
