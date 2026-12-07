"""Feature engineering, model training and inference for monthly price forecasts."""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor

LAGS = (1, 2, 3, 6, 12)
MAX_LAG = max(LAGS)
MIN_TRAIN_ROWS = 24
MAX_HORIZON = 6
MAX_HISTORY_AGE_MONTHS = 2
SCHEMA_VERSION = "1.0"
SCHEMA_PATH = Path(__file__).parent / "integration" / "forecast_response.schema.json"
FEATURE_COLUMNS = [
    "ratio_2", "ratio_3", "ratio_6", "ratio_12", "mean_ratio_3", "mean_ratio_6", "month_sin", "month_cos",
]
MODEL_NAMES = {"random_forest": "random_forest", "gradient_boosting": "gradient_boosting",
               "last_value": "last_value_baseline"}
CAVEAT = (
    "Estimated outlook from historical monthly prices; not a live market quote. "
    "The range is indicative only (based on past validation errors) and is not a calibrated interval."
)


class InsufficientDataError(ValueError):
    """Raised when the series is too short to train a supervised model."""


def minimum_observations(validation_months=12, min_train_rows=MIN_TRAIN_ROWS):
    """Months of history needed before a lag-based model is worth fitting.

    The first MAX_LAG months only supply lags, the last `validation_months` rows are used to choose
    between models, and the remaining rows must still be enough to train on. With the defaults this is
    12 + 12 + 24 = 48. It is a practical floor for this feature set, not a universal rule: more
    features or a noisier series would need more data.
    """
    return MAX_LAG + validation_months + min_train_rows


def last_value_forecast(history, horizon):
    next_months = pd.date_range(history.index[-1], periods=horizon + 1, freq="MS")[1:]
    return pd.Series(history.iloc[-1], index=next_months)


def seasonal_naive_forecast(history, horizon):
    next_months = pd.date_range(history.index[-1], periods=horizon + 1, freq="MS")[1:]
    values = [history.get(month - pd.DateOffset(years=1), np.nan) for month in next_months]
    return pd.Series(values, index=next_months)


def _require_regular_monthly(series):
    expected = pd.date_range(series.index[0], series.index[-1], freq="MS")
    if not series.index.equals(expected) or series.isna().any():
        raise ValueError(
            "Series must be consecutive monthly values without gaps; use data_preprocessing.contiguous_tail"
        )


def _feature_row(lagged, month):
    """Scale-free features from past prices, ordered most recent first in `lagged`."""
    last = lagged[0]
    row = {f"ratio_{lag}": lagged[lag - 1] / last for lag in (2, 3, 6, 12)}
    row["mean_ratio_3"] = np.mean(lagged[:3]) / last
    row["mean_ratio_6"] = np.mean(lagged[:6]) / last
    row["month_sin"] = np.sin(2 * np.pi * month / 12)
    row["month_cos"] = np.cos(2 * np.pi * month / 12)
    return row


def build_training_frame(series):
    """Each row uses only prices strictly before the target month; target is the log change vs. last month."""
    values = series.to_numpy()
    rows, targets, index = [], [], []
    for position in range(MAX_LAG, len(values)):
        lagged = values[position - 12:position][::-1]
        rows.append(_feature_row(lagged, series.index[position].month))
        targets.append(np.log(values[position] / values[position - 1]))
        index.append(series.index[position])
    return pd.DataFrame(rows, index=index)[FEATURE_COLUMNS], pd.Series(targets, index=index, name="log_change")


def candidate_models(random_state=42):
    return {
        "random_forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=3, random_state=random_state, n_jobs=-1
        ),
        "gradient_boosting": GradientBoostingRegressor(
            n_estimators=200, learning_rate=0.05, max_depth=2, subsample=0.8, random_state=random_state
        ),
    }


def _spread(log_errors):
    return {"lower": float(np.quantile(log_errors, 0.1)), "upper": float(np.quantile(log_errors, 0.9))}


def historical_change_spread(history, window=36):
    """10th/90th percentile of recent month-to-month log changes (used for baseline-only ranges)."""
    changes = np.log(history / history.shift(1)).dropna().tail(window)
    return _spread(changes)


def fit_model(series, validation_months=12, min_train_rows=MIN_TRAIN_ROWS):
    """Choose a model on a chronological validation block, then refit the best candidate on all data.

    The last-value baseline is scored on the same block. If no machine-learning candidate beats it,
    the baseline stays the selected method.
    """
    series = series.dropna()
    needed = minimum_observations(validation_months, min_train_rows)
    if len(series) < needed:
        raise InsufficientDataError(
            f"{len(series)} monthly observations; {needed} are needed "
            f"({MAX_LAG} lag months + {validation_months} validation + {min_train_rows} training rows). "
            "Use last_value_forecast instead."
        )
    _require_regular_monthly(series)

    X, y = build_training_frame(series)
    split = len(X) - validation_months
    X_train, y_train, X_val = X.iloc[:split], y.iloc[:split], X.iloc[split:]
    actual_val = series.loc[X_val.index]
    previous_val = series.shift(1).loc[X_val.index]

    scores, errors = {}, {}
    for name, model in candidate_models().items():
        model.fit(X_train, y_train)
        predicted = previous_val * np.exp(model.predict(X_val))
        scores[name] = float(np.mean(np.abs(actual_val - predicted)))
        errors[name] = np.log(actual_val / predicted)
    scores["last_value"] = float(np.mean(np.abs(actual_val - previous_val)))
    errors["last_value"] = np.log(actual_val / previous_val)

    best_ml = min(candidate_models(), key=scores.get)
    beats_baseline = scores[best_ml] < scores["last_value"]
    selected = best_ml if beats_baseline else "last_value"

    final_model = candidate_models()[best_ml].fit(X, y)
    info = {
        "selected_model": selected,
        "best_ml_candidate": best_ml,
        "ml_beats_last_value_on_validation": bool(beats_baseline),
        "validation_mae": scores,
        "validation_months": validation_months,
        "log_error_spread": _spread(errors[selected]),
        "ml_log_error_spread": _spread(errors[best_ml]),
        "spread_sample_size": int(validation_months),
        "feature_importance_impurity": {
            name: float(value) for name, value in zip(FEATURE_COLUMNS, final_model.feature_importances_)
        },
        "trained_from": str(series.index[0].date()),
        "trained_to": str(series.index[-1].date()),
        "observations": int(len(series)),
    }
    return final_model, info


def forecast_prices(model, history, horizon):
    """Recursive multi-step forecast of monthly prices."""
    if len(history) < MAX_LAG:
        raise ValueError(f"At least {MAX_LAG} months of history are required")
    prices = list(history.to_numpy())
    months = pd.date_range(history.index[-1], periods=horizon + 1, freq="MS")[1:]
    predictions = []
    for month in months:
        lagged = np.array(prices[-12:][::-1])
        features = pd.DataFrame([_feature_row(lagged, month.month)])[FEATURE_COLUMNS]
        next_price = prices[-1] * float(np.exp(model.predict(features)[0]))
        prices.append(next_price)
        predictions.append(next_price)
    return pd.Series(predictions, index=months)


def save_artifact(model, info, metadata, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "info": info, "metadata": metadata}, path)


def load_artifact(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Model artifact not found: {path}. Run 03_price_forecasting.ipynb first.")
    return joblib.load(path)


def _check_same_series(artifact_metadata, metadata):
    for key in ("commodity", "market", "currency", "unit", "pricetype"):
        if artifact_metadata.get(key) != metadata.get(key):
            raise ValueError(
                f"Model was trained on {key}={artifact_metadata.get(key)!r} but the history is {metadata.get(key)!r}"
            )


def _forecast_points(predictions, spread):
    lower = min(spread["lower"], 0.0)
    upper = max(spread["upper"], 0.0)
    points = []
    for step, (month, price) in enumerate(predictions.items(), start=1):
        widen = np.sqrt(step)
        points.append({
            "forecast_month": month.strftime("%Y-%m"),
            "predicted_price": round(float(price), 2),
            "indicative_low": round(float(price * np.exp(lower * widen)), 2),
            "indicative_high": round(float(price * np.exp(upper * widen)), 2),
        })
    return points


def get_forecast(history, artifact=None, horizon=3, metadata=None, generated_on=None):
    """Build the forecast payload described in integration/forecast_response.schema.json.

    With a trained artifact whose selected method is a model, the model forecast is returned
    (status "ok"). With no artifact, or when the baseline was selected, the last-value baseline is
    returned (status "baseline_only") with a warning saying why. `metadata` is required without an
    artifact.

    The range is an indicative range: 10th/90th percentile of past one-step errors, widened by
    sqrt(horizon). It is not a calibrated prediction interval.
    """
    if not 1 <= horizon <= MAX_HORIZON:
        raise ValueError(f"horizon must be between 1 and {MAX_HORIZON} months")
    if artifact is None and metadata is None:
        raise ValueError("metadata is required when no model artifact is supplied")
    if len(history) < MAX_LAG:
        raise ValueError(f"At least {MAX_LAG} months of history are required")
    _require_regular_monthly(history)

    if artifact is not None and metadata is not None:
        _check_same_series(artifact["metadata"], metadata)
    metadata = metadata or artifact["metadata"]

    warnings = []
    use_model = artifact is not None and artifact["info"]["selected_model"] != "last_value"
    if use_model:
        info = artifact["info"]
        predictions = forecast_prices(artifact["model"], history, horizon)
        spread = info["log_error_spread"]
        model_key, status, sample_size = info["selected_model"], "ok", info["spread_sample_size"]
        method = "10th-90th percentile of one-step validation errors, widened by sqrt(horizon)"
    else:
        predictions = last_value_forecast(history, horizon)
        spread = historical_change_spread(history)
        model_key, status, sample_size = "last_value", "baseline_only", min(36, len(history) - 1)
        method = "10th-90th percentile of recent month-to-month changes, widened by sqrt(horizon)"
        warnings.append(
            "No trained model supplied; last-value baseline used." if artifact is None
            else "A trained model did not beat the last-value baseline on validation; baseline used."
        )

    points = _forecast_points(predictions, spread)
    last_price = float(history.iloc[-1])
    generated_on = generated_on or datetime.now(timezone.utc).date().isoformat()

    months_old = (pd.Period(generated_on, freq="M") - pd.Period(history.index[-1], freq="M")).n
    if months_old > MAX_HISTORY_AGE_MONTHS:
        warnings.append(
            f"Price history ends {months_old} months before the forecast date; "
            "the forecast describes months that may already have passed. Refresh the data."
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "data_type": (
            "model_forecast_historical_public_data" if status == "ok"
            else "baseline_forecast_historical_public_data"
        ),
        "crop": metadata["commodity"],
        "market": metadata["market"],
        "country": metadata["country"],
        "price_type": metadata["pricetype"],
        "currency": metadata["currency"],
        "unit": metadata["unit"],
        "data_source": metadata["source"],
        "generated_at": generated_on,
        "last_observed_month": history.index[-1].strftime("%Y-%m"),
        "last_observed_price": round(last_price, 2),
        "horizon_months": horizon,
        "model_name": MODEL_NAMES[model_key],
        "forecast": points,
        "expected_change_pct": round((points[-1]["predicted_price"] / last_price - 1) * 100, 1),
        "uncertainty": {
            "type": "indicative_range",
            "calibrated": False,
            "nominal_level": 0.8,
            "method": method,
            "sample_size": int(sample_size),
        },
        "warnings": warnings,
        "caveat": CAVEAT,
    }


def error_payload(message):
    return {"schema_version": SCHEMA_VERSION, "status": "error", "message": str(message)}


def validate_forecast_payload(payload, schema_path=SCHEMA_PATH):
    """Validate a payload against the JSON schema plus the rules a schema cannot express."""
    import jsonschema

    jsonschema.validate(payload, json.loads(Path(schema_path).read_text()))
    if payload["status"] == "error":
        return
    points = payload["forecast"]
    if len(points) != payload["horizon_months"]:
        raise ValueError("forecast length must equal horizon_months")
    months = pd.PeriodIndex([p["forecast_month"] for p in points], freq="M")
    if not (np.diff(months.asi8) == 1).all():
        raise ValueError("forecast months must be consecutive")
    if months[0] != pd.Period(payload["last_observed_month"], freq="M") + 1:
        raise ValueError("first forecast month must follow last_observed_month")
    for point in points:
        low, high = point.get("indicative_low"), point.get("indicative_high")
        if low is not None and high is not None and not low <= point["predicted_price"] <= high:
            raise ValueError("indicative_low <= predicted_price <= indicative_high must hold")


def forecast_from_files(monthly_csv, artifact_path=None, horizon=3, generated_on=None):
    """Backend entry point: files in, schema-conformant payload out.

    Falls back to the last-value baseline if the artifact is missing or the history is too short for
    it. Missing data files or invalid inputs return a payload with status "error".
    """
    from data_preprocessing import load_monthly

    try:
        history, metadata = load_monthly(monthly_csv)
        artifact = None
        if artifact_path is not None and Path(artifact_path).exists():
            artifact = load_artifact(artifact_path)
        return get_forecast(history, artifact, horizon, metadata, generated_on)
    except (FileNotFoundError, ValueError) as error:
        return error_payload(error)


def write_forecast_json(forecast, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(forecast, indent=2, ensure_ascii=False))
