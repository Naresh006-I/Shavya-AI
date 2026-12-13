import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
HEATMAP_DIR = DATA_DIR / "heatmaps"
DB_PATH = Path(os.getenv("AGREECROP_DB_PATH", str(DATA_DIR / "agreecrop.db")))

# Confidence threshold from AgreeCrop 7-step workflow:
# Cases below this threshold are routed to Expert Review before final advisory
EXPERT_REVIEW_CONFIDENCE_THRESHOLD = 0.72

# DBSCAN geospatial clustering parameters (in km)
HOTSPOT_EPS_KM = 15.0
HOTSPOT_MIN_SAMPLES = 3

SECRET_SALT = os.getenv("AGREECROP_SECRET_SALT", "agreecrop-dev-secret-2026")

for d in (DATA_DIR, UPLOAD_DIR, HEATMAP_DIR):
    d.mkdir(parents=True, exist_ok=True)
