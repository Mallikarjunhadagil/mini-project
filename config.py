"""Central configuration. Values come from environment variables / the .env file."""
import os
import secrets

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _flag(name):
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def _secret_key():
    """Use SECRET_KEY from .env; otherwise create a random one once and keep it in .secret_key."""
    key = os.getenv("SECRET_KEY", "").strip()
    if key and key != "change-this-to-a-long-random-string":
        return key
    path = os.path.join(BASE_DIR, ".secret_key")
    try:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                saved = fh.read().strip()
            if saved:
                return saved
        key = secrets.token_hex(32)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(key)
        return key
    except OSError:
        return secrets.token_hex(32)  # read-only folder: sessions last until the app restarts


SECRET_KEY = _secret_key()
# Hosting: set DATABASE_PATH / UPLOAD_PATH to put the data somewhere else (e.g. a mounted volume).
DATABASE = os.getenv("DATABASE_PATH", "").strip() or os.path.join(BASE_DIR, "farm.db")

# Weather: OpenWeatherMap when a key is set, otherwise Open-Meteo (free, no key needed).
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()
# Market prices: needs a free data.gov.in key; without it clearly-labelled sample data is shown.
DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "").strip()

# DEMO_MODE=1 shows labelled SAMPLE weather and prices (useful for demos without internet).
DEMO_MODE = _flag("DEMO_MODE")

MODEL_DIR = os.path.join(BASE_DIR, "models")
DATA_DIR = os.path.join(BASE_DIR, "data")
DISEASE_CONF_THRESHOLD = float(os.getenv("DISEASE_CONF_THRESHOLD", "0.70"))

MAX_UPLOAD_MB = 8

# Farm Connect marketplace
UPLOAD_DIR = os.getenv("UPLOAD_PATH", "").strip() or os.path.join(BASE_DIR, "uploads")                      # product and profile photos (served by the app)
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
MAX_PRODUCT_IMAGES = 5
MAX_IMAGE_MB = 5
