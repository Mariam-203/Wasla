from backend.services.buyer_matching import match_buyers
from backend.services.net_return import calculate_net_return


TRANSPORT_COST_PER_KM = 3
HANDLING_COST = 100
LOSS_RATE = 0.05


def recommend_buyers(lot, buyers):
    matched_buyers = match_buyers(lot, buyers)

    recommendations = []

    for buyer in matched_buyers:
        financials = calculate_net_return(
            quantity_kg=lot.quantity_kg,
            price_per_kg=buyer["price_per_kg"],
            distance_km=buyer["distance_km"],
            transport_cost_per_km=TRANSPORT_COST_PER_KM,
            handling_cost=HANDLING_COST,
            loss_rate=LOSS_RATE
        )

        recommendations.append({
            "buyer_id": buyer["buyer_id"],
            "buyer_name": buyer["name"],
            "location": buyer["location"],
            "match_reason": buyer["match_reason"],
            "price_per_kg": buyer["price_per_kg"],
            "distance_km": buyer["distance_km"],
            **financials
        })

    recommendations.sort(
        key=lambda item: item["net_return"],
        reverse=True
    )

    return recommendations[:3]