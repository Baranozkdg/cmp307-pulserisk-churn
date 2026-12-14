# PulseRisk — Customer Churn Risk Classification with MongoDB and Random Forest

**Course:** CMP307 Database Management Systems (2026–2027 Fall)  
**Student:** Baran Ozakdag — 230408039  
**GitHub:** https://github.com/Baranozkdg/cmp307-pulserisk-churn  
**Project report:** [`docs/report.pdf`](docs/report.pdf)  
**Architecture diagram:** [`docs/architecture.png`](docs/architecture.png)  
**Medium article draft:** [`docs/medium_article.md`](docs/medium_article.md)  
**Demo video:** recorded separately by the author and attached to the final submission email.

PulseRisk is a small but complete **database + machine learning** project. A synthetic telecom
customer dataset is loaded into MongoDB, read back directly from the database for training, and a
Random Forest classifier writes churn probabilities and risk bands back into the database. A
read-only web dashboard displays the latest run, top high-risk customers and feature importances
from live MongoDB queries.

## Architecture

```
customers.csv ──► src/pipeline.py ──find()──► MongoDB (pulserisk)
                         ▲                      │  customers
                         └──insert_many()───────┤  predictions
                                                │  model_runs
                                       read ───►└──► src/app.py (dashboard :8060)
```

The model never reads the CSV directly during training and the dashboard never reads a CSV or a
hard-coded metric. Data flows in both directions between the model pipeline and MongoDB.

## Dataset

- 1,800 synthetic customers (seed 307), 27.2% churners.
- Features: `tenure_months`, `monthly_charge`, `support_calls`, `data_usage_gb`,
  `payment_delay_days`, `contract_type`, `auto_pay`.
- Target: `churn` (0/1).

The dataset is generated deterministically with `python -m src.generate_data`. The generator is
described in `src/generate_data.py` and in Section 4.3 of the report.

## MongoDB model

Database: `pulserisk`

| Collection | Documents | Purpose |
|---|---:|---|
| `customers` | 1,800 | Raw customer records and churn label |
| `predictions` | 1,800 per run | Churn probability, predicted churn, risk band |
| `model_runs` | 1 per run | Metrics, hyperparameters, confusion matrix, feature importances |

Indexes:

- `customers`: `uq_customer_id` (`customer_id` unique), `idx_contract_churn`
- `predictions`: `idx_run_risk_prob` (`run_id`, `risk_band`, `churn_probability` desc),
  `idx_pred_customer`
- `model_runs`: `uq_run_id` (`run_id` unique)

## Model and measured results

`RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5,
class_weight="balanced_subsample", random_state=42)` inside a scikit-learn pipeline
(`StandardScaler` + `OneHotEncoder`). Stratified 80/20 split: 1,440 train / 360 test rows.

| Metric | Value |
|---|---:|
| Accuracy | 0.7806 |
| Precision | 0.5872 |
| Recall | 0.6531 |
| F1-score | 0.6184 |
| ROC-AUC | 0.8157 |
| Confusion matrix | TN 217, FP 45, FN 34, TP 64 |

Risk bands: high ≥ 0.50 (607 customers), medium 0.25–0.49 (514), low < 0.25 (679).

Index benchmark for the high-risk dashboard query (80 repeats):

| Plan | Avg. query time |
|---|---:|
| With `idx_run_risk_prob` | 1.699 ms |
| Without compound index | 4.761 ms |
| Speedup | 2.80× |

## Setup and run

Requirements: Python 3.10+ (tested with 3.14.3), MongoDB 8.0 (local `mongod` or Docker).

```powershell
# 1) Start MongoDB (choose one)
mongod --dbpath C:\data\pulserisk-db --port 27017 --bind_ip 127.0.0.1
docker compose up -d

# 2) Python environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3) Reproduce the data, database load, training, predictions and benchmark
python -m src.generate_data
python -m src.pipeline --seed-db --train
python -m src.benchmark
python -m src.queries

# 4) Dashboard
python -m src.app            # http://127.0.0.1:8060/  and  /api/summary
```

Environment variables (see `.env.example`): `MONGO_URI` (default
`mongodb://127.0.0.1:27017`), `MONGO_DB` (default `pulserisk`), `APP_PORT` (default `8060`).

## Project structure

```
pulserisk-churn-mongodb/
├── data/raw/customers.csv
├── docker-compose.yml
├── docs/
│   ├── architecture.png
│   ├── dashboard.png
│   ├── last_run.json
│   ├── benchmark.json
│   ├── query_output.txt
│   ├── medium_article.md
│   └── report.pdf
├── src/
│   ├── generate_data.py
│   ├── pipeline.py
│   ├── benchmark.py
│   ├── queries.py
│   └── app.py
├── tools/
│   ├── make_diagram.py
│   ├── screenshot_dashboard.js
│   ├── build_report.py
│   └── render_pdf.js
├── requirements.txt
└── README.md
```

## Report sections

The 12-page report (`docs/report.pdf`) contains: cover page, abstract, introduction and
theoretical background, system architecture with diagram, database design (schemas, sample
documents, indexes and rationale), implementation and setup, results and evaluation (classification
metrics, feature importance, dashboard, index benchmark, data-structure discussion), conclusion and
evaluation, and references.
