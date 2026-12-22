"""Shipment fraud risk model.

There is no public labelled freight-fraud dataset, so training data is SYNTHETIC:
realistic shipments are generated per transport mode, and a share are turned into
known fraud patterns. Labels get 2% noise and normal shipments get natural variance,
so the model has to learn patterns rather than memorise thresholds.

Fraud patterns modelled:
  * phantom shipment  - declared transit time far shorter than physically possible
  * price inflation   - freight charge well above the typical rate for the mode
  * diversion         - large route deviation together with extra custody handoffs
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_PATH = MODEL_DIR / "fraud_model.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"

MODES = ["road", "rail", "sea", "air"]
SPEED_KMH = {"road": 55, "rail": 45, "sea": 30, "air": 650}            # door-to-door average
HANDLING_H = {"road": 4, "rail": 12, "sea": 48, "air": 10}             # loading, customs, etc.
RATE_INR_PER_TKM = {"road": 3.2, "rail": 1.6, "sea": 0.9, "air": 28.0}  # typical freight rate
FEATURES = ["time_ratio", "price_ratio", "route_deviation_pct", "handoffs", "distance_km", "weight_tonnes"] + [f"mode_{m}" for m in MODES]
THRESHOLD = 0.5


def expected_hours(distance_km: float, mode: str) -> float:
    return distance_km / SPEED_KMH[mode] + HANDLING_H[mode]


def expected_price(distance_km: float, weight_tonnes: float, mode: str) -> float:
    return distance_km * weight_tonnes * RATE_INR_PER_TKM[mode]


def features(row: dict) -> dict:
    """Turn a raw shipment into model features (ratios against what is normal for the route)."""
    mode = row["mode"]
    feats = {
        "time_ratio": row["declared_hours"] / expected_hours(row["distance_km"], mode),
        "price_ratio": row["price_inr"] / expected_price(row["distance_km"], row["weight_tonnes"], mode),
        "route_deviation_pct": row["route_deviation_pct"],
        "handoffs": row["handoffs"],
        "distance_km": row["distance_km"],
        "weight_tonnes": row["weight_tonnes"],
    }
    feats.update({f"mode_{m}": int(mode == m) for m in MODES})
    return feats


def generate_dataset(n: int = 6000, fraud_rate: float = 0.12, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        mode = rng.choice(MODES, p=[0.55, 0.2, 0.15, 0.1])
        distance = float(rng.uniform(50, 2500 if mode in ("road", "rail") else 9000))
        weight = float(rng.uniform(0.2, 25 if mode != "air" else 3))
        row = {
            "mode": mode,
            "distance_km": distance,
            "weight_tonnes": weight,
            "declared_hours": expected_hours(distance, mode) * rng.normal(1.0, 0.18),
            "price_inr": expected_price(distance, weight, mode) * rng.lognormal(0, 0.18),
            "route_deviation_pct": abs(rng.normal(4, 4)),
            "handoffs": int(rng.integers(1, 4)),
            "fraud": 0,
            "pattern": "normal",
        }
        if rng.random() < fraud_rate:
            pattern = rng.choice(["phantom", "inflation", "diversion"])
            row["fraud"], row["pattern"] = 1, pattern
            if pattern == "phantom":
                row["declared_hours"] *= rng.uniform(0.15, 0.5)
            elif pattern == "inflation":
                row["price_inr"] *= rng.uniform(1.7, 4.0)
            else:
                row["route_deviation_pct"] = rng.uniform(25, 80)
                row["handoffs"] += int(rng.integers(2, 6))
        if rng.random() < 0.02:  # label noise: real data is never perfectly labelled
            row["fraud"] = 1 - row["fraud"]
        row["declared_hours"] = max(row["declared_hours"], 0.5)
        rows.append(row)
    return pd.DataFrame(rows)


def train(seed: int = 42) -> dict:
    df = generate_dataset(seed=seed)
    X = pd.DataFrame([features(r) for r in df.to_dict("records")])[FEATURES]
    y = df["fraud"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)

    model = RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=3, class_weight="balanced", random_state=seed, n_jobs=-1)
    model.fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= THRESHOLD).astype(int)
    metrics = {
        "dataset": "synthetic (see sdg/fraud.py)",
        "rows": len(df),
        "fraud_share": round(float(y.mean()), 3),
        "test_rows": len(y_test),
        "precision": round(float(precision_score(y_test, pred)), 3),
        "recall": round(float(recall_score(y_test, pred)), 3),
        "f1": round(float(f1_score(y_test, pred)), 3),
        "roc_auc": round(float(roc_auc_score(y_test, proba)), 3),
        "feature_importance": {f: round(float(i), 3) for f, i in sorted(zip(FEATURES, model.feature_importances_), key=lambda x: -x[1])},
    }
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    return metrics


_model = None


def load_model():
    """Load the trained model, training it first if it isn't on disk yet (takes a few seconds)."""
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            train()
        _model = joblib.load(MODEL_PATH)
    return _model


def score(shipment: dict) -> dict:
    """Fraud probability plus plain-language reasons a reviewer can check."""
    if shipment["mode"] not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    for key in ("distance_km", "weight_tonnes", "declared_hours", "price_inr"):
        if not float(shipment[key]) > 0:
            raise ValueError(f"{key} must be positive")
    if float(shipment.get("route_deviation_pct", 0)) < 0 or int(shipment.get("handoffs", 1)) < 1:
        raise ValueError("route_deviation_pct must be >= 0 and handoffs >= 1")

    row = {
        "mode": shipment["mode"],
        "distance_km": float(shipment["distance_km"]),
        "weight_tonnes": float(shipment["weight_tonnes"]),
        "declared_hours": float(shipment["declared_hours"]),
        "price_inr": float(shipment["price_inr"]),
        "route_deviation_pct": float(shipment.get("route_deviation_pct", 0)),
        "handoffs": int(shipment.get("handoffs", 1)),
    }
    feats = features(row)
    proba = float(load_model().predict_proba(pd.DataFrame([feats])[FEATURES])[0, 1])

    reasons = []
    if feats["time_ratio"] < 0.6:
        reasons.append(f"Declared transit time is {feats['time_ratio']:.0%} of what this route normally takes")
    if feats["price_ratio"] > 1.5:
        reasons.append(f"Freight charge is {feats['price_ratio']:.1f}x the typical {row['mode']} rate")
    if feats["route_deviation_pct"] > 20:
        reasons.append(f"Route deviates {feats['route_deviation_pct']:.0f}% from the planned distance")
    if row["handoffs"] >= 5:
        reasons.append(f"{row['handoffs']} custody handoffs (usually 1 to 3)")

    level = "high" if proba >= 0.7 else "medium" if proba >= THRESHOLD else "low"
    return {"probability": round(proba, 3), "risk": level, "flagged": proba >= THRESHOLD, "reasons": reasons}


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
