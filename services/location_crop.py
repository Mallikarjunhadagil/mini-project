"""Location-based crop advice for farmers who do not know their NPK values.

1. Find the farmer's place and district (GPS or typed name).
2. First priority: the crop(s) most grown in that district.
3. Then: other crops that suit the soil, water the farmer has, rainfall class and the current sowing season.
Nearby rivers, canals and dams come from OpenStreetMap (Overpass); the map is a Google Maps view of the same point.
"""
import csv
import math
import os
from datetime import date

import requests

from data.crop_profiles import PROFILES
from data.karnataka_districts import ALIASES, DISTRICTS, RANK
from services import weather

OVERPASS = "https://overpass-api.de/api/interpreter"
CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "district_crops.csv")
SYNONYMS = {"toor": ("tur", "arhar", "pigeon"), "jowar": ("jowar", "sorghum"), "paddy": ("paddy", "rice"), "bengal_gram": ("gram", "chickpea", "chana"),
            "green_gram": ("moong", "green gram"), "black_gram": ("urad", "black gram"), "ragi": ("ragi", "finger"), "groundnut": ("groundnut", "peanut"),
            "cotton": ("cotton",), "maize": ("maize", "corn"), "sugarcane": ("sugarcane",), "sunflower": ("sunflower",), "soybean": ("soybean", "soyabean"),
            "bajra": ("bajra", "pearl"), "wheat": ("wheat",), "onion": ("onion",), "coconut": ("coconut",), "areca": ("arecanut", "areca"), "coffee": ("coffee",)}


class LocationError(Exception):
    pass


def maps_urls(lat, lon):
    return {"embed": f"https://www.google.com/maps?q={lat:.5f},{lon:.5f}&z=13&output=embed",
            "open": f"https://www.google.com/maps/search/?api=1&query={lat:.5f},{lon:.5f}"}


def match_district(*names):
    """Karnataka district for any of the given names (handles 'Kalaburagi District', old names like Gulbarga)."""
    for n in names:
        if not n:
            continue
        s = n.lower().replace("district", "").replace("taluk", "").strip(" ,")
        for d in DISTRICTS:
            if d.lower() == s:
                return d
        if s in ALIASES:
            return ALIASES[s]
    return None


def reverse(lat, lon):
    try:
        r = requests.get(weather.NOMINATIM, params={"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 10, "addressdetails": 1,
                                                    "accept-language": "en"}, headers={"User-Agent": weather.USER_AGENT}, timeout=8)
        addr = r.json().get("address", {}) if r.ok else {}
    except (requests.RequestException, ValueError):
        addr = {}
    place = next((addr[k] for k in ("village", "town", "city", "hamlet", "suburb") if addr.get(k)), "")
    district_raw = addr.get("state_district") or addr.get("county") or ""
    state = addr.get("state", "")
    district = match_district(district_raw, addr.get("city"), place) if (not state or state == "Karnataka") else None
    return {"lat": lat, "lon": lon, "place": place, "district_raw": district_raw.replace(" District", ""), "state": state,
            "district": district, "name": ", ".join(dict.fromkeys(p for p in (place, district_raw.replace(" District", ""), state) if p)) or f"{lat:.3f}, {lon:.3f}"}


def geocode(q):
    try:
        r = requests.get(weather.OM_GEOCODE, params={"name": q.split(",")[0].strip(), "count": 5, "language": "en", "format": "json"},
                         headers={"User-Agent": weather.USER_AGENT}, timeout=8)
        results = (r.json().get("results") or []) if r.ok else []
    except (requests.RequestException, ValueError):
        results = []
    if not results:
        raise LocationError(f'Could not find "{q}". Try a nearby town, or pick your district from the list.')
    g = next((x for x in results if x.get("country_code") == "IN"), results[0])
    district = match_district(g.get("admin2"), g.get("name"))
    return {"lat": g["latitude"], "lon": g["longitude"], "place": g.get("name", ""), "district_raw": g.get("admin2", ""),
            "state": g.get("admin1", ""), "district": district,
            "name": ", ".join(dict.fromkeys(p for p in (g.get("name"), g.get("admin2"), g.get("admin1")) if p))}


def _hav(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def water_features(lat, lon, radius_m=5000):
    """Rivers, canals, dams and lakes/reservoirs within about radius_m (OpenStreetMap). Raises LocationError if unreachable."""
    around = f"(around:{radius_m},{lat},{lon})"
    q = f"""[out:json][timeout:15];(
      way{around}[waterway~"^(river|canal)$"]; way{around}[waterway=dam]; way{around}[natural=water][name];
      way{around}[water~"^(reservoir|lake|pond)$"][name]; relation{around}[natural=water][name]; relation{around}[water~"^(reservoir|lake)$"];
    );out tags center 60;"""
    try:
        r = requests.post(OVERPASS, data={"data": q}, headers={"User-Agent": weather.USER_AGENT}, timeout=20)
        r.raise_for_status()
        elements = r.json().get("elements", [])
    except (requests.RequestException, ValueError) as exc:
        raise LocationError("Nearby water bodies could not be checked right now.") from exc
    return parse_water(elements, lat, lon)


def parse_water(elements, lat, lon):
    best = {}
    for e in elements:
        t = e.get("tags", {})
        c = e.get("center") or {}
        if "lat" not in c:
            continue
        if t.get("waterway") == "river":
            kind = "River"
        elif t.get("waterway") == "canal":
            kind = "Canal"
        elif t.get("waterway") == "dam":
            kind = "Dam"
        elif t.get("water") == "reservoir":
            kind = "Reservoir"
        elif t.get("water") in ("lake", "pond") or t.get("natural") == "water":
            kind = "Lake / tank"
        else:
            continue
        name = t.get("name:en") or t.get("name") or ""
        km = round(_hav(lat, lon, c["lat"], c["lon"]), 1)
        key = (kind, name.lower() or f"unnamed{len(best)}")
        if key not in best or km < best[key]["km"]:
            best[key] = {"kind": kind, "name": name or f"(unnamed {kind.lower()})", "km": km}
    order = {"River": 0, "Canal": 1, "Dam": 2, "Reservoir": 3, "Lake / tank": 4}
    return sorted(best.values(), key=lambda x: (x["km"], order[x["kind"]]))[:8]


def _csv_ranking(district):
    """Crop ranking from data/district_crops.csv (State,District,Crop,Area) if the farmer/admin supplied one."""
    if not os.path.exists(CSV_PATH):
        return None
    totals = {}
    try:
        with open(CSV_PATH, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                if match_district(row.get("District")) != district:
                    continue
                name = (row.get("Crop") or "").lower()
                key = next((k for k, words in SYNONYMS.items() if any(w in name for w in words)), None)
                try:
                    totals[key] = totals.get(key, 0) + float(row.get("Area") or 0)
                except ValueError:
                    pass
    except OSError:
        return None
    totals.pop(None, None)
    return [k for k, _ in sorted(totals.items(), key=lambda kv: -kv[1])] or None


def _sow_info(key, month):
    label, months, *_ = PROFILES[key]
    return month in months


def recommend(district, soil=None, has_water=False, today=None, state=None):
    """Priority crops + other suitable crops. has_water: farmer has a well / borewell / canal water for the field."""
    today = today or date.today()
    month = today.month
    info = DISTRICTS.get(district)
    notes = []
    if info:
        dom_soil, rain, ranked = info
        ranked = _csv_ranking(district) or ranked
        source = "data/district_crops.csv" if _csv_ranking(district) else "built-in table of the crops commonly grown in each district"
    else:
        dom_soil, rain, ranked, source = None, "medium", [], None
        notes.append("Crop-trend data is available for Karnataka districts only, so below is a suitability list for your soil and water, not a local trend.")
    soil = soil or dom_soil or "Loamy"
    rain_rank = RANK[rain]

    def card(key, why):
        label, months, water, soils, rain_min, season, model_key, tip = PROFILES[key]
        return {"key": key, "name": label, "season": season, "water": ["low", "medium", "high"][water - 1], "tip": tip, "why": why,
                "sow_now": month in months, "model_crop": model_key}

    priority = []
    for i, key in enumerate(ranked[:3]):
        label, months, water, soils, rain_min, season, model_key, tip = PROFILES[key]
        c = card(key, "Most widely grown crop in " + district if i == 0 else "Also widely grown in " + district)
        warn = []
        if water == 3 and not has_water and rain_rank < 3:
            warn.append("needs assured irrigation - risky without a well, borewell or canal water")
        elif water == 2 and not has_water and rain_rank == 0:
            warn.append("needs some irrigation in dry spells")
        if not c["sow_now"]:
            warn.append(f"not the sowing time right now ({season})")
        c["warnings"] = warn
        priority.append(c)

    others = []
    for key, (label, months, water, soils, rain_min, season, model_key, tip) in PROFILES.items():
        if key in ranked[:3]:
            continue
        if key in ("coffee", "areca") and RANK[rain_min] > rain_rank:
            continue                       # climate crops: only where rainfall is high enough
        if water == 3 and not has_water and rain_rank < 3:
            continue
        if water == 2 and not has_water and rain_rank == 0:
            continue
        score, why = 0, []
        if soil in soils:
            score += 3
            why.append(f"suits {soil} soil")
        else:
            score -= 1
        if key in ranked:
            score += 1
            why.append(f"already grown in {district}")
        if month in months:
            score += 2
            why.append("good time to sow now")
        if water == 1:
            score += 1
            why.append("grows on rain alone")
        elif has_water:
            why.append("you have irrigation water for it")
        if score < 2:
            continue
        others.append((score, month in months, card(key, ("; ".join(why)[:1].upper() + "; ".join(why)[1:]) or "Suits your conditions")))
    others.sort(key=lambda x: (-x[0], not x[1], x[2]["name"]))
    return {"district": district, "state": state, "soil": soil, "rainfall_class": rain, "has_water": has_water, "source": source,
            "priority": priority, "others": [o[2] for o in others[:6]], "sow_now": [c["name"] for c in priority if c["sow_now"]],
            "notes": notes + (["These are general guidelines. Confirm variety and sowing dates with your local agriculture office (Raitha Samparka Kendra)."])}
