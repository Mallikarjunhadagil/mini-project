"""Landing-page photography. Photos live in static/farmconnect/photos/ and are described by photos.json
(written by tools/fetch_photos.py, which records each photographer's credit). A missing photo returns None, and
the templates then draw a plain green fallback, so the page never shows a broken image."""
import json
import os

from flask import url_for

import config

DIR = os.path.join(config.BASE_DIR, "static", "farmconnect", "photos")

SLOTS = {   # slot -> (what it should show, search query used by tools/fetch_photos.py)
    "hero": ("Indian farmer standing in a green field holding freshly harvested vegetables", "indian farmer holding vegetables green field"),
    "farmer_card": ("Indian farmer standing in a green field", "indian farmer standing green field portrait"),
    "supermarket_card": ("Modern supermarket with fresh fruit and vegetables", "supermarket fresh vegetables fruits aisle"),
    "field_work": ("Indian farmer working in a green field", "indian farmer working in green field"),
    "tomato_harvest": ("Farmer harvesting tomatoes", "farmer harvesting tomatoes"),
    "onion_harvest": ("Farmer harvesting onions", "farmer harvesting onions"),
    "vegetable_farm": ("Farmer standing in a vegetable farm", "farmer standing in vegetable farm"),
    "crates": ("Fresh vegetables arranged in agricultural crates", "fresh vegetables in crates"),
    "wholesale_market": ("Wholesale vegetable market", "wholesale vegetable market india"),
    "transport": ("Farmers transporting produce", "farmers transporting vegetables truck india"),
    "chef": ("Restaurant chef preparing fresh vegetables", "chef preparing fresh vegetables kitchen"),
    "warehouse": ("Large agricultural warehouse", "agricultural warehouse storage grain"),
    "loading": ("Farmers loading vegetables into a transport vehicle", "loading vegetables into truck farmers"),
}


def manifest():
    try:
        with open(os.path.join(DIR, "photos.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def photo(slot):
    info = manifest().get(slot)
    if not info or not os.path.exists(os.path.join(DIR, os.path.basename(info.get("file", "")))):
        return None
    return {"url": url_for("static", filename="farmconnect/photos/" + os.path.basename(info["file"])),
            "alt": info.get("alt") or SLOTS.get(slot, ("", ""))[0],
            "credit": info.get("credit", ""), "credit_url": info.get("credit_url", "")}


def credits():
    out = []
    for slot, info in manifest().items():
        if info.get("credit") and os.path.exists(os.path.join(DIR, os.path.basename(info.get("file", "")))):
            out.append({"slot": slot, **info})
    return out
