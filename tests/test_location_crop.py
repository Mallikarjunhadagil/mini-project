"""Location-based crop advice (for farmers without NPK values)."""
import os
import sys
import tempfile
import unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "loc.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")

import app as app_module  # noqa: E402
import db  # noqa: E402
from data.crop_profiles import PROFILES  # noqa: E402
from data.karnataka_districts import DISTRICTS  # noqa: E402
from services import location_crop as L  # noqa: E402


class Service(unittest.TestCase):
    def test_data_is_consistent(self):
        self.assertEqual(len(DISTRICTS), 31)
        for d, (soil, rain, crops) in DISTRICTS.items():
            for c in crops:
                self.assertIn(c, PROFILES, d)

    def test_kalaburagi_priority_is_toor(self):
        r = L.recommend("Kalaburagi", None, False, date(2027, 6, 20))
        self.assertEqual(r["priority"][0]["key"], "toor")
        self.assertTrue(r["priority"][0]["sow_now"])
        self.assertNotIn("Toor dal (pigeon pea)", [c["name"] for c in r["others"]])
        self.assertEqual(r["soil"], "Black (Regur)")

    def test_out_of_season_warning(self):
        r = L.recommend("Kalaburagi", None, False, date(2026, 12, 10))
        self.assertTrue(any("not the sowing time" in w for w in r["priority"][0]["warnings"]))

    def test_water_changes_the_list(self):
        dry = {c["key"] for c in L.recommend("Kalaburagi", None, False, date(2027, 6, 20))["others"]}
        wet = L.recommend("Kalaburagi", None, True, date(2027, 6, 20))
        self.assertNotIn("banana", dry)
        self.assertNotIn("sugarcane", dry)
        paddy_warn = L.recommend("Koppal", None, False, date(2027, 6, 20))["priority"][0]
        self.assertEqual(paddy_warn["key"], "paddy")
        self.assertTrue(any("irrigation" in w for w in paddy_warn["warnings"]))
        self.assertEqual(L.recommend("Koppal", None, True, date(2027, 6, 20))["priority"][0]["warnings"], [])
        self.assertTrue(wet["has_water"])

    def test_hill_crops_only_in_wet_districts(self):
        self.assertNotIn("coffee", {c["key"] for c in L.recommend("Kalaburagi", None, True, date(2027, 6, 20))["others"]})
        self.assertEqual(L.recommend("Kodagu", None, True)["priority"][0]["key"], "coffee")

    def test_unknown_state_gets_generic_list_with_note(self):
        r = L.recommend("", "Red", False, date(2027, 6, 20), state="Punjab")
        self.assertEqual(r["priority"], [])
        self.assertTrue(r["others"])
        self.assertIn("Karnataka", r["notes"][0])

    def test_district_name_matching(self):
        self.assertEqual(L.match_district("Kalaburagi District"), "Kalaburagi")
        self.assertEqual(L.match_district("Gulbarga"), "Kalaburagi")
        self.assertIsNone(L.match_district("Pune"))

    def test_water_parsing(self):
        els = [{"tags": {"waterway": "river", "name": "Bhima"}, "center": {"lat": 17.30, "lon": 76.90}},
               {"tags": {"waterway": "canal"}, "center": {"lat": 17.34, "lon": 76.83}},
               {"tags": {"waterway": "dam", "name": "Sonna"}, "center": {"lat": 17.40, "lon": 76.95}},
               {"tags": {"natural": "wood"}, "center": {"lat": 17.34, "lon": 76.83}}]
        out = L.parse_water(els, 17.33, 76.83)
        self.assertEqual([o["kind"] for o in out][0], "Canal")
        self.assertEqual({o["kind"] for o in out}, {"Canal", "River", "Dam"})

    def test_csv_overrides_ranking(self):
        csvp = os.path.join(_tmp, "d.csv")
        with open(csvp, "w") as fh:
            fh.write("State,District,Crop,Area\nKarnataka,Gulbarga,Jowar,900\nKarnataka,Gulbarga,Arhar/Tur,100\nKarnataka,Gulbarga,Cotton,500\n")
        with mock.patch.object(L, "CSV_PATH", csvp):
            r = L.recommend("Kalaburagi", None, False, date(2027, 6, 20))
        self.assertEqual([c["key"] for c in r["priority"]], ["jowar", "cotton", "toor"])


class Api(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        app_module.app.config["TESTING"] = True
        self.c = app_module.app.test_client()

    def test_page_has_both_parts(self):
        t = self.c.get("/crop").get_data(as_text=True)
        self.assertIn("I know my soil NPK values", t)
        self.assertIn("use my location", t)
        self.assertIn('id="cropForm"', t)
        self.assertIn("<option>Kalaburagi</option>", t)

    def test_crop_location_api(self):
        r = self.c.post("/api/crop/location", json={"district": "Gulbarga", "water": {"borewell": True}})
        j = r.get_json()
        self.assertEqual((r.status_code, j["district"], j["priority"][0]["key"], j["has_water"]), (200, "Kalaburagi", "toor", True))
        self.assertEqual(self.c.post("/api/crop/location", json={}).status_code, 400)
        self.assertEqual(self.c.post("/api/crop/location", json={"district": "Kalaburagi", "soil": "Moon"}).status_code, 400)

    def test_resolve_and_water_endpoints(self):
        loc = {"lat": 17.33, "lon": 76.83, "name": "Kalaburagi", "district": "Kalaburagi", "state": "Karnataka"}
        with mock.patch("services.location_crop.reverse", return_value=dict(loc)):
            j = self.c.get("/api/location/resolve?lat=17.33&lon=76.83").get_json()
        self.assertIn("google.com/maps", j["maps"]["open"])
        self.assertIn("output=embed", j["maps"]["embed"])
        self.assertEqual(self.c.get("/api/location/resolve?lat=abc&lon=1").status_code, 400)
        with mock.patch("services.location_crop.water_features", return_value=[{"kind": "River", "name": "Bhima", "km": 2.0}]):
            self.assertEqual(self.c.get("/api/location/water?lat=17.3&lon=76.8").get_json()["features"][0]["name"], "Bhima")
        with mock.patch("services.location_crop.water_features", side_effect=L.LocationError("down")):
            self.assertEqual(self.c.get("/api/location/water?lat=17.3&lon=76.8").status_code, 502)


if __name__ == "__main__":
    unittest.main()
