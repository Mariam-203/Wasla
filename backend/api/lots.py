import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.schemas.lot import LotCreate
from backend.services.lot_storage import create_lot, load_lots
from backend.services.decision_engine import recommend_buyers


router = APIRouter()

BASE_DIR = Path(__file__).resolve().parents[2]
BUYERS_FILE = BASE_DIR / "data" / "sample" / "buyers.json"

@router.get("/lots")
def get_all_lots():
    try:
        lots = load_lots()

    except (OSError, ValueError):
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve crop lots."
        )

    return {
        "status": "success",
        "total_lots": len(lots),
        "lots": lots
    }

@router.post("/lots")
def register_lot(lot: LotCreate):
    try:
        new_lot = create_lot(lot)

        return {
            "status": "success",
            "message": "Crop lot registered successfully.",
            "lot": new_lot
        }

    except (OSError, ValueError):
        raise HTTPException(
            status_code=500,
            detail="Failed to save crop lot."
        )


@router.get("/lots/{lot_id}")
def get_lot(lot_id: str):
    try:
        lots = load_lots()

    except (OSError, ValueError):
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve crop lots."
        )

    for lot in lots:
        if lot["lot_id"] == lot_id:
            return {
                "status": "success",
                "lot": lot
            }

    raise HTTPException(
        status_code=404,
        detail="Crop lot not found."
    )


@router.get("/lots/{lot_id}/recommendations")
def get_lot_recommendations(lot_id: str):

    try:
        lots = load_lots()

        with open(BUYERS_FILE, "r", encoding="utf-8") as file:
            buyers = json.load(file)

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=500,
            detail="Required data is currently unavailable."
        )

    lot_data = next(
        (item for item in lots if item["lot_id"] == lot_id),
        None
    )

    if lot_data is None:
        raise HTTPException(
            status_code=404,
            detail="Crop lot not found."
        )

    lot = LotCreate.model_validate(lot_data)

    recommendations = recommend_buyers(lot, buyers)

    if not recommendations:
        return {
            "status": "no_matches",
            "lot_id": lot_id,
            "message": "No suitable buyers found for this crop lot.",
            "recommendations": [],
            "total_matches": 0
        }

    return {
        "status": "success",
        "lot_id": lot_id,
        "crop": lot.crop,
        "quantity_kg": lot.quantity_kg,
        "recommended_buyer": recommendations[0]["buyer_name"],
        "expected_net_return": recommendations[0]["net_return"],
        "recommendations": recommendations,
        "total_matches": len(recommendations)
    }