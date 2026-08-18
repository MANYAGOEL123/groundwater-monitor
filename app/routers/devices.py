from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Device, Reading
from app.schemas import DeviceOut, DeviceIn, ReadingOut
from app.auth import verify_api_key

router = APIRouter(prefix="/devices", tags=["devices"])

@router.get("", response_model=List[DeviceOut])
def list_devices(db: Session = Depends(get_db)):
    return db.query(Device).all()

@router.post("", response_model=DeviceOut, dependencies=[Depends(verify_api_key)])
def register_device(payload: DeviceIn, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.device_code == payload.device_code).first()
    if device:
        device.region = payload.region
        device.latitude = payload.latitude
        device.longitude = payload.longitude
    else:
        device = Device(**payload.model_dump())
        db.add(device)
    db.commit()
    db.refresh(device)
    return device

@router.get("/{device_id}/readings", response_model=List[ReadingOut])
def device_readings(device_id: int, limit: int = 100, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return (
        db.query(Reading)
        .filter(Reading.device_id == device_id)
        .order_by(Reading.recorded_at.desc())
        .limit(limit)
        .all()
    )
