# -*- coding: utf-8 -*-
"""Build docs/report.html for PulseRisk from measured run outputs."""
import html
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
run = json.loads((DOCS / "last_run.json").read_text(encoding="utf-8"))
bench = json.loads((DOCS / "benchmark.json").read_text(encoding="utf-8"))
q = json.loads((DOCS / "query_output.txt").read_text(encoding="utf-8"))
m = run["metrics"]
cm = run["confusion_matrix"]
fi = run["feature_importances"]


def e(text):
    return html.escape(str(text))


fi_rows = "".join(
    f"<tr><td>{e(k)}</td><td>{v:.4f}</td><td><div class='minibar'><span style='width:{v / max(fi.values()) * 100:.1f}%'></span></div></td></tr>"
    for k, v in list(fi.items())[:7]
)
band_html = "".join(
    f"<tr><td>{e(d['_id'])}</td><td>{d['count']}</td></tr>" for d in sorted(q["band_counts"], key=lambda x: x["_id"])
)
customer_json = json.dumps(q["sample_customer"], indent=2)
pred_json = json.dumps(q["sample_prediction"], indent=2)

HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PulseRisk: Customer Churn Risk Classification with MongoDB and Random Forest</title>
<style>
@page {{ size: A4; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 10.2pt; line-height: 1.55; color: #1e2a36; margin: 0; }}
h1.title {{ font-size: 30pt; line-height: 1.15; margin: 0 0 8px; color: #12304d; letter-spacing: -.3px; }}
h2 {{ font-size: 16pt; color: #12304d; margin: 22px 0 8px; border-bottom: 2px solid #2e6da4; padding-bottom: 4px; }}
h3 {{ font-size: 11.8pt; color: #1b4f7a; margin: 14px 0 5px; }}
p {{ margin: 0 0 8px; text-align: justify; }}
.cover {{ page-break-after: always; padding-top: 24mm; min-height: 245mm; position: relative; }}
.cover .rule {{ height: 7px; width: 75px; background: #2e6da4; margin-bottom: 22px; }}
.cover .course {{ font-size: 11pt; letter-spacing: 1.4px; text-transform: uppercase; color: #2e6da4; font-weight: 700; margin-bottom: 50px; }}
.cover .sub {{ font-size: 15pt; color: #40576d; margin-top: 8px; }}
.cover .meta {{ margin-top: 100px; border-left: 5px solid #2e6da4; padding-left: 18px; }}
.cover .meta .row {{ margin: 7px 0; font-size: 11pt; }}
.cover .meta .lbl {{ display: inline-block; width: 120px; color: #667788; text-transform: uppercase; font-size: 8.5pt; letter-spacing: .8px; }}
.cover .meta .val {{ font-weight: 600; color: #12304d; }}
.cover .foot {{ position: absolute; bottom: 0; left: 0; right: 0; border-top: 1px solid #d8e0e8; padding-top: 8px; font-size: 8.8pt; color: #6c7d8d; }}
.abstract {{ page-break-after: always; }}
.abstract .box {{ background: #f2f7fb; border: 1px solid #d7e3ee; border-radius: 8px; padding: 18px 22px; }}
.abstract h2 {{ border: 0; margin-top: 0; }}
.keywords {{ margin-top: 12px; font-size: 9.6pt; color: #526374; }}
.note {{ background: #f8f9fb; border-left: 4px solid #2e6da4; padding: 9px 13px; margin: 10px 0; font-size: 9.5pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.1pt; page-break-inside: avoid; }}
th {{ background: #e8f0f7; color: #12304d; text-align: left; padding: 6px 8px; border: 1px solid #c8d6e3; font-weight: 700; }}
td {{ padding: 5px 8px; border: 1px solid #d8e1e9; vertical-align: top; }}
tr:nth-child(even) td {{ background: #fafcfe; }}
.figure {{ text-align: center; margin: 12px 0 14px; page-break-inside: avoid; }}
.figure img {{ max-width: 100%; border: 1px solid #dbe3eb; border-radius: 5px; }}
.figure.small img {{ max-width: 96%; }}
.caption {{ font-size: 8.7pt; color: #5d6d7d; margin-top: 5px; }}
code, pre {{ font-family: Consolas, 'Courier New', monospace; }}
code {{ background: #f0f3f6; padding: 1px 4px; border-radius: 3px; font-size: 9pt; }}
pre {{ background: #f5f7fa; border: 1px solid #dde4ec; border-left: 3px solid #2e6da4; border-radius: 4px; padding: 9px 11px; font-size: 8.4pt; line-height: 1.45; overflow-wrap: anywhere; white-space: pre-wrap; margin: 7px 0 10px; page-break-inside: avoid; }}
ul, ol {{ margin: 5px 0 9px 20px; padding: 0; }}
li {{ margin: 2px 0; }}
.grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 13px; }}
.card {{ background: #f7fafc; border: 1px solid #dbe4ec; border-radius: 6px; padding: 10px 13px; }}
.card .num {{ font-size: 20pt; font-weight: 700; color: #1f5c8b; line-height: 1.1; }}
.card .lbl {{ font-size: 8.5pt; color: #667788; text-transform: uppercase; letter-spacing: .6px; }}
.minibar {{ width: 150px; height: 9px; background: #e7edf3; border-radius: 3px; overflow: hidden; }}
.minibar span {{ display: block; height: 9px; background: #2e6da4; }}
.refs p {{ padding-left: 22px; text-indent: -22px; margin-bottom: 6px; font-size: 9.4pt; }}
.small {{ font-size: 9.1pt; color: #4d5e6e; }}
.pagebreak {{ page-break-before: always; }}
.avoid {{ page-break-inside: avoid; }}
</style></head>
<body>

<section class="cover">
  <div class="rule"></div>
  <div class="course">CMP307 Database Management Systems &middot; 2026&ndash;2027 Fall</div>
  <h1 class="title">PulseRisk: Customer Churn Risk Classification with MongoDB and Random Forest</h1>
  <div class="sub">A two-way database&ndash;machine learning integration project</div>
  <div class="meta">
    <div class="row"><span class="lbl">Student</span><span class="val">Baran Ozakdag</span></div>
    <div class="row"><span class="lbl">Student ID</span><span class="val">230408039</span></div>
    <div class="row"><span class="lbl">Course</span><span class="val">CMP307 Database Management Systems</span></div>
    <div class="row"><span class="lbl">Scenario</span><span class="val">Classification model using data retrieved from MongoDB</span></div>
    <div class="row"><span class="lbl">Date</span><span class="val">20 December 2026</span></div>
  </div>
  <div class="foot">Project report &middot; GitHub repository: cmp307-pulserisk-churn &middot; Companion files: architecture diagram, source code, Medium article draft</div>
</section>

<section class="abstract">
  <h2>Abstract</h2>
  <div class="box">
    <p>This project studies how a document database and a machine learning model can operate as one system rather than as two disconnected tools. PulseRisk stores telecom customer records in MongoDB, reads the training data directly from the <code>customers</code> collection through PyMongo, trains a Random Forest classifier for churn risk, and writes the resulting churn probabilities, risk bands and run metrics back into the same database. The project uses 1,800 customer records with nine attributes, a stratified 80/20 train&ndash;test split, and a scikit-learn preprocessing pipeline that standardizes numeric fields and one-hot encodes the contract type.</p>
    <p>The evaluated model reached {m['accuracy']:.4f} accuracy, {m['precision']:.4f} precision, {m['recall']:.4f} recall, {m['f1']:.4f} F1-score and {m['roc_auc']:.4f} ROC-AUC on the 360-record test set. The strongest predictors were tenure, data usage and monthly charge. After training, 1,800 prediction documents were inserted into the <code>predictions</code> collection and displayed by a read-only dashboard built with Python's standard HTTP server. A small indexing experiment showed that the dashboard query for the 20 highest-risk customers for a run took {bench['indexed_avg_ms']} ms with the compound index and {bench['unindexed_avg_ms']} ms without it, a {bench['speedup']}x difference. The results show that the two-way flow works and that document design and indexing directly affect how quickly model output can be served.</p>
  </div>
  <div class="keywords"><b>Keywords:</b> MongoDB, document database, machine learning, churn prediction, Random Forest, PyMongo, database&ndash;ML integration, indexing</div>
  <div class="note"><b>Contents:</b> 1 Introduction &middot; 2 System Architecture &middot; 3 Database Design &middot; 4 Implementation and Setup &middot; 5 Results and Evaluation &middot; 6 Conclusion &middot; 7 References</div>
</section>

<h2>1. Introduction</h2>
<p>Telecom operators lose revenue when customers cancel their subscriptions. A retention team cannot call every customer, so it needs a ranked list of accounts with a high probability of leaving. The data needed for that ranking is usually stored in several operational systems: subscription tenure and contract type in billing, payment delays in the finance system, usage volume in network records, and support-call counts in the help desk. This project collects those attributes into one MongoDB database and asks a simple technical question: <b>can the database itself act as the data source and the destination of a churn classifier, so that analysts only query the database and never exchange manual CSV files?</b></p>
<p>MongoDB was selected because a customer record is naturally a document. Numeric fields, boolean flags and a categorical contract type fit into one JSON-like object without joins, and the schema can evolve when new features (for example, a new support-channel field) are added. MongoDB is widely used in customer-360, retail and IoT analytics where flexible documents and horizontal scaling matter. In this project the database is a local single-node instance, but the collection design and indexes do not depend on a particular deployment size.</p>
<h3>1.1 Theoretical background</h3>
<p>Churn prediction is a supervised binary classification problem: each customer has a feature vector <i>x</i> and a label <i>y</i> &isin; {{0, 1}}, where 1 means the customer left. A Random Forest builds many decision trees on bootstrap samples of the training data and averages their class probabilities. Each split is chosen to reduce class impurity, usually Gini impurity; randomness in the bootstrap sample and in the subset of features considered at each split decorrelates the trees and lowers variance compared with a single deep tree (Breiman, 2001). The forest output is converted to a churn decision with a probability threshold of 0.5. Performance is measured with accuracy, precision, recall, F1-score and ROC-AUC. Precision measures how many predicted churners are real churners, recall measures how many real churners are found, F1 balances the two, and ROC-AUC summarizes ranking quality across all thresholds (Hastie et al., 2009).</p>
<p>From the database side, the project uses the document model, CRUD operations, aggregation pipelines, projections and secondary indexes. A compound index stores keys in a defined order, so a query that filters on <code>run_id</code> and <code>risk_band</code> and sorts by <code>churn_probability</code> can be answered by walking the index instead of scanning every prediction document (MongoDB, 2026). The project also uses the PyMongo driver, which maps Python dictionaries to BSON documents and uses the MongoDB wire protocol over TCP.</p>

<h2>2. System Architecture</h2>
<p>PulseRisk is a single-machine application with four logical components: a synthetic data source, an ETL/ML pipeline, a MongoDB database and a read-only dashboard. Figure 1 shows the components, the direction of each data flow, and the concrete collections used by each step.</p>
<div class="figure">
  <img src="architecture.png" alt="PulseRisk architecture diagram">
  <div class="caption">Figure 1. PulseRisk system architecture. The ML pipeline both reads from and writes to MongoDB; the dashboard only reads from MongoDB.</div>
</div>
<p>The main components and their responsibilities are:</p>
<ul>
  <li><b>Data source and ETL (<code>src/generate_data.py</code>, <code>src/pipeline.py</code>):</b> generates the reproducible customer CSV and loads it into MongoDB. The same pipeline queries the database, builds the feature matrix, trains and evaluates the model, and writes predictions and run metadata back.</li>
  <li><b>Database (<code>MongoDB 8.0.14</code>, database <code>pulserisk</code>):</b> stores raw customer documents in <code>customers</code>, model outcomes in <code>predictions</code>, and run-level metrics and parameters in <code>model_runs</code>.</li>
  <li><b>Dashboard (<code>src/app.py</code>):</b> a read-only HTTP server on port 8060. <code>GET /</code> renders an HTML view and <code>GET /api/summary</code> returns JSON. It reads the latest run and the top high-risk customers from the database on every request; no prediction is stored in the dashboard itself.</li>
  <li><b>Supporting tools:</b> <code>src/benchmark.py</code> measures the index effect; <code>src/queries.py</code> prints collection counts, indexes and sample documents for verification.</li>
</ul>
<p>The protocol between the Python processes and MongoDB is the MongoDB wire protocol over TCP on <code>127.0.0.1:27017</code>; the browser talks to the dashboard over HTTP/1.1 on port 8060. The whole system runs on one machine, so there is no network partition or distributed transaction. The data flow is explicitly two-way: <code>pipeline.py</code> calls <code>db.customers.find(...)</code> to pull features, then calls <code>db.predictions.insert_many(...)</code> and inserts one <code>model_runs</code> document, while the dashboard calls <code>find()</code> and <code>aggregate()</code> to read the stored outputs.</p>

<h2>3. Database Design</h2>
<p>The <code>pulserisk</code> database contains three collections. Customer master data is kept separate from derived prediction data; this avoids duplicating customer fields inside every prediction run and allows the same customer to have predictions from several model versions.</p>
<h3>3.1 Collection <code>customers</code></h3>
<table>
<tr><th>Field</th><th>BSON type</th><th>Description / example</th></tr>
<tr><td><code>_id</code></td><td>ObjectId</td><td>MongoDB primary key, generated on insert</td></tr>
<tr><td><code>customer_id</code></td><td>string</td><td>Business key, e.g. <code>"C0001"</code>; unique index</td></tr>
<tr><td><code>tenure_months</code></td><td>int</td><td>Months since subscription started (1&ndash;60)</td></tr>
<tr><td><code>monthly_charge</code></td><td>double</td><td>Monthly bill in USD, e.g. 20.31</td></tr>
<tr><td><code>support_calls</code></td><td>int</td><td>Number of support contacts in the last period</td></tr>
<tr><td><code>data_usage_gb</code></td><td>double</td><td>Average monthly mobile data usage</td></tr>
<tr><td><code>payment_delay_days</code></td><td>int</td><td>Total late-payment days (0&ndash;21)</td></tr>
<tr><td><code>contract_type</code></td><td>string</td><td><code>month-to-month</code>, <code>one-year</code> or <code>two-year</code></td></tr>
<tr><td><code>auto_pay</code></td><td>int (0/1)</td><td>Whether automatic payment is enabled</td></tr>
<tr><td><code>churn</code></td><td>int (0/1)</td><td>Ground-truth label; 490 of 1,800 customers are churners (27.2%)</td></tr>
</table>
<p>A sample document returned by <code>src/queries.py</code> is shown below. The document is flat because every attribute is scalar; there is no reason to embed billing or usage history in this version, and keeping the fields at the top level makes indexing and projection simple.</p>
<pre>{e(customer_json)}</pre>

<h3>3.2 Collection <code>predictions</code></h3>
<p>Each document in <code>predictions</code> is one model outcome for one customer in one run. The field <code>run_id</code> groups predictions by training run; <code>actual_churn</code> is copied from the customer record only for offline analysis of the batch and can be omitted in a production extension.</p>
<table>
<tr><th>Field</th><th>BSON type</th><th>Description / example</th></tr>
<tr><td><code>run_id</code></td><td>string</td><td>Identifier of the model run, e.g. <code>"run_20261220T192707Z"</code></td></tr>
<tr><td><code>customer_id</code></td><td>string</td><td>Reference to <code>customers.customer_id</code></td></tr>
<tr><td><code>churn_probability</code></td><td>double</td><td>Forest probability for class 1 (0.0&ndash;1.0)</td></tr>
<tr><td><code>predicted_churn</code></td><td>int (0/1)</td><td>Thresholded label at probability &ge; 0.5</td></tr>
<tr><td><code>risk_band</code></td><td>string</td><td><code>high</code> (&ge; 0.50), <code>medium</code> (0.25&ndash;0.49), <code>low</code> (&lt; 0.25)</td></tr>
<tr><td><code>actual_churn</code></td><td>int (0/1)</td><td>Known label for evaluation and dashboard inspection</td></tr>
</table>
<pre>{e(pred_json)}</pre>

<h3>3.3 Collection <code>model_runs</code></h3>
<p>This collection stores one document per training run: <code>run_id</code>, <code>model_type</code>, <code>hyperparameters</code>, <code>dataset_size</code>, <code>train_size</code>, <code>test_size</code>, <code>metrics</code> (accuracy, precision, recall, f1, roc_auc), <code>confusion_matrix</code>, <code>feature_importances</code>, <code>fit_seconds</code>, <code>created_at</code> and <code>decision_threshold</code>. Storing evaluation results as a document makes every dashboard number reproducible and avoids hard-coded metric values in application code.</p>
<h3>3.4 Indexes and design rationale</h3>
<table>
<tr><th>Collection</th><th>Index</th><th>Purpose</th></tr>
<tr><td><code>customers</code></td><td><code>{{customer_id: 1}}</code> unique (<code>uq_customer_id</code>)</td><td>Guarantees one document per business key and speeds lookups</td></tr>
<tr><td><code>customers</code></td><td><code>{{contract_type: 1, churn: 1}}</code> (<code>idx_contract_churn</code>)</td><td>Supports churn-rate breakdowns by contract type</td></tr>
<tr><td><code>predictions</code></td><td><code>{{customer_id: 1}}</code> (<code>idx_pred_customer</code>)</td><td>Fetches predictions for a specific customer</td></tr>
<tr><td><code>predictions</code></td><td><code>{{run_id: 1, risk_band: 1, churn_probability: -1}}</code> (<code>idx_run_risk_prob</code>)</td><td>Covers the dashboard's filter + sort query for one run</td></tr>
<tr><td><code>model_runs</code></td><td><code>{{run_id: 1}}</code> unique (<code>uq_run_id</code>)</td><td>Prevents duplicate run metadata and supports latest-run lookup</td></tr>
</table>
<p>The reference between collections is the application-level key <code>customer_id</code> (and <code>run_id</code> for grouping), not a MongoDB manual reference. This is a deliberate normalization choice: customer features and predictions change at different frequencies, and predictions are append-only per run. Embedding all predictions inside a customer document would make the customer document grow with every run and would turn the dashboard's cross-customer top-20 query into a collection scan over customer documents. The chosen design adds one lookup only where needed and keeps the hot read path (latest run, high-risk band, probability sort) covered by a single compound index.</p>

<h2>4. Implementation and Setup</h2>
<h3>4.1 Software and environment</h3>
<table>
<tr><th>Component</th><th>Version / specification</th></tr>
<tr><td>Operating system</td><td>Windows 11, x64, local single-machine deployment</td></tr>
<tr><td>Database</td><td>MongoDB Server 8.0.14, <code>mongod</code> on <code>127.0.0.1:27017</code>, storage engine WiredTiger</td></tr>
<tr><td>Python</td><td>3.14.3</td></tr>
<tr><td>Libraries</td><td>pymongo 4.20.3, pandas 2.3.3, numpy 2.5.1, scikit-learn 1.8.0, scipy 1.17.1, joblib 1.5.3</td></tr>
<tr><td>Dashboard</td><td>Python standard library <code>http.server</code>, port 8060</td></tr>
<tr><td>Optional container setup</td><td><code>docker-compose.yml</code> with <code>mongo:8.0</code> image (not required for local run)</td></tr>
</table>
<h3>4.2 Installation and step-by-step commands</h3>
<p>The repository is self-contained. A fresh user can either start a local <code>mongod</code> or use Docker Compose, install the Python requirements, and run the three-step pipeline. The commands below are the ones used to produce the results in Section 5:</p>
<pre># 1) database (choose one)
mongod --dbpath C:\\data\\pulserisk-db --port 27017 --bind_ip 127.0.0.1
# or: docker compose up -d

# 2) Python environment
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt

# 3) reproduce data, database load and model run
python -m src.generate_data
python -m src.pipeline --seed-db --train
python -m src.benchmark
python -m src.queries > docs/query_output.txt

# 4) dashboard
set APP_PORT=8060
python -m src.app      # http://127.0.0.1:8060/  and  /api/summary</pre>
<p>Configuration is read from environment variables with safe defaults (<code>MONGO_URI=mongodb://127.0.0.1:27017</code>, <code>MONGO_DB=pulserisk</code>, <code>APP_PORT=8060</code>); <code>.env.example</code> documents the values. No credentials are committed to the repository.</p>
<h3>4.3 Data loading and model pipeline</h3>
<p><code>src/generate_data.py</code> creates 1,800 rows with <code>numpy.random.default_rng(307)</code> so the experiment is repeatable. The churn label is sampled from a logistic risk function of tenure, support calls, payment delay, monthly charge, data usage, auto-pay and contract type; the resulting class balance is 27.2% churners. <code>src.pipeline --seed-db</code> reads the CSV with pandas, removes old <code>customers</code> documents, inserts all 1,800 records with <code>insert_many()</code>, and creates the unique and compound indexes. <code>--train</code> then calls <code>db.customers.find({{}}, {{"_id": 0}})</code>; no CSV is read during training.</p>
<p>The model is a scikit-learn <code>Pipeline</code> with a <code>ColumnTransformer</code> that applies <code>StandardScaler</code> to the six numeric fields and <code>OneHotEncoder(handle_unknown="ignore")</code> to <code>contract_type</code>. The classifier is a <code>RandomForestClassifier</code> with 300 trees, maximum depth 8, minimum leaf size 5 and <code>class_weight="balanced_subsample"</code> to give the minority churn class more weight. The split is stratified 80/20 (1,440 train / 360 test, <code>random_state=42</code>). After evaluation the same pipeline is refit on all 1,800 customers and used for batch scoring. Predictions are written with one <code>insert_many()</code> call (1,800 documents), and the run metadata is inserted into <code>model_runs</code>. The serialized model is saved to <code>artifacts/churn_model.joblib</code> for inspection.</p>
<h3>4.4 Example database queries and verification</h3>
<p>The dashboard's main read is a filtered, sorted query on the compound index. In PyMongo it is written as:</p>
<pre>top = list(
    db.predictions.find(
        {{"run_id": run_id, "risk_band": "high"}},
        {{"_id": 0, "customer_id": 1, "churn_probability": 1, "risk_band": 1}},
    ).sort("churn_probability", -1).limit(15)
)</pre>
<p>Running <code>python -m src.queries</code> confirms the persisted state: <code>customers</code> has 1,800 documents, <code>predictions</code> has 1,800 documents for run <code>{e(bench['run_id'])}</code>, and 607 of them are in the <code>high</code> band. The aggregation grouping by <code>risk_band</code> returns: {', '.join(f"{e(d['_id'])}={d['count']}" for d in sorted(q['band_counts'], key=lambda x: x['_id']))}. The top three stored high-risk customers are C0760 (0.9455), C0221 (0.9417) and C0500 (0.9343).</p>

<h2>5. Results and Evaluation</h2>
<h3>5.1 Classification performance</h3>
<p>On the held-out 360-customer test set the Random Forest reached the following scores:</p>
<table>
<tr><th>Metric</th><th>Value</th><th>Interpretation</th></tr>
<tr><td>Accuracy</td><td>{m['accuracy']:.4f}</td><td>78.1% of all test customers classified correctly</td></tr>
<tr><td>Precision</td><td>{m['precision']:.4f}</td><td>Of customers flagged as churners, 58.7% actually churned</td></tr>
<tr><td>Recall</td><td>{m['recall']:.4f}</td><td>65.3% of real churners were found (64 of 98)</td></tr>
<tr><td>F1-score</td><td>{m['f1']:.4f}</td><td>Harmonic mean of precision and recall</td></tr>
<tr><td>ROC-AUC</td><td>{m['roc_auc']:.4f}</td><td>Good ranking ability across thresholds</td></tr>
</table>
<div class="grid2">
  <div class="card"><div class="num">{cm[0][0]}</div><div class="lbl">True negatives (stayed, predicted stayed)</div></div>
  <div class="card"><div class="num">{cm[0][1]}</div><div class="lbl">False positives (stayed, flagged as churn)</div></div>
  <div class="card"><div class="num">{cm[1][0]}</div><div class="lbl">False negatives (churned, predicted stayed)</div></div>
  <div class="card"><div class="num">{cm[1][1]}</div><div class="lbl">True positives (churned, correctly flagged)</div></div>
</div>
<p style="margin-top:10px">Because churn is the minority class (98 of 360 test records), accuracy alone is not sufficient: a model that predicts &ldquo;no churn&rdquo; for everyone would already get 72.8% accuracy but would find zero churners. The balanced class weighting raises recall to 65.3% at the cost of 45 false positives, which is a reasonable trade-off for a retention team that can contact a limited number of customers. Lowering the decision threshold below 0.5 would raise recall further, while a threshold above 0.5 would raise precision. The ROC-AUC of {m['roc_auc']:.4f} shows that the ranking of high-risk customers is useful even when a particular threshold is changed.</p>

<h3>5.2 Feature importance and dashboard output</h3>
<table>
<tr><th>Feature</th><th>Importance</th><th>Relative weight</th></tr>
{fi_rows}
</table>
<p>Tenure is by far the dominant feature (0.4347): customers in their first months are much more likely to leave. Data usage (0.1632), monthly charge (0.1348) and support calls (0.1081) follow. This ordering is consistent with the synthetic data-generating process, where short tenure, more support calls, higher payment delays and month-to-month contracts increase churn risk. The fitted model also kept all features, including the one-hot encoded contract categories, without hand-written if/else rules.</p>
<div class="figure small">
  <img src="dashboard.png" alt="PulseRisk dashboard reading from MongoDB">
  <div class="caption">Figure 2. Read-only dashboard (<code>src/app.py</code>). The cards show metrics from <code>model_runs</code>; the table is the top 15 high-risk customers queried from <code>predictions</code>; the right panel shows band counts from an aggregation.</div>
</div>
<p>The dashboard demonstrates the second direction of the integration. No metric or customer value is embedded in its HTML: every request reads <code>model_runs</code>, <code>predictions</code>, an aggregation of band counts and a lookup of customer attributes from MongoDB. The page displayed 607 high-risk, 514 medium-risk and 679 low-risk customers for run <code>{e(bench['run_id'])}</code>, and the top customers (starting with C0760 at 0.9455) match the sample stored in the database.</p>

<h3>5.3 Effect of the data structure and indexes</h3>
<p>To measure the effect of the document design on read processing, <code>src/benchmark.py</code> executed the dashboard's high-risk query 80 times with the compound index and 80 times after dropping that index from the 1,800-document <code>predictions</code> collection. The query filters on <code>run_id</code> and <code>risk_band</code> and sorts on <code>churn_probability</code> descending, returning 20 rows.</p>
<table>
<tr><th>Execution plan</th><th>Average time per query (ms)</th><th>Returned rows</th><th>Relative speed</th></tr>
<tr><td>With <code>idx_run_risk_prob</code> compound index</td><td>{bench['indexed_avg_ms']:.3f}</td><td>{bench['returned_rows']}</td><td>{bench['speedup']:.2f}x faster</td></tr>
<tr><td>Without the compound index (collection scan)</td><td>{bench['unindexed_avg_ms']:.3f}</td><td>{bench['returned_rows']}</td><td>1.00x</td></tr>
</table>
<p>The absolute times are small because the dataset is small and MongoDB runs on localhost, but the relative difference is clear: the index stores the keys in exactly the order needed by the filter and sort, so MongoDB can stop after finding 20 matching index entries; without it, the server must inspect every prediction document and sort the matches. As the number of historical runs grows, the index advantage increases because the scan cost grows linearly with the collection size.</p>
<p>The document model also has a direct effect on model data processing. A flat customer document can be converted to a DataFrame row with a single <code>find()</code> and no joins, which keeps preprocessing simple and fast. In a relational schema, the same information would be split across customer, contract and usage tables and would require joins before feature construction, while the prediction output would need a separate table keyed by <code>(run_id, customer_id)</code>. The document model is therefore convenient for feature retrieval and for storing the nested metrics/confusion-matrix object of a run. The trade-off is that MongoDB does not enforce the reference from <code>predictions.customer_id</code> to <code>customers.customer_id</code> automatically; the application must keep it consistent. For this project, the pipeline writes both collections in one run and <code>src/queries.py</code> verifies the counts; a production version could add a schema validator or periodic consistency check.</p>

<h2>6. Conclusion and Evaluation</h2>
<p>PulseRisk shows a complete two-way integration between a document database and a machine learning classifier. Customer records are loaded into MongoDB, the training script pulls its features from the database, the Random Forest writes 1,800 predictions and a run-metadata document back into MongoDB, and a dashboard displays the stored results. The model achieved {m['accuracy']:.4f} accuracy, {m['f1']:.4f} F1-score and {m['roc_auc']:.4f} ROC-AUC on the test set, and the compound index reduced the dashboard query time from {bench['unindexed_avg_ms']:.3f} ms to {bench['indexed_avg_ms']:.3f} ms. The project thus answers the research question positively: the database can be both the source and the destination of the model without manual CSV exchange.</p>
<p><b>Strengths.</b> The pipeline is reproducible (fixed seed, requirements file, single command sequence), the model outputs are persisted with run metadata instead of being lost in console output, and the dashboard is a separate read-only consumer of the database. The flat customer documents keep feature extraction simple, while separating predictions from customers avoids duplicating master data across runs.</p>
<p><b>Weaknesses and limitations.</b> The dataset is synthetic, so the measured accuracy describes a controlled risk function rather than a real operator's customers. The model is trained in batch mode; if a customer's usage changes, predictions are only refreshed on the next pipeline run. The reference between collections is enforced by application code, not by a database constraint. Finally, the benchmark runs on a single local node with 1,800 prediction documents, so it shows the direction of the index effect but not throughput under a large workload.</p>
<p><b>Scalability and real-world use.</b> The design can be extended to a replica set or a sharded cluster without changing the collection names or the application queries. Sharding <code>predictions</code> by <code>run_id</code> (hashed or ranged) would keep each run's documents together and preserve the compound-index benefit. In a real deployment the batch script could be scheduled after feature updates, and change streams could trigger re-scoring when a customer document changes. For operational use, the next steps would be (1) replacing the synthetic data with a real CRM extract and validating the features with domain experts, (2) calibrating probabilities and choosing a threshold from retention capacity, (3) adding schema validation and authentication, (4) logging model drift and comparing each run in <code>model_runs</code>, and (5) building a small authenticated UI for the retention team. These additions address the weaknesses above while keeping the core two-way database&ndash;ML architecture unchanged.</p>

<h2>7. References</h2>
<div class="refs">
<p>Breiman, L. (2001). Random forests. <i>Machine Learning</i>, 45(1), 5&ndash;32. https://doi.org/10.1023/A:1010933404324</p>
<p>Hastie, T., Tibshirani, R., &amp; Friedman, J. (2009). <i>The elements of statistical learning: Data mining, inference, and prediction</i> (2nd ed.). Springer.</p>
<p>MongoDB. (2026). <i>MongoDB manual (version 8.0): Indexes, compound indexes, and the aggregation pipeline</i>. https://www.mongodb.com/docs/manual/</p>
<p>MongoDB. (2026). <i>PyMongo 4 documentation</i>. https://pymongo.readthedocs.io/</p>
<p>Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., &amp; Duchesnay, E. (2011). Scikit-learn: Machine learning in Python. <i>Journal of Machine Learning Research</i>, 12, 2825&ndash;2830.</p>
<p>Scikit-learn developers. (2026). <i>RandomForestClassifier and Pipeline documentation</i>. https://scikit-learn.org/stable/</p>
</div>
<p class="small">Project artifacts: source code in this repository, <code>docs/architecture.png</code>, <code>docs/dashboard.png</code>, <code>docs/medium_article.md</code> and this report. Demo video: to be attached with the final project email by the author.</p>
</body></html>
"""

(DOCS / "report.html").write_text(HTML, encoding="utf-8")
print("wrote", DOCS / "report.html", len(HTML), "chars")
