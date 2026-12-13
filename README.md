# Shavya AI — Universal AI Crop Health & Pest Management Platform

Shavya AI is a full-stack crop-health and pest management platform built for **farmers**, **KVK agricultural experts**, and **agriculture officials**.

## Implemented Features

- **7-Step Field Workflow**: Capture -> Detect -> Assess -> Confidence Gate (Expert Review) -> Advise -> Alert & Map -> Follow-up & Continuous Learning.
- **Offline-First PWA & On-Device Nano Screening**: Progressive Web App with Service Worker (`public/sw.js`) and IndexedDB queue (`src/utils/offlineDb.js`) that runs client-side canvas lesion estimation offline and auto-syncs to FastAPI when connectivity returns.
- **Leaf Severity & Eigen-CAM Explainability** (`backend/app/ml/vision.py`): Segments chlorotic and necrotic leaf tissue, computes leaf severity %, generates an Eigen-CAM-style visual heatmap overlay PNG, and routes low-confidence (`<72%`) or rare-disease candidates to human experts.
- **LightGBM 7-Day Pest Risk Forecasting** (`backend/app/ml/risk_model.py`): Predicts pest and disease risk from weather, trap counts, soil moisture, and crop stage.
- **DBSCAN Outbreak Hotspot Mapping & Alerts** (`backend/app/ml/hotspot.py`): Clusters nearby cases using Haversine DBSCAN (`15 km` radius) on a Leaflet OpenStreetMap dashboard and dispatches multilingual (`en`, `hi`, `mr`) outbreak alerts.
- **Voice Assistant & Grounded ICAR/KVK RAG** (`backend/app/ml/rag_safety.py`): Multilingual voice Q&A (`SpeechRecognition` + `speechSynthesis`) grounded strictly in approved ICAR/KVK crop protection guidance.
- **Pesticide Safety Guard**: Checks CIB&RC crop/pest approval, safe spray dose, and Pre-Harvest Interval (PHI) waiting periods before application.
- **Recovery Tracker & Active Learning**: Compares baseline vs follow-up leaf photos to measure lesion reduction and collects expert-confirmed labels for retraining.

## Demo Accounts

| Role | Username | Password |
| :--- | :--- | :--- |
| Farmer (Marathi) | `farmer1` | `farmer123` |
| Farmer (Hindi) | `farmer2` | `farmer123` |
| KVK Expert | `expert1` | `expert123` |
| Agri Official | `official1` | `official123` |

## Running Locally

### 1. Backend (FastAPI + ML Services)
```powershell
cd backend
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite + Tailwind PWA)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Backend Test Suite
```powershell
python -m unittest discover -s backend/tests -v
```

## License Note (Detector Weights)

This platform codebase is licensed under **MIT** and uses permissive dependencies (`FastAPI`, `LightGBM`, `scikit-learn`, `Pillow`, `NumPy`). Note that if you swap in **YOLO26** model weights (which are distributed under **AGPL-3.0**), you must either comply with AGPL-3.0, acquire an Ultralytics enterprise license, or use an Apache-2.0/BSD-licensed object detector.
