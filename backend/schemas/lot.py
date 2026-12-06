from datetime import date
from pydantic import BaseModel, Field


class LotCreate(BaseModel):
    crop: str = "Tomato"
    quantity_kg: float = Field(gt=0)
    grade: str
    origin: str = "Beheira"
    destination: str = "El Obour Market"
    harvest_date: date
    delivery_deadline_hours: int = Field(gt=0)