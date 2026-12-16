# -*- coding: utf-8 -*-
"""Measure the indexed vs collection-scan query time for the dashboard query."""
import json
import time

from src.config import DOCS_DIR
from src.db import get_db

INDEX_NAME = "idx_run_risk_prob"


def measure(coll, run_id, repeats=80):
    t0 = time.perf_counter()
    rows = []
    for _ in range(repeats):
        rows = list(
            coll.find(
                {"run_id": run_id, "risk_band": "high"},
                {"_id": 0, "customer_id": 1, "churn_probability": 1, "risk_band": 1},
            ).sort("churn_probability", -1).limit(20)
        )
    elapsed_ms = (time.perf_counter() - t0) * 1000 / repeats
    return round(elapsed_ms, 3), len(rows), rows[0] if rows else None


def main():
    db = get_db()
    run = db.model_runs.find_one(sort=[("created_at", -1)])
    if not run:
        raise SystemExit("no model_runs document; run pipeline first")
    run_id = run["run_id"]
    coll = db.predictions
    total_docs = coll.count_documents({})
    high_docs = coll.count_documents({"run_id": run_id, "risk_band": "high"})

    coll.create_index(
        [("run_id", 1), ("risk_band", 1), ("churn_probability", -1)],
        name=INDEX_NAME,
    )
    indexed_ms, returned, top = measure(coll, run_id)

    try:
        coll.drop_index(INDEX_NAME)
    except Exception:
        pass
    unindexed_ms, returned_no_idx, _ = measure(coll, run_id)
    coll.create_index(
        [("run_id", 1), ("risk_band", 1), ("churn_probability", -1)],
        name=INDEX_NAME,
    )

    result = {
        "run_id": run_id,
        "total_prediction_documents": total_docs,
        "high_risk_documents": high_docs,
        "repeats": 80,
        "returned_rows": returned,
        "indexed_avg_ms": indexed_ms,
        "unindexed_avg_ms": unindexed_ms,
        "speedup": round(unindexed_ms / indexed_ms, 2) if indexed_ms else None,
        "top_row": top,
    }
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
