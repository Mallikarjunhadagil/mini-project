"""Crop recommendation using the trained Random Forest model."""
import os
import threading

import joblib
import numpy as np
import pandas as pd
import sklearn

import config
from ml.train_crop import CSV_PATH, FEATURES, MODEL_PATH, train

_lock = threading.Lock()
_artifact = None

LABELS = {
    "N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)", "temperature": "Temperature",
    "humidity": "Humidity", "ph": "Soil pH", "rainfall": "Rainfall",
}
UNITS = {"N": "kg/ha", "P": "kg/ha", "K": "kg/ha", "temperature": "°C", "humidity": "%", "ph": "", "rainfall": "mm"}
LIMITS = {"N": (0, 300), "P": (0, 300), "K": (0, 400), "temperature": (-5, 55),
          "humidity": (0, 100), "ph": (3, 10), "rainfall": (0, 3000)}

SOILS = ["Alluvial", "Black (Regur)", "Red", "Laterite", "Sandy", "Loamy", "Clay"]
# crops that traditionally do well on a soil type (Loamy suits almost everything -> no adjustment)
SOIL_SUITS = {
    "Alluvial": {"rice", "maize", "jute", "banana", "lentil", "chickpea", "mango", "papaya"},
    "Black (Regur)": {"cotton", "chickpea", "pigeonpeas", "watermelon", "muskmelon", "grapes", "orange", "pomegranate", "maize", "lentil"},
    "Red": {"pigeonpeas", "mothbeans", "blackgram", "mungbean", "kidneybeans", "maize", "mango", "pomegranate", "coffee", "orange"},
    "Laterite": {"coffee", "coconut", "mango", "banana", "papaya", "orange"},
    "Sandy": {"watermelon", "muskmelon", "mothbeans", "coconut", "grapes", "pomegranate", "papaya"},
    "Clay": {"rice", "jute", "banana", "lentil"},
}
SOIL_BOOST = 1.3


def _load_or_train():
    """Use the saved model when it is usable; otherwise train a fresh one (takes about a second).

    A model saved by a different scikit-learn version can fail to load or behave differently,
    so it is retrained instead of risking a crash on someone else's computer.
    """
    if os.path.exists(MODEL_PATH):
        try:
            art = joblib.load(MODEL_PATH)
            same_lib = art.get("sklearn_version") == sklearn.__version__ and art.get("features") == FEATURES
            stale = os.path.exists(CSV_PATH) and str(art.get("source", "")).startswith("Synthetic")
            if same_lib and not stale:
                return art
        except Exception:  # corrupt file, incompatible pickle ...
            pass
    return train()


def load():
    """Load the saved model, training it first if it is missing or unusable."""
    global _artifact
    with _lock:
        if _artifact is None:
            _artifact = _load_or_train()
        return _artifact


def info():
    art = load()
    return {"trained": True, "accuracy": round(art["accuracy"] * 100, 1), "source": art["source"],
            "rows": art["rows"], "crops": len(art["crops"]),
            "synthetic": art["source"].startswith("Synthetic")}


def validate(raw):
    values, errors = {}, []
    for f in FEATURES:
        v = raw.get(f)
        if v in (None, ""):
            errors.append(f"{LABELS[f]} is required.")
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            errors.append(f"{LABELS[f]} must be a number.")
            continue
        lo, hi = LIMITS[f]
        if not lo <= v <= hi:
            errors.append(f"{LABELS[f]} should be between {lo} and {hi}.")
            continue
        values[f] = v
    return values, errors


def _explain(art, crop, values):
    rows, within = [], 0
    for f in FEATURES:
        r = art["ranges"][crop][f]
        lo, hi = r["p5"], r["p95"]
        v = values[f]
        if lo <= v <= hi:
            status, within = "ideal", within + 1
        elif v < lo:
            status = "low"
        else:
            status = "high"
        rows.append({"feature": f, "label": LABELS[f], "unit": UNITS[f], "value": v,
                     "ideal_min": round(lo, 1), "ideal_max": round(hi, 1), "status": status})
    return rows, within


def recommend(values, soil=None):
    art = load()
    x = pd.DataFrame([[values[f] for f in FEATURES]], columns=FEATURES)
    proba = art["model"].predict_proba(x)[0]
    crops = list(art["model"].classes_)

    adj = proba.copy()
    soil_note = None
    suits = SOIL_SUITS.get(soil or "")
    if suits:
        for i, c in enumerate(crops):
            if c in suits:
                adj[i] *= SOIL_BOOST
        adj = adj / adj.sum()

    order = np.argsort(-adj)[:4]
    best = crops[order[0]]
    explain_rows, within = _explain(art, best, values)

    if soil and soil != "Loamy":
        if suits and best in suits:
            soil_note = f"{best.title()} is also traditionally grown on {soil} soil, which supports this choice."
        elif suits:
            soil_note = f"{best.title()} is not typically associated with {soil} soil. Check drainage and local advice."
    elif soil == "Loamy":
        soil_note = "Loamy soil suits most crops, so it did not change the ranking."

    reasons = [f"{r['label']} ({r['value']:g}{(' ' + r['unit']) if r['unit'] else ''}) is in the ideal range "
               f"for {best} ({r['ideal_min']:g} to {r['ideal_max']:g})."
               for r in explain_rows if r["status"] == "ideal"]
    concerns = [f"{r['label']} is {r['status']} for {best}: you entered {r['value']:g}, ideal is "
                f"{r['ideal_min']:g} to {r['ideal_max']:g}."
                for r in explain_rows if r["status"] != "ideal"]

    return {
        "best": {"crop": best, "confidence": round(float(adj[order[0]]) * 100, 1)},
        "alternatives": [{"crop": crops[i], "confidence": round(float(adj[i]) * 100, 1)} for i in order[1:]],
        "match_summary": f"{within} of {len(FEATURES)} conditions are in the ideal range for {best}.",
        "reasons": reasons,
        "concerns": concerns,
        "conditions": explain_rows,
        "soil_note": soil_note,
        "model": info(),
    }
