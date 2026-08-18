from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Device, Reading
from app.schemas import ReadingIn, ReadingOut
from app.auth import verify_api_key
from app.timeutils import utcnow
from datetime import timezone

router = APIRouter(prefix="/ingestion", tags=["ingestion"])

@router.post("/readings", response_model=ReadingOut, dependencies=[Depends(verify_api_key)])
def ingest_reading(payload: ReadingIn, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.device_code == payload.device_code).first()
    if not device:
        device = Device(device_code=payload.device_code)
        db.add(device)
        db.commit()
        db.refresh(device)
    recorded_at = payload.recorded_at
    if recorded_at.tzinfo is not None:
        recorded_at = recorded_at.astimezone(timezone.utc).replace(tzinfo=None)
    reading = Reading(
        device_id=device.id,
        water_level=payload.water_level,
        battery_level=payload.battery_level,
        recorded_at=recorded_at,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
