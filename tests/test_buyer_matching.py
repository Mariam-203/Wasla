import json
from pathlib import Path
from datetime import date

from backend.schemas.lot import LotCreate
from backend.services.buyer_matching import match_buyers


# Load sample buyers
BASE_DIR = Path(__file__).resolve().parent.parent

with open(BASE_DIR / "data" / "sample" / "buyers.json", "r") as file:
    buyers = json.load(file)


# Create a sample farmer lot
lot = LotCreate(
    quantity_kg=1000,
    grade="A",
    harvest_date=date.today(),
    delivery_deadline_hours=10
)


# Run matching engine
results = match_buyers(lot, buyers)


# Display results
print("\n=== WASLA BUYER MATCHING RESULTS ===")

for buyer in results:
    print(f"\nBuyer: {buyer['name']}")
    print(f"Price: {buyer['price_per_kg']} EGP/kg")
    print(f"Match: {buyer['match_reason']}")

print(f"\nTotal matched buyers: {len(results)}")