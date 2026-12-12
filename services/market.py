"""Live mandi prices from Agmarknet via the data.gov.in open API.

Resource: "Current Daily Price of Various Commodities from Various Markets (Mandi)".
Prices are in Rs per quintal. Needs DATA_GOV_API_KEY (free). Without it, or when the
live request fails, clearly-labelled SAMPLE data is returned instead.

The API only returns the latest update, so each live record is saved in the
`price_snapshots` table. The "change" column compares today's price with the most
recent earlier update we stored for the same crop and market.
"""
import json
import logging
import shutil
import subprocess
import time
from datetime import datetime
from urllib.parse import urlencode

import requests

import config

log = logging.getLogger(__name__)

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
TIMEOUT = 25      # per request
FIRST_TRY = 8     # seconds to wait for Python's own request before switching to curl
# Spelled the way Agmarknet spells them, so the State filter always lists everything, not just the states in the
# first batch of records that happened to download.
INDIAN_STATES = [
    "Andaman and Nicobar", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh", "Chattisgarh",
    "Dadra and Nagar Haveli", "Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh",
    "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep", "Madhya Pradesh", "Maharashtra",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Pondicherry", "Punjab", "Rajasthan", "Sikkim",
    "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttrakhand", "West Bengal",
]
PAGE_LIMIT = 1200   # most records one unfiltered download returns
CACHE_SECONDS = 600
_cache = {}

CATEGORIES = {
    "Cereals": ["rice", "paddy", "wheat", "maize", "jowar", "sorghum", "bajra", "ragi", "barley", "millet"],
    "Pulses": ["gram", "tur", "arhar", "moong", "green gram", "urad", "black gram", "lentil", "masoor", "peas", "beans", "cowpea"],
    "Oilseeds": ["groundnut", "soyabean", "soybean", "mustard", "sunflower", "sesamum", "sesame", "castor", "linseed", "copra", "niger"],
    "Vegetables": ["tomato", "potato", "onion", "brinjal", "cabbage", "cauliflower", "okra", "bhindi", "carrot", "capsicum",
                   "cucumber", "pumpkin", "bottle gourd", "bitter gourd", "ridge gourd", "radish", "beetroot", "spinach", "garlic", "ginger", "green chilli"],
    "Fruits": ["banana", "mango", "apple", "orange", "grapes", "papaya", "pomegranate", "watermelon", "guava", "lemon", "pineapple", "coconut"],
    "Spices": ["chilli", "turmeric", "coriander", "cumin", "pepper", "cardamom", "clove", "fenugreek"],
    "Fibre & Cash crops": ["cotton", "jute", "sugarcane", "tobacco", "coffee", "tea", "rubber", "arecanut"],
}


def is_configured():
    return bool(config.DATA_GOV_API_KEY) and not config.DEMO_MODE


def status():
    if config.DEMO_MODE:
        return {"mode": "demo", "reason": "DEMO_MODE is on"}
    if not config.DATA_GOV_API_KEY:
        return {"mode": "demo", "reason": "No DATA_GOV_API_KEY in .env"}
    return {"mode": "live", "reason": ""}


def _error_chain(exc):
    """Class names only (for the server log), e.g. 'ConnectionError > MaxRetryError > NewConnectionError'.
    Never str(exc): request errors contain the URL and the API key."""
    names, seen = [], set()
    cur = exc
    while cur is not None and id(cur) not in seen and len(names) < 6:
        seen.add(id(cur))
        names.append(type(cur).__name__)
        if isinstance(cur, requests.HTTPError) and cur.response is not None:
            names.append(f"HTTP{cur.response.status_code}")
        nxt = getattr(cur, "reason", None) or (cur.args[0] if cur.args and isinstance(cur.args[0], BaseException) else None) \
            or cur.__cause__ or cur.__context__
        cur = nxt if isinstance(nxt, BaseException) else None
    return " > ".join(names)


def _safe_error(exc):
    """Short, user-facing reason. Never include str(exc): request errors contain the URL and API key."""
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        code = exc.response.status_code
        if code in (401, 403):
            return "data.gov.in rejected the API key"
        return f"data.gov.in answered with error {code}"
    if isinstance(exc, requests.Timeout):
        return "data.gov.in took too long to answer"
    if isinstance(exc, requests.RequestException):
        return "could not reach data.gov.in"
    if isinstance(exc, RuntimeError):
        return str(exc)[:120]  # raised by us with a message from the API body, never a URL
    return "unexpected response from data.gov.in"


def categorize(commodity):
    c = commodity.lower()
    for cat, words in CATEGORIES.items():
        if any(w in c for w in words):
            return cat
    return "Others"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _iso_date(s):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except (TypeError, ValueError):
            continue
    return None


_use_curl = False


def _curl_json(params):
    """Same request through the system's curl. data.gov.in answers curl and PowerShell but blocks or stalls
    Python's own HTTPS connection on some networks. The API key goes in on stdin, not on the command line."""
    exe = shutil.which("curl")
    if not exe:
        raise requests.ConnectionError("curl is not installed")
    config_text = 'globoff\nurl = "%s?%s"\nwrite-out = "\\n%%{http_code}"\n' % (URL, urlencode(params))
    try:
        out = subprocess.run([exe, "-sS", "-m", str(TIMEOUT), "-K", "-"], input=config_text, capture_output=True,
                             text=True, encoding="utf-8", timeout=TIMEOUT + 10)
    except subprocess.TimeoutExpired:
        raise requests.Timeout("curl timed out") from None
    body, _, code = (out.stdout or "").rpartition("\n")
    if out.returncode != 0 or not code.strip().isdigit():
        raise requests.ConnectionError("curl failed")
    code = int(code)
    if code in (401, 403):
        raise RuntimeError("data.gov.in rejected the API key")
    if code != 200:
        raise RuntimeError(f"data.gov.in answered with error {code}")
    return json.loads(body)


def _get_json(params):
    """Try the normal request briefly; if it is blocked or stalls, use curl (and keep using it)."""
    global _use_curl
    if not _use_curl:
        try:
            r = requests.get(URL, params=params, timeout=FIRST_TRY)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 401:
                raise
            try:
                data = _curl_json(params)
            except requests.RequestException:
                raise exc
            _use_curl = True
            return data
    return _curl_json(params)



def _fetch_live(state=None, commodity=None, page_size=100, max_pages=12):
    """Download the latest daily prices (up to 1200 records, in small pages because data.gov.in is slow with big ones) and cache them for 10 minutes."""
    base = {"api-key": config.DATA_GOV_API_KEY, "format": "json", "limit": page_size}
    if state:
        base["filters[state]"] = state
    if commodity:
        base["filters[commodity]"] = commodity
    key = tuple(sorted((k, v) for k, v in base.items() if k != "api-key"))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]

    records, offset = [], 0
    for page in range(max_pages):
        try:
            payload = _get_json(dict(base, offset=offset))
            if payload.get("status") == "error" or "records" not in payload:
                raise RuntimeError(str(payload.get("message", "unexpected response from data.gov.in")))
        except Exception:
            if records:          # a later page was slow: keep what we already have
                break
            if hit:              # fall back to the last good download
                return hit[1]
            raise
        batch = payload["records"]
        records.extend(batch)
        offset += len(batch)
        try:
            total = int(payload.get("total") or 0)
        except (TypeError, ValueError):
            total = 0
        if not batch or offset >= total:
            break
    _cache[key] = (time.time(), records)
    return records


def _store_and_compare(db, records):
    rows = []
    for rec in records:
        date = _iso_date(rec.get("arrival_date"))
        modal = _num(rec.get("modal_price"))
        if not date or modal is None:
            continue
        rows.append({
            "commodity": (rec.get("commodity") or "").strip(),
            "variety": (rec.get("variety") or "").strip(),
            "state": (rec.get("state") or "").strip(),
            "district": (rec.get("district") or "").strip(),
            "market": (rec.get("market") or "").strip(),
            "arrival_date": date,
            "min_price": _num(rec.get("min_price")),
            "max_price": _num(rec.get("max_price")),
            "modal_price": modal,
        })

    db.executemany(
        """INSERT OR IGNORE INTO price_snapshots
           (commodity, variety, state, district, market, arrival_date, min_price, max_price, modal_price)
           VALUES (:commodity, :variety, :state, :district, :market, :arrival_date, :min_price, :max_price, :modal_price)""",
        rows)
    db.commit()

    for row in rows:
        prev = db.execute(
            """SELECT modal_price, arrival_date FROM price_snapshots
               WHERE commodity=? AND variety=? AND market=? AND arrival_date < ?
               ORDER BY arrival_date DESC LIMIT 1""",
            (row["commodity"], row["variety"], row["market"], row["arrival_date"])).fetchone()
        if prev and prev["modal_price"]:
            diff = row["modal_price"] - prev["modal_price"]
            row["prev_price"] = prev["modal_price"]
            row["prev_date"] = prev["arrival_date"]
            row["change"] = round(diff, 2)
            row["change_pct"] = round(diff / prev["modal_price"] * 100, 2)
        else:
            row["prev_price"] = row["prev_date"] = row["change"] = row["change_pct"] = None
        row["category"] = categorize(row["commodity"])
    return rows


def get_prices(db, q="", category="", state="", market="", limit=300):
    mode, notice, rows, partial, state_note = "live", None, [], False, None

    if not is_configured():
        mode = "demo"
        why = "DEMO_MODE is on" if config.DEMO_MODE else "No DATA_GOV_API_KEY is configured"
        notice = f"{why}, so these are SAMPLE prices for demonstration only."
        rows = _sample_rows()
    else:
        try:
            try:
                records = _fetch_live(state=state or None)
            except Exception:
                if not state:
                    raise
                records = []          # the state filter was refused: fall back below
            if state and not any((r.get("state") or "").strip().lower() == state.lower() for r in records):
                # state filter gave nothing: look for the state inside the general download instead
                records = _fetch_live()
                if not any((r.get("state") or "").strip().lower() == state.lower() for r in records):
                    state_note = f"No prices for {state} were found in the latest Agmarknet update."
            partial = not state and len(records) >= PAGE_LIMIT
            if q.strip():
                # the unfiltered download is only a slice of the country, so ask the API for this crop directly
                seen = {json.dumps(r, sort_keys=True) for r in records}
                for name in {q.strip().title(), q.strip().capitalize()}:
                    try:
                        for r in _fetch_live(state=state or None, commodity=name):
                            k = json.dumps(r, sort_keys=True)
                            if k not in seen:
                                seen.add(k)
                                records.append(r)
                    except Exception:
                        pass
                partial = False
            rows = _store_and_compare(db, records)
        except Exception as exc:  # network, bad key, API outage ...
            mode = "demo"
            log.warning("data.gov.in live fetch failed: %s", _error_chain(exc))
            notice = f"Live prices could not be fetched ({_safe_error(exc)}). Showing SAMPLE prices for demonstration only."
            rows = _sample_rows()

    all_states = sorted(set(INDIAN_STATES) | {r["state"] for r in rows if r["state"]}) if mode == "live" else sorted({r["state"] for r in rows if r["state"]})
    all_markets = sorted({r["market"] for r in rows if r["market"]})

    ql = q.strip().lower()
    out = []
    for r in rows:
        if ql and ql not in r["commodity"].lower() and ql not in r["variety"].lower():
            continue
        if category and r["category"] != category:
            continue
        if state and r["state"].lower() != state.lower():
            continue
        if market and r["market"].lower() != market.lower():
            continue
        out.append(r)
    out.sort(key=lambda r: (r["commodity"], r["market"]))

    dates = [r["arrival_date"] for r in rows]
    return {
        "mode": mode,
        "notice": notice,
        "source": "Agmarknet via data.gov.in" if mode == "live" else "Sample data",
        "unit": "Rs per quintal",
        "latest_market_date": max(dates) if dates else None,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "partial": partial,
        "state_note": state_note,
        "total": len(out),
        "records": out[:limit],
        "states": all_states,
        "markets": all_markets,
        "categories": list(CATEGORIES.keys()) + ["Others"],
    }


def _sample_rows():
    today = datetime.now().date().isoformat()
    s = [  # commodity, variety, state, district, market, min, max, modal, previous modal
        ("Tomato", "Local", "Karnataka", "Kolar", "Kolar", 1800, 2600, 2200, 2050),
        ("Onion", "Red", "Karnataka", "Bangalore", "Bangalore", 1900, 2800, 2400, 2500),
        ("Potato", "Jyoti", "Karnataka", "Hassan", "Hassan", 1700, 2300, 2000, 1950),
        ("Rice", "Sona Masuri", "Karnataka", "Mandya", "Mandya", 3200, 3900, 3600, 3600),
        ("Maize", "Hybrid", "Karnataka", "Davangere", "Davangere", 2050, 2350, 2200, 2150),
        ("Wheat", "Lokwan", "Madhya Pradesh", "Indore", "Indore", 2400, 2750, 2600, 2580),
        ("Groundnut", "Bold", "Gujarat", "Rajkot", "Rajkot", 5600, 6500, 6100, 6250),
        ("Cotton", "H-4", "Maharashtra", "Nagpur", "Nagpur", 6800, 7400, 7100, 7000),
        ("Banana", "Robusta", "Tamil Nadu", "Theni", "Theni", 1800, 2600, 2300, 2100),
        ("Green Chilli", "Local", "Andhra Pradesh", "Guntur", "Guntur", 3500, 5200, 4400, 4700),
        ("Turmeric", "Finger", "Telangana", "Nizamabad", "Nizamabad", 11000, 13200, 12100, 11800),
        ("Tur (Arhar)", "Local", "Karnataka", "Kalaburagi", "Kalaburagi", 6800, 7700, 7300, 7300),
    ]
    rows = []
    for c, v, st, d, m, lo, hi, modal, prev in s:
        diff = modal - prev
        rows.append({
            "commodity": c, "variety": v, "state": st, "district": d, "market": m,
            "arrival_date": today, "min_price": lo, "max_price": hi, "modal_price": modal,
            "prev_price": prev, "prev_date": None, "change": diff,
            "change_pct": round(diff / prev * 100, 2), "category": categorize(c),
        })
    return rows
