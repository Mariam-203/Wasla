from fastapi import APIRouter, HTTPException, Query

from backend.services.forecast_service import generate_price_forecast

router = APIRouter()


@router.get("/forecast", tags=["Price Forecasting"])
def get_price_forecast(
    horizon: int = Query(default=3, ge=1, le=6, description="Forecast horizon in months")
):
    """Historical public-data price outlook; not a live market quote."""
    payload = generate_price_forecast(horizon=horizon)
    if payload.get("status") == "error":
        raise HTTPException(status_code=503, detail=payload)
    return payload
