from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import get_current_user, require_role
from ..database import db_session
from ..ml.hotspot import detect_hotspots

router = APIRouter(prefix="/api/hotspots", tags=["hotspots"])


class BroadcastAlertRequest(BaseModel):
    disease_label: str
    district: str = "Nashik"
    lat: float = 20.0772
    lon: float = 74.1077
    radius_km: float = 15.0
    channel: str = "WhatsApp + SMS"
    message_en: str
    message_hi: str = ""
    message_mr: str = ""


@router.get("")
def get_hotspots(eps_km: float = 15.0, min_samples: int = 3):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT d.id, d.crop, d.predicted_label, d.expert_label, d.severity_pct, d.severity_level,
                   d.status, d.lat, d.lon, d.district, d.created_at
            FROM diagnoses d
            WHERE d.status != 'referred'
            ORDER BY d.id DESC
            """
        ).fetchall()
        alerts = conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT 20").fetchall()

    cases = [dict(r) for r in rows]
    clustered = detect_hotspots(cases, eps_km=eps_km, min_samples=min_samples)
    return {
        "cases": cases,
        "clusters": clustered["clusters"],
        "noise_points": clustered["noise_points"],
        "alerts": [dict(a) for a in alerts],
    }


@router.post("/broadcast")
def broadcast_alert(
    payload: BroadcastAlertRequest,
    user=Depends(require_role("official", "expert")),
):
    now = datetime.now(timezone.utc).isoformat()
    msg_hi = payload.message_hi or f"चेतावनी ({payload.district}): {payload.message_en}"
    msg_mr = payload.message_mr or f"इशारा ({payload.district}): {payload.message_en}"
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO alerts (
                cluster_id, disease_label, district, lat, lon, radius_km, case_count,
                channel, recipient_phone, message_en, message_hi, message_mr, status, created_at
            ) VALUES (NULL, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, 'sent', ?)
            """,
            (
                payload.disease_label,
                payload.district,
                payload.lat,
                payload.lon,
                payload.radius_km,
                payload.channel,
                "+91-FARMER-GROUP",
                payload.message_en,
                msg_hi,
                msg_mr,
                now,
            ),
        )
        alert_id = cur.lastrowid
        row = dict(conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone())
    return {"alert": row}


@router.get("/official-stats")
def official_dashboard_stats(user=Depends(get_current_user)):
    with db_session() as conn:
        total_diag = conn.execute("SELECT COUNT(*) FROM diagnoses").fetchone()[0]
        needs_expert = conn.execute("SELECT COUNT(*) FROM diagnoses WHERE status = 'needs_expert'").fetchone()[0]
        retraining_ready = conn.execute("SELECT COUNT(*) FROM diagnoses WHERE retraining_approved = 1").fetchone()[0]
        alert_count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        recovery_count = conn.execute("SELECT COUNT(*) FROM recovery_logs").fetchone()[0]
        improved_count = conn.execute("SELECT COUNT(*) FROM recovery_logs WHERE improvement_pct > 0").fetchone()[0]

        crop_dist = conn.execute(
            "SELECT crop, COUNT(*) AS count, ROUND(AVG(severity_pct), 1) AS avg_severity FROM diagnoses GROUP BY crop"
        ).fetchall()
        reviewed = conn.execute(
            "SELECT predicted_label, expert_label FROM diagnoses WHERE status IN ('expert_confirmed', 'expert_corrected')"
        ).fetchall()
        cases = [dict(r) for r in conn.execute("SELECT id, predicted_label, expert_label, severity_pct, lat, lon, district FROM diagnoses").fetchall()]

    agreement = 100.0
    if reviewed:
        agreed = sum(1 for r in reviewed if (r["expert_label"] or r["predicted_label"]) == r["predicted_label"])
        agreement = round((agreed / len(reviewed)) * 100.0, 1)

    clusters = detect_hotspots(cases)["clusters"]
    return {
        "kpis": {
            "total_diagnoses": total_diag,
            "pending_expert_reviews": needs_expert,
            "active_hotspot_clusters": len(clusters),
            "outbreak_alerts_sent": alert_count,
            "retraining_approved_samples": retraining_ready,
            "expert_agreement_rate_pct": agreement,
            "recovery_followups": recovery_count,
            "recovery_success_rate_pct": round((improved_count / recovery_count) * 100.0, 1) if recovery_count else 100.0,
        },
        "crop_breakdown": [dict(r) for r in crop_dist],
        "clusters": clusters,
    }
