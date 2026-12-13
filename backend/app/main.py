from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import DATA_DIR, EXPERT_REVIEW_CONFIDENCE_THRESHOLD
from .database import seed_initial_data
from .routers import (
    advisory_router,
    auth_router,
    diagnosis_router,
    expert_router,
    forecast_router,
    hotspot_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_initial_data()
    yield


app = FastAPI(
    title="Shavya AI API",
    description="Universal AI crop-health & pest management platform with automatic crop identification, MobileNetV2 + PlantVillage + CLIP vision, LightGBM risk forecasting, grounded ICAR/KVK RAG, and Pesticide Safety Guard.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/media", StaticFiles(directory=str(DATA_DIR)), name="media")

app.include_router(auth_router.router)
app.include_router(diagnosis_router.router)
app.include_router(expert_router.router)
app.include_router(forecast_router.router)
app.include_router(hotspot_router.router)
app.include_router(advisory_router.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "Shavya AI",
        "expert_confidence_threshold": EXPERT_REVIEW_CONFIDENCE_THRESHOLD,
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
