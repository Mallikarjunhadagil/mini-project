"""Milk estimator and helpers. Typical litres per animal are hints for the farmer, not facts about their animals."""
TYPES = {   # label: (typical litres per animal per day - approximate range)
    "Cross-bred cow": (8, 12), "Local / indigenous cow": (2, 5), "Buffalo": (5, 8),
}
COST_CATEGORIES = ["Feed (concentrate)", "Fodder", "Medicine / vet", "Labour", "Electricity / water", "Other"]


def estimate(animals, litres_per_animal, lactation_days, fat, price, per_fat_point=False, feed_cost_per_animal_day=0.0, other_monthly=0.0):
    """Expected milk and money. price = Rs/litre, or Rs per litre per 1% fat when per_fat_point (then fat is required)."""
    if not 1 <= animals <= 1000:
        raise ValueError("Enter the number of milking animals (1 to 1000).")
    if not 0 < litres_per_animal <= 60:
        raise ValueError("Litres per animal per day should be between 0 and 60.")
    if not 30 <= lactation_days <= 366:
        raise ValueError("Milking days per year should be between 30 and 366.")
    if fat is not None and not 0 < fat <= 12:
        raise ValueError("Fat % should be between 0 and 12.")
    if per_fat_point and not fat:
        raise ValueError("Enter the fat % to price by fat.")
    if price is None or price <= 0:
        raise ValueError("Enter the price you get.")
    rate = price * fat if per_fat_point else price
    day = animals * litres_per_animal
    year_l = day * lactation_days
    month_l = year_l / 12
    cost_day = animals * (feed_cost_per_animal_day or 0)
    cost_year = cost_day * lactation_days + (other_monthly or 0) * 12
    rev_year = year_l * rate
    return {"rate": round(rate, 2), "litres_day": round(day, 1), "litres_month": round(month_l), "litres_year": round(year_l),
            "revenue_day": round(day * rate), "revenue_month": round(rev_year / 12), "revenue_year": round(rev_year),
            "cost_year": round(cost_year), "net_year": round(rev_year - cost_year), "net_month": round((rev_year - cost_year) / 12),
            "cost_per_litre": round(cost_year / year_l, 2) if year_l else 0, "profit_per_litre": round((rev_year - cost_year) / year_l, 2) if year_l else 0}


# ---------------------------------------------------------------- animals, reminders, feed
GESTATION_DAYS = {"Cross-bred cow": 283, "Local / indigenous cow": 283, "Buffalo": 310, "Other": 283}
ANIMAL_KINDS = list(TYPES) + ["Other"]
EVENT_KINDS = ["Vaccination", "Deworming", "Insemination (AI / natural)", "Pregnancy check", "Calving", "Treatment / vet visit", "Dry-off", "Other"]
DEFAULT_WEIGHT = {"Cross-bred cow": 400, "Local / indigenous cow": 300, "Buffalo": 450, "Other": 350}


def expected_calving(event_date, kind):
    from datetime import date, timedelta
    return (date.fromisoformat(event_date) + timedelta(days=GESTATION_DAYS.get(kind, 283))).isoformat()


def milk_drop(daily):
    """daily: [(date, litres)] oldest..newest. Compare the last 7 days with the 7 before; returns (percent_drop, last7, prev7) or None."""
    if len(daily) < 10:
        return None
    last, prev = daily[-7:], daily[-14:-7]
    if len(prev) < 3:
        return None
    a = sum(x[1] for x in last) / len(last)
    b = sum(x[1] for x in prev) / len(prev)
    if b <= 0:
        return None
    return round((b - a) / b * 100, 1), round(a, 1), round(b, 1)


def fodder_plan(animals, weight_kg, milk_l_per_animal, green_price, dry_price, conc_price):
    """Rule-of-thumb daily ration for one herd (general guideline, not a vet's diet):
    dry matter about 3% of body weight, split half green and half dry fodder (green fodder ~ 20% dry matter, straw ~ 90%);
    concentrate 1 kg for the animal's upkeep + 0.4 kg for every litre of milk."""
    if not 1 <= animals <= 1000 or not 100 <= weight_kg <= 900 or not 0 <= milk_l_per_animal <= 60:
        raise ValueError("Check the number of animals, the weight (100-900 kg) and the milk per day.")
    dm = weight_kg * 0.03
    green_dm, dry_dm = dm * 0.5, dm * 0.5       # the concentrate also supplies dry matter, so roughly half and half from fodder
    conc = 1.0 + 0.4 * milk_l_per_animal
    green = green_dm / 0.2 - 0                  # kg fresh green fodder
    dry = dry_dm / 0.9
    per = {"green": round(green, 1), "dry": round(dry, 1), "concentrate": round(conc, 1)}
    cost_animal = green * (green_price or 0) + dry * (dry_price or 0) + conc * (conc_price or 0)
    out = {"per_animal": per, "herd_day": {k: round(v * animals, 1) for k, v in per.items()},
           "herd_month": {k: round(v * animals * 30) for k, v in per.items()},
           "cost_day": round(cost_animal * animals), "cost_month": round(cost_animal * animals * 30)}
    herd_l = milk_l_per_animal * animals
    out["cost_per_litre"] = round(cost_animal * animals / herd_l, 2) if herd_l else None
    return out
