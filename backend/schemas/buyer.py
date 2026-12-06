from pydantic import BaseModel, Field


class Buyer(BaseModel):
    buyer_id: int
    name: str
    location: str
    crop: str = "Tomato"
    min_quantity_kg: float = Field(ge=0)
    max_quantity_kg: float = Field(gt=0)
    accepted_grades: list[str]
    price_per_kg: float = Field(gt=0)
    distance_km: float = Field(ge=0)
    max_delivery_hours: int = Field(gt=0)