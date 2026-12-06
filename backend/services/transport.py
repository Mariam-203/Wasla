def calculate_transport_cost(
    distance_km,
    cost_per_km=3
):
    if distance_km < 0:
        raise ValueError("Distance cannot be negative")

    if cost_per_km < 0:
        raise ValueError("Cost per km cannot be negative")

    return round(distance_km * cost_per_km, 2)