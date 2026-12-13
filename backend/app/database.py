import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib

from .config import DB_PATH, SECRET_SALT


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def hash_password(password: str) -> str:
    return hashlib.sha256(f"{SECRET_SALT}:{password}".encode("utf-8")).hexdigest()


def init_db() -> None:
    with db_session() as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('farmer', 'expert', 'official')),
                phone TEXT,
                language TEXT NOT NULL DEFAULT 'en',
                village TEXT,
                district TEXT,
                lat REAL DEFAULT 19.9975,
                lon REAL DEFAULT 73.7898,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS diagnoses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                crop TEXT NOT NULL,
                crop_stage TEXT NOT NULL DEFAULT 'vegetative',
                predicted_label TEXT NOT NULL,
                confidence REAL NOT NULL,
                severity_pct REAL NOT NULL,
                severity_level TEXT NOT NULL,
                model_source TEXT NOT NULL DEFAULT 'server-vision',
                is_rare_candidate INTEGER NOT NULL DEFAULT 0,
                rare_matches_json TEXT,
                status TEXT NOT NULL CHECK(status IN ('auto_advised', 'needs_expert', 'expert_confirmed', 'expert_corrected', 'referred')),
                expert_label TEXT,
                expert_notes TEXT,
                expert_id INTEGER,
                image_path TEXT,
                heatmap_path TEXT,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                district TEXT NOT NULL DEFAULT 'Nashik',
                advisory_json TEXT,
                retraining_approved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS recovery_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                diagnosis_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                followup_severity_pct REAL NOT NULL,
                baseline_severity_pct REAL NOT NULL,
                improvement_pct REAL NOT NULL,
                recovery_status TEXT NOT NULL,
                notes TEXT,
                image_path TEXT,
                heatmap_path TEXT,
                expert_reviewed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (diagnosis_id) REFERENCES diagnoses(id)
            );

            CREATE TABLE IF NOT EXISTS trap_sensors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                sensor_name TEXT NOT NULL,
                crop TEXT NOT NULL,
                crop_stage TEXT NOT NULL,
                trap_count INTEGER NOT NULL,
                temp_c REAL NOT NULL,
                humidity_pct REAL NOT NULL,
                rainfall_mm REAL NOT NULL,
                soil_moisture_pct REAL NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                district TEXT NOT NULL,
                predicted_risk REAL NOT NULL,
                risk_level TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cluster_id INTEGER,
                disease_label TEXT NOT NULL,
                district TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                radius_km REAL NOT NULL,
                case_count INTEGER NOT NULL,
                channel TEXT NOT NULL,
                recipient_phone TEXT,
                message_en TEXT NOT NULL,
                message_hi TEXT NOT NULL,
                message_mr TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'sent',
                created_at TEXT NOT NULL
            );
            """
        )


def seed_initial_data() -> None:
    init_db()
    with db_session() as conn:
        cur = conn.cursor()
        count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return

        now = datetime.now(timezone.utc)
        users = [
            ("farmer1", hash_password("farmer123"), "Ramesh Patil", "farmer", "+919820011223", "mr", "Niphad", "Nashik", 20.0772, 74.1077),
            ("farmer2", hash_password("farmer123"), "Sita Devi", "farmer", "+919820044556", "hi", "Sinnar", "Nashik", 19.8450, 73.9980),
            ("expert1", hash_password("expert123"), "Dr. Ananya Deshmukh (KVK)", "expert", "+919820077889", "en", "Nashik KVK", "Nashik", 19.9975, 73.7898),
            ("official1", hash_password("official123"), "Vikram Kulkarni (Agri Dept)", "official", "+919820099001", "en", "District HQ", "Nashik", 20.0059, 73.7910),
        ]
        for u in users:
            cur.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role, phone, language, village, district, lat, lon, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*u, now.isoformat()),
            )

        # Seed realistic crop diagnoses aligned with the 5 trained dataset classes across Nashik & Pune regions
        sample_diagnoses = [
            (1, "Rice", "tillering", "Blight", 0.89, 24.5, "Moderate", "PlantDiseaseCNN (PyTorch)", 0, "[]", "expert_confirmed", "Blight", "Confirmed bacterial leaf blight lesions. Copper oxychloride recommended.", 3, 20.0772, 74.1077, "Nashik", 1, -3),
            (2, "Rice", "flowering", "Blight", 0.84, 31.2, "Moderate", "PlantDiseaseCNN (PyTorch)", 0, "[]", "auto_advised", None, None, None, 20.0450, 74.0820, "Nashik", 0, -2),
            (1, "Rice", "vegetative", "Blight", 0.91, 18.4, "Mild", "PlantDiseaseCNN (PyTorch)", 0, "[]", "expert_confirmed", "Blight", "Early leaf margins affected; drain excess standing water.", 3, 20.0950, 74.1320, "Nashik", 1, -1),
            (2, "Rice", "flowering", "Brown Spot", 0.78, 22.0, "Moderate", "PlantDiseaseCNN (PyTorch)", 0, "[]", "auto_advised", None, None, None, 19.8450, 73.9980, "Nashik", 0, -2),
            (1, "Rice", "tillering", "Pest Damage", 0.64, 36.8, "Severe", "PlantDiseaseCNN (PyTorch)", 1, json.dumps([{"label": "Pest Damage", "score": 0.64}, {"label": "Rice Leaf Folder / Stem Borer Damage", "score": 0.56}]), "needs_expert", None, None, None, 20.0120, 73.8150, "Nashik", 0, -1),
            (2, "Rice", "tillering", "Tungro", 0.61, 28.0, "Moderate", "on-device-nano", 1, json.dumps([{"label": "Tungro", "score": 0.61}, {"label": "Rice Tungro Virus (RTV)", "score": 0.54}]), "needs_expert", None, None, None, 18.5204, 73.8567, "Pune", 0, 0),
            (1, "Rice", "vegetative", "Brown Spot", 0.86, 15.2, "Mild", "PlantDiseaseCNN (PyTorch)", 0, "[]", "expert_corrected", "Tungro", "Corrected from Brown Spot to Tungro after Green Leafhopper vector check.", 3, 20.1100, 74.1500, "Nashik", 1, -4),
        ]

        for d in sample_diagnoses:
            created = (now + timedelta(days=d[17])).isoformat()
            advisory = json.dumps({
                "disease": d[11] or d[3],
                "summary": "Follow ICAR/KVK Integrated Pest Management (IPM) protocol. Remove heavily infected leaves and maintain field drainage.",
                "ipm_steps": [
                    "Inspect 10 plants per acre every 48 hours.",
                    "Use pheromone/sticky traps (5 traps/acre) to monitor adult vector density.",
                    "Apply recommended fungicide/biopesticide only if severity exceeds economic threshold."
                ],
                "source": "ICAR-IARI / KVK Nashik Crop Protection Bulletin 2026"
            })
            cur.execute(
                """
                INSERT INTO diagnoses (
                    user_id, crop, crop_stage, predicted_label, confidence, severity_pct, severity_level,
                    model_source, is_rare_candidate, rare_matches_json, status, expert_label, expert_notes,
                    expert_id, image_path, heatmap_path, lat, lon, district, advisory_json, retraining_approved,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    d[0], d[1], d[2], d[3], d[4], d[5], d[6],
                    d[7], d[8], d[9], d[10], d[11], d[12], d[13],
                    d[14], d[15], d[16], advisory, d[16] and 0 or 0, created, created
                ),
            )
            # Fix retraining_approved from tuple index 16:
        cur.execute("UPDATE diagnoses SET retraining_approved = 1 WHERE status IN ('expert_confirmed', 'expert_corrected')")

        # Seed trap & weather sensor readings
        sensors = [
            (1, "Trap-Niphad-A1", "Tomato", "flowering", 18, 24.5, 86.0, 14.0, 68.0, 20.0772, 74.1077, "Nashik", 0.81, "High"),
            (2, "Trap-Sinnar-B2", "Cotton", "bolls", 24, 29.0, 74.0, 4.0, 52.0, 19.8450, 73.9980, "Nashik", 0.74, "High"),
            (1, "Trap-Dindori-C1", "Onion", "vegetative", 7, 27.5, 62.0, 0.0, 45.0, 20.2010, 73.8410, "Nashik", 0.34, "Low"),
        ]
        for s in sensors:
            cur.execute(
                """
                INSERT INTO trap_sensors (
                    user_id, sensor_name, crop, crop_stage, trap_count, temp_c, humidity_pct,
                    rainfall_mm, soil_moisture_pct, lat, lon, district, predicted_risk, risk_level, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*s, now.isoformat()),
            )

        # Seed an initial outbreak early warning alert
        cur.execute(
            """
            INSERT INTO alerts (
                cluster_id, disease_label, district, lat, lon, radius_km, case_count,
                channel, recipient_phone, message_en, message_hi, message_mr, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                0,
                "Blight",
                "Nashik",
                20.0724,
                74.1072,
                15.0,
                3,
                "WhatsApp + SMS",
                "+919820011223",
                "OUTBREAK ALERT: 3 confirmed Blight cases near Niphad (Nashik). High humidity risk. Inspect crops & drain excess standing water.",
                "प्रकोप चेतावनी: निफाड़ (नासिक) के पास झुलसा रोग (Blight) के 3 मामले मिले हैं। नमी अधिक है, फसल की जांच करें।",
                "प्रादुर्भाव इशारा: निफाड (नाशिक) जवळ करपा (Blight) रोगाचे ३ रुग्ण आढळले आहेत. पिकाची तपासणी करा.",
                "sent",
                now.isoformat(),
            ),
        )
