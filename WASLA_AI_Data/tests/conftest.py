"""Shared test helpers. All data here is synthetic and generated at test time; it is never shipped."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def synthetic_prices(months=108, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2016-01-01", periods=months, freq="MS")
    trend = 5 * np.exp(0.02 * np.arange(months))
    season = 1 + 0.25 * np.sin(2 * np.pi * (dates.month - 3) / 12)
    return pd.Series(trend * season * np.exp(rng.normal(0, 0.05, months)), index=dates).round(2)


def write_fpma_layout(path, prices, drop=(), country="Testland", commodity="TestCrop"):
    frame = pd.DataFrame({
        "date": prices.index.strftime("%Y-%m-%d"), "price_usd": 0.1, "price_local": prices.values,
        "currency": "TST", "commodity_name": commodity, "country": country, "market": "National Average",
        "price_type": "RETAIL", "unit": "Kg", "price_source": "Domestic",
    })
    frame = frame.drop(index=list(drop))
    frame.to_csv(path, index=False)
    return frame


def write_wfp_layout(path, prices):
    frame = pd.DataFrame({
        "date": prices.index.strftime("%Y-%m-%d"), "admin1": "A", "admin2": "B", "market": "TestMarket",
        "latitude": 30, "longitude": 31, "category": "veg", "commodity": "TestCrop", "unit": "KG",
        "priceflag": "actual", "pricetype": "Wholesale", "currency": "TST", "price": prices.values,
        "usdprice": 0.1,
    })
    hxl = pd.DataFrame([{column: "#tag" for column in frame.columns}])
    pd.concat([hxl, frame]).to_csv(path, index=False)


@pytest.fixture
def monthly_series():
    return synthetic_prices()


@pytest.fixture
def metadata():
    return {"country": "Testland", "commodity": "TestCrop", "market": "National Average", "unit": "Kg",
            "currency": "TST", "pricetype": "RETAIL", "source": "synthetic test fixture"}
