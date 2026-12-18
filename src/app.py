# -*- coding: utf-8 -*-
"""Small read-only web dashboard that displays the latest PulseRisk output from MongoDB."""
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.config import APP_PORT
from src.db import get_db


def get_summary():
    db = get_db()
    run = db.model_runs.find_one(sort=[("created_at", -1)], projection={"_id": 0})
    if not run:
        return None
    run_id = run["run_id"]
    band_counts = {
        row["_id"]: row["count"]
        for row in db.predictions.aggregate([
            {"$match": {"run_id": run_id}},
            {"$group": {"_id": "$risk_band", "count": {"$sum": 1}}},
        ])
    }
    top = list(
        db.predictions.find(
            {"run_id": run_id, "risk_band": "high"},
            {"_id": 0, "customer_id": 1, "churn_probability": 1, "risk_band": 1, "actual_churn": 1},
        ).sort("churn_probability", -1).limit(15)
    )
    customers = {
        d["customer_id"]: d
        for d in db.customers.find(
            {"customer_id": {"$in": [r["customer_id"] for r in top]}},
            {"_id": 0, "customer_id": 1, "tenure_months": 1, "monthly_charge": 1,
             "support_calls": 1, "payment_delay_days": 1, "contract_type": 1},
        )
    }
    for r in top:
        r.update({k: v for k, v in customers.get(r["customer_id"], {}).items() if k != "customer_id"})
    return {"run": run, "band_counts": band_counts, "top_high_risk": top}


def render_html(data):
    run = data["run"]
    m = run["metrics"]
    bands = data["band_counts"]
    rows = []
    for r in data["top_high_risk"]:
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['customer_id'])}</td>"
            f"<td>{r.get('contract_type', '')}</td>"
            f"<td>{r.get('tenure_months', '')}</td>"
            f"<td>{r.get('monthly_charge', '')}</td>"
            f"<td>{r.get('support_calls', '')}</td>"
            f"<td>{r.get('payment_delay_days', '')}</td>"
            f"<td><span class='prob'>{r['churn_probability']:.3f}</span></td>"
            "</tr>"
        )
    fi = list(run.get("feature_importances", {}).items())[:6]
    max_fi = max((v for _, v in fi), default=1)
    fi_html = "".join(
        f"<div class='bar-row'><span class='bar-label'>{html.escape(k)}</span>"
        f"<span class='bar-track'><span class='bar-fill' style='width:{v / max_fi * 100:.1f}%'></span></span>"
        f"<span class='bar-val'>{v:.3f}</span></div>"
        for k, v in fi
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PulseRisk | Churn Risk Dashboard</title>
<style>
body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: #f4f6f9; color: #1c2833; }}
header {{ background: #16324f; color: #fff; padding: 22px 34px; }}
header h1 {{ margin: 0; font-size: 25px; letter-spacing: .3px; }}
header p {{ margin: 6px 0 0; color: #c7d6e6; font-size: 13px; }}
.wrap {{ max-width: 1060px; margin: 24px auto; padding: 0 18px; }}
.cards {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 18px; }}
.card {{ background: #fff; border: 1px solid #dde3ea; border-radius: 7px; padding: 14px 16px; }}
.card .k {{ font-size: 12px; color: #667788; text-transform: uppercase; letter-spacing: .4px; }}
.card .v {{ font-size: 26px; font-weight: 700; margin-top: 5px; color: #16324f; }}
.panel {{ background: #fff; border: 1px solid #dde3ea; border-radius: 7px; padding: 18px 20px; margin-bottom: 18px; }}
.panel h2 {{ margin: 0 0 12px; font-size: 17px; color: #16324f; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; }}
th {{ text-align: left; background: #eef2f6; color: #34495e; padding: 8px 9px; border-bottom: 1px solid #cfd8e3; }}
td {{ padding: 7px 9px; border-bottom: 1px solid #e7ecf2; }}
.prob {{ font-weight: 700; color: #b03a2e; }}
.two {{ display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 18px; }}
.bar-row {{ display: flex; align-items: center; gap: 9px; margin: 8px 0; font-size: 13px; }}
.bar-label {{ width: 145px; color: #34495e; }}
.bar-track {{ flex: 1; height: 12px; background: #edf1f5; border-radius: 4px; overflow: hidden; }}
.bar-fill {{ display: block; height: 12px; background: #2e6da4; border-radius: 4px; }}
.bar-val {{ width: 45px; text-align: right; color: #566573; }}
.bands {{ display: flex; gap: 10px; margin-top: 8px; }}
.band {{ padding: 8px 12px; border-radius: 5px; font-size: 13px; background: #eef2f6; }}
footer {{ color: #7f8c8d; font-size: 12px; text-align: center; margin: 20px 0 28px; }}
</style></head><body>
<header><h1>PulseRisk &mdash; Customer Churn Risk</h1>
<p>CMP307 Database Management Systems &middot; data and predictions read from MongoDB ({html.escape(run['run_id'])})</p></header>
<div class="wrap">
  <div class="cards">
    <div class="card"><div class="k">Customers</div><div class="v">{run['dataset_size']}</div></div>
    <div class="card"><div class="k">Accuracy</div><div class="v">{m['accuracy']:.3f}</div></div>
    <div class="card"><div class="k">Precision</div><div class="v">{m['precision']:.3f}</div></div>
    <div class="card"><div class="k">Recall</div><div class="v">{m['recall']:.3f}</div></div>
    <div class="card"><div class="k">F1 score</div><div class="v">{m['f1']:.3f}</div></div>
  </div>
  <div class="panel">
    <h2>Top 15 high-risk customers (written back to MongoDB)</h2>
    <table><thead><tr><th>Customer</th><th>Contract</th><th>Tenure (mo)</th><th>Monthly charge</th><th>Support calls</th><th>Payment delay (days)</th><th>Churn probability</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table>
  </div>
  <div class="two">
    <div class="panel"><h2>Feature importance (Random Forest)</h2>{fi_html}</div>
    <div class="panel"><h2>Risk bands and model run</h2>
      <p style="font-size:13.5px;line-height:1.6">High: <b>{bands.get('high', 0)}</b> customers &nbsp;&middot;&nbsp; Medium: <b>{bands.get('medium', 0)}</b> &nbsp;&middot;&nbsp; Low: <b>{bands.get('low', 0)}</b></p>
      <p style="font-size:13.5px;line-height:1.6">ROC-AUC: <b>{m['roc_auc']:.3f}</b><br>Model: {html.escape(run['model_type'])}<br>Created: {html.escape(run['created_at'][:19].replace('T', ' '))} UTC</p>
      <div class="bands"><span class="band">High &ge; 0.50</span><span class="band">Medium 0.25&ndash;0.49</span><span class="band">Low &lt; 0.25</span></div>
    </div>
  </div>
  <footer>PulseRisk &middot; Baran Ozakdag &middot; 230408039 &middot; MongoDB 8.0 + scikit-learn</footer>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/api/summary"):
            data = get_summary()
            self._send(200 if data else 404, json.dumps(data, default=str), "application/json")
            return
        if self.path not in ("/", "/index.html"):
            self._send(404, "not found", "text/plain")
            return
        data = get_summary()
        if not data:
            self._send(503, "No model run yet. Run src.pipeline --train first.", "text/plain")
            return
        self._send(200, render_html(data))


if __name__ == "__main__":
    print(f"PulseRisk dashboard: http://127.0.0.1:{APP_PORT}")
    ThreadingHTTPServer(("127.0.0.1", APP_PORT), Handler).serve_forever()
