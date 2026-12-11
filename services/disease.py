"""Plant disease detection with a CNN (MobileNetV2 trained on PlantVillage).

Needs two things that are NOT shipped with the code:
  1. TensorFlow installed (pip install tensorflow, Python 3.10 - 3.12)
  2. A trained model: models/disease_model.keras + models/disease_classes.json
     (create them with:  python ml/train_disease.py <path-to-PlantVillage-folder>)

Until both exist the feature runs in DEMONSTRATION MODE: it makes no diagnosis at all
(it never invents a result) and explains what is missing.
"""
import io
import json
import os
import threading

import numpy as np
from PIL import Image, ImageOps

import config
from ml.disease_info import lookup

MODEL_PATH = os.path.join(config.MODEL_DIR, "disease_model.keras")
CLASSES_PATH = os.path.join(config.MODEL_DIR, "disease_classes.json")
META_PATH = os.path.join(config.MODEL_DIR, "disease_meta.json")
IMG_SIZE = 224

_lock = threading.Lock()
_state = {"loaded": False, "model": None, "classes": None, "problem": None}


def _load():
    with _lock:
        if _state["loaded"]:
            return
        _state["loaded"] = True
        try:
            import tensorflow as tf  # noqa: WPS433 (imported lazily on purpose)
        except Exception:
            _state["problem"] = "TensorFlow is not installed (pip install tensorflow, Python 3.10 to 3.12)."
            return
        if not (os.path.exists(MODEL_PATH) and os.path.exists(CLASSES_PATH)):
            _state["problem"] = ("No trained model found. Train one with "
                                 "'python ml/train_disease.py <PlantVillage folder>' and restart the app.")
            return
        try:
            _state["model"] = tf.keras.models.load_model(MODEL_PATH)
            with open(CLASSES_PATH, encoding="utf-8") as fh:
                _state["classes"] = json.load(fh)
        except Exception as exc:
            _state["model"] = None
            _state["problem"] = f"The model file could not be loaded: {exc}"
            return
        try:  # written by ml/train_disease.py; optional
            with open(META_PATH, encoding="utf-8") as fh:
                _state["meta"] = json.load(fh)
        except (OSError, ValueError):
            _state["meta"] = {}


def status():
    _load()
    ready = _state["model"] is not None
    meta = _state.get("meta") or {}
    return {"ready": ready, "mode": "model" if ready else "demo", "problem": _state["problem"],
            "classes": len(_state["classes"]) if ready else 0, "accuracy": meta.get("val_accuracy")}


def _quality_problem(img):
    """Return a message if the photo is clearly unusable, else None."""
    w, h = img.size
    if min(w, h) < 96:
        return "The image is too small. Please upload a larger, closer photo of the leaf."
    gray = np.asarray(ImageOps.grayscale(img.resize((256, 256))), dtype=np.float32)
    if gray.mean() < 25:
        return "The photo is too dark. Take it in daylight."
    if gray.mean() > 245:
        return "The photo is overexposed. Avoid direct glare."
    lap = (4 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:])
    if lap.var() < 15:
        return "The photo looks blurry. Hold the phone steady and focus on a single leaf."
    return None


def analyze(image_bytes):
    _load()
    if _state["model"] is None:
        return {"mode": "demo", "diagnosed": False,
                "message": "Disease detection is in demonstration mode, so no diagnosis was made. " + (_state["problem"] or "")}

    try:
        img = Image.open(io.BytesIO(image_bytes))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception:
        return {"mode": "model", "diagnosed": False, "retry": True,
                "message": "That file could not be read as an image. Please upload a JPG or PNG photo."}

    problem = _quality_problem(img)
    if problem:
        return {"mode": "model", "diagnosed": False, "retry": True, "message": problem}

    arr = np.asarray(img.resize((IMG_SIZE, IMG_SIZE)), dtype=np.float32)[None, ...]
    probs = _state["model"].predict(arr, verbose=0)[0]
    classes = _state["classes"]
    order = np.argsort(-probs)[:3]
    top_conf = float(probs[order[0]])
    top3 = [{"label": " - ".join(x for x in lookup(classes[i])[:2] if x), "confidence": round(float(probs[i]) * 100, 1)}
            for i in order]

    if top_conf < config.DISEASE_CONF_THRESHOLD:
        return {"mode": "model", "diagnosed": False, "retry": True, "top_guesses": top3,
                "message": (f"The model is not confident enough ({top_conf * 100:.0f}%) to give a reliable diagnosis. "
                            "Please upload another clear, well-lit photo of a single leaf against a plain background.")}

    crop, disease, info = lookup(classes[order[0]])
    healthy = "healthy" in disease.lower()
    return {
        "mode": "model", "diagnosed": True, "crop": crop, "disease": disease, "healthy": healthy,
        "confidence": round(top_conf * 100, 1), "symptoms": info["symptoms"],
        "treatment": info["treatment"], "prevention": info["prevention"], "top_guesses": top3,
        "disclaimer": "This is an AI estimate. Confirm with a local agriculture expert before spraying chemicals.",
    }
