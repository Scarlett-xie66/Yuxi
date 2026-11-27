from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

root = Path(__file__).resolve().parents[1]
tables = root / "results/tables"
figures = root / "results/figures"
raw = pd.read_csv(root / "data/raw/hour.csv")
stamp = pd.to_datetime(raw.dteday) + pd.to_timedelta(raw.hr, unit="h")
assert stamp.is_unique and (raw.cnt == raw.casual + raw.registered).all()
observed = raw.set_index(stamp)
hours = pd.date_range(stamp.min(), stamp.max(), freq="h")
counts = observed.cnt.reindex(hours)
workday = observed.groupby("dteday").workingday.first()
working = pd.Series(hours.normalize().strftime("%Y-%m-%d"), index=hours).map(workday)
frame = pd.DataFrame({"rentals": counts, "hour": hours.hour,
                      "weekday": hours.dayofweek, "month": hours.month,
                      "holiday": observed.holiday.reindex(hours), "workingday": working})
# At 23:00 on the previous day, the last known complete hour starts at 22:00.
# Days 2–29 are a 28-day history safely before that cutoff for every target hour.
prior = pd.concat({day: counts.shift(day * 24) for day in range(2, 30)}, axis=1)
matches = pd.concat({day: working.eq(working.shift(day * 24))
                     for day in range(2, 30)}, axis=1)
frame["recent_mean"] = prior.where(matches).mean(axis=1)
for day in (2, 7, 14):
    frame[f"lag_{day}d"] = prior[day]
frame["benchmark"] = frame.recent_mean.fillna(prior.mean(axis=1))
frame = frame.iloc[29 * 24:].dropna(subset=["rentals"]).copy()
train = frame.loc[:"2011-12-31"]
validation = frame.loc["2012-01-01":"2012-06-30"]
test = frame.loc["2012-07-01":]
frame["split"] = np.repeat(["train", "validation", "test"], [len(train), len(validation), len(test)])
frame.to_csv(root / "data/processed/model_hours.csv", index_label="hour_local")
calendar = ["hour", "weekday", "month", "holiday", "workingday"]
history = ["recent_mean", "lag_2d", "lag_7d", "lag_14d"]
assert frame.benchmark.notna().all()

def model(name, config, groups=("calendar", "history")):
    transforms = []
    if "calendar" in groups:
        transforms.append(("calendar", OneHotEncoder(handle_unknown="ignore", sparse_output=False), calendar))
    if "history" in groups:
        transforms.append(("history", make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                                                     StandardScaler()), history))
    estimator = (Ridge(**config) if name == "Ridge" else
                 RandomForestRegressor(n_estimators=100, random_state=41, n_jobs=4, **config))
    return make_pipeline(ColumnTransformer(transforms), estimator)

def predict(estimator, data):
    return np.maximum(estimator.predict(data), 0)

def mae(actual, predicted):
    return float(np.abs(actual - predicted).mean())

grid = {
    "Ridge": [{"alpha": a} for a in (0.1, 1, 10, 100)],
    "Random forest": [{"max_depth": d, "min_samples_leaf": l}
                      for d in (8, 16, None) for l in (3, 12)],
}
scores = []
chosen = {}
validation_mae = {"Seasonal average": mae(validation.rentals, validation.benchmark)}
for name, configs in grid.items():
    candidates = []
    for config in configs:
        fitted = model(name, config).fit(train, train.rentals)
        error = mae(validation.rentals, predict(fitted, validation))
        candidates.append((config, error))
        scores.append({"model": name, "parameters": json.dumps(config), "validation_mae": error})
    chosen[name], validation_mae[name] = min(candidates, key=lambda item: item[1])

winner = min(validation_mae, key=validation_mae.get)
# Explain the best ML model on validation data with settings held fixed.
explain = min(grid, key=validation_mae.get)
ablations = {}
for removed, remaining in (("Calendar", "history"), ("Recent rentals", "calendar")):
    fitted = model(explain, chosen[explain], (remaining,)).fit(train, train.rentals)
    ablations[removed] = mae(validation.rentals, predict(fitted, validation))
pd.DataFrame(scores).to_csv(tables / "validation_grid.csv", index=False)

dev = pd.concat([train, validation])
predictions = pd.DataFrame({"actual": test.rentals, "Seasonal average": test.benchmark})
for name, config in chosen.items():
    predictions[name] = predict(model(name, config).fit(dev, dev.rentals), test)
threshold = float(train.rentals.quantile(.90, interpolation="higher"))
busy = predictions.actual >= threshold
results = []
for name in validation_mae:
    error = predictions[name] - predictions.actual
    flagged = predictions[name] >= threshold
    results.append({"model": name, "validation_mae": validation_mae[name],
                    "mae": float(error.abs().mean()), "rmse": float(np.sqrt((error**2).mean())),
                    "busy_bias": float(error[busy].mean()),
                    "busy_mae": float(error[busy].abs().mean()),
                    "missed_busy": int((busy & ~flagged).sum()),
                    "extra_alerts": int((~busy & flagged).sum())})
predictions.to_csv(tables / "test_predictions.csv", index_label="hour_local")
pd.DataFrame(results).to_csv(tables / "test_metrics.csv", index=False)

curve = train.groupby(["hour", "workingday"]).rentals.mean().unstack()
curve.to_csv(tables / "hourly_profile.csv")
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(8, 3.7), layout="constrained")
ax.plot(curve.index, curve[1], marker="o", ms=3, color="#164f59", label="Workdays")
ax.plot(curve.index, curve[0], linestyle="--", marker="o", ms=3, color="#a04d26",
        label="Weekends and holidays")
ax.set(xlabel="Local hour", ylabel="Average rentals per hour", xticks=range(0, 24, 3))
ax.grid(axis="y", alpha=.24)
ax.legend(frameon=False)
fig.savefig(figures / "hourly_profile.png", dpi=300)
plt.close(fig)

names = [row["model"] for row in results]
labels = ["Recent average", "Ridge", "Random forest"]
colors = ["#164f59", "#a04d26", "#5a566e"]
busy_errors = [predictions.loc[busy, name] - predictions.loc[busy, "actual"] for name in names]
fig, ax = plt.subplots(figsize=(6.8, 3.3), layout="constrained")
boxes = ax.boxplot(busy_errors, orientation="horizontal", tick_labels=labels,
                   whis=(10, 90), showfliers=False, patch_artist=True,
                   medianprops={"color": "#171b18", "linewidth": 1.6})
for box, color in zip(boxes["boxes"], colors):
    box.set(facecolor=color, alpha=.52)
ax.axvline(0, color="#555555", ls="--", lw=1)
ax.set(xlabel="Forecast minus actual (rentals per hour)")
ax.invert_yaxis()
ax.grid(axis="x", alpha=.24)
fig.savefig(figures / "busy_error_distribution.png", dpi=300)
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.8, 3.4), layout="constrained")
positions = np.arange(len(results))
for offset, key, label, color in (
    (-.17, "missed_busy", "Busy hours missed", "#164f59"),
    (.17, "extra_alerts", "Quieter hours flagged", "#a04d26"),
):
    bars = ax.barh(positions + offset, [row[key] for row in results], height=.29,
                   label=label, color=color)
    ax.bar_label(bars, padding=4)
ax.set(yticks=positions, yticklabels=labels, xlabel="Number of test hours",
       xlim=(0, max(row["extra_alerts"] for row in results) + 40))
ax.invert_yaxis()
ax.grid(axis="x", alpha=.24)
ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.18), ncol=2)
fig.savefig(figures / "staffing_alerts.png", dpi=300)
plt.close(fig)

print(json.dumps({"winner": winner, "explain": explain, "chosen": chosen, "results": results,
                  "sizes": [len(train), len(validation), len(test)], "busy_threshold": threshold,
                  "busy_count": int(busy.sum()), "ablations": ablations,
                  "peaks": {str(group): [int(curve[group].idxmax()), float(curve[group].max())]
                            for group in curve.columns},
                  "workday_8": float(curve.loc[8,1]), "nonwork_8": float(curve.loc[8,0]),
                  "workday_17": float(curve.loc[17,1])}, indent=2))
