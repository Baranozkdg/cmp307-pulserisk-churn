# -*- coding: utf-8 -*-
"""Read-only checks that show the MongoDB collections, indexes and query results."""
import json

from src.db import get_db


def main():
    db = get_db()
    run = db.model_runs.find_one(sort=[("created_at", -1)], projection={"_id": 0})
    run_id = run["run_id"]
    summary = {
        "database": db.name,
        "collections": sorted(db.list_collection_names()),
        "counts": {
            "customers": db.customers.count_documents({}),
            "predictions": db.predictions.count_documents({"run_id": run_id}),
            "high_risk": db.predictions.count_documents({"run_id": run_id, "risk_band": "high"}),
        },
        "indexes": {
            "customers": db.customers.index_information(),
            "predictions": db.predictions.index_information(),
            "model_runs": db.model_runs.index_information(),
        },
        "sample_customer": db.customers.find_one({}, {"_id": 0}),
        "sample_prediction": db.predictions.find_one(
            {"run_id": run_id}, {"_id": 0}, sort=[("churn_probability", -1)]
        ),
        "top3_high_risk": list(
            db.predictions.find(
                {"run_id": run_id, "risk_band": "high"},
                {"_id": 0, "customer_id": 1, "churn_probability": 1, "risk_band": 1},
            ).sort("churn_probability", -1).limit(3)
        ),
        "band_counts": list(
            db.predictions.aggregate([
                {"$match": {"run_id": run_id}},
                {"$group": {"_id": "$risk_band", "count": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ])
        ),
        "run_metrics": run["metrics"],
    }
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
