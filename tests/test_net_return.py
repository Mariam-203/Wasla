from backend.services.net_return import calculate_net_return


result = calculate_net_return(
    quantity_kg=1000,
    price_per_kg=12.5,
    distance_km=5,
    transport_cost_per_km=3,
    handling_cost=100,
    loss_rate=0.05
)

print("\n=== WASLA NET RETURN ANALYSIS ===")

for key, value in result.items():
    print(f"{key}: {value} EGP")