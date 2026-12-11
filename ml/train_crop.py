"""Train the crop recommendation model (Random Forest).

Usage:
    python ml/train_crop.py

Data:
  * If data/Crop_recommendation.csv exists (the public Kaggle "Crop Recommendation
    Dataset", columns N,P,K,temperature,humidity,ph,rainfall,label) it is used.
  * Otherwise a training set is GENERATED from typical growing-condition ranges for
    22 crops (modelled on that dataset's published ranges). The model is genuinely
    trained, but on synthetic data - drop the real CSV in data/ and re-run this
    script for a model trained on measured data.
"""
import os
import sys

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
MODEL_PATH = os.path.join(config.MODEL_DIR, "crop_model.joblib")
CSV_PATH = os.path.join(config.DATA_DIR, "Crop_recommendation.csv")

# crop: (N, P, K, temperature C, humidity %, pH, rainfall mm) as (mean, std)
PROFILES = {
    "rice":        [(80, 10), (48, 8), (40, 5), (23.7, 2), (82, 3), (6.4, 0.8), (236, 40)],
    "maize":       [(77, 12), (48, 8), (20, 5), (22.4, 2.5), (65, 5), (6.2, 0.5), (85, 15)],
    "chickpea":    [(40, 8), (68, 10), (80, 8), (18.9, 2), (17, 3), (7.3, 0.5), (80, 12)],
    "kidneybeans": [(20, 8), (68, 8), (20, 5), (20, 3), (21, 3), (5.7, 0.4), (106, 15)],
    "pigeonpeas":  [(20, 8), (68, 8), (20, 5), (27.7, 3), (49, 8), (5.8, 0.6), (149, 25)],
    "mothbeans":   [(21, 8), (48, 8), (20, 5), (28, 3), (53, 7), (6.8, 0.9), (51, 10)],
    "mungbean":    [(21, 8), (47, 8), (20, 5), (28.5, 1), (85, 3), (6.7, 0.4), (48, 8)],
    "blackgram":   [(40, 8), (67, 8), (19, 5), (30, 2.5), (65, 4), (7.1, 0.5), (68, 8)],
    "lentil":      [(19, 8), (68, 8), (19, 5), (25, 5), (65, 5), (6.9, 0.5), (46, 10)],
    "pomegranate": [(19, 8), (19, 6), (40, 5), (21.8, 3), (90, 3), (6.4, 0.5), (108, 12)],
    "banana":      [(100, 10), (82, 10), (50, 5), (27.4, 1), (80, 3), (6.0, 0.4), (105, 12)],
    "mango":       [(20, 8), (27, 6), (30, 5), (31.2, 2), (50, 5), (5.8, 0.5), (95, 12)],
    "grapes":      [(23, 8), (132, 8), (200, 6), (23.8, 5), (82, 3), (6.0, 0.5), (70, 8)],
    "watermelon":  [(99, 8), (17, 6), (50, 5), (25.6, 1.5), (85, 3), (6.5, 0.4), (50, 8)],
    "muskmelon":   [(100, 8), (17, 6), (50, 5), (28.7, 1), (92, 2), (6.4, 0.4), (25, 5)],
    "apple":       [(21, 8), (134, 8), (200, 6), (22.6, 1.5), (92, 2), (5.9, 0.4), (113, 10)],
    "orange":      [(20, 8), (17, 6), (10, 3), (22.8, 3), (92, 2), (7.0, 0.5), (110, 12)],
    "papaya":      [(50, 8), (59, 8), (50, 5), (33.7, 2.5), (92, 2), (6.7, 0.4), (143, 30)],
    "coconut":     [(22, 8), (17, 6), (30, 5), (27.4, 1), (95, 2), (6.0, 0.5), (175, 30)],
    "cotton":      [(118, 10), (46, 8), (20, 5), (24, 1.5), (80, 3), (6.9, 0.5), (80, 10)],
    "jute":        [(78, 10), (46, 8), (40, 5), (25, 1.5), (80, 3), (6.7, 0.5), (175, 25)],
    "coffee":      [(101, 10), (28, 6), (30, 5), (25.5, 1.5), (58, 5), (6.8, 0.4), (158, 20)],
}
CLIP = {"N": (0, 140), "P": (5, 145), "K": (5, 205), "temperature": (8, 44),
        "humidity": (14, 100), "ph": (3.5, 9.9), "rainfall": (20, 300)}


def synthetic_dataset(per_crop=300, seed=42):
    rng = np.random.default_rng(seed)
    frames = []
    for crop, params in PROFILES.items():
        data = {f: rng.normal(m, s, per_crop) for f, (m, s) in zip(FEATURES, params)}
        df = pd.DataFrame(data)
        for f, (lo, hi) in CLIP.items():
            df[f] = df[f].clip(lo, hi)
        df["label"] = crop
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def train():
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH)
        source = "Kaggle Crop Recommendation dataset (data/Crop_recommendation.csv)"
    else:
        df = synthetic_dataset()
        source = "Synthetic data generated from typical crop growing-condition ranges"

    X, y = df[FEATURES], df["label"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    model = RandomForestClassifier(n_estimators=150, min_samples_leaf=3, random_state=42, n_jobs=-1)
    model.fit(X_tr, y_tr)
    accuracy = float(accuracy_score(y_te, model.predict(X_te)))

    model.fit(X, y)  # final model uses all rows

    ranges = {}
    for crop, grp in df.groupby("label"):
        ranges[crop] = {
            f: {"mean": float(grp[f].mean()), "p5": float(grp[f].quantile(0.05)), "p95": float(grp[f].quantile(0.95))}
            for f in FEATURES
        }

    artifact = {"model": model, "features": FEATURES, "crops": list(model.classes_),
                "accuracy": accuracy, "source": source, "rows": int(len(df)), "ranges": ranges,
                "sklearn_version": sklearn.__version__}
    try:
        os.makedirs(config.MODEL_DIR, exist_ok=True)
        joblib.dump(artifact, MODEL_PATH, compress=3)
    except OSError:
        pass  # read-only folder: keep the model in memory for this run
    return artifact


if __name__ == "__main__":
    art = train()
    print(f"Saved {MODEL_PATH}")
    print(f"Data source : {art['source']}")
    print(f"Rows        : {art['rows']}")
    print(f"Hold-out accuracy: {art['accuracy'] * 100:.1f}%")
