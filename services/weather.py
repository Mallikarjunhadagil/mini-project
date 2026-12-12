"""Weather for farmers: current conditions, 5-day forecast and farming alerts.

Providers (chosen automatically):
  * OpenWeatherMap - used when OPENWEATHER_API_KEY is set in .env
  * Open-Meteo     - used otherwise. Real forecast data, free, no key or sign-up needed.

Set DEMO_MODE=1 to show clearly-labelled SAMPLE weather instead (for demos without internet).
Error messages never include request URLs, because those contain API keys.
"""
import threading
import time
from collections import defaultdict
from datetime import date, datetime, timedelta

import requests

import config

OWM = "https://api.openweathermap.org"
OM_FORECAST = "https://api.open-meteo.com/v1/forecast"
OM_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "SmartFarmingAssistant/1.0 (student project)"
TIMEOUT = 10


class WeatherError(Exception):
    pass


class BadRequest(WeatherError):
    """The service answered HTTP 400 (e.g. an unknown variable name)."""


def status():
    if config.DEMO_MODE:
        return {"mode": "demo", "provider": "Sample data (DEMO_MODE is on)"}
    return {"mode": "live", "provider": "OpenWeatherMap" if config.OPENWEATHER_API_KEY else "Open-Meteo"}


def _request(url, params, headers=None, timeout=TIMEOUT):
    try:
        return requests.get(url, params=params, headers=headers, timeout=timeout)
    except requests.RequestException as exc:
        raise WeatherError("Could not reach the weather service. Check your internet connection and try again.") from exc


# --------------------------------------------------------------------------- OpenWeatherMap
def _owm_get(path, **params):
    params["appid"] = config.OPENWEATHER_API_KEY
    r = _request(OWM + path, params)
    if r.status_code == 401:
        raise WeatherError("OpenWeatherMap rejected the API key (new keys can take up to 2 hours to activate).")
    if r.status_code == 404:
        raise WeatherError("Location not found.")
    if not r.ok:
        raise WeatherError(f"Weather service error ({r.status_code}).")
    return r.json()


def _owm_geocode(query):
    results = _owm_get("/geo/1.0/direct", q=query, limit=1)
    if not results:
        raise WeatherError(f'Could not find "{query}". Try adding the state or country, e.g. "Mandya, Karnataka, IN".')
    g = results[0]
    parts = [g.get("name"), g.get("state"), g.get("country")]
    return g["lat"], g["lon"], ", ".join(p for p in parts if p)


def _owm_reverse(lat, lon):
    try:
        results = _owm_get("/geo/1.0/reverse", lat=lat, lon=lon, limit=1)
    except WeatherError:
        return _nominatim_reverse(lat, lon)
    if not results:
        return _nominatim_reverse(lat, lon)
    g = results[0]
    parts = [g.get("name"), g.get("state"), g.get("country")]
    return ", ".join(p for p in parts if p)


def _aggregate_forecast(items):
    """Turn 3-hourly forecast entries into per-day summaries."""
    days = defaultdict(list)
    for it in items:
        days[it["dt_txt"][:10]].append(it)

    out = []
    for day, entries in sorted(days.items()):
        temps = [e["main"]["temp"] for e in entries]
        # pick the entry closest to midday for the icon / description
        mid = min(entries, key=lambda e: abs(int(e["dt_txt"][11:13]) - 12))
        out.append({
            "date": day,
            "temp_min": round(min(temps), 1),
            "temp_max": round(max(temps), 1),
            "humidity": round(sum(e["main"]["humidity"] for e in entries) / len(entries)),
            "rain_mm": round(sum(e.get("rain", {}).get("3h", 0) for e in entries), 1),
            "rain_prob": round(max(e.get("pop", 0) for e in entries) * 100),
            "wind_kmh": round(max(e["wind"]["speed"] for e in entries) * 3.6, 1),
            "condition": mid["weather"][0]["description"].title(),
            "icon": mid["weather"][0]["icon"],
        })
    return out[:5]


def _get_owm(lat, lon, query):
    if query:
        lat, lon, name = _owm_geocode(query)
    else:
        if lat is None or lon is None:
            raise WeatherError("Provide a location name or GPS coordinates.")
        name = _owm_reverse(lat, lon)

    cur = _owm_get("/data/2.5/weather", lat=lat, lon=lon, units="metric")
    fc = _owm_get("/data/2.5/forecast", lat=lat, lon=lon, units="metric")
    daily = _aggregate_forecast(fc["list"])

    current = {
        "temperature": round(cur["main"]["temp"], 1),
        "feels_like": round(cur["main"]["feels_like"], 1),
        "humidity": cur["main"]["humidity"],
        "wind_kmh": round(cur["wind"]["speed"] * 3.6, 1),
        "rain_mm": round(cur.get("rain", {}).get("1h", 0), 1),
        "rain_prob": daily[0]["rain_prob"] if daily else 0,
        "condition": cur["weather"][0]["description"].title(),
        "icon": cur["weather"][0]["icon"],
        "pressure": cur["main"]["pressure"],
    }
    return _package("OpenWeatherMap", name, lat, lon, current, daily)


# --------------------------------------------------------------------------- Open-Meteo (no key)
# WMO weather codes -> (description, OpenWeatherMap-style icon code used by the front end)
_WMO = {
    0: ("Clear Sky", "01d"), 1: ("Mainly Clear", "01d"), 2: ("Partly Cloudy", "02d"), 3: ("Overcast", "04d"),
    45: ("Fog", "50d"), 48: ("Rime Fog", "50d"),
    51: ("Light Drizzle", "09d"), 53: ("Drizzle", "09d"), 55: ("Dense Drizzle", "09d"),
    56: ("Freezing Drizzle", "09d"), 57: ("Freezing Drizzle", "09d"),
    61: ("Light Rain", "10d"), 63: ("Moderate Rain", "10d"), 65: ("Heavy Rain", "10d"),
    66: ("Freezing Rain", "10d"), 67: ("Freezing Rain", "10d"),
    71: ("Light Snow", "13d"), 73: ("Snow", "13d"), 75: ("Heavy Snow", "13d"), 77: ("Snow Grains", "13d"),
    80: ("Light Rain Showers", "09d"), 81: ("Rain Showers", "09d"), 82: ("Violent Rain Showers", "09d"),
    85: ("Snow Showers", "13d"), 86: ("Heavy Snow Showers", "13d"),
    95: ("Thunderstorm", "11d"), 96: ("Thunderstorm With Hail", "11d"), 97: ("Heavy Thunderstorm", "11d"),
    99: ("Thunderstorm With Heavy Hail", "11d"),
}


def _wmo(code):
    return _WMO.get(code, ("Unknown", "03d"))


_CACHE = {}
_CACHE_LOCK = threading.Lock()
CACHE_SECONDS = 600       # reuse an answer for 10 minutes: fewer calls, so the free service does not block us
STALE_SECONDS = 6 * 3600  # if the service is busy, an answer up to 6 hours old is better than an error


def _cache_get(key, max_age):
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
    if hit and time.time() - hit[0] <= max_age:
        return hit[1]
    return None


def _cache_put(key, value):
    with _CACHE_LOCK:
        if len(_CACHE) > 500:
            _CACHE.clear()
        _CACHE[key] = (time.time(), value)


def _om_get(url, **params):
    key = (url, tuple(sorted((k, str(v)) for k, v in params.items())))
    fresh = _cache_get(key, CACHE_SECONDS)
    if fresh is not None:
        return fresh
    r = _request(url, params, headers={"User-Agent": USER_AGENT})
    if r.status_code == 429:           # "too many requests": wait a moment and try once more
        time.sleep(1.5)
        r = _request(url, params, headers={"User-Agent": USER_AGENT})
    if r.status_code == 400:
        try:
            reason = r.json().get("reason", "")
        except ValueError:
            reason = ""
        raise BadRequest(f"The weather service rejected the request. {reason}".strip())
    if r.status_code == 429 or r.status_code >= 500:
        old = _cache_get(key, STALE_SECONDS)
        if old is not None:
            return old
        if r.status_code == 429:
            raise WeatherError("The free weather service is busy right now (too many requests). "
                               "Please wait a minute and try again.")
    if not r.ok:
        raise WeatherError(f"Weather service error ({r.status_code}).")
    data = r.json()
    _cache_put(key, data)
    return data


def _om_geocode(query):
    tries = [query.strip()]
    first = query.split(",")[0].strip()
    if first and first != tries[0]:
        tries.append(first)  # "Mandya, Karnataka" -> also try plain "Mandya"
    for q in tries:
        data = _om_get(OM_GEOCODE, name=q, count=5, language="en", format="json")
        results = data.get("results") or []
        if results:
            g = results[0]
            parts = [g.get("name"), g.get("admin1"), g.get("country")]
            return g["latitude"], g["longitude"], ", ".join(dict.fromkeys(p for p in parts if p))
    raise WeatherError(f'Could not find "{query}". Try a nearby town, or add the state, e.g. "Mandya, Karnataka".')


def _nominatim_reverse(lat, lon):
    """GPS coordinates -> 'Village, District, State' (falls back to the raw coordinates)."""
    try:
        r = requests.get(NOMINATIM, params={"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 10,
                                            "accept-language": "en"},
                         headers={"User-Agent": USER_AGENT}, timeout=6)
        addr = r.json().get("address", {}) if r.ok else {}
    except (requests.RequestException, ValueError):
        addr = {}
    place = next((addr[k] for k in ("village", "town", "city", "hamlet", "suburb", "municipality") if addr.get(k)), None)
    parts = [place, addr.get("state_district") or addr.get("county"), addr.get("state")]
    return ", ".join(dict.fromkeys(p for p in parts if p)) or f"{lat:.3f}, {lon:.3f}"


def _at(arr, i, default=0.0):
    """arr[i], tolerating a missing array, a short array or a null value."""
    try:
        v = arr[i]
    except (TypeError, IndexError):
        return default
    return default if v is None else v


def _om_forecast(lat, lon):
    base = dict(latitude=lat, longitude=lon, timezone="auto", forecast_days=5,
                current="temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,"
                        "weather_code,wind_speed_10m,surface_pressure")
    daily = ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
             "precipitation_probability_max,wind_speed_10m_max")
    try:
        return _om_get(OM_FORECAST, daily=daily + ",relative_humidity_2m_mean", **base)
    except BadRequest:
        return _om_get(OM_FORECAST, daily=daily, **base)  # mean humidity not offered: use current humidity


def _get_openmeteo(lat, lon, query):
    if query:
        lat, lon, name = _om_geocode(query)
    else:
        if lat is None or lon is None:
            raise WeatherError("Provide a location name or GPS coordinates.")
        name = _nominatim_reverse(lat, lon)

    data = _om_forecast(lat, lon)
    c, d = data["current"], data["daily"]
    humidity_now = c.get("relative_humidity_2m", 0)

    daily = []
    for i, day in enumerate(d["time"][:5]):
        cond, icon = _wmo(_at(d.get("weather_code"), i, None))
        daily.append({
            "date": day,
            "temp_min": round(_at(d.get("temperature_2m_min"), i), 1),
            "temp_max": round(_at(d.get("temperature_2m_max"), i), 1),
            "humidity": round(_at(d.get("relative_humidity_2m_mean"), i, humidity_now)),
            "rain_mm": round(_at(d.get("precipitation_sum"), i), 1),
            "rain_prob": round(_at(d.get("precipitation_probability_max"), i)),
            "wind_kmh": round(_at(d.get("wind_speed_10m_max"), i), 1),
            "condition": cond,
            "icon": icon,
        })

    cond, icon = _wmo(c.get("weather_code"))
    current = {
        "temperature": round(c["temperature_2m"], 1),
        "feels_like": round(c.get("apparent_temperature", c["temperature_2m"]), 1),
        "humidity": round(humidity_now),
        "wind_kmh": round(c.get("wind_speed_10m", 0), 1),
        "rain_mm": round(c.get("precipitation") or 0, 1),
        "rain_prob": daily[0]["rain_prob"] if daily else 0,
        "condition": cond,
        "icon": icon,
        "pressure": round(c.get("surface_pressure") or 0),
    }
    return _package("Open-Meteo", name, lat, lon, current, daily)


# --------------------------------------------------------------------------- shared
def build_alerts(current, daily):
    alerts = []

    def add(level, title, text):
        alerts.append({"level": level, "title": title, "text": text})

    for d in daily:
        label = d["date"]
        if d["rain_mm"] >= 50:
            add("danger", "Heavy rainfall expected",
                f"{label}: about {d['rain_mm']} mm of rain ({d['rain_prob']}% chance). "
                "Avoid spraying and fertilizer application; check field drainage.")
        elif d["rain_mm"] >= 15 or (d["rain_prob"] >= 80 and d["rain_mm"] >= 8):
            add("warning", "Rain likely",
                f"{label}: about {d['rain_mm']} mm ({d['rain_prob']}% chance). Spray and fertilize on a drier day.")
        if d["temp_max"] >= 40:
            add("danger", "Extreme heat",
                f"{label}: up to {d['temp_max']}°C. Irrigate in the early morning or evening and protect young plants.")
        elif d["temp_max"] >= 36:
            add("warning", "Hot weather", f"{label}: up to {d['temp_max']}°C. Increase irrigation frequency.")
        if d["temp_min"] <= 4:
            add("danger", "Frost risk", f"{label}: as low as {d['temp_min']}°C. Cover sensitive crops at night.")
        elif d["temp_min"] <= 8:
            add("warning", "Cold night", f"{label}: as low as {d['temp_min']}°C. Watch cold-sensitive crops.")
        if d["wind_kmh"] >= 40:
            add("warning", "Strong winds", f"{label}: gusts up to {d['wind_kmh']} km/h. Do not spray; support tall crops.")
        if d["humidity"] >= 85 and 18 <= (d["temp_min"] + d["temp_max"]) / 2 <= 30:
            add("warning", "Fungal disease risk",
                f"{label}: warm and very humid ({d['humidity']}%). Inspect leaves for spots or mildew.")

    if current["temperature"] >= 40 and not any(a["title"] == "Extreme heat" for a in alerts):
        add("danger", "Extreme heat", f"Right now it is {current['temperature']}°C.")

    # keep the list short and avoid exact duplicates
    seen, unique = set(), []
    for a in alerts:
        key = (a["title"], a["text"])
        if key not in seen:
            seen.add(key)
            unique.append(a)
    if not unique:
        unique.append({"level": "success", "title": "No weather warnings",
                       "text": "Conditions look suitable for normal farm work over the next 5 days."})
    return unique[:8]


def _package(source, name, lat, lon, current, daily):
    return {
        "mode": "live",
        "source": source,
        "location": {"name": name, "lat": lat, "lon": lon},
        "current": current,
        "daily": daily,
        "alerts": build_alerts(current, daily),
        "updated_at": datetime.now().isoformat(timespec="minutes"),
    }


def get_weather(lat=None, lon=None, query=None):
    """Return a dict with location, current, daily forecast, alerts and mode."""
    if config.DEMO_MODE:
        return _demo(query)
    if config.OPENWEATHER_API_KEY:
        return _get_owm(lat, lon, query)
    return _get_openmeteo(lat, lon, query)


def _demo(query):
    """Clearly-labelled sample data, used only when DEMO_MODE is on."""
    base = date.today()
    daily = []
    sample = [(29, 21, 62, 0.0, 10, "Partly Cloudy", "02d"), (30, 22, 70, 4.5, 40, "Light Rain", "10d"),
              (27, 21, 82, 24.0, 85, "Moderate Rain", "10d"), (28, 21, 76, 6.0, 50, "Scattered Clouds", "03d"),
              (31, 22, 58, 0.0, 5, "Clear Sky", "01d")]
    for i, (tmax, tmin, hum, rain, prob, cond, icon) in enumerate(sample):
        daily.append({"date": (base + timedelta(days=i)).isoformat(), "temp_min": tmin, "temp_max": tmax,
                      "humidity": hum, "rain_mm": rain, "rain_prob": prob, "wind_kmh": 14.0 + i,
                      "condition": cond, "icon": icon})
    current = {"temperature": 28.0, "feels_like": 29.5, "humidity": 64, "wind_kmh": 12.0, "rain_mm": 0.0,
               "rain_prob": 10, "condition": "Partly Cloudy", "icon": "02d", "pressure": 1011}
    return {
        "mode": "demo",
        "source": "Sample data (DEMO_MODE is on)",
        "location": {"name": query or "Sample location", "lat": None, "lon": None},
        "current": current,
        "daily": daily,
        "alerts": build_alerts(current, daily),
        "updated_at": datetime.now().isoformat(timespec="minutes"),
    }
