from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class ReadingIn(BaseModel):
    device_code: str
    water_level: float
    battery_level: float
    recorded_at: datetime

class ReadingOut(BaseModel):
    id: int
    device_id: int
    water_level: float
    battery_level: float
    recorded_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DeviceIn(BaseModel):
    device_code: str
    region: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class DeviceOut(BaseModel):
    id: int
    device_code: str
    region: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]

    model_config = ConfigDict(from_attributes=True)

class AlertOut(BaseModel):
    id: int
    device_id: int
    alert_type: str
    message: str
    severity: str
    created_at: datetime
    resolved: bool

    model_config = ConfigDict(from_attributes=True)
