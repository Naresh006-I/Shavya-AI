from fastapi import APIRouter
from pydantic import BaseModel

from ..ml.rag_safety import PESTICIDE_REGISTRY, check_pesticide_safety, rag_engine

router = APIRouter(prefix="/api/advisory", tags=["advisory"])


class AdvisoryQuery(BaseModel):
    question: str
    language: str = "en"
    crop: str | None = None


class PesticideCheckRequest(BaseModel):
    chemical: str
    crop: str
    target_pest: str
    planned_dose_per_liter: float
    days_to_harvest: int


@router.post("/ask")
def ask_advisory(payload: AdvisoryQuery):
    return rag_engine.query(payload.question, language=payload.language, crop=payload.crop)


@router.post("/pesticide-check")
def pesticide_safety_check(payload: PesticideCheckRequest):
    return check_pesticide_safety(
        chemical=payload.chemical,
        crop=payload.crop,
        target_pest=payload.target_pest,
        planned_dose_per_liter=payload.planned_dose_per_liter,
        days_to_harvest=payload.days_to_harvest,
    )


@router.get("/pesticides")
def list_registered_pesticides():
    return {"pesticides": PESTICIDE_REGISTRY}
