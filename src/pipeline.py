# -*- coding: utf-8 -*-
"""PulseRisk end-to-end pipeline: CSV -> MongoDB -> ML -> MongoDB."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import ARTIFACT_DIR, DOCS_DIR, RAW_DIR
from src.db import get_db

NUMERIC = [
    "tenure_months", "monthly_charge", "support_calls",
    "data_usage_gb", "payment_delay_days", "auto_pay",
]
CATEGORICAL = ["contract_type"]


def seed_db(csv_path=None):
    csv_path = Path(csv_path or RAW_DIR / "customers.csv")
    df = pd.read_csv(csv_path)
    db = get_db()
    db.customers.delete_many({})
    records = df.to_dict(orient="records")
    db.customers.insert_many(records)
    db.customers.create_index("customer_id", unique=True, name="uq_customer_id")
    db.customers.create_index([("contract_type", 1), ("churn", 1)], name="idx_contract_churn")
    return len(records)


def load_customers():
    db = get_db()
    docs = list(db.customers.find({}, {"_id": 0}))
    return pd.DataFrame(docs)


def build_pipeline(random_state=42):
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    clf = RandomForestClassifier(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        random_state=random_state,
        n_jobs=-1,
    )
    return Pipeline([("preprocess", pre), ("model", clf)])


def train_and_score():
    started = time.perf_counter()
    df = load_customers()
    if df.empty:
        raise RuntimeError("customers collection is empty; run with --seed-db first")

    X = df[NUMERIC + CATEGORICAL]
    y = df["churn"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    pipeline = build_pipeline()
    fit_start = time.perf_counter()
    pipeline.fit(X_train, y_train)
    fit_seconds = time.perf_counter() - fit_start

    proba_test = pipeline.predict_proba(X_test)[:, 1]
    pred_test = (proba_test >= 0.5).astype(int)
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, pred_test)), 4),
        "precision": round(float(precision_score(y_test, pred_test)), 4),
        "recall": round(float(recall_score(y_test, pred_test)), 4),
        "f1": round(float(f1_score(y_test, pred_test)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, proba_test)), 4),
    }
    cm = confusion_matrix(y_test, pred_test).astype(int).tolist()
    report_text = classification_report(y_test, pred_test, digits=4)

    # Refit on all customers for the batch scoring stored back in MongoDB.
    final_model = clone(pipeline)
    final_model.fit(X, y)
    all_proba = final_model.predict_proba(X)[:, 1]

    run_id = "run_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    created_at = datetime.now(timezone.utc).isoformat()

    pre = final_model.named_steps["preprocess"]
    names = pre.get_feature_names_out().tolist()
    importances = final_model.named_steps["model"].feature_importances_
    feature_importance = {
        name.replace("num__", "").replace("cat__", ""): round(float(val), 4)
        for name, val in sorted(zip(names, importances), key=lambda t: t[1], reverse=True)
    }

    run_doc = {
        "run_id": run_id,
        "model_type": "RandomForestClassifier",
        "hyperparameters": {
            "n_estimators": 300, "max_depth": 8, "min_samples_leaf": 5,
            "class_weight": "balanced_subsample", "random_state": 42, "test_size": 0.20,
        },
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "churn_rate": round(float(y.mean()), 4),
        "metrics": metrics,
        "confusion_matrix": cm,
        "feature_importances": feature_importance,
        "fit_seconds": round(float(fit_seconds), 3),
        "total_seconds": round(float(time.perf_counter() - started), 3),
        "created_at": created_at,
        "decision_threshold": 0.5,
    }

    db = get_db()
    db.model_runs.create_index("run_id", unique=True, name="uq_run_id")
    db.model_runs.insert_one(run_doc)

    risk_bands = np.where(all_proba >= 0.50, "high", np.where(all_proba >= 0.25, "medium", "low"))
    prediction_docs = []
    for cid, prob, band, actual in zip(df["customer_id"], all_proba, risk_bands, df["churn"].astype(int)):
        prediction_docs.append({
            "run_id": run_id,
            "customer_id": cid,
            "churn_probability": round(float(prob), 4),
            "predicted_churn": int(prob >= 0.5),
            "risk_band": str(band),
            "actual_churn": int(actual),
        })

    db.predictions.delete_many({"run_id": run_id})
    db.predictions.insert_many([dict(d) for d in prediction_docs])
    db.predictions.create_index("customer_id", name="idx_pred_customer")
    db.predictions.create_index(
        [("run_id", 1), ("risk_band", 1), ("churn_probability", -1)],
        name="idx_run_risk_prob",
    )

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, ARTIFACT_DIR / "churn_model.joblib")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "run_id": run_id,
        "metrics": metrics,
        "confusion_matrix": cm,
        "classification_report": report_text,
        "feature_importances": feature_importance,
        "dataset_size": int(len(df)),
        "risk_band_counts": pd.Series(risk_bands).value_counts().to_dict(),
        "sample_predictions": sorted(prediction_docs, key=lambda d: d["churn_probability"], reverse=True)[:10],
    }
    (DOCS_DIR / "last_run.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps({
        "run_id": run_id, "dataset_size": len(df), "train_size": len(X_train),
        "test_size": len(X_test), "metrics": metrics, "confusion_matrix": cm,
        "fit_seconds": run_doc["fit_seconds"], "total_seconds": run_doc["total_seconds"],
        "risk_band_counts": summary["risk_band_counts"],
    }, indent=2))
    print("\nTop feature importances:")
    for k, v in list(feature_importance.items())[:6]:
        print(f"  {k}: {v:.4f}")
    print(f"\nSaved model to {ARTIFACT_DIR / 'churn_model.joblib'}")
    return run_id


def main():
    ap = argparse.ArgumentParser(description="PulseRisk ETL + ML pipeline")
    ap.add_argument("--seed-db", action="store_true", help="load data/raw/customers.csv into MongoDB")
    ap.add_argument("--train", action="store_true", help="read customers from MongoDB, train and save predictions")
    args = ap.parse_args()
    if not args.seed_db and not args.train:
        ap.print_help()
        return
    if args.seed_db:
        n = seed_db()
        print(f"seeded customers collection with {n} documents")
    if args.train:
        train_and_score()


if __name__ == "__main__":
    main()
