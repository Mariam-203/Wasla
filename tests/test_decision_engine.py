import json
from pathlib import Path
from datetime import date

from backend.schemas.lot import LotCreate
from backend.services.decision_engine import recommend_buyers


BASE_DIR = Path(__file__).resolve().parent.parent

with open(BASE_DIR / "data" / "sample" / "buyers.json", "r", encoding="utf-8") as file:
    buyers = json.load(file)


lot = LotCreate(
    quantity_kg=1000,
    grade="A",
    harvest_date=date.today(),
    delivery_deadline_hours=10
)

results = recommend_buyers(lot, buyers)

print("\n=== WASLA SMART DECISION ENGINE ===")

for index, buyer in enumerate(results, start=1):
    print(f"\nRank: {index}")
    print(f"Buyer: {buyer['buyer_name']}")
    print(f"Price: {buyer['price_per_kg']} EGP/kg")
    print(f"Transport: {buyer['transport_cost']} EGP")
    print(f"Net Return: {buyer['net_return']} EGP")

assert len(results) == 2
assert results[0]["net_return"] >= results[1]["net_return"]

print("\nAll tests passed!")