from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.analytics import AnalyticsSummary, IrrigationPrediction
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary, summary="Aggregated sensor analytics")
def get_summary(
    device_id: str | None = Query(default=None, max_length=64),
    hours: int = Query(default=24, ge=1, le=720),
    db: Session = Depends(get_db),
) -> AnalyticsSummary:
    return analytics_service.summary(db, device_id=device_id, hours=hours)


@router.get(
    "/irrigation-prediction",
    response_model=IrrigationPrediction,
    summary="Baseline predictive irrigation estimate",
)
def get_irrigation_prediction(
    device_id: str = Query(default="node1", max_length=64),
    db: Session = Depends(get_db),
) -> IrrigationPrediction:
    return analytics_service.irrigation_prediction(db, device_id)
