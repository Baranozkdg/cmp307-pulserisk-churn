# Demo video script — PulseRisk (Baran Ozakdag, 230408039)

Target length: about 3–4 minutes. The MongoDB service must be running on `127.0.0.1:27017`
(`mongod --dbpath C:\data\pulserisk-db` or `docker compose up -d`).

1. **Show the project folder and architecture** (20 s)
   - Open `docs/architecture.png` or the repository page.
   - Say: the CSV is loaded into MongoDB; the pipeline reads `customers` from MongoDB, trains the
     Random Forest and writes 1,800 predictions plus one run document back; the dashboard only reads
     from MongoDB.

2. **Generate data and seed the database** (30 s)
   ```powershell
   python -m src.generate_data
   python -m src.pipeline --seed-db --train
   ```
   - Mention the 1,800 customers, 27.2% churn rate, 1,440/360 split, and the printed metrics
     (accuracy 0.7806, precision 0.5872, recall 0.6531, F1 0.6184, ROC-AUC 0.8157).

3. **Show that data and predictions are in MongoDB** (30 s)
   ```powershell
   python -m src.queries
   ```
   - Point out collections `customers`, `predictions`, `model_runs`, the counts (1,800 / 1,800 / 607
     high risk) and the sample prediction document starting with C0760 (0.9455).

4. **Show the index benchmark** (25 s)
   ```powershell
   python -m src.benchmark
   ```
   - Say: the dashboard's high-risk query took 1.699 ms with the compound index and 4.761 ms
     without it (2.8× faster).

5. **Start the dashboard and open it in the browser** (45 s)
   ```powershell
   python -m src.app
   ```
   - Open `http://127.0.0.1:8060/` and show the metric cards, top 15 high-risk customers and
     feature importance bars.
   - Optional: open `http://127.0.0.1:8060/api/summary` to show the JSON returned from MongoDB.
   - Say: every number on the page is read from the database on request.

6. **Close** (15 s)
   - Stop the server with `Ctrl+C` (or close the terminal).
   - Mention the report (`docs/report.pdf`), GitHub repository and Medium article.
