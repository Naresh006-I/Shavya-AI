import base64
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..auth import get_optional_user
from ..database import db_session
from ..ml.vision import analyze_crop_image, analyze_recovery_image, get_model_metrics
from ..ml.rag_safety import rag_engine
from ..ml.hotspot import detect_hotspots

MAX_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB

router = APIRouter(prefix="/api/diagnoses", tags=["diagnoses"])


@router.get("/model-info")
def model_info():
    return get_model_metrics()


def _maybe_trigger_outbreak_alert(conn, district: str) -> dict | None:
    rows = conn.execute(
        "SELECT id, predicted_label, expert_label, severity_pct, lat, lon, district FROM diagnoses WHERE status != 'referred'"
    ).fetchall()
    cases = [dict(r) for r in rows]
    res = detect_hotspots(cases)
    for cluster in res["clusters"]:
        if cluster["district"].lower() == district.lower() and cluster["case_count"] >= 3:
            existing = conn.execute(
                "SELECT id FROM alerts WHERE disease_label = ? AND district = ? AND case_count >= ?",
                (cluster["dominant_disease"], cluster["district"], cluster["case_count"]),
            ).fetchone()
            if not existing:
                now = datetime.now(timezone.utc).isoformat()
                msg_en = (
                    f"OUTBREAK WARNING: {cluster['case_count']} cases of {cluster['dominant_disease']} "
                    f"clustered in {cluster['district']} (radius {cluster['radius_km']} km). Inspect fields now."
                )
                msg_hi = (
                    f"प्रकोप चेतावनी: {cluster['district']} में {cluster['dominant_disease']} के {cluster['case_count']} मामले मिले हैं। तुरंत फसल की जांच करें।"
                )
                msg_mr = (
                    f"प्रादुर्भाव इशारा: {cluster['district']} मध्ये {cluster['dominant_disease']} चे {cluster['case_count']} रुग्ण आढळले आहेत. त्वरित पिकाची तपासणी करा."
                )
                conn.execute(
                    """
                    INSERT INTO alerts (
                        cluster_id, disease_label, district, lat, lon, radius_km, case_count,
                        channel, recipient_phone, message_en, message_hi, message_mr, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cluster["cluster_id"],
                        cluster["dominant_disease"],
                        cluster["district"],
                        cluster["center_lat"],
                        cluster["center_lon"],
                        cluster["radius_km"],
                        cluster["case_count"],
                        "WhatsApp + SMS (Auto-DBSCAN)",
                        "+9198200-DISTRICT",
                        msg_en,
                        msg_hi,
                        msg_mr,
                        "sent",
                        now,
                    ),
                )
                return cluster
    return None


def _serialize_diagnosis(row) -> dict:
    d = dict(row)
    d["rare_matches"] = json.loads(d.pop("rare_matches_json") or "[]")
    d["advisory"] = json.loads(d.pop("advisory_json") or "{}")
    d["is_rare_candidate"] = bool(d["is_rare_candidate"])
    d["retraining_approved"] = bool(d["retraining_approved"])
    return d


@router.post("")
async def create_diagnosis(
    image: UploadFile = File(...),
    crop: str | None = Form(None),
    crop_stage: str = Form("vegetative"),
    lat: float = Form(20.0772),
    lon: float = Form(74.1077),
    district: str = Form("All Regions"),
    hint_label: str | None = Form(None),
    model_source: str = Form("auto"),
    user=Depends(get_optional_user),
):
    raw_bytes = await image.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image size exceeds the 15 MB limit. Please upload a smaller image.")

    try:
        vision = analyze_crop_image(raw_bytes, crop=crop, crop_stage=crop_stage, hint_label=hint_label)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Non-plant image: return clear guidance immediately without storing a bogus crop diagnosis
    if not vision.get("is_plant", True):
        return JSONResponse(status_code=200, content=vision)

    detected_crop = vision["detected_crop"]
    status_val = "needs_expert" if vision["needs_expert"] else "auto_advised"
    advisory = rag_engine.get_disease_advisory(detected_crop, vision["predicted_label"])
    advisory["guidance"] = vision["guidance"]
    advisory["crop_category"] = vision["crop_category"]
    advisory["health_status"] = vision["health_status"]
    advisory["top_predictions"] = vision["top_predictions"]
    advisory["top_crop_candidates"] = vision["top_crop_candidates"]

    effective_source = vision["model_used"] if model_source in ("auto", "server-vision") else model_source
    now = datetime.now(timezone.utc).isoformat()

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO diagnoses (
                user_id, crop, crop_stage, predicted_label, confidence, severity_pct, severity_level,
                model_source, is_rare_candidate, rare_matches_json, status, image_path, heatmap_path,
                lat, lon, district, advisory_json, retraining_approved, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                user["id"],
                detected_crop,
                crop_stage,
                vision["predicted_label"],
                vision["confidence"],
                vision["severity_pct"],
                vision["severity_level"],
                effective_source,
                1 if vision["is_rare_candidate"] else 0,
                json.dumps(vision["rare_matches"]),
                status_val,
                vision["image_url"],
                vision["heatmap_url"],
                lat,
                lon,
                district,
                json.dumps(advisory),
                now,
                now,
            ),
        )
        diag_id = cur.lastrowid
        triggered_cluster = (
            _maybe_trigger_outbreak_alert(conn, district)
            if vision["health_status"] == "Diseased"
            else None
        )
        row = conn.execute("SELECT * FROM diagnoses WHERE id = ?", (diag_id,)).fetchone()

    result = _serialize_diagnosis(row)
    result["is_plant"] = True
    result["detected_crop"] = detected_crop
    result["crop_category"] = vision["crop_category"]
    result["health_status"] = vision["health_status"]
    result["guidance"] = vision["guidance"]
    result["vision_details"] = vision
    result["triggered_outbreak_cluster"] = triggered_cluster
    return result


class OfflineQueueItem(BaseModel):
    local_id: str
    crop: str | None = None
    crop_stage: str = "vegetative"
    lat: float = 20.0772
    lon: float = 74.1077
    district: str = "All Regions"
    local_prediction: str | None = None
    image_base64: str


@router.post("/sync-offline")
def sync_offline_batch(items: list[OfflineQueueItem], user=Depends(get_optional_user)):
    synced = []
    skipped = []
    with db_session() as conn:
        for item in items:
            try:
                b64 = item.image_base64.split(",")[-1]
                raw_bytes = base64.b64decode(b64)
                if len(raw_bytes) > MAX_IMAGE_BYTES:
                    skipped.append({"local_id": item.local_id, "reason": "Image exceeds 15 MB"})
                    continue
                vision = analyze_crop_image(
                    raw_bytes, crop=item.crop, crop_stage=item.crop_stage, hint_label=item.local_prediction
                )
            except Exception as exc:
                skipped.append({"local_id": item.local_id, "reason": str(exc)})
                continue

            if not vision.get("is_plant", True):
                skipped.append({"local_id": item.local_id, "reason": "Non-plant image detected"})
                continue

            detected_crop = vision["detected_crop"]
            status_val = "needs_expert" if vision["needs_expert"] else "auto_advised"
            advisory = rag_engine.get_disease_advisory(detected_crop, vision["predicted_label"])
            advisory["guidance"] = vision["guidance"]
            advisory["crop_category"] = vision["crop_category"]
            advisory["health_status"] = vision["health_status"]
            advisory["top_predictions"] = vision["top_predictions"]

            now = datetime.now(timezone.utc).isoformat()
            cur = conn.execute(
                """
                INSERT INTO diagnoses (
                    user_id, crop, crop_stage, predicted_label, confidence, severity_pct, severity_level,
                    model_source, is_rare_candidate, rare_matches_json, status, image_path, heatmap_path,
                    lat, lon, district, advisory_json, retraining_approved, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'offline-synced', ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    user["id"],
                    detected_crop,
                    item.crop_stage,
                    vision["predicted_label"],
                    vision["confidence"],
                    vision["severity_pct"],
                    vision["severity_level"],
                    1 if vision["is_rare_candidate"] else 0,
                    json.dumps(vision["rare_matches"]),
                    status_val,
                    vision["image_url"],
                    vision["heatmap_url"],
                    item.lat,
                    item.lon,
                    item.district,
                    json.dumps(advisory),
                    now,
                    now,
                ),
            )
            diag_id = cur.lastrowid
            if vision["health_status"] == "Diseased":
                _maybe_trigger_outbreak_alert(conn, item.district)
            row = conn.execute("SELECT * FROM diagnoses WHERE id = ?", (diag_id,)).fetchone()
            synced.append({"local_id": item.local_id, "diagnosis": _serialize_diagnosis(row)})
    return {"synced_count": len(synced), "skipped_count": len(skipped), "items": synced, "skipped": skipped}


@router.get("")
def list_diagnoses(mine_only: bool = False, user=Depends(get_optional_user)):
    with db_session() as conn:
        if mine_only or user["role"] == "farmer":
            rows = conn.execute(
                """
                SELECT d.*, u.full_name AS farmer_name FROM diagnoses d
                JOIN users u ON u.id = d.user_id
                WHERE d.user_id = ?
                ORDER BY d.id DESC
                """,
                (user["id"],),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT d.*, u.full_name AS farmer_name FROM diagnoses d
                JOIN users u ON u.id = d.user_id
                ORDER BY d.id DESC
                """
            ).fetchall()
    return {"diagnoses": [_serialize_diagnosis(r) for r in rows]}


@router.get("/{diagnosis_id}")
def get_diagnosis(diagnosis_id: int, user=Depends(get_optional_user)):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT d.*, u.full_name AS farmer_name FROM diagnoses d
            JOIN users u ON u.id = d.user_id
            WHERE d.id = ?
            """,
            (diagnosis_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Diagnosis not found")
        rec_rows = conn.execute(
            "SELECT * FROM recovery_logs WHERE diagnosis_id = ? ORDER BY id DESC",
            (diagnosis_id,),
        ).fetchall()
    data = _serialize_diagnosis(row)
    data["recovery_logs"] = [dict(r) for r in rec_rows]
    return data


@router.post("/{diagnosis_id}/recovery")
async def upload_recovery_photo(
    diagnosis_id: int,
    image: UploadFile = File(...),
    notes: str = Form(""),
    user=Depends(get_optional_user),
):
    raw_bytes = await image.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Follow-up image is empty")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Follow-up image exceeds 15 MB limit.")

    with db_session() as conn:
        diag = conn.execute("SELECT * FROM diagnoses WHERE id = ?", (diagnosis_id,)).fetchone()
        if not diag:
            raise HTTPException(status_code=404, detail="Diagnosis not found")

        try:
            rec = analyze_recovery_image(float(diag["severity_pct"]), raw_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        now = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            """
            INSERT INTO recovery_logs (
                diagnosis_id, user_id, followup_severity_pct, baseline_severity_pct,
                improvement_pct, recovery_status, notes, image_path, heatmap_path, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                diagnosis_id,
                user["id"],
                rec["followup_severity_pct"],
                rec["baseline_severity_pct"],
                rec["improvement_pct"],
                rec["recovery_status"],
                notes,
                rec["image_url"],
                rec["heatmap_url"],
                now,
            ),
        )
        rec_id = cur.lastrowid
        row = conn.execute("SELECT * FROM recovery_logs WHERE id = ?", (rec_id,)).fetchone()
    return dict(row)
