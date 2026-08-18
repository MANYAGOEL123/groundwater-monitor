from apscheduler.schedulers.background import BackgroundScheduler
from app.database import SessionLocal
from app.services.anomaly_detection import run_all_checks
from app.services.alerting import create_alert
from app.config import settings

def run_anomaly_job():
    db = SessionLocal()
    try:
        for device_id, finding in run_all_checks(db):
            create_alert(db, device_id, finding)
    finally:
        db.close()

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_anomaly_job, "interval", minutes=settings.anomaly_check_interval_minutes)
    scheduler.start()
    return scheduler
