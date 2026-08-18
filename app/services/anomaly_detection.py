import pandas as pd
import numpy as np
from datetime import timedelta
from sqlalchemy.orm import Session
from app.models import Device, Reading
from app.config import settings
from app.timeutils import utcnow

def check_missing_data(db: Session, device: Device):
    cutoff = utcnow() - timedelta(hours=settings.missing_data_hours)
    latest = (
        db.query(Reading)
        .filter(Reading.device_id == device.id)
        .order_by(Reading.recorded_at.desc())
        .first()
    )
    if latest is None or latest.recorded_at < cutoff:
        return {
            "alert_type": "missing_data",
            "message": f"No readings from {device.device_code} in the last {settings.missing_data_hours}h",
            "severity": "high",
        }
    return None

def check_out_of_range(reading: Reading, device_code: str):
    if reading.water_level < settings.water_level_min or reading.water_level > settings.water_level_max:
        return {
            "alert_type": "out_of_range",
            "message": f"{device_code} recorded implausible water level {reading.water_level}",
            "severity": "high",
        }
    return None

def check_low_battery(reading: Reading, device_code: str):
    if reading.battery_level < settings.battery_low_threshold:
        return {
            "alert_type": "low_battery",
            "message": f"{device_code} battery at {reading.battery_level}%",
            "severity": "medium",
        }
    return None

def check_flatline(db: Session, device: Device):
    readings = (
        db.query(Reading)
        .filter(Reading.device_id == device.id)
        .order_by(Reading.recorded_at.desc())
        .limit(settings.flatline_repeat_count)
        .all()
    )
    if len(readings) < settings.flatline_repeat_count:
        return None
    values = {r.water_level for r in readings}
    if len(values) == 1:
        return {
            "alert_type": "flatline",
            "message": f"{device.device_code} reported the same value {readings[0].water_level} for {settings.flatline_repeat_count} consecutive readings",
            "severity": "medium",
        }
    return None

def check_drift(db: Session, device: Device, window: int = 30):
    readings = (
        db.query(Reading)
        .filter(Reading.device_id == device.id)
        .order_by(Reading.recorded_at.desc())
        .limit(window)
        .all()
    )
    if len(readings) < 10:
        return None
    values = pd.Series([r.water_level for r in readings])
    mean, std = values.mean(), values.std()
    if std == 0:
        return None
    latest_z = (values.iloc[0] - mean) / std
    if abs(latest_z) > settings.zscore_threshold:
        return {
            "alert_type": "statistical_drift",
            "message": f"{device.device_code} latest reading deviates {round(latest_z, 2)} std from recent average",
            "severity": "medium",
        }
    return None

def run_checks_for_device(db: Session, device: Device):
    findings = []
    missing = check_missing_data(db, device)
    if missing:
        findings.append(missing)
        return findings
    latest = (
        db.query(Reading)
        .filter(Reading.device_id == device.id)
        .order_by(Reading.recorded_at.desc())
        .first()
    )
    for check in (check_out_of_range, check_low_battery):
        result = check(latest, device.device_code)
        if result:
            findings.append(result)
    drift = check_drift(db, device)
    if drift:
        findings.append(drift)
    flatline = check_flatline(db, device)
    if flatline:
        findings.append(flatline)
    return findings

def run_all_checks(db: Session):
    all_findings = []
    for device in db.query(Device).all():
        for finding in run_checks_for_device(db, device):
            all_findings.append((device.id, finding))
    return all_findings
