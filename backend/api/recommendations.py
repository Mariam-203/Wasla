import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.schemas.lot import LotCreate
from backend.services.decision_engine import recommend_buyers


router = APIRouter()

BASE_DIR = Path(__file__).resolve().parents[2]
BUYERS_FILE = BASE_DIR / "data" / "sample" / "buyers.json"


@router.post("/recommendations")
def get_recommendations(lot: LotCreate):

    try:
        with open(BUYERS_FILE, "r", encoding="utf-8") as file:
            buyers = json.load(file)

    except (FileNotFoundError, json.JSONDecodeError):
        raise HTTPException(
            status_code=500,
            detail="Buyer data is currently unavailable."
        )

    recommendations = recommend_buyers(lot, buyers)

    if not recommendations:
        return {
            "status": "no_matches",
            "message": "No suitable buyers found for this crop lot.",
            "recommendations": [],
            "total_matches": 0
        }

    return {
        "status": "success",
        "crop": lot.crop,
        "quantity_kg": lot.quantity_kg,
        "recommended_buyer": recommendations[0]["buyer_name"],
        "expected_net_return": recommendations[0]["net_return"],
        "recommendations": recommendations,
        "total_matches": len(recommendations)
    }