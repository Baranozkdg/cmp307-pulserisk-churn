# -*- coding: utf-8 -*-
"""Draw the PulseRisk architecture diagram (docs/architecture.png)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "architecture.png"
FONT_DIR = Path(r"C:\Windows\Fonts")
W, H = 1700, 940

NAVY = (22, 50, 79)
BLUE = (46, 109, 164)
LIGHT = (234, 241, 248)
WHITE = (255, 255, 255)
GRAY = (90, 104, 118)
LINE = (126, 151, 178)
GREEN = (39, 128, 96)
AMBER = (176, 112, 24)


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_TITLE = font("arialbd.ttf", 36)
F_SUB = font("arial.ttf", 19)
F_BOX = font("arialbd.ttf", 22)
F_TXT = font("arial.ttf", 17)
F_SMALL = font("arial.ttf", 15)
F_LABEL = font("arialbd.ttf", 16)
F_NUM = font("arialbd.ttf", 18)

img = Image.new("RGB", (W, H), (247, 249, 252))
d = ImageDraw.Draw(img)


def center_text(cx, y, text, f, fill=NAVY):
    w = d.textlength(text, font=f)
    d.text((cx - w / 2, y), text, font=f, fill=fill)


def box(x, y, w, h, title, lines, fill=LIGHT, border=BLUE, title_color=NAVY):
    d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=fill, outline=border, width=3)
    # header stripe
    d.rounded_rectangle([x, y, x + w, y + 46], radius=16, fill=border)
    d.rectangle([x, y + 28, x + w, y + 46], fill=border)
    tw = d.textlength(title, font=F_BOX)
    d.text((x + (w - tw) / 2, y + 9), title, font=F_BOX, fill=WHITE)
    yy = y + 62
    for ln in lines:
        lw = d.textlength(ln, font=F_TXT)
        d.text((x + (w - lw) / 2, yy), ln, font=F_TXT, fill=(35, 45, 55))
        yy += 27


def arrow(points, color=BLUE, width=4, head=13, dashed=False):
    # draw polyline with arrow head at final segment
    for i in range(len(points) - 2):
        d.line(points[i:i + 2], fill=color, width=width)
    p0, p1 = points[-2], points[-1]
    if dashed:
        # simple dashes along final segment
        import math
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        dist = math.hypot(dx, dy)
        steps = max(2, int(dist // 16))
        for k in range(0, steps, 2):
            s = k / steps
            e = min(1.0, (k + 1) / steps)
            d.line([(p0[0] + dx * s, p0[1] + dy * s), (p0[0] + dx * e, p0[1] + dy * e)], fill=color, width=width)
    else:
        d.line([p0, p1], fill=color, width=width)
    import math
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1 = (p1[0] - head * math.cos(ang - 0.45), p1[1] - head * math.sin(ang - 0.45))
    a2 = (p1[0] - head * math.cos(ang + 0.45), p1[1] - head * math.sin(ang + 0.45))
    d.polygon([p1, a1, a2], fill=color)


def label(x, y, text, color=GRAY, f=F_LABEL):
    if isinstance(text, str):
        text = [text]
    for i, ln in enumerate(text):
        d.text((x, y + i * 21), ln, font=f, fill=color)


# Title
d.text((50, 34), "PulseRisk — Customer Churn Risk Platform", font=F_TITLE, fill=NAVY)
d.text((52, 82), "Two-way MongoDB + Machine Learning data flow  |  CMP307 Database Management Systems  |  Baran Ozakdag (230408039)",
       font=F_SUB, fill=GRAY)

# Boxes
box(55, 235, 250, 270, "Data Source", ["customers.csv", "1,800 synthetic", "telecom customers", "9 attributes", "churn = 27.2%"],
    fill=(244, 247, 250), border=(108, 125, 143))

box(385, 210, 300, 320, "ETL + ML Pipeline", ["src/generate_data.py", "src/pipeline.py", "pandas + scikit-learn", "StandardScaler + OneHot", "RandomForestClassifier", "300 trees, depth 8"], fill=LIGHT, border=BLUE)

# MongoDB cylinder
db_x, db_y, db_w, db_h = 790, 200, 380, 350
d.ellipse([db_x, db_y, db_x + db_w, db_y + 56], fill=(214, 231, 245), outline=NAVY, width=3)
d.rectangle([db_x, db_y + 28, db_x + db_w, db_y + db_h - 28], fill=(226, 238, 248), outline=NAVY, width=3)
d.line([(db_x, db_y + 28), (db_x, db_y + db_h - 28)], fill=NAVY, width=3)
d.line([(db_x + db_w, db_y + 28), (db_x + db_w, db_y + db_h - 28)], fill=NAVY, width=3)
d.ellipse([db_x, db_y + db_h - 56, db_x + db_w, db_y + db_h], fill=(226, 238, 248), outline=NAVY, width=3)
d.arc([db_x, db_y + db_h - 56, db_x + db_w, db_y + db_h], 0, 180, fill=NAVY, width=3)
center_text(db_x + db_w / 2, db_y + 62, "MongoDB 8.0", F_BOX, NAVY)
center_text(db_x + db_w / 2, db_y + 96, "database: pulserisk", F_TXT, GRAY)
cols = [
    ("customers", "1,800 docs · unique customer_id"),
    ("predictions", "1,800 docs · risk score + band"),
    ("model_runs", "metrics, parameters, importances"),
]
yy = db_y + 126
for cname, cdesc in cols:
    d.rounded_rectangle([db_x + 26, yy, db_x + db_w - 26, yy + 42], radius=8, fill=WHITE, outline=LINE, width=2)
    d.text((db_x + 40, yy + 3), cname, font=F_LABEL, fill=NAVY)
    d.text((db_x + 40, yy + 22), cdesc, font=font("arial.ttf", 13), fill=GRAY)
    yy += 50

box(1255, 210, 390, 320, "Dashboard (reads DB)", ["src/app.py", "http.server on :8060", "GET /  →  HTML report", "GET /api/summary  →  JSON", "shows metrics + top 15", "high-risk customers"], fill=(237, 246, 241), border=GREEN)

# Arrows between pipeline and DB
arrow([(685, 330), (790, 330)], BLUE, 5)
label(711, 299, "find()", BLUE)
arrow([(790, 425), (685, 425)], AMBER, 5)
label(694, 434, "insert_many()", AMBER)
# CSV -> pipeline
arrow([(305, 370), (385, 370)], GRAY, 4)
label(325, 338, "load", GRAY)
# DB -> dashboard
arrow([(1170, 350), (1255, 350)], GREEN, 5)
label(1202, 319, "read", GREEN)

# bottom explanation cards
info_y = 610
d.rounded_rectangle([55, info_y, 835, 885], radius=14, fill=WHITE, outline=(210, 218, 226), width=2)
d.text((80, info_y + 20), "How the two-way integration works", font=F_BOX, fill=NAVY)
steps_left = [
    "1. generate_data.py creates data/raw/customers.csv (seed 307).",
    "2. pipeline.py --seed-db loads 1,800 documents into customers.",
    "3. pipeline.py --train reads customers directly from MongoDB (find).",
    "4. Random Forest is trained on 1,440 rows and evaluated on 360 test rows.",
    "5. Batch predictions are written back with insert_many() into predictions.",
    "6. Model parameters and metrics are stored as one document in model_runs.",
]
for i, s in enumerate(steps_left):
    d.text((82, info_y + 62 + i * 31), s, font=F_TXT, fill=(45, 55, 65))

d.rounded_rectangle([870, info_y, 1645, 885], radius=14, fill=WHITE, outline=(210, 218, 226), width=2)
d.text((895, info_y + 20), "Protocols, deployment and indexing", font=F_BOX, fill=NAVY)
notes = [
    "• Protocol: MongoDB wire protocol over localhost TCP (default port 27017).",
    "• Deployment: single machine (local Windows + mongod 8.0; optional Docker Compose).",
    "• Driver: PyMongo 4.x; analytical reads use projections ({\"_id\": 0}).",
    "• Indexes: customers.customer_id (unique); predictions(run_id, risk_band,",
    "  churn_probability desc) for the high-risk dashboard query; model_runs.run_id (unique).",
    "• Data flow is two-way: DB → model for features, model → DB for predictions/metrics.",
]
for i, s in enumerate(notes):
    d.text((893, info_y + 62 + i * 31), s, font=F_TXT, fill=(45, 55, 65))

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print("saved", OUT)
