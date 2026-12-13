import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..auth import require_role
from ..database import db_session
from ..ml.rag_safety import rag_engine
from .diagnosis_router import _maybe_trigger_outbreak_alert, _serialize_diagnosis

router = APIRouter(prefix="/api/expert", tags=["expert"])


class ExpertReviewRequest(BaseModel):
    action: str  # 'confirm' | 'correct' | 'refer'
    expert_label: str
    expert_notes: str = ""
    approve_for_retraining: bool = True


@router.get("/queue")
def get_expert_queue(user=Depends(require_role("expert", "official"))):
    with db_session() as conn:
        pending_rows = conn.execute(
            """
            SELECT d.*, u.full_name AS farmer_name, u.village AS farmer_village
            FROM diagnoses d
            JOIN users u ON u.id = d.user_id
            WHERE d.status = 'needs_expert'
            ORDER BY d.id DESC
            """
        ).fetchall()
        reviewed_rows = conn.execute(
            """
            SELECT d.*, u.full_name AS farmer_name, u.village AS farmer_village
            FROM diagnoses d
            JOIN users u ON u.id = d.user_id
            WHERE d.status IN ('expert_confirmed', 'expert_corrected', 'referred')
            ORDER BY d.updated_at DESC
            LIMIT 25
            """
        ).fetchall()
        recovery_rows = conn.execute(
            """
            SELECT r.*, d.crop, d.predicted_label, d.expert_label, u.full_name AS farmer_name
            FROM recovery_logs r
            JOIN diagnoses d ON d.id = r.diagnosis_id
            JOIN users u ON u.id = r.user_id
            ORDER BY r.id DESC
            LIMIT 20
            """
        ).fetchall()
    return {
        "pending_queue": [_serialize_diagnosis(r) for r in pending_rows],
        "recently_reviewed": [_serialize_diagnosis(r) for r in reviewed_rows],
        "recovery_reviews": [dict(r) for r in recovery_rows],
    }


@router.post("/review/{diagnosis_id}")
def submit_expert_review(
    diagnosis_id: int,
    payload: ExpertReviewRequest,
    user=Depends(require_role("expert", "official")),
):
    status_map = {
        "confirm": "expert_confirmed",
        "correct": "expert_corrected",
        "refer": "referred",
    }
    if payload.action not in status_map:
        raise HTTPException(status_code=400, detail="action must be confirm, correct, or refer")

    new_status = status_map[payload.action]
    now = datetime.now(timezone.utc).isoformat()

    with db_session() as conn:
        diag = conn.execute("SELECT * FROM diagnoses WHERE id = ?", (diagnosis_id,)).fetchone()
        if not diag:
            raise HTTPException(status_code=404, detail="Diagnosis not found")

        advisory = rag_engine.get_disease_advisory(diag["crop"], payload.expert_label)
        conn.execute(
            """
            UPDATE diagnoses
            SET status = ?, expert_label = ?, expert_notes = ?, expert_id = ?,
                advisory_json = ?, retraining_approved = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                new_status,
                payload.expert_label,
                payload.expert_notes,
                user["id"],
                json.dumps(advisory),
                1 if payload.approve_for_retraining else 0,
                now,
                diagnosis_id,
            ),
        )
        _maybe_trigger_outbreak_alert(conn, diag["district"])
        updated = conn.execute("SELECT * FROM diagnoses WHERE id = ?", (diagnosis_id,)).fetchone()

    return _serialize_diagnosis(updated)


@router.get("/retraining-dataset")
def get_retraining_dataset(user=Depends(require_role("expert", "official"))):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, crop, crop_stage, predicted_label, expert_label, confidence, severity_pct,
                   status, model_source, image_path, updated_at
            FROM diagnoses
            WHERE retraining_approved = 1
            ORDER BY updated_at DESC
            """
        ).fetchall()
        total = len(rows)
        agreed = sum(1 for r in rows if (r["expert_label"] or r["predicted_label"]) == r["predicted_label"])
        agreement_rate = round((agreed / total) * 100.0, 1) if total else 100.0
    return {
        "samples": [dict(r) for r in rows],
        "total_approved": total,
        "expert_agreement_rate_pct": agreement_rate,
    }
