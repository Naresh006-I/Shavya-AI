import base64
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
import httpx
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TEST_DB = Path(tempfile.gettempdir()) / "agreecrop_test.db"
os.environ["AGREECROP_DB_PATH"] = str(TEST_DB)

from app.database import seed_initial_data
from app.main import app


def _make_leaf_image(lesion_type: str = "blight") -> bytes:
    img = Image.new("RGB", (256, 256), (40, 145, 50))
    draw = ImageDraw.Draw(img)
    if lesion_type == "blight":
        draw.ellipse((40, 40, 140, 140), fill=(70, 45, 28))
        draw.ellipse((130, 110, 210, 200), fill=(85, 55, 30))
    elif lesion_type == "healthy":
        draw.ellipse((120, 120, 130, 130), fill=(45, 155, 55))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_non_plant_document_image() -> bytes:
    """Create a synthetic white text/document screenshot-like image (not a plant)."""
    img = Image.new("RGB", (256, 256), (250, 250, 250))
    draw = ImageDraw.Draw(img)
    for y in range(25, 230, 22):
        draw.rectangle((20, y, 220, y + 8), fill=(30, 30, 35))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class AgreeCropTestSuite(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        if TEST_DB.exists():
            TEST_DB.unlink()
        seed_initial_data()

    @classmethod
    def tearDownClass(cls):
        if TEST_DB.exists():
            TEST_DB.unlink()

    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _login(self, username: str, password: str) -> str:
        res = await self.client.post("/api/auth/login", json={"username": username, "password": password})
        self.assertEqual(res.status_code, 200)
        return res.json()["token"]

    async def test_01_health_model_info_and_auth(self):
        res = await self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

        minfo = await self.client.get("/api/diagnoses/model-info")
        self.assertEqual(minfo.status_code, 200)
        self.assertGreaterEqual(minfo.json()["supported_crops_count"], 35)
        self.assertEqual(minfo.json()["plantvillage_classes_count"], 38)

        token = await self._login("farmer1", "farmer123")
        me = await self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["role"], "farmer")

    async def test_02_auto_crop_detection_without_manual_crop_and_recovery(self):
        token = await self._login("farmer1", "farmer123")
        headers = {"Authorization": f"Bearer {token}"}

        # Use real dataset sample if available, otherwise synthetic leaf
        sample_path = Path(r"C:\Users\nares\Downloads\blight\blight (1).jpg")
        if sample_path.exists():
            img_bytes = sample_path.read_bytes()
        else:
            img_bytes = _make_leaf_image("blight")

        # Notice: NO manual crop field passed!
        res = await self.client.post(
            "/api/diagnoses",
            headers=headers,
            files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
            data={"lat": "20.077", "lon": "74.107", "district": "Nashik"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["is_plant"])
        self.assertTrue(body["detected_crop"])
        self.assertIn(body["health_status"], ["Healthy", "Diseased", "Uncertain"])
        self.assertTrue(body["heatmap_path"].endswith("_eigencam.png"))

        # Verify comprehensive guidance fields including risk_factors and expected_outcome
        guidance = body["guidance"]
        for key in (
            "symptoms",
            "possible_causes",
            "risk_factors",
            "recommended_treatment",
            "organic_treatment",
            "chemical_treatment",
            "prevention_methods",
            "fertilizer_and_crop_care",
        ):
            self.assertIn(key, guidance)
            self.assertGreaterEqual(len(guidance[key]), 1)
        self.assertTrue(guidance["expected_outcome"])
        self.assertTrue(guidance["justification"])

        # Public visitor upload with NO token and with an EXPIRED/STALE token must succeed without 401
        stale_res = await self.client.post(
            "/api/diagnoses",
            headers={"Authorization": "Bearer stale-expired-token-xyz"},
            files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
        )
        self.assertEqual(stale_res.status_code, 200)
        anon_res = await self.client.post(
            "/api/diagnoses",
            files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
        )
        self.assertEqual(anon_res.status_code, 200)

        # Follow-up recovery tracker
        healthy_path = Path(r"C:\Users\nares\Downloads\healthy\healthy (1).jpg")
        healthy_bytes = healthy_path.read_bytes() if healthy_path.exists() else _make_leaf_image("healthy")
        rec = await self.client.post(
            f"/api/diagnoses/{body['id']}/recovery",
            headers=headers,
            files={"image": ("followup.jpg", healthy_bytes, "image/jpeg")},
            data={"notes": "Applied treatment 5 days ago"},
        )
        self.assertEqual(rec.status_code, 200)
        self.assertIn("recovery_status", rec.json())

    async def test_03_non_plant_and_invalid_file_handling(self):
        token = await self._login("farmer1", "farmer123")
        headers = {"Authorization": f"Bearer {token}"}

        # Non-plant image should return is_plant=False
        doc_bytes = _make_non_plant_document_image()
        res = await self.client.post(
            "/api/diagnoses",
            headers=headers,
            files={"image": ("doc.png", doc_bytes, "image/png")},
            data={"district": "Nashik"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.json()["is_plant"])
        self.assertEqual(res.json()["status"], "invalid_non_plant")

        # Corrupt non-image file should return HTTP 400
        bad = await self.client.post(
            "/api/diagnoses",
            headers=headers,
            files={"image": ("bad.txt", b"not an image file", "text/plain")},
            data={"district": "Nashik"},
        )
        self.assertEqual(bad.status_code, 400)

    async def test_04_real_dataset_classes_and_expert_review(self):
        farmer_token = await self._login("farmer2", "farmer123")
        headers = {"Authorization": f"Bearer {farmer_token}"}

        # Test real Tungro and Healthy images if present on disk
        for folder, fname in [("tungro", "tungro (1).jpg"), ("healthy", "healthy (1).jpg"), ("brown spot", "brown spot (1).jpg")]:
            p = Path(r"C:\Users\nares\Downloads") / folder / fname
            if p.exists():
                r = await self.client.post(
                    "/api/diagnoses",
                    headers=headers,
                    files={"image": (fname, p.read_bytes(), "image/jpeg")},
                    data={"district": "Nashik"},
                )
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.json()["is_plant"])
                if folder == "healthy":
                    self.assertEqual(r.json()["health_status"], "Healthy")

        # Offline batch sync without manual crop
        leaf_b64 = base64.b64encode(_make_leaf_image("blight")).decode("utf-8")
        sync_res = await self.client.post(
            "/api/diagnoses/sync-offline",
            headers=headers,
            json=[
                {
                    "local_id": "offline-201",
                    "lat": 20.08,
                    "lon": 74.11,
                    "district": "Nashik",
                    "image_base64": f"data:image/png;base64,{leaf_b64}",
                }
            ],
        )
        self.assertEqual(sync_res.status_code, 200)
        self.assertGreaterEqual(sync_res.json()["synced_count"] + sync_res.json()["skipped_count"], 1)

        expert_token = await self._login("expert1", "expert123")
        q_res = await self.client.get("/api/expert/queue", headers={"Authorization": f"Bearer {expert_token}"})
        self.assertEqual(q_res.status_code, 200)

    async def test_05_lightgbm_risk_and_dbscan_hotspots(self):
        sim = await self.client.post(
            "/api/forecast/simulate",
            json={
                "crop": "Rice",
                "crop_stage": "flowering",
                "trap_count": 28,
                "temp_c": 25.0,
                "humidity_pct": 89.0,
                "rainfall_mm": 18.0,
                "soil_moisture_pct": 72.0,
            },
        )
        self.assertEqual(sim.status_code, 200)
        self.assertEqual(len(sim.json()["forecast_7d"]), 7)
        self.assertGreater(sim.json()["risk_score"], 0.5)

        hot = await self.client.get("/api/hotspots")
        self.assertEqual(hot.status_code, 200)
        self.assertGreaterEqual(len(hot.json()["clusters"]), 1)

    async def test_06_rag_advisory_and_pesticide_safety_guard(self):
        rag_hi = await self.client.post(
            "/api/advisory/ask",
            json={"question": "झुलसा रोग Blight का इलाज क्या है", "language": "hi", "crop": "Rice"},
        )
        self.assertEqual(rag_hi.status_code, 200)
        self.assertTrue(rag_hi.json()["matched"])
        self.assertIn("ICAR", rag_hi.json()["source"])

        unsafe = await self.client.post(
            "/api/advisory/pesticide-check",
            json={
                "chemical": "Tricyclazole 75% WP",
                "crop": "Rice",
                "target_pest": "Brown Spot",
                "planned_dose_per_liter": 0.6,
                "days_to_harvest": 5,
            },
        )
        self.assertEqual(unsafe.status_code, 200)
        self.assertFalse(unsafe.json()["safe_to_apply"])
        self.assertEqual(unsafe.json()["status"], "BLOCKED")

        safe = await self.client.post(
            "/api/advisory/pesticide-check",
            json={
                "chemical": "Copper Oxychloride 50% WP",
                "crop": "Rice",
                "target_pest": "Blight",
                "planned_dose_per_liter": 2.0,
                "days_to_harvest": 14,
            },
        )
        self.assertEqual(safe.status_code, 200)
        self.assertTrue(safe.json()["safe_to_apply"])
        self.assertEqual(safe.json()["status"], "APPROVED")


if __name__ == "__main__":
    unittest.main()
