"""Automated checks for the Smart Farming Assistant backend.

Run from the project folder:   python -m unittest discover -s tests -v

External services (weather / market APIs, TensorFlow model) are replaced with
mocked responses, so these tests need no internet and no API keys.
"""
import io
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "test.db")
config.OPENWEATHER_API_KEY = ""
config.DATA_GOV_API_KEY = ""

import app as app_module  # noqa: E402
import db  # noqa: E402
from services import crop, disease, market, weather  # noqa: E402


def fresh_db():
    if os.path.exists(config.DATABASE):
        os.remove(config.DATABASE)
    db.init_db()


def make_client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def register(client, email="a@example.com", name="Asha"):
    return client.post("/register", data={"name": name, "email": email, "password": "secret12"})


def leaf_png(size=300, blur=False, brightness=None):
    """A synthetic textured green 'leaf' picture."""
    rng = np.random.default_rng(1)
    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 1] = 140
    base[..., 0] = 50
    base[..., 2] = 40
    base += rng.normal(0, 25, base.shape)
    if brightness is not None:
        base[:] = brightness
    img = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(25))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return buf


class FakeModel:
    """Stand-in for the Keras CNN so the inference logic can be tested without TensorFlow."""
    def __init__(self, probs):
        self.probs = np.array([probs], dtype=np.float32)

    def predict(self, arr, verbose=0):
        assert arr.shape == (1, 224, 224, 3)
        return self.probs


class Pages(unittest.TestCase):
    def setUp(self):
        fresh_db()
        self.c = make_client()

    def test_public_pages_load(self):
        for path in ["/", "/weather", "/market", "/disease", "/crop", "/about", "/login", "/register"]:
            r = self.c.get(path)
            self.assertEqual(r.status_code, 200, path)

    def test_language_switch_is_on_every_page(self):
        for path in ["/", "/weather", "/market", "/disease", "/crop", "/about", "/login"]:
            html = self.c.get(path).get_data(as_text=True)
            self.assertIn('data-lang-btn="kn"', html, path)
            self.assertIn("js/i18n_kn.js", html, path)
        for f in ("i18n.js", "i18n_kn.js"):
            self.assertEqual(self.c.get("/static/js/" + f).status_code, 200)

    def test_expenses_requires_login(self):
        r = self.c.get("/expenses")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])
        self.assertEqual(self.c.get("/api/expenses").status_code, 401)

    def test_status(self):
        s = self.c.get("/api/status").get_json()
        self.assertEqual(s["weather"], {"mode": "live", "provider": "Open-Meteo"})   # no key needed
        self.assertEqual(s["market"]["mode"], "demo")                                # needs a data.gov.in key
        self.assertIn("ready", s["disease"])
        self.assertTrue(s["crop"]["trained"])

    def test_status_in_demo_mode(self):
        with mock.patch.object(config, "DEMO_MODE", True):
            s = self.c.get("/api/status").get_json()
        self.assertEqual(s["weather"]["mode"], "demo")
        self.assertEqual(s["market"]["mode"], "demo")


class Auth(unittest.TestCase):
    def setUp(self):
        fresh_db()
        self.c = make_client()

    def test_register_login_logout(self):
        r = register(self.c)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.c.get("/expenses").status_code, 200)
        self.c.get("/logout")
        self.assertEqual(self.c.get("/expenses").status_code, 302)
        r = self.c.post("/login", data={"email": "a@example.com", "password": "wrong"})
        self.assertIn(b"Incorrect email or password", r.data)
        r = self.c.post("/login", data={"email": "A@Example.com", "password": "secret12"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.c.get("/expenses").status_code, 200)

    def test_duplicate_and_weak(self):
        register(self.c)
        self.c.get("/logout")
        r = register(self.c)
        self.assertIn(b"already exists", r.data)
        r = self.c.post("/register", data={"name": "X", "email": "bad", "password": "1"})
        self.assertIn(b"valid email", r.data)

    def test_password_is_hashed(self):
        register(self.c)
        row = db.sqlite3.connect(config.DATABASE).execute("SELECT password_hash FROM users").fetchone()
        self.assertNotIn("secret12", row[0])

    def test_open_redirect_blocked(self):
        register(self.c)
        self.c.get("/logout")
        r = self.c.post("/login?next=//evil.example", data={"email": "a@example.com", "password": "secret12"})
        self.assertNotIn("evil.example", r.headers["Location"])


class Expenses(unittest.TestCase):
    def setUp(self):
        fresh_db()
        self.c = make_client()
        register(self.c)

    def add(self, **kw):
        body = dict(crop="Tomato", land_area=2, seeds=1000, fertilizer=2500, pesticide=500, labor=3000,
                    irrigation=800, equipment=1200, other=100, expense_date="2026-03-10")
        body.update(kw)
        return self.c.post("/api/expenses", json=body)

    def test_crud_and_total(self):
        self.assertEqual(self.add().status_code, 201)
        rows = self.c.get("/api/expenses").get_json()["expenses"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["total"], 9100)
        eid = rows[0]["id"]
        r = self.c.put(f"/api/expenses/{eid}", json=dict(crop="Tomato", seeds=2000, expense_date="2026-03-11"))
        self.assertEqual(r.status_code, 200)
        row = self.c.get("/api/expenses").get_json()["expenses"][0]
        self.assertEqual(row["total"], 2000)
        self.assertEqual(row["expense_date"], "2026-03-11")
        self.assertEqual(self.c.delete(f"/api/expenses/{eid}").status_code, 200)
        self.assertEqual(self.c.get("/api/expenses").get_json()["expenses"], [])

    def test_validation(self):
        self.assertEqual(self.add(crop="").status_code, 400)
        self.assertEqual(self.add(seeds=-5).status_code, 400)
        self.assertEqual(self.add(seeds="abc").status_code, 400)
        self.assertEqual(self.add(expense_date="10-03-2026").status_code, 400)
        self.assertEqual(self.add(seeds="").status_code, 201)  # empty cost field counts as 0

    def test_summary(self):
        self.add(crop="Tomato", expense_date="2026-03-10")
        self.add(crop="Tomato", expense_date="2026-04-02", seeds=0, fertilizer=0, pesticide=0, labor=1000,
                 irrigation=0, equipment=0, other=0)
        self.add(crop="Wheat", expense_date="2025-11-20", land_area=5)
        s = self.c.get("/api/expenses/summary?year=2026").get_json()
        self.assertEqual(s["records"], 3)
        self.assertEqual(s["total_investment"], 9100 + 1000 + 9100)
        self.assertEqual(s["by_crop"]["Tomato"]["total"], 10100)
        self.assertEqual(s["by_crop"]["Wheat"]["total"], 9100)
        self.assertEqual(s["by_month"][2], 9100)   # March
        self.assertEqual(s["by_month"][3], 1000)   # April
        self.assertEqual(s["by_year"]["2025"], 9100)
        self.assertEqual(s["by_category"]["labor"], 3000 + 1000 + 3000)

    def test_users_cannot_see_each_others_records(self):
        self.add()
        eid = self.c.get("/api/expenses").get_json()["expenses"][0]["id"]
        other = make_client()
        register(other, email="b@example.com", name="Bala")
        self.assertEqual(other.get("/api/expenses").get_json()["expenses"], [])
        self.assertEqual(other.delete(f"/api/expenses/{eid}").status_code, 404)
        self.assertEqual(other.put(f"/api/expenses/{eid}", json=dict(crop="X", expense_date="2026-01-01")).status_code, 404)
        self.assertEqual(other.get("/api/expenses/summary").get_json()["records"], 0)
        self.assertEqual(len(self.c.get("/api/expenses").get_json()["expenses"]), 1)


class CropRecommendation(unittest.TestCase):
    def setUp(self):
        self.c = make_client()

    def post(self, **over):
        body = dict(N=80, P=48, K=40, temperature=23.7, humidity=82, ph=6.4, rainfall=236)
        body.update(over)
        return self.c.post("/api/crop", json=body)

    def test_known_profiles(self):
        cases = {
            "rice": dict(),
            "chickpea": dict(N=40, P=68, K=80, temperature=18.9, humidity=17, ph=7.3, rainfall=80),
            "coffee": dict(N=101, P=28, K=30, temperature=25.5, humidity=58, ph=6.8, rainfall=158),
            "banana": dict(N=100, P=82, K=50, temperature=27.4, humidity=80, ph=6.0, rainfall=105),
        }
        for crop_name, over in cases.items():
            r = self.post(**over)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.get_json()["best"]["crop"], crop_name, crop_name)

    def test_result_shape(self):
        d = self.post().get_json()
        self.assertEqual(len(d["alternatives"]), 3)
        self.assertEqual(len(d["conditions"]), 7)
        self.assertTrue(d["reasons"])
        self.assertTrue(d["model"]["trained"])
        probs = [d["best"]["confidence"]] + [a["confidence"] for a in d["alternatives"]]
        self.assertEqual(probs, sorted(probs, reverse=True))

    def test_validation(self):
        self.assertEqual(self.post(ph=15).status_code, 400)
        self.assertEqual(self.post(N="abc").status_code, 400)
        self.assertEqual(self.post(humidity="").status_code, 400)
        self.assertEqual(self.post(soil="Moon dust").status_code, 400)
        r = self.c.post("/api/crop", json={})
        self.assertEqual(r.status_code, 400)

    def test_soil_is_a_gentle_nudge_not_an_override(self):
        d = self.post(soil="Alluvial").get_json()
        self.assertEqual(d["best"]["crop"], "rice")
        self.assertIsNotNone(d["soil_note"])

    def test_model_reloads_when_file_is_unreadable(self):
        """A model pickled by another scikit-learn version must not crash the app."""
        crop._artifact = None
        with mock.patch("joblib.load", side_effect=ValueError("incompatible pickle")), \
             mock.patch("joblib.dump"), \
             mock.patch("services.crop.train", wraps=crop.train) as tr:
            art = crop.load()
        self.assertTrue(tr.called)
        self.assertIn("model", art)
        crop._artifact = None

    def test_model_from_another_sklearn_version_is_retrained(self):
        crop._artifact = None
        stale = dict(crop.load(), sklearn_version="0.0.1")
        crop._artifact = None
        with mock.patch("joblib.load", return_value=stale), mock.patch("joblib.dump"), \
             mock.patch("services.crop.train", wraps=crop.train) as tr:
            crop.load()
        self.assertTrue(tr.called)
        crop._artifact = None

    def test_saved_model_is_small_and_current(self):
        import joblib
        import sklearn
        art = joblib.load(crop.MODEL_PATH)
        self.assertEqual(art["sklearn_version"], sklearn.__version__)
        self.assertLess(os.path.getsize(crop.MODEL_PATH), 10 * 1024 * 1024)


OWM_CURRENT = {"weather": [{"description": "light rain", "icon": "10d"}],
               "main": {"temp": 27.34, "feels_like": 29.1, "pressure": 1010, "humidity": 78},
               "wind": {"speed": 3.0}, "rain": {"1h": 0.4}}


def owm_forecast():
    items = []
    for day in range(6):
        for hour in (0, 3, 6, 9, 12, 15, 18, 21):
            items.append({
                "dt_txt": f"2026-11-{8 + day:02d} {hour:02d}:00:00",
                "main": {"temp": 22 + (hour / 3) + (14 if day == 2 else 0), "humidity": 90 if day == 1 else 60},
                "weather": [{"description": "heavy intensity rain" if day == 3 else "clear sky", "icon": "10d"}],
                "wind": {"speed": 3}, "pop": 0.9 if day == 3 else 0.1,
                "rain": {"3h": 7.0} if day == 3 else {},
            })
    return {"list": items}


class FakeResp:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status
        self.ok = status < 400

    def json(self):
        return self.payload

    def raise_for_status(self):
        if not self.ok:
            raise RuntimeError(f"HTTP {self.status_code}")


OM_GEO = {"results": [{"id": 1, "name": "Mandya", "latitude": 12.52, "longitude": 76.9,
                        "admin1": "Karnataka", "country": "India", "country_code": "IN"}]}


def om_forecast(with_mean_humidity=True):
    daily = {
        "time": ["2026-11-08", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12"],
        "weather_code": [1, 61, 95, 3, 0],
        "temperature_2m_max": [30.2, 28.0, 41.5, 29.0, 30.0],
        "temperature_2m_min": [20.1, 19.5, 23.0, 3.2, 20.0],
        "precipitation_sum": [0.0, 12.4, 61.0, 0.0, None],
        "precipitation_probability_max": [5, 70, 95, 10, None],
        "wind_speed_10m_max": [12.0, 18.5, 44.0, 9.0, 10.0],
    }
    if with_mean_humidity:
        daily["relative_humidity_2m_mean"] = [60, 88, 90, 55, 50]
    return {"latitude": 12.5, "longitude": 76.9, "timezone": "Asia/Kolkata", "daily": daily,
            "current": {"time": "2026-11-08T14:00", "interval": 900, "temperature_2m": 29.44,
                        "relative_humidity_2m": 64, "apparent_temperature": 31.0, "precipitation": 0.0,
                        "weather_code": 2, "wind_speed_10m": 11.2, "surface_pressure": 1008.6}}


def om_router(forecast=None, geo=None, nominatim=None, forecast_400_when_mean=False):
    calls = []

    def fake_get(url, params=None, timeout=None, **kw):
        calls.append((url, dict(params or {})))
        if "geocoding-api.open-meteo.com" in url:
            return FakeResp(geo if geo is not None else OM_GEO)
        if "api.open-meteo.com/v1/forecast" in url:
            if forecast_400_when_mean and "relative_humidity_2m_mean" in params["daily"]:
                return FakeResp({"error": True, "reason": "Cannot initialize WeatherVariable"}, 400)
            return FakeResp(forecast or om_forecast(with_mean_humidity="relative_humidity_2m_mean" in params["daily"]))
        if "nominatim" in url:
            return FakeResp(nominatim if nominatim is not None else {"address": {
                "village": "Hulikere", "state_district": "Mandya district", "state": "Karnataka"}})
        raise AssertionError(url)

    fake_get.calls = calls
    return fake_get


class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.c = make_client()

    def test_demo_mode_is_labelled(self):
        with mock.patch.object(config, "DEMO_MODE", True):
            d = self.c.get("/api/weather?q=Mandya").get_json()
        self.assertEqual(d["mode"], "demo")
        self.assertIn("Sample", d["source"])
        self.assertEqual(len(d["daily"]), 5)

    def test_openmeteo_search_by_place_needs_no_key(self):
        fake = om_router()
        with mock.patch("requests.get", fake):
            d = self.c.get("/api/weather?q=Mandya, Karnataka").get_json()
        self.assertEqual(d["mode"], "live")
        self.assertEqual(d["source"], "Open-Meteo")
        self.assertEqual(d["location"], {"name": "Mandya, Karnataka, India", "lat": 12.52, "lon": 76.9})
        self.assertEqual(d["current"]["temperature"], 29.4)
        self.assertEqual(d["current"]["condition"], "Partly Cloudy")
        self.assertEqual(d["current"]["icon"], "02d")
        self.assertEqual(d["current"]["rain_prob"], 5)
        self.assertEqual(len(d["daily"]), 5)
        self.assertEqual(d["daily"][1]["condition"], "Light Rain")
        self.assertEqual(d["daily"][1]["humidity"], 88)
        self.assertEqual(d["daily"][4]["rain_mm"], 0.0)   # null from the API becomes 0
        titles = {a["title"] for a in d["alerts"]}
        self.assertTrue({"Heavy rainfall expected", "Extreme heat", "Strong winds", "Frost risk"} <= titles, titles)
        self.assertTrue(all("appid" not in p and "api-key" not in p for _, p in fake.calls))

    def test_openmeteo_gps_uses_reverse_geocoding(self):
        with mock.patch("requests.get", om_router()):
            d = self.c.get("/api/weather?lat=12.5&lon=76.9").get_json()
        self.assertEqual(d["location"]["name"], "Hulikere, Mandya district, Karnataka")

    def test_openmeteo_gps_name_falls_back_to_coordinates(self):
        with mock.patch("requests.get", om_router(nominatim={})):
            d = self.c.get("/api/weather?lat=12.5&lon=76.9").get_json()
        self.assertEqual(d["location"]["name"], "12.500, 76.900")

    def test_openmeteo_unknown_variable_is_retried_without_it(self):
        fake = om_router(forecast_400_when_mean=True)
        with mock.patch("requests.get", fake):
            d = self.c.get("/api/weather?lat=12.5&lon=76.9").get_json()
        self.assertEqual(d["mode"], "live")
        self.assertEqual(d["daily"][1]["humidity"], 64)   # falls back to current humidity

    def test_place_not_found(self):
        with mock.patch("requests.get", om_router(geo={})):
            r = self.c.get("/api/weather?q=Nowhereville")
        self.assertEqual(r.status_code, 502)
        self.assertIn("Could not find", r.get_json()["error"])

    def test_network_failure_is_friendly_and_leaks_no_key(self):
        import requests
        boom = requests.ConnectionError("Max retries exceeded with url: /data/2.5/weather?appid=SECRET123&lat=1")
        for key in ("", "SECRET123"):
            with mock.patch.object(config, "OPENWEATHER_API_KEY", key), mock.patch("requests.get", side_effect=boom):
                r = self.c.get("/api/weather?q=Mandya")
            self.assertEqual(r.status_code, 502)
            self.assertNotIn("SECRET123", r.get_data(as_text=True))
            self.assertIn("internet connection", r.get_json()["error"])

    def test_bad_requests(self):
        self.assertEqual(self.c.get("/api/weather").status_code, 400)
        self.assertEqual(self.c.get("/api/weather?lat=abc&lon=1").status_code, 400)
        self.assertEqual(self.c.get("/api/weather?lat=95&lon=1").status_code, 400)

    def test_live_parsing_and_alerts(self):
        def fake_get(url, params=None, timeout=None, **kw):
            if "/geo/1.0/direct" in url:
                return FakeResp([{"name": "Mandya", "state": "Karnataka", "country": "IN", "lat": 12.52, "lon": 76.9}])
            if "/data/2.5/weather" in url:
                return FakeResp(OWM_CURRENT)
            if "/data/2.5/forecast" in url:
                return FakeResp(owm_forecast())
            raise AssertionError(url)

        with mock.patch.object(config, "OPENWEATHER_API_KEY", "k"), mock.patch("requests.get", fake_get):
            d = self.c.get("/api/weather?q=Mandya").get_json()
        self.assertEqual(d["mode"], "live")
        self.assertEqual(d["location"]["name"], "Mandya, Karnataka, IN")
        self.assertEqual(d["current"]["temperature"], 27.3)
        self.assertEqual(d["current"]["wind_kmh"], 10.8)
        self.assertEqual(len(d["daily"]), 5)
        titles = {a["title"] for a in d["alerts"]}
        self.assertIn("Heavy rainfall expected", titles)   # day 4: 56 mm
        self.assertIn("Extreme heat", titles)              # day 3: 36 + 7 = 43 C

    def test_api_key_rejected(self):
        with mock.patch.object(config, "OPENWEATHER_API_KEY", "bad"), \
             mock.patch("requests.get", lambda *a, **k: FakeResp({}, 401)):
            r = self.c.get("/api/weather?q=Mandya")
        self.assertEqual(r.status_code, 502)
        self.assertIn("API key", r.get_json()["error"])


def agmark_records(date="08/11/2026", tomato=2200):
    return {"status": "ok", "total": 3, "count": 3, "records": [
        {"state": "Karnataka", "district": "Kolar", "market": "Kolar", "commodity": "Tomato", "variety": "Local",
         "arrival_date": date, "min_price": "1800", "max_price": "2600", "modal_price": str(tomato)},
        {"state": "Karnataka", "district": "Mandya", "market": "Mandya", "commodity": "Rice", "variety": "Sona",
         "arrival_date": date, "min_price": "3200", "max_price": "3900", "modal_price": "3600"},
        {"state": "Gujarat", "district": "Rajkot", "market": "Rajkot", "commodity": "Groundnut", "variety": "Bold",
         "arrival_date": date, "min_price": "5600", "max_price": "6500", "modal_price": "NA"},
    ]}


class MarketTests(unittest.TestCase):
    def setUp(self):
        fresh_db()
        market._cache.clear()
        self.c = make_client()

    def test_demo_is_labelled_and_filters_work(self):
        d = self.c.get("/api/market").get_json()
        self.assertEqual(d["mode"], "demo")
        self.assertIn("SAMPLE", d["notice"])
        d = self.c.get("/api/market?q=tom").get_json()
        self.assertEqual([r["commodity"] for r in d["records"]], ["Tomato"])
        d = self.c.get("/api/market?category=Cereals").get_json()
        self.assertTrue(d["records"] and all(r["category"] == "Cereals" for r in d["records"]))
        d = self.c.get("/api/market?state=Gujarat").get_json()
        self.assertTrue(all(r["state"] == "Gujarat" for r in d["records"]))

    def test_live_prices_and_change_tracking(self):
        with mock.patch.object(config, "DATA_GOV_API_KEY", "k"), \
             mock.patch("requests.get", lambda *a, **k: FakeResp(agmark_records("07/11/2026", 2000))):
            first = self.c.get("/api/market").get_json()
        self.assertEqual(first["mode"], "live")
        tomato = next(r for r in first["records"] if r["commodity"] == "Tomato")
        self.assertIsNone(tomato["change"])
        self.assertEqual(first["total"], 2)  # the record with modal_price "NA" is skipped

        market._cache.clear()
        with mock.patch.object(config, "DATA_GOV_API_KEY", "k"), \
             mock.patch("requests.get", lambda *a, **k: FakeResp(agmark_records("08/11/2026", 2200))):
            second = self.c.get("/api/market").get_json()
        tomato = next(r for r in second["records"] if r["commodity"] == "Tomato")
        self.assertEqual(tomato["change"], 200)
        self.assertEqual(tomato["change_pct"], 10.0)
        self.assertEqual(tomato["prev_date"], "2026-11-07")
        rice = next(r for r in second["records"] if r["commodity"] == "Rice")
        self.assertEqual(rice["change"], 0)
        self.assertEqual(second["latest_market_date"], "2026-11-08")

    def test_live_failure_falls_back_to_labelled_sample(self):
        with mock.patch.object(config, "DATA_GOV_API_KEY", "k"), \
             mock.patch("requests.get", lambda *a, **k: FakeResp({}, 403)):
            d = self.c.get("/api/market").get_json()
        self.assertEqual(d["mode"], "demo")
        self.assertIn("could not be fetched", d["notice"])

    def test_failure_message_never_contains_the_api_key(self):
        import requests
        resp = FakeResp({}, 403)
        for exc in (requests.ConnectionError("failed: https://api.data.gov.in/x?api-key=SECRET123&format=json"),
                    requests.Timeout("timeout url api-key=SECRET123"),
                    requests.HTTPError("403 for url: https://api.data.gov.in/x?api-key=SECRET123", response=resp)):
            market._cache.clear()
            with mock.patch.object(config, "DATA_GOV_API_KEY", "SECRET123"), \
                 mock.patch("requests.get", side_effect=exc):
                body = self.c.get("/api/market").get_data(as_text=True)
            self.assertNotIn("SECRET123", body)
            self.assertIn("SAMPLE", body)

    def test_all_pages_are_downloaded(self):
        """data.gov.in returns at most 1000 rows per call, so the app must keep paging."""
        calls = []

        def fake_get(url, params=None, timeout=None, **kw):
            calls.append(params["offset"])
            n = min(1000, 2500 - params["offset"])
            recs = [{"state": "Karnataka", "district": "D", "market": f"M{params['offset'] + i}", "commodity": "Tomato",
                     "variety": "Local", "arrival_date": "08/11/2026", "min_price": "1", "max_price": "3",
                     "modal_price": "2"} for i in range(n)]
            return FakeResp({"status": "ok", "total": 2500, "records": recs})

        with mock.patch.object(config, "DATA_GOV_API_KEY", "k"), mock.patch("requests.get", fake_get):
            d = self.c.get("/api/market").get_json()
        self.assertEqual(calls, [0, 1000, 2000])
        self.assertEqual(d["total"], 2500)

    def test_demo_mode_overrides_a_configured_key(self):
        with mock.patch.object(config, "DATA_GOV_API_KEY", "k"), mock.patch.object(config, "DEMO_MODE", True), \
             mock.patch("requests.get", side_effect=AssertionError("must not call the network")):
            d = self.c.get("/api/market").get_json()
        self.assertEqual(d["mode"], "demo")
        self.assertIn("DEMO_MODE", d["notice"])


class MarketStateFallback(unittest.TestCase):
    def test_state_filter_refused_falls_back_to_general_download(self):
        from services import market
        import config as cfg
        rows = [{"state": "Karnataka", "district": "Kolar", "market": "Kolar", "commodity": "Tomato", "variety": "Local",
                 "arrival_date": "08/11/2026", "min_price": "1", "max_price": "3", "modal_price": "2"}]

        def fake(state=None, commodity=None, page_size=100, max_pages=12):
            if state:
                raise RuntimeError("Key not authorised")
            return rows
        fresh_db()
        old_key, old_fetch = cfg.DATA_GOV_API_KEY, market._fetch_live
        cfg.DATA_GOV_API_KEY, market._fetch_live = "k", fake
        try:
            conn = sqlite3.connect(cfg.DATABASE); conn.row_factory = sqlite3.Row
            got = market.get_prices(conn, state="Karnataka")
            self.assertEqual(got["total"], 1)
            self.assertIsNone(got["state_note"])
            got = market.get_prices(conn, state="Kerala")
            self.assertEqual(got["total"], 0)
            self.assertIn("No prices for Kerala", got["state_note"])
            self.assertIn("Karnataka", got["states"])
            self.assertIn("Kerala", got["states"])
            conn.close()
        finally:
            cfg.DATA_GOV_API_KEY, market._fetch_live = old_key, old_fetch


class ConfigTests(unittest.TestCase):
    def test_secret_key_is_generated_once_and_reused(self):
        d = tempfile.mkdtemp()
        with mock.patch.object(config, "BASE_DIR", d), mock.patch.dict(os.environ, {"SECRET_KEY": ""}):
            first = config._secret_key()
            second = config._secret_key()
        self.assertEqual(first, second)
        self.assertGreaterEqual(len(first), 32)

    def test_placeholder_secret_is_not_accepted(self):
        d = tempfile.mkdtemp()
        with mock.patch.object(config, "BASE_DIR", d), \
             mock.patch.dict(os.environ, {"SECRET_KEY": "change-this-to-a-long-random-string"}):
            self.assertNotEqual(config._secret_key(), "change-this-to-a-long-random-string")


class DiseaseTests(unittest.TestCase):
    CLASSES = ["Tomato___Late_blight", "Tomato___Early_blight", "Tomato___healthy"]

    def setUp(self):
        self.c = make_client()
        self._saved = dict(disease._state)

    def tearDown(self):
        disease._state.clear()
        disease._state.update(self._saved)

    def use_model(self, probs):
        disease._state.update(loaded=True, model=FakeModel(probs), classes=self.CLASSES, problem=None)

    def post(self, buf):
        return self.c.post("/api/disease", data={"image": (buf, "leaf.png")}, content_type="multipart/form-data")

    def test_demo_mode_never_invents_a_diagnosis(self):
        disease._state.update(loaded=True, model=None, classes=None, problem="No trained model found.")
        d = self.post(leaf_png()).get_json()
        self.assertFalse(d["diagnosed"])
        self.assertEqual(d["mode"], "demo")
        self.assertNotIn("disease", d)

    def test_confident_diagnosis(self):
        self.use_model([0.92, 0.05, 0.03])
        d = self.post(leaf_png()).get_json()
        self.assertTrue(d["diagnosed"])
        self.assertEqual((d["crop"], d["disease"]), ("Tomato", "Late blight"))
        self.assertEqual(d["confidence"], 92.0)
        self.assertTrue(d["symptoms"] and d["treatment"] and d["prevention"])
        self.assertFalse(d["healthy"])

    def test_healthy_leaf(self):
        self.use_model([0.02, 0.03, 0.95])
        d = self.post(leaf_png()).get_json()
        self.assertTrue(d["diagnosed"] and d["healthy"])

    def test_uncertain_model_asks_for_another_photo(self):
        self.use_model([0.45, 0.35, 0.20])
        d = self.post(leaf_png()).get_json()
        self.assertFalse(d["diagnosed"])
        self.assertTrue(d["retry"])
        self.assertEqual(len(d["top_guesses"]), 3)

    def test_bad_photos_are_rejected_before_the_model(self):
        self.use_model([0.99, 0.005, 0.005])
        for name, buf in {"blurry": leaf_png(blur=True), "dark": leaf_png(brightness=5),
                          "tiny": leaf_png(size=40)}.items():
            d = self.post(buf).get_json()
            self.assertFalse(d["diagnosed"], name)
            self.assertTrue(d["retry"], name)

    def test_not_an_image(self):
        self.use_model([0.9, 0.05, 0.05])
        d = self.post(io.BytesIO(b"this is not an image")).get_json()
        self.assertFalse(d["diagnosed"])
        self.assertIn("could not be read", d["message"])

    def test_missing_and_oversized_upload(self):
        self.assertEqual(self.c.post("/api/disease", data={}).status_code, 400)
        big = io.BytesIO(b"0" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 10))
        r = self.c.post("/api/disease", data={"image": (big, "big.jpg")}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 413)


class DiseaseTraining(unittest.TestCase):
    """The data-preparation half of ml/train_disease.py is plain Python, so it is tested here."""

    def make_tree(self, per_class):
        root = tempfile.mkdtemp()
        for cls, n in per_class.items():
            os.makedirs(os.path.join(root, cls))
            for i in range(n):
                open(os.path.join(root, cls, f"{i}.JPG"), "wb").close()
            open(os.path.join(root, cls, "notes.txt"), "w").close()   # not an image
        return root

    def test_listing_and_cap(self):
        from ml.train_disease import list_images
        root = self.make_tree({"Tomato___healthy": 10, "Tomato___Late_blight": 6})
        paths, labels, names = list_images(root)
        self.assertEqual(names, ["Tomato___Late_blight", "Tomato___healthy"])
        self.assertEqual((len(paths), labels.count(0), labels.count(1)), (16, 6, 10))
        paths, labels, _ = list_images(root, max_per_class=4)
        self.assertEqual((labels.count(0), labels.count(1)), (4, 4))
        self.assertTrue(all(p.lower().endswith(".jpg") for p in paths))

    def test_split_is_stratified_and_disjoint(self):
        from ml.train_disease import list_images, split_train_val
        root = self.make_tree({"A___x": 10, "B___y": 20})
        paths, labels, _ = list_images(root)
        (trp, trl), (vap, val) = split_train_val(paths, labels, 0.2)
        self.assertEqual((val.count(0), val.count(1)), (2, 4))
        self.assertEqual((trl.count(0), trl.count(1)), (8, 16))
        self.assertFalse(set(trp) & set(vap))
        self.assertEqual(len(trp) + len(vap), 30)

    def test_wrong_folder_gives_a_helpful_message(self):
        from ml.train_disease import list_images
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "color", "Tomato___healthy"))
        open(os.path.join(root, "color", "Tomato___healthy", "1.jpg"), "wb").close()
        with self.assertRaises(SystemExit) as cm:
            list_images(root)
        self.assertIn("one level deeper", str(cm.exception))
        with self.assertRaises(SystemExit):
            list_images(os.path.join(root, "missing"))

    def test_status_reports_accuracy_from_meta_file(self):
        saved = dict(disease._state)
        try:
            disease._state.update(loaded=True, model=FakeModel([1.0]), classes=["Tomato___healthy"],
                                  problem=None, meta={"val_accuracy": 96.4})
            s = disease.status()
            self.assertTrue(s["ready"])
            self.assertEqual((s["classes"], s["accuracy"]), (1, 96.4))
        finally:
            disease._state.clear()
            disease._state.update(saved)


class DiseaseKnowledge(unittest.TestCase):
    def test_every_plantvillage_class_has_advice(self):
        from ml.disease_info import lookup
        classes = """Apple___Apple_scab Apple___Black_rot Apple___Cedar_apple_rust Apple___healthy Blueberry___healthy
Cherry_(including_sour)___Powdery_mildew Cherry_(including_sour)___healthy
Corn_(maize)___Cercospora_leaf_spot_Gray_leaf_spot Corn_(maize)___Common_rust_ Corn_(maize)___Northern_Leaf_Blight Corn_(maize)___healthy
Grape___Black_rot Grape___Esca_(Black_Measles) Grape___Leaf_blight_(Isariopsis_Leaf_Spot) Grape___healthy
Orange___Haunglongbing_(Citrus_greening) Peach___Bacterial_spot Peach___healthy Pepper,_bell___Bacterial_spot Pepper,_bell___healthy
Potato___Early_blight Potato___Late_blight Potato___healthy Raspberry___healthy Soybean___healthy Squash___Powdery_mildew
Strawberry___Leaf_scorch Strawberry___healthy Tomato___Bacterial_spot Tomato___Early_blight Tomato___Late_blight
Tomato___Leaf_Mold Tomato___Septoria_leaf_spot Tomato___Spider_mites_Two-spotted_spider_mite Tomato___Target_Spot
Tomato___Tomato_Yellow_Leaf_Curl_Virus Tomato___Tomato_mosaic_virus Tomato___healthy""".split()
        self.assertEqual(len(classes), 38)
        generic = lookup("Tomato___healthy")[2]
        for name in classes:
            crop_name, disease_name, info = lookup(name)
            self.assertTrue(crop_name and disease_name, name)
            self.assertTrue(info["symptoms"] and info["treatment"] and info["prevention"], name)
            if "healthy" not in name:
                self.assertIsNot(info, generic, f"{name} fell through to the 'healthy' advice")


if __name__ == "__main__":
    unittest.main()
