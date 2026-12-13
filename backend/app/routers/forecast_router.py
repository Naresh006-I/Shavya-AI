from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import get_current_user
from ..database import db_session
from ..ml.risk_model import risk_forecaster

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


class SensorInput(BaseModel):
    sensor_name: str = "Field-Trap-01"
    crop: str = "Tomato"
    crop_stage: str = "flowering"
    trap_count: int = 15
    temp_c: float = 26.0
    humidity_pct: float = 82.0
    rainfall_mm: float = 8.0
    soil_moisture_pct: float = 65.0
    lat: float = 20.0772
    lon: float = 74.1077
    district: str = "Nashik"


@router.post("/simulate")
def simulate_risk(payload: SensorInput):
    return risk_forecaster.predict(
        crop=payload.crop,
        crop_stage=payload.crop_stage,
        trap_count=payload.trap_count,
        temp_c=payload.temp_c,
        humidity_pct=payload.humidity_pct,
        rainfall_mm=payload.rainfall_mm,
        soil_moisture_pct=payload.soil_moisture_pct,
    )


@router.post("/sensor")
def ingest_sensor(payload: SensorInput, user=Depends(get_current_user)):
    pred = risk_forecaster.predict(
        crop=payload.crop,
        crop_stage=payload.crop_stage,
        trap_count=payload.trap_count,
        temp_c=payload.temp_c,
        humidity_pct=payload.humidity_pct,
        rainfall_mm=payload.rainfall_mm,
        soil_moisture_pct=payload.soil_moisture_pct,
    )
    now = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO trap_sensors (
                user_id, sensor_name, crop, crop_stage, trap_count, temp_c, humidity_pct,
                rainfall_mm, soil_moisture_pct, lat, lon, district, predicted_risk, risk_level, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                payload.sensor_name,
                payload.crop,
                payload.crop_stage,
                payload.trap_count,
                payload.temp_c,
                payload.humidity_pct,
                payload.rainfall_mm,
                payload.soil_moisture_pct,
                payload.lat,
                payload.lon,
                payload.district,
                pred["risk_score"],
                pred["risk_level"],
                now,
            ),
        )
        sensor_id = cur.lastrowid
        row = dict(conn.execute("SELECT * FROM trap_sensors WHERE id = ?", (sensor_id,)).fetchone())
    return {"reading": row, "forecast": pred}


@router.get("/sensors")
def list_sensors(user=Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM trap_sensors ORDER BY id DESC LIMIT 30").fetchall()
    readings = [dict(r) for r in rows]
    latest_forecast = None
    if readings:
        top = readings[0]
        latest_forecast = risk_forecaster.predict(
            crop=top["crop"],
            crop_stage=top["crop_stage"],
            trap_count=top["trap_count"],
            temp_c=top["temp_c"],
            humidity_pct=top["humidity_pct"],
            rainfall_mm=top["rainfall_mm"],
            soil_moisture_pct=top["soil_moisture_pct"],
        )
    return {"readings": readings, "latest_forecast": latest_forecast}
