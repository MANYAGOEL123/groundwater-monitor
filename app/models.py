from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base
from app.timeutils import utcnow

class Device(Base):
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True)
    device_code = Column(String(100), unique=True, index=True, nullable=False)
    region = Column(String(100), index=True)
    latitude = Column(Float)
    longitude = Column(Float)
    installed_at = Column(DateTime, default=utcnow)
    readings = relationship("Reading", back_populates="device")
    alerts = relationship("Alert", back_populates="device")

class Reading(Base):
    __tablename__ = "readings"
    id = Column(Integer, primary_key=True)
    device_id = Column(Integer, ForeignKey("devices.id"), index=True, nullable=False)
    water_level = Column(Float, nullable=False)
    battery_level = Column(Float, nullable=False)
    recorded_at = Column(DateTime, index=True, nullable=False)
    device = relationship("Device", back_populates="readings")

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True)
    device_id = Column(Integer, ForeignKey("devices.id"), index=True, nullable=False)
    alert_type = Column(String(50), index=True, nullable=False)
    message = Column(String(500), nullable=False)
    severity = Column(String(20), default="medium")
    created_at = Column(DateTime, default=utcnow, index=True)
    resolved = Column(Boolean, default=False)
    device = relationship("Device", back_populates="alerts")
