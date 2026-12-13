from datetime import datetime, timedelta, timezone
from typing import Any
import numpy as np
import lightgbm as lgb

CROP_RISK_SENSITIVITY = {
    "Tomato": 0.14,
    "Cotton": 0.12,
    "Rice": 0.11,
    "Onion": 0.10,
    "Wheat": 0.08,
}

STAGE_SENSITIVITY = {
    "seedling": 0.08,
    "vegetative": 0.05,
    "flowering": 0.15,
    "fruiting": 0.14,
    "bolls": 0.16,
    "tillering": 0.10,
}


class PestRiskForecaster:
    """LightGBM pest & disease outbreak risk forecaster trained on weather, trap, soil & crop stage."""

    def __init__(self) -> None:
        self.model = self._train_model()

    def _train_model(self) -> lgb.LGBMClassifier:
        rng = np.random.default_rng(42)
        n = 800
        temp = rng.uniform(14.0, 40.0, n)
        humidity = rng.uniform(30.0, 98.0, n)
        rainfall = rng.exponential(8.0, n)
        soil_moisture = rng.uniform(20.0, 90.0, n)
        trap_count = rng.integers(0, 45, n)
        crop_sens = rng.uniform(0.08, 0.15, n)
        stage_sens = rng.uniform(0.05, 0.16, n)

        # Ground-truth agronomic risk score combining fungal humidity window + vector trap load
        fungal_window = ((humidity > 75.0) & (temp >= 18.0) & (temp <= 30.0)).astype(float) * 0.32
        trap_pressure = np.clip(trap_count / 30.0, 0.0, 1.0) * 0.35
        rain_trigger = np.clip(rainfall / 25.0, 0.0, 1.0) * 0.15
        soil_trigger = (soil_moisture > 65.0).astype(float) * 0.10
        score = fungal_window + trap_pressure + rain_trigger + soil_trigger + crop_sens + stage_sens - 0.25
        y = (score + rng.normal(0, 0.06, n) > 0.42).astype(int)

        X = np.column_stack([temp, humidity, rainfall, soil_moisture, trap_count, crop_sens, stage_sens])
        clf = lgb.LGBMClassifier(
            n_estimators=60,
            learning_rate=0.08,
            num_leaves=15,
            n_jobs=1,
            random_state=42,
            verbose=-1,
        )
        clf.fit(X, y)
        return clf

    def predict(
        self,
        crop: str,
        crop_stage: str,
        trap_count: int,
        temp_c: float,
        humidity_pct: float,
        rainfall_mm: float,
        soil_moisture_pct: float,
    ) -> dict[str, Any]:
        crop_sens = CROP_RISK_SENSITIVITY.get(crop, 0.10)
        stage_sens = STAGE_SENSITIVITY.get(crop_stage, 0.08)

        features = np.array([[temp_c, humidity_pct, rainfall_mm, soil_moisture_pct, trap_count, crop_sens, stage_sens]])
        prob = float(self.model.predict_proba(features)[0][1])
        prob = round(max(0.05, min(0.98, prob)), 2)

        if prob >= 0.75:
            level = "Critical"
        elif prob >= 0.55:
            level = "High"
        elif prob >= 0.35:
            level = "Moderate"
        else:
            level = "Low"

        drivers = []
        if humidity_pct >= 75:
            drivers.append(f"High humidity ({humidity_pct}%) favors fungal spore germination")
        if trap_count >= 15:
            drivers.append(f"Elevated pest-trap catch ({trap_count} adults/trap)")
        if rainfall_mm >= 10:
            drivers.append(f"Recent rainfall ({rainfall_mm} mm) increases splash dispersal")
        if crop_stage in ("flowering", "fruiting", "bolls"):
            drivers.append(f"Vulnerable crop stage ({crop_stage})")
        if not drivers:
            drivers.append("Weather and trap counts are currently within safe thresholds")

        # Generate 7-day rolling forecast using diurnal humidity & trap growth projection
        now = datetime.now(timezone.utc)
        forecast_7d = []
        for day in range(7):
            delta_hum = np.sin(day * 0.8) * 5.0
            delta_trap = trap_count + day * (2 if prob > 0.5 else 0)
            f_row = np.array([[
                temp_c + np.cos(day * 0.6) * 1.5,
                np.clip(humidity_pct + delta_hum, 25.0, 99.0),
                max(0.0, rainfall_mm * (0.7 ** day)),
                soil_moisture_pct,
                delta_trap,
                crop_sens,
                stage_sens,
            ]])
            d_prob = round(float(self.model.predict_proba(f_row)[0][1]), 2)
            forecast_7d.append({
                "date": (now + timedelta(days=day)).strftime("%Y-%m-%d"),
                "risk_score": d_prob,
                "humidity_pct": round(float(f_row[0][1]), 1),
                "projected_trap_count": int(delta_trap),
            })

        return {
            "risk_score": prob,
            "risk_level": level,
            "drivers": drivers,
            "forecast_7d": forecast_7d,
            "model_name": "LightGBM-AgriRisk-v1",
        }


risk_forecaster = PestRiskForecaster()
