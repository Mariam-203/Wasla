import json
from pathlib import Path
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parents[2]
LOTS_FILE = BASE_DIR / "data" / "sample" / "lots.json"


def load_lots():
    with open(LOTS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_lots(lots):
    with open(LOTS_FILE, "w", encoding="utf-8") as file:
        json.dump(lots, file, indent=4, ensure_ascii=False)


def create_lot(lot):
    lots = load_lots()

    lot_data = lot.model_dump(mode="json")

    lot_data["lot_id"] = f"LOT-{uuid4().hex[:8].upper()}"

    lots.append(lot_data)

    save_lots(lots)

    return lot_data