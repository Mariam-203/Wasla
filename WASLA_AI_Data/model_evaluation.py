"""Chronological evaluation of the forecasting model against simple baselines."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from forecasting import (
    FEATURE_COLUMNS,
    build_training_frame,
    fit_model,
    forecast_prices,
    last_value_forecast,
    seasonal_naive_forecast,
)


def mae(actual, predicted):
    return float(np.mean(np.abs(np.asarray(actual) - np.asarray(predicted))))


def rmse(actual, predicted):
    return float(np.sqrt(np.mean((np.asarray(actual) - np.asarray(predicted)) ** 2)))


def mape_pct(actual, predicted):
    actual = np.asarray(actual)
    return float(np.mean(np.abs(actual - np.asarray(predicted)) / actual) * 100)


def chronological_split(series, test_months):
    if test_months >= len(series) // 2:
        raise ValueError("test_months must be less than half of the series")
    return series.iloc[:-test_months], series.iloc[-test_months:]


def rolling_origin_forecasts(series, test_months, horizon, validation_months=12, interpolated=None):
    """Fit on the training block only, then forecast `horizon` months ahead from every test origin.

    Each forecast uses actual prices up to its origin and nothing later. The "model" column is the best
    machine-learning candidate chosen on the training block, whether or not it beat the baseline there.
    `interpolated` (bool series by month) marks targets that were filled rather than observed.
    """
    train, test = chronological_split(series, test_months)
    model, info = fit_model(train, validation_months=validation_months)
    spread = info["ml_log_error_spread"]
    lower, upper = min(spread["lower"], 0.0), max(spread["upper"], 0.0)

    records = []
    for target_month in test.index:
        origin = target_month - pd.DateOffset(months=horizon)
        if origin < train.index[-1]:
            continue
        history = series.loc[:origin]
        predicted = forecast_prices(model, history, horizon).iloc[-1]
        widen = np.sqrt(horizon)
        records.append({
            "target_month": target_month,
            "actual": series.loc[target_month],
            "model": predicted,
            "low": predicted * np.exp(lower * widen),
            "high": predicted * np.exp(upper * widen),
            "last_value": last_value_forecast(history, horizon).iloc[-1],
            "seasonal_naive": seasonal_naive_forecast(history, horizon).iloc[-1],
            "target_interpolated": bool(interpolated.get(target_month, False)) if interpolated is not None else False,
        })
    return pd.DataFrame(records).set_index("target_month"), info


def _observed(forecasts):
    return forecasts[~forecasts["target_interpolated"]]


def score_forecasts(forecasts):
    """MAE and RMSE per method, excluding targets that were interpolated rather than observed."""
    observed = _observed(forecasts)
    scores = []
    for method in ("model", "last_value", "seasonal_naive"):
        valid = observed[["actual", method]].dropna()
        scores.append({
            "method": method,
            "n_points": len(valid),
            "mae": mae(valid["actual"], valid[method]),
            "rmse": rmse(valid["actual"], valid[method]),
            "mape_pct": mape_pct(valid["actual"], valid[method]),
        })
    return pd.DataFrame(scores).set_index("method")


def range_coverage(forecasts):
    """Share of observed test targets that fall inside the indicative range, with a binomial note.

    Compare it with the nominal level (0.8). With a small test set the share is very noisy, so a
    close match is not evidence of calibration.
    """
    observed = _observed(forecasts)
    inside = (observed["actual"] >= observed["low"]) & (observed["actual"] <= observed["high"])
    return {"n_points": int(len(observed)), "inside": int(inside.sum()),
            "share_inside": float(inside.mean()) if len(observed) else float("nan")}


def largest_errors(forecasts, n=5):
    """The test months where the model missed by the largest percentage."""
    table = _observed(forecasts)[["actual", "model", "last_value"]].copy()
    table["model_error_pct"] = (table["model"] / table["actual"] - 1) * 100
    table["last_value_error_pct"] = (table["last_value"] / table["actual"] - 1) * 100
    order = table["model_error_pct"].abs().sort_values(ascending=False).index[:n]
    return table.loc[order]


def permutation_feature_importance(series, test_months, validation_months=12, n_repeats=30):
    """Permutation importance on the held-out block for a model fitted on the training block only.

    The score is the increase in mean absolute error of the predicted monthly log change when one
    feature is shuffled. Unlike impurity importance it is measured on data the model did not train on.
    """
    train, _ = chronological_split(series, test_months)
    model, _ = fit_model(train, validation_months=validation_months)
    X, y = build_training_frame(series)
    X_test, y_test = X.iloc[-test_months:], y.iloc[-test_months:]
    result = permutation_importance(
        model, X_test, y_test, scoring="neg_mean_absolute_error", n_repeats=n_repeats, random_state=42
    )
    table = pd.DataFrame(
        {"importance_mean": result.importances_mean, "importance_std": result.importances_std},
        index=FEATURE_COLUMNS,
    )
    return table.sort_values("importance_mean", ascending=False)


def plot_actual_vs_predicted(forecasts, title, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.fill_between(forecasts.index, forecasts["low"], forecasts["high"], alpha=0.15, label="Indicative range")
    ax.plot(forecasts.index, forecasts["actual"], marker="o", label="Actual", color="black")
    ax.plot(forecasts.index, forecasts["model"], marker="s", label="Model")
    ax.plot(forecasts.index, forecasts["last_value"], linestyle="--", label="Last-value baseline")
    ax.plot(forecasts.index, forecasts["seasonal_naive"], linestyle=":", label="Seasonal-naive baseline")
    ax.set_title(title)
    ax.set_xlabel("Month")
    ax.set_ylabel("Price")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    return fig


def save_results(results, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(results, indent=2, default=str))
