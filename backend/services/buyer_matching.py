def match_buyers(lot, buyers):
    matched_buyers = []

    for buyer in buyers:

        # 1. Check crop compatibility
        if buyer["crop"].lower() != lot.crop.lower():
            continue

        # 2. Check quantity
        if not (
            buyer["min_quantity_kg"]
            <= lot.quantity_kg
            <= buyer["max_quantity_kg"]
        ):
            continue

        # 3. Check product grade
        if lot.grade not in buyer["accepted_grades"]:
            continue

        # 4. Check delivery deadline
        if lot.delivery_deadline_hours > buyer["max_delivery_hours"]:
            continue

        matched_buyers.append({
            **buyer,
            "match_reason": (
                "Crop, quantity, grade, and delivery requirements satisfied."
            )
        })

    return matched_buyers