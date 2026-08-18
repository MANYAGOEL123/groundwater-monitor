from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models import Alert
from app.schemas import AlertOut
from app.services.summary import generate_daily_summary

router = APIRouter(prefix="/alerts", tags=["alerts"])

@router.get("/summary")
def daily_summary(db: Session = Depends(get_db)):
    return {"summary": generate_daily_summary(db)}

@router.get("", response_model=List[AlertOut])
def list_alerts(resolved: Optional[bool] = None, db: Session = Depends(get_db)):
    query = db.query(Alert)
    if resolved is not None:
        query = query.filter(Alert.resolved == resolved)
    return query.order_by(Alert.created_at.desc()).all()

@router.post("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.resolved = True
    db.commit()
    db.refresh(alert)
    return alert
