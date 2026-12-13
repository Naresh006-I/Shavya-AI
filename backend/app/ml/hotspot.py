from collections import Counter
from typing import Any
import numpy as np
from sklearn.cluster import DBSCAN

from ..config import HOTSPOT_EPS_KM, HOTSPOT_MIN_SAMPLES

EARTH_RADIUS_KM = 6371.0088


def detect_hotspots(
    cases: list[dict[str, Any]],
    eps_km: float = HOTSPOT_EPS_KM,
    min_samples: int = HOTSPOT_MIN_SAMPLES,
) -> dict[str, Any]:
    """Run DBSCAN geospatial clustering over active diseased crop cases (excluding Healthy/Uncertain)."""
    diseased_cases = [
        c for c in cases
        if "healthy" not in (c.get("expert_label") or c.get("predicted_label") or "").lower()
        and "uncertain" not in (c.get("expert_label") or c.get("predicted_label") or "").lower()
    ]

    if len(diseased_cases) < min_samples:
        return {"clusters": [], "noise_points": len(diseased_cases), "total_cases": len(diseased_cases)}

    coords_rad = np.radians([[float(c["lat"]), float(c["lon"])] for c in diseased_cases])
    eps_rad = eps_km / EARTH_RADIUS_KM

    clustering = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine").fit(coords_rad)
    labels = clustering.labels_

    clusters = []
    unique_labels = sorted(set(labels))
    for cid in unique_labels:
        if cid == -1:
            continue
        indices = [i for i, lbl in enumerate(labels) if lbl == cid]
        group = [diseased_cases[i] for i in indices]
        center_lat = float(np.mean([float(g["lat"]) for g in group]))
        center_lon = float(np.mean([float(g["lon"]) for g in group]))
        disease_counts = Counter(g.get("expert_label") or g["predicted_label"] for g in group)
        dominant_disease, dom_count = disease_counts.most_common(1)[0]
        avg_sev = round(float(np.mean([float(g["severity_pct"]) for g in group])), 1)
        districts = Counter(g.get("district", "Nashik") for g in group)

        clusters.append({
            "cluster_id": int(cid),
            "center_lat": round(center_lat, 5),
            "center_lon": round(center_lon, 5),
            "radius_km": eps_km,
            "case_count": len(group),
            "dominant_disease": dominant_disease,
            "dominant_count": dom_count,
            "avg_severity_pct": avg_sev,
            "district": districts.most_common(1)[0][0],
            "severity_alert": "Critical Outbreak" if len(group) >= 4 or avg_sev >= 30 else "Active Cluster",
        })

    noise_count = int(sum(1 for lbl in labels if lbl == -1))
    return {
        "clusters": clusters,
        "noise_points": noise_count,
        "total_cases": len(diseased_cases),
    }
