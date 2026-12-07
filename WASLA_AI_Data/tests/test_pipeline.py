import json

import numpy as np
import pandas as pd
import pytest

import data_preprocessing as dp
import forecasting as fc
import model_evaluation as me
from conftest import synthetic_prices, write_fpma_layout, write_wfp_layout


# ---------- loading and validation ----------

def test_fpma_layout_is_converted_to_common_layout(tmp_path, monthly_series):
    write_fpma_layout(tmp_path / "f.csv", monthly_series)
    raw = dp.load_price_csv(tmp_path / "f.csv")
    assert list(raw.columns) == ["date", "country", "commodity", "market", "pricetype", "unit", "currency", "price"]
    assert raw["price"].iloc[0] == monthly_series.iloc[0]
    assert raw["currency"].iloc[0] == "TST"


def test_wfp_layout_skips_hxl_row_and_uses_country_argument(tmp_path, monthly_series):
    write_wfp_layout(tmp_path / "w.csv", monthly_series)
    raw = dp.load_price_csv(tmp_path / "w.csv", country="Testland")
    assert len(raw) == len(monthly_series)
    assert raw["country"].iloc[0] == "Testland"
    assert raw["date"].notna().all()


def test_unknown_layout_and_missing_date_column_raise(tmp_path):
    pd.DataFrame({"a": [1], "date": ["2020-01-01"]}).to_csv(tmp_path / "x.csv", index=False)
    with pytest.raises(dp.SchemaError, match="Unrecognised"):
        dp.load_price_csv(tmp_path / "x.csv")
    pd.DataFrame({"a": [1]}).to_csv(tmp_path / "y.csv", index=False)
    with pytest.raises(dp.SchemaError, match="date"):
        dp.load_price_csv(tmp_path / "y.csv")


def test_validate_selection_passes_and_fails_clearly(tmp_path, monthly_series):
    write_fpma_layout(tmp_path / "f.csv", monthly_series)
    raw = dp.load_price_csv(tmp_path / "f.csv")
    assert dp.validate_selection(raw, "Testland", "TestCrop", "National Average", "RETAIL")["passed"].all()
    wrong = dp.validate_selection(raw, "Elsewhere", "TestCrop", "National Average")
    assert not wrong["passed"].all()
    raw.loc[0, "unit"] = "Ton"
    mixed = dp.validate_selection(raw, "Testland", "TestCrop", "National Average")
    assert not mixed.set_index("check").loc["single unit", "passed"]


def test_select_series_refuses_mixed_currency_and_missing_series(tmp_path, monthly_series):
    write_fpma_layout(tmp_path / "f.csv", monthly_series)
    raw = dp.load_price_csv(tmp_path / "f.csv")
    with pytest.raises(dp.DataUnavailableError):
        dp.select_series(raw, "Nope", "National Average")
    raw.loc[0, "currency"] = "USD"
    with pytest.raises(ValueError, match="Mixed currency"):
        dp.select_series(raw, "TestCrop", "National Average")


def test_manual_import_registers_provenance(tmp_path, monthly_series):
    write_fpma_layout(tmp_path / "f.csv", monthly_series)
    target = dp.import_manual_csv(tmp_path / "f.csv", tmp_path / "raw", "my download", "http://example.test")
    source = dp.read_source(tmp_path / "raw")
    assert target.exists() and source["access_route"] == "manual_csv" and len(source["downloaded_file_sha256"]) == 64
    with pytest.raises(dp.DataUnavailableError):
        dp.import_manual_csv(tmp_path / "missing.csv", tmp_path / "raw", "x")


# ---------- cleaning ----------

def test_clean_prices_counts_every_change(tmp_path, monthly_series):
    frame = write_fpma_layout(tmp_path / "f.csv", monthly_series)
    frame.loc[3, "price_local"] = np.nan
    frame.loc[4, "price_local"] = -1
    frame = pd.concat([frame, frame.iloc[[10]]])
    conflicting = frame.iloc[[20]].copy()
    conflicting["price_local"] = conflicting["price_local"] + 1
    frame = pd.concat([frame, conflicting])
    frame.to_csv(tmp_path / "f.csv", index=False)
    raw = dp.load_price_csv(tmp_path / "f.csv")
    cleaned, log = dp.clean_prices(dp.select_series(raw, "TestCrop", "National Average"), "test")
    assert log["dropped_missing"] == 1 and log["dropped_non_positive"] == 1
    assert log["exact_duplicates_removed"] == 1 and log["conflicting_dates_averaged"] == 1
    assert cleaned["date"].is_unique


def test_monthly_gap_handling(tmp_path, monthly_series):
    write_fpma_layout(tmp_path / "f.csv", monthly_series, drop=[10, 30, 31, 60, 61, 62])
    raw = dp.load_price_csv(tmp_path / "f.csv")
    cleaned, _ = dp.clean_prices(dp.select_series(raw, "TestCrop", "National Average"), "t")
    monthly = dp.to_monthly(cleaned, max_gap=2)
    assert monthly["interpolated"].sum() == 3          # 1-month gap + 2-month gap
    assert monthly["remaining_gap"].sum() == 3         # 3-month gap stays empty
    monthly.to_csv(tmp_path / "m.csv", index=False)
    series, _ = dp.load_monthly(tmp_path / "m.csv")
    assert series.index[0] == pd.Timestamp("2016-01-01") + pd.DateOffset(months=63)
    assert series.notna().all()


# ---------- features, leakage, horizon ----------

def test_features_use_only_past_prices(monthly_series):
    X, y = fc.build_training_frame(monthly_series)
    changed = monthly_series.copy()
    target_month = X.index[40]
    changed.loc[target_month:] = changed.loc[target_month:] * 3
    X2, _ = fc.build_training_frame(changed)
    pd.testing.assert_frame_equal(X.loc[:target_month], X2.loc[:target_month])
    assert not np.isclose(y.loc[target_month], fc.build_training_frame(changed)[1].loc[target_month])


def test_recursive_forecast_months_and_length(monthly_series):
    model, _ = fc.fit_model(monthly_series)
    out = fc.forecast_prices(model, monthly_series, 4)
    assert len(out) == 4
    assert out.index[0] == monthly_series.index[-1] + pd.DateOffset(months=1)
    assert (np.diff(out.index.month) % 12 == 1).all()
    assert (out > 0).all()


def test_rolling_origin_does_not_use_future_actuals(monthly_series):
    base, _ = me.rolling_origin_forecasts(monthly_series, 12, 1)
    changed = monthly_series.copy()
    changed.iloc[-1] *= 10
    other, _ = me.rolling_origin_forecasts(changed, 12, 1)
    pd.testing.assert_series_equal(base["model"], other["model"])
    pd.testing.assert_series_equal(base["last_value"], other["last_value"])
    assert (base["actual"].iloc[:-1] == other["actual"].iloc[:-1]).all()


def test_multi_step_forecast_targets_the_right_month(monthly_series):
    forecasts, _ = me.rolling_origin_forecasts(monthly_series, 12, 3)
    assert forecasts.index[0] == monthly_series.index[-12] + pd.DateOffset(months=2)
    seasonal = fc.seasonal_naive_forecast(monthly_series.iloc[:-3], 3).iloc[-1]
    assert seasonal == monthly_series.iloc[-1 - 12]


def test_chronological_split_is_ordered_and_disjoint(monthly_series):
    train, test = me.chronological_split(monthly_series, 12)
    assert train.index.max() < test.index.min() and len(train) + len(test) == len(monthly_series)
    with pytest.raises(ValueError):
        me.chronological_split(monthly_series, len(monthly_series))


def test_scoring_excludes_interpolated_targets(monthly_series):
    flags = pd.Series(False, index=monthly_series.index)
    flags.iloc[-1] = True
    forecasts, _ = me.rolling_origin_forecasts(monthly_series, 12, 1, interpolated=flags)
    scores = me.score_forecasts(forecasts)
    assert scores.loc["model", "n_points"] == len(forecasts) - 1


# ---------- minimum data and baseline retention ----------

def test_minimum_observations_rule():
    assert fc.minimum_observations() == 48
    assert fc.minimum_observations(validation_months=6, min_train_rows=12) == 30


def test_short_series_is_refused_with_explanation(monthly_series):
    with pytest.raises(fc.InsufficientDataError, match="48 are needed"):
        fc.fit_model(monthly_series.iloc[:40])


def test_gappy_series_is_rejected(monthly_series):
    with pytest.raises(ValueError, match="without gaps"):
        fc.fit_model(monthly_series.drop(monthly_series.index[50]))


def test_fit_model_reports_comparison_and_importance(monthly_series):
    _, info = fc.fit_model(monthly_series)
    assert {"random_forest", "gradient_boosting", "last_value"} <= set(info["validation_mae"])
    assert set(info["feature_importance_impurity"]) == set(fc.FEATURE_COLUMNS)
    assert info["selected_model"] in {"random_forest", "gradient_boosting", "last_value"}


def test_permutation_importance_covers_all_features(monthly_series):
    table = me.permutation_feature_importance(monthly_series, 12, n_repeats=5)
    assert set(table.index) == set(fc.FEATURE_COLUMNS)


# ---------- payload, fallback, schema ----------

def fitted_artifact(series, metadata):
    model, info = fc.fit_model(series)
    return {"model": model, "info": info, "metadata": metadata}


def test_model_payload_is_valid_json_and_schema(monthly_series, metadata):
    payload = fc.get_forecast(monthly_series, fitted_artifact(monthly_series, metadata), 3, generated_on="2026-01-15")
    fc.validate_forecast_payload(payload)
    assert json.loads(json.dumps(payload)) == payload
    assert payload["uncertainty"]["calibrated"] is False
    assert payload["status"] in {"ok", "baseline_only"}


def test_baseline_fallback_without_artifact(monthly_series, metadata):
    payload = fc.get_forecast(monthly_series, None, 2, metadata=metadata, generated_on="2026-01-15")
    fc.validate_forecast_payload(payload)
    assert payload["status"] == "baseline_only" and payload["model_name"] == "last_value_baseline"
    last = round(float(monthly_series.iloc[-1]), 2)
    assert all(point["predicted_price"] == last for point in payload["forecast"])
    assert payload["warnings"]


def test_baseline_selected_artifact_uses_baseline(monthly_series, metadata):
    artifact = {"model": None, "metadata": metadata,
                "info": {"selected_model": "last_value", "spread_sample_size": 12,
                         "log_error_spread": {"lower": -0.1, "upper": 0.1}}}
    payload = fc.get_forecast(monthly_series, artifact, 3, generated_on="2026-01-15")
    assert payload["status"] == "baseline_only" and "did not beat" in payload["warnings"][0]


def test_get_forecast_input_checks(monthly_series, metadata):
    artifact = fitted_artifact(monthly_series, metadata)
    for bad in (0, 7):
        with pytest.raises(ValueError, match="horizon"):
            fc.get_forecast(monthly_series, artifact, bad)
    with pytest.raises(ValueError, match="metadata is required"):
        fc.get_forecast(monthly_series, None, 3)
    with pytest.raises(ValueError, match="trained on"):
        fc.get_forecast(monthly_series, artifact, 3, metadata={**metadata, "unit": "Ton"})
    with pytest.raises(ValueError, match="without gaps"):
        fc.get_forecast(monthly_series.drop(monthly_series.index[20]), artifact, 3)


def test_stale_history_warning(monthly_series, metadata):
    stale = fc.get_forecast(monthly_series, None, 1, metadata=metadata, generated_on="2030-01-01")
    fresh_day = (monthly_series.index[-1] + pd.DateOffset(months=1)).date().isoformat()
    fresh = fc.get_forecast(monthly_series, None, 1, metadata=metadata, generated_on=fresh_day)
    assert any("Refresh the data" in w for w in stale["warnings"])
    assert not any("Refresh the data" in w for w in fresh["warnings"])


def test_indicative_range_always_contains_point_forecast():
    predictions = pd.Series([10.0, 11.0], index=pd.date_range("2030-01-01", periods=2, freq="MS"))
    for spread in ({"lower": 0.1, "upper": 0.2}, {"lower": -0.3, "upper": -0.1}):
        for point in fc._forecast_points(predictions, spread):
            assert point["indicative_low"] <= point["predicted_price"] <= point["indicative_high"]


def test_schema_rejects_bad_payloads(monthly_series, metadata):
    import jsonschema
    good = fc.get_forecast(monthly_series, None, 3, metadata=metadata, generated_on="2026-01-15")
    missing = {k: v for k, v in good.items() if k != "unit"}
    with pytest.raises(jsonschema.ValidationError):
        fc.validate_forecast_payload(missing)
    skipped = json.loads(json.dumps(good))
    skipped["forecast"][1]["forecast_month"] = "2099-12"
    with pytest.raises(ValueError):
        fc.validate_forecast_payload(skipped)
    with pytest.raises(jsonschema.ValidationError):
        fc.validate_forecast_payload({"schema_version": "1.0", "status": "error"})


def test_placeholder_example_validates_and_is_unmistakable():
    path = fc.SCHEMA_PATH.parent / "forecast_response_example_PLACEHOLDER.json"
    example = json.loads(path.read_text())
    fc.validate_forecast_payload(example)
    assert example["data_type"] == "illustrative_placeholder" and "PLACEHOLDER" in example["crop"]


def test_forecast_from_files_end_to_end(tmp_path, monthly_series, metadata):
    frame = pd.DataFrame({"date": monthly_series.index, "price": monthly_series.values, "interpolated": False,
                          "remaining_gap": False, **{k: v for k, v in metadata.items()}})
    frame.to_csv(tmp_path / "monthly.csv", index=False)
    artifact_path = tmp_path / "model.joblib"

    no_model = fc.forecast_from_files(tmp_path / "monthly.csv", artifact_path, 3, "2026-01-15")
    assert no_model["status"] == "baseline_only"

    series, meta = dp.load_monthly(tmp_path / "monthly.csv")
    model, info = fc.fit_model(series)
    fc.save_artifact(model, info, meta, artifact_path)
    with_model = fc.forecast_from_files(tmp_path / "monthly.csv", artifact_path, 3, "2026-01-15")
    fc.validate_forecast_payload(with_model)
    assert with_model["model_name"] == fc.MODEL_NAMES[info["selected_model"]]

    missing = fc.forecast_from_files(tmp_path / "absent.csv", artifact_path, 3)
    assert missing["status"] == "error"
    fc.validate_forecast_payload(missing)


# ---------- network routes, with mocked responses (not live) ----------

def test_mirror_fetch_filters_and_records_provenance(tmp_path, monkeypatch, monthly_series):
    write_fpma_layout(tmp_path / "all.csv", monthly_series, country="Testland", commodity="TestCrop")
    other = pd.read_csv(tmp_path / "all.csv").assign(country="Other")
    combined = pd.concat([pd.read_csv(tmp_path / "all.csv"), other])
    monkeypatch.setattr(dp, "_download", lambda url, timeout: combined.to_csv(index=False).encode())
    path = dp.fetch_fpma_mirror(tmp_path / "raw", "Testland", "TestCrop")
    assert len(pd.read_csv(path)) == len(monthly_series)
    assert "mirror" in dp.read_source(tmp_path / "raw")["access_route"]
    with pytest.raises(dp.DataUnavailableError, match="Countries with this commodity"):
        dp.fetch_fpma_mirror(tmp_path / "raw", "Nowhere", "TestCrop")


def test_unreachable_source_gives_clear_error(monkeypatch, tmp_path):
    import urllib.error
    def refuse(*args, **kwargs):
        raise urllib.error.URLError("blocked")
    monkeypatch.setattr(dp.urllib.request, "urlopen", refuse)
    with pytest.raises(dp.DataUnavailableError, match="Could not reach"):
        dp.fetch_fpma_mirror(tmp_path, "Egypt", "Tomatoes")


def test_fpma_api_parsing_with_mocked_payloads_only(tmp_path, monkeypatch):
    series_payload = {"results": [{"uuid": "u-1", "iso3_country_code": "EGY", "commodity": "Tomatoes",
                                   "market": "Cairo", "price_type": "WHOLESALE", "currency": "EGP",
                                   "measure_unit_label": "Kg"}], "next": None}
    price_payload = {"results": [{"uuid": "u-1", "datapoints": [
        {"date": "2020-01-01", "price_value": 5.0}, {"date": "2020-02-01", "price_value": 6.0}]}]}
    responses = {"FpmaSerieDomestic": series_payload, "FpmaSeriePrice": price_payload}
    monkeypatch.setattr(dp, "_download", lambda url, timeout: json.dumps(
        next(v for k, v in responses.items() if k in url)).encode())
    listed = dp.list_fpma_series("EGY", "tomato")
    path = dp.fetch_fpma_series(listed.iloc[0], tmp_path)
    raw = dp.load_price_csv(path)
    assert raw["price"].tolist() == [5.0, 6.0] and raw["pricetype"].iloc[0] == "WHOLESALE"
    with pytest.raises(dp.DataUnavailableError):
        dp.list_fpma_series("EGY", "no-such-crop")


def test_wfp_missing_dataset_message(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "_download", lambda url, timeout: b'{"success": false}')
    with pytest.raises(dp.DataUnavailableError, match="was not found"):
        dp.fetch_wfp_prices(tmp_path)


# ---------- real data (skipped when the real file is absent) ----------

REAL = dp.Path(__file__).resolve().parents[1] / "data" / "raw" / "fpma_egypt_tomatoes.csv"


@pytest.mark.skipif(not REAL.exists(), reason="real data file not present")
def test_real_egypt_tomato_series_passes_validation():
    raw = dp.load_price_csv(REAL)
    checks = dp.validate_selection(raw, "Egypt", "Tomatoes", "National Average", "RETAIL")
    assert checks["passed"].all()
    assert set(raw["currency"]) == {"EGP"} and set(raw["unit"]) == {"Kg"}
    cleaned, _ = dp.clean_prices(dp.select_series(raw, "Tomatoes", "National Average", "RETAIL", country="Egypt"), "t")
    monthly = dp.to_monthly(cleaned)
    assert len(monthly) >= fc.minimum_observations(12) and monthly["remaining_gap"].sum() == 0
