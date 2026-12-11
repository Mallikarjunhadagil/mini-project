"""Crop calendar: general sowing-to-harvest schedule for each crop. Typical guidance for South India - local variety,
season and weather change the real dates, so check with your local Krishi Vigyan Kendra / agriculture officer."""
from datetime import date, timedelta

# crop: (season, usual sowing/planting months, days to first harvest, irrigation every N days, perennial?)
CROPS = {
    "rice": ("Kharif (also Rabi)", "Jun-Jul (Kharif), Nov-Dec (Rabi)", 120, 5, False),
    "maize": ("Kharif / Rabi", "Jun-Jul, Oct-Nov", 100, 10, False),
    "chickpea": ("Rabi", "Oct-Nov", 100, 20, False), "kidneybeans": ("Kharif / Rabi", "Jun-Jul, Oct", 90, 10, False),
    "pigeonpeas": ("Kharif", "Jun-Jul", 160, 25, False), "mothbeans": ("Kharif", "Jun-Jul", 75, 20, False),
    "mungbean": ("Kharif / Zaid", "Jun-Jul, Feb-Mar", 65, 12, False), "blackgram": ("Kharif / Rabi", "Jun-Jul, Sep-Oct", 75, 12, False),
    "lentil": ("Rabi", "Oct-Nov", 110, 25, False), "cotton": ("Kharif", "Jun-Jul", 170, 12, False),
    "jute": ("Kharif", "Mar-May", 120, 10, False), "watermelon": ("Zaid", "Jan-Mar", 90, 6, False),
    "muskmelon": ("Zaid", "Jan-Mar", 85, 6, False),
    "banana": ("Perennial", "Jun-Aug or Feb-Mar", 300, 4, True), "mango": ("Perennial", "Jul-Aug (planting)", 1460, 15, True),
    "grapes": ("Perennial", "Oct-Mar (pruning cycles)", 150, 7, True), "pomegranate": ("Perennial", "Jul-Aug or Feb-Mar", 540, 5, True),
    "papaya": ("Perennial", "Jun-Jul or Oct-Nov", 270, 6, True), "apple": ("Perennial (cool hills)", "Dec-Feb (planting)", 1460, 15, True),
    "orange": ("Perennial", "Jul-Aug (planting)", 1460, 12, True), "coconut": ("Perennial", "Jun-Dec (planting)", 2190, 7, True),
    "coffee": ("Perennial", "Jun-Jul (planting)", 1095, 10, True),
}


def crops():
    return sorted(CROPS)


def build(crop, start):
    """List of {date, title, detail, kind} for a crop starting on `start` (a date)."""
    season, months, dur, irr, perennial = CROPS[crop]
    d = lambda n: start + timedelta(days=n)   # noqa: E731
    t = []
    add = lambda n, title, detail="", kind="task": t.append({"date": d(n), "title": title, "detail": detail, "kind": kind})   # noqa: E731
    add(-7, "Prepare the land", "Plough, level and remove weeds and old residue. Add well-rotted farmyard manure.")
    add(0, "Sow / plant" if not perennial else "Plant", f"Usual season: {months}. Use healthy seed or seedlings and treat seed against disease where advised.", "key")
    add(0, "Basal fertiliser", "Apply phosphorus and potash (and a part of nitrogen) at sowing, as per your soil test.")
    add(min(5, irr), "First irrigation", f"Then water about every {irr} days depending on soil and rain.")
    add(20, "First weeding", "Remove weeds early; they compete for water and nutrients.")
    add(int(dur * 0.3), "Top-dress nitrogen", "Apply the first top-dressing of nitrogen fertiliser; irrigate lightly after.")
    add(int(dur * 0.5), "Scout for pests and disease", "Walk the field weekly. Use the Disease Detection page on any spotted leaves.")
    if not perennial:
        add(int(dur * 0.6), "Second top-dressing / flowering care", "Keep soil moist during flowering; avoid water stress.")
        add(dur - 14, "Stop irrigation soon", "Reduce water as the crop matures so it dries evenly.")
    add(dur - 7, "Plan harvest and selling", "Check weather, arrange labour and storage, and check mandi prices (Price Alerts page).")
    add(dur, "Harvest time (approximate)" if not perennial else "First harvest (approximate)",
        "Harvest when the crop shows maturity signs; dry and grade the produce before selling.", "key")
    if perennial:
        add(dur + 30, "After harvest: prune and feed", "Prune dead wood, apply manure and fertiliser, and irrigate.")
    t.sort(key=lambda x: x["date"])
    return {"crop": crop, "season": season, "months": months, "duration": dur, "perennial": perennial, "tasks": t}
