"""Run the whole AI & data pipeline without Jupyter: clean -> EDA charts -> train -> evaluate -> forecast JSON.

Usage (from this folder):  python run_pipeline.py
Reads data/raw/, writes data/processed/, models/, outputs/.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import data_preprocessing as dp
import forecasting as fc
import model_evaluation as me

RAW, PROC, CHARTS = Path("data/raw"), Path("data/processed"), Path("outputs/charts")
MODEL, FORECAST = Path("models/price_model.joblib"), Path("outputs/forecast_latest.json")
TEST_MONTHS, HORIZONS = 12, (1, 3)

for d in (PROC, CHARTS, MODEL.parent):
    d.mkdir(parents=True, exist_ok=True)

# 1. Clean
sel = dp.load_selection(RAW / "selection.json")
raw = dp.load_price_csv(RAW / sel["raw_file"], country=sel["country"])
source = dp.read_source(RAW)
subset = dp.select_series(raw, sel["commodity"], sel["market"], sel["pricetype"], country=sel["country"])
cleaned, log = dp.clean_prices(subset, source["source"])
monthly = dp.to_monthly(cleaned, max_gap=2)
monthly.to_csv(PROC / "monthly_prices.csv", index=False)
cleaned.to_csv(PROC / "clean_prices.csv", index=False)
print("Cleaning log:", log)

# 2. EDA charts
series = monthly.set_index("date")["price"]
unit = f"{monthly['currency'].iloc[0]}/{monthly['unit'].iloc[0]}"
filled = monthly["interpolated"].to_numpy()
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(series.index, series, label="Monthly mean")
ax.scatter(series.index[filled], series[filled], color="orange", label="Interpolated", zorder=3)
ax.set(title=f"{sel['commodity']} - {sel['market']} ({sel['pricetype']}, {sel['country']})", ylabel=unit)
ax.legend(); fig.savefig(CHARTS / "price_trend.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# 3. Train + forecast
series, metadata = dp.load_monthly(PROC / "monthly_prices.csv")
model, info = fc.fit_model(series)
fc.save_artifact(model, info, metadata, MODEL)
forecast = fc.get_forecast(series, fc.load_artifact(MODEL), horizon=3)
fc.validate_forecast_payload(forecast)
fc.write_forecast_json(forecast, FORECAST)
print("Forecast:", forecast["model_name"], forecast["forecast"])

# 4. Evaluate
flags = dp.load_interpolation_flags(PROC / "monthly_prices.csv")
tables, results = [], {}
for h in HORIZONS:
    fcs, i = me.rolling_origin_forecasts(series, TEST_MONTHS, h, interpolated=flags)
    s = me.score_forecasts(fcs); s.insert(0, "horizon_months", h); tables.append(s)
    me.plot_actual_vs_predicted(fcs, f"{metadata['commodity']} - {metadata['market']}: {h}-month-ahead",
                                CHARTS / f"actual_vs_predicted_h{h}.png")
    plt.close("all")
    results[f"horizon_{h}"] = {"ml_candidate_chosen_on_training_block": i["best_ml_candidate"],
                               "range_coverage": me.range_coverage(fcs)}
summary = pd.concat(tables)
lv = summary.loc["last_value", ["horizon_months", "mae"]].set_index("horizon_months")["mae"]
summary["mae_vs_last_value_pct"] = (summary["mae"] / summary["horizon_months"].map(lv) - 1) * 100
imp = me.permutation_feature_importance(series, TEST_MONTHS)
me.save_results({"test_months": TEST_MONTHS, "metadata": metadata, "results": results,
                 "scores": summary.round(4).reset_index().to_dict("records"),
                 "permutation_importance": imp.round(5).to_dict("index")},
                "outputs/model_evaluation_results.json")
summary.round(4).to_csv("outputs/model_evaluation_summary.csv")
print(summary.round(3))
print("Done. Outputs in outputs/, model in models/.")
