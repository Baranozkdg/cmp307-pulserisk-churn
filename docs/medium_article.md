# Predicting Customer Churn with MongoDB and a Random Forest

*Medium article draft for the CMP307 Database Management Systems project — Baran Ozakdag, 230408039*

Most machine learning tutorials start with `pd.read_csv()` and end with a printed accuracy score.
The database is reduced to a file on disk. For a database course project I wanted to remove that
shortcut: the model should take its training data from the database and put its predictions back
into the database, so a separate application could serve the results.

The project is called **PulseRisk**. It predicts telecom customer churn with a Random Forest and
uses **MongoDB 8.0** as the only data store between the pipeline and the dashboard.

## Why MongoDB

A telecom customer record is a small, mostly flat object: tenure, monthly charge, support-call
count, data usage, payment delay, contract type, auto-pay flag and the churn label. In MongoDB that
is one document per customer. There are no joins to build a feature row and new attributes can be
added later without changing an existing table definition. The database held 1,800 synthetic
customers in the `customers` collection for this project; 27.2% of them were churners.

I also wanted the model's outputs to stay in the database. Predictions go into a separate
`predictions` collection and each training run writes one document to `model_runs` with its
metrics, hyperparameters, confusion matrix and feature importances. Keeping predictions separate
from customers means an old prediction run can stay in the database while customer records are
updated.

## The two-way data flow

The pipeline (`src/pipeline.py`) reads the data with PyMongo:

```python
docs = list(db.customers.find({}, {"_id": 0}))
```

It splits the 1,800 rows into 1,440 training and 360 test rows, with stratification on churn. A
scikit-learn `ColumnTransformer` scales the numeric columns and one-hot encodes the contract type.
The classifier is a `RandomForestClassifier` with 300 trees, a maximum depth of 8, a minimum leaf
size of 5 and `class_weight="balanced_subsample"` to give the smaller churn class more weight. The
test results were:

| Metric | Score |
|---|---:|
| Accuracy | 0.7806 |
| Precision | 0.5872 |
| Recall | 0.6531 |
| F1-score | 0.6184 |
| ROC-AUC | 0.8157 |

Accuracy alone can be misleading because churners are only about 27% of the data. Recall matters
more for a retention team: the model finds about 65% of the customers who actually churn. The
confusion matrix was 217 true negatives, 45 false positives, 34 false negatives and 64 true
positives. Tenure was the most important feature (0.4347), followed by data usage (0.1632),
monthly charge (0.1348) and support calls (0.1081).

After evaluation the pipeline writes 1,800 prediction documents back with `insert_many()`:

```json
{
  "run_id": "run_20261220T192707Z",
  "customer_id": "C0760",
  "churn_probability": 0.9455,
  "predicted_churn": 1,
  "risk_band": "high",
  "actual_churn": 1
}
```

## Reading the results back

The second half of the integration is a read-only dashboard written with Python's standard
`http.server`. It has no stored metric values. Every request reads the newest document from
`model_runs`, aggregates the risk-band counts, and runs this query for the high-risk list:

```python
db.predictions.find(
    {"run_id": run_id, "risk_band": "high"},
    {"_id": 0, "customer_id": 1, "churn_probability": 1, "risk_band": 1},
).sort("churn_probability", -1).limit(15)
```

That query is covered by a compound index on `(run_id, risk_band, churn_probability desc)`. To see
whether the index mattered I ran the query 80 times with the index and 80 times without it. The
average time was **1.699 ms** with the index and **4.761 ms** without it — 2.8 times faster. The
absolute numbers are small because 1,800 documents fit easily in memory, but the difference shows
how index key order supports the filter-and-sort pattern. It also changes how the dashboard can
grow: scanning all predictions for every request becomes expensive as historical runs accumulate.

## What I learned

The database was not just a storage box at the beginning and end of the project. Its document
design decided how easy feature extraction was, its indexes decided how fast the dashboard query
ran, and its separate `model_runs` collection made every experiment reproducible. The main
limitation is that the customer data is synthetic and the predictions are batch-scored; a real
deployment would use real CRM records, schedule retraining, and store future predictions with a
timestamp. Still, the project demonstrates the pattern clearly: **data out of MongoDB, model
results back into MongoDB, application on top**.

*Source code, architecture diagram and the full report are in the project repository
(`cmp307-pulserisk-churn`).*
