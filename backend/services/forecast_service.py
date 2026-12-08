"""Adapter between WASLA FastAPI and Mariam's forecasting pipeline."""
import sys
from pathlib import Path

AI_DIR = Path(__file__).resolve().parents[1] / "ai_forecasting"
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

import forecasting as fc  # noqa: E402

MONTHLY_DATA = AI_DIR / "data" / "monthly_prices.csv"
MODEL_ARTIFACT = AI_DIR / "price_model.joblib"


def generate_price_forecast(horizon: int = 3):
    """Return the AI team's schema-conformant forecast payload."""
    return fc.forecast_from_files(
        monthly_csv=MONTHLY_DATA,
        artifact_path=MODEL_ARTIFACT,
        horizon=horizon,
    )
