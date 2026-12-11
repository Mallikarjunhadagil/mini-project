"""Crop yield and revenue estimator.

How it works (be honest about it):
  1. Start from a TYPICAL Indian average yield per hectare for the crop, with a normal low-high range.
  2. Adjust it for irrigation, fertiliser level and soil type (simple, explainable multipliers).
  3. If the farmer gives soil/weather numbers, compare each with the range the crop-recommendation model learnt for
     that crop (from the Kaggle crop dataset) and scale the estimate by how many of the 7 conditions are ideal.
  4. Multiply by land area and by a price per quintal (live mandi price when available, or the farmer's own).
This is an ESTIMATE from typical figures, not a model trained on yield records, and it is never a guarantee.
"""
from services import crop as crop_service

HA_PER = {"acre": 0.404686, "hectare": 1.0, "guntha": 0.010117}   # 40 guntha = 1 acre

# crop: (low, typical, good) yield in kg per hectare, unit, market search word. Approximate national averages.
BASE = {
    "rice": (2000, 3000, 5000, "kg", "paddy"), "maize": (2000, 3000, 6000, "kg", "maize"),
    "chickpea": (700, 1000, 1800, "kg", "bengal gram"), "kidneybeans": (800, 1000, 2000, "kg", "rajma"),
    "pigeonpeas": (600, 800, 1500, "kg", "arhar"), "mothbeans": (300, 450, 800, "kg", "moth"),
    "mungbean": (400, 550, 1000, "kg", "green gram"), "blackgram": (400, 600, 1000, "kg", "black gram"),
    "lentil": (600, 900, 1400, "kg", "masur"), "pomegranate": (8000, 12000, 20000, "kg", "pomegranate"),
    "banana": (25000, 35000, 60000, "kg", "banana"), "mango": (5000, 8000, 15000, "kg", "mango"),
    "grapes": (15000, 20000, 30000, "kg", "grapes"), "watermelon": (15000, 25000, 40000, "kg", "water melon"),
    "muskmelon": (10000, 15000, 25000, "kg", "musk melon"), "apple": (5000, 8000, 15000, "kg", "apple"),
    "orange": (6000, 10000, 20000, "kg", "orange"), "papaya": (30000, 40000, 70000, "kg", "papaya"),
    "coconut": (5000, 8000, 12000, "nuts", ""), "cotton": (1200, 1800, 2800, "kg", "cotton"),
    "jute": (2000, 2500, 3200, "kg", "jute"), "coffee": (500, 800, 1500, "kg", "coffee"),
}
IRRIGATION = {"rainfed": ("Rain-fed (no irrigation)", 0.82), "canal": ("Canal / borewell / tank", 1.0), "drip": ("Drip / sprinkler", 1.08)}
FERTILISER = {"low": ("Low (little or none)", 0.82), "medium": ("Medium (recommended dose)", 1.0), "high": ("High (full recommended + organic)", 1.08)}


def crops():
    return sorted(BASE)


def to_hectares(area, unit):
    return area * HA_PER[unit]


def estimate(crop, area, unit, soil, irrigation, fertiliser, conditions=None, price=None):
    """Return a dict with yield (low/expected/high), revenue and the reasons. Raises ValueError on bad input."""
    if crop not in BASE:
        raise ValueError("Choose a crop from the list.")
    if unit not in HA_PER:
        raise ValueError("Choose acre, hectare or guntha.")
    if not area or area <= 0 or area > 100000:
        raise ValueError("Enter a land area greater than zero.")
    if irrigation not in IRRIGATION or fertiliser not in FERTILISER:
        raise ValueError("Choose the irrigation and fertiliser level.")
    low, typ, good, ykind, _ = BASE[crop]
    ha = to_hectares(area, unit)

    factors = [("Irrigation: " + IRRIGATION[irrigation][0], IRRIGATION[irrigation][1]),
               ("Fertiliser: " + FERTILISER[fertiliser][0], FERTILISER[fertiliser][1])]
    suits = crop_service.SOIL_SUITS.get(soil or "")
    if suits:
        factors.append((f"Soil: {soil} is {'a traditional match' if crop in suits else 'not a traditional match'} for {crop}",
                        1.04 if crop in suits else 0.94))
    rows, ideal = None, None
    if conditions:
        art = crop_service.load()
        rows, ideal = crop_service._explain(art, crop, conditions)
        n = len(rows)
        f = round(0.75 + 0.35 * ideal / n, 3)
        factors.append((f"Soil and weather: {ideal} of {n} readings are in the ideal range for {crop}", f))
    adj = 1.0
    for _, f in factors:
        adj *= f

    exp_kg, lo_kg, hi_kg = (round(v * ha * adj) for v in (typ, low, good))
    out = {"crop": crop, "unit": ykind, "hectares": round(ha, 3), "adjustment": round(adj, 3), "factors": factors,
           "expected": exp_kg, "low": lo_kg, "high": hi_kg, "conditions": rows, "ideal": ideal,
           "per_hectare_typical": typ, "revenue": None}
    if price and price > 0:
        # price: Rs per quintal (100 kg) for crops sold by weight, Rs per nut for coconut
        mult = 1 if ykind == "nuts" else 0.01
        out["revenue"] = {"low": round(lo_kg * mult * price), "expected": round(exp_kg * mult * price),
                          "high": round(hi_kg * mult * price), "price": price,
                          "price_unit": "per nut" if ykind == "nuts" else "per quintal"}
    return out


def market_price(db, crop):
    """(average modal price in Rs/quintal, 'live'|'sample', note) from the market service, or (None, None, reason)."""
    word = BASE.get(crop, ("", "", "", "", ""))[4]
    if not word:
        return None, None, "Enter your own selling price per nut."
    try:
        from services import market
        res = market.get_prices(db, q=word, limit=200)
    except Exception:   # noqa: BLE001
        return None, None, "Market prices could not be loaded; enter your own price."
    vals = [r["modal_price"] for r in res["records"] if r.get("modal_price")]
    if not vals:
        return None, None, "No market price found for this crop; enter your own price."
    return round(sum(vals) / len(vals)), res["mode"], f"Average of {len(vals)} market prices ({res['source']})"
