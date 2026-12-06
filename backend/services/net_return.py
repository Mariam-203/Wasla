def calculate_net_return(
    quantity_kg,
    price_per_kg,
    distance_km,
    transport_cost_per_km,
    handling_cost,
    loss_rate
):
    gross_revenue = quantity_kg * price_per_kg

    transport_cost = distance_km * transport_cost_per_km

    expected_loss_cost = gross_revenue * loss_rate

    net_return = (
        gross_revenue
        - transport_cost
        - handling_cost
        - expected_loss_cost
    )

    return {
        "gross_revenue": round(gross_revenue, 2),
        "transport_cost": round(transport_cost, 2),
        "handling_cost": round(handling_cost, 2),
        "expected_loss_cost": round(expected_loss_cost, 2),
        "net_return": round(net_return, 2)
    }