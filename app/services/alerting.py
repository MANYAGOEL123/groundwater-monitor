import smtplib
from email.mime.text import MIMEText
from sqlalchemy.orm import Session
from app.models import Alert
from app.config import settings

def create_alert(db: Session, device_id: int, finding: dict):
    existing = (
        db.query(Alert)
        .filter(
            Alert.device_id == device_id,
            Alert.alert_type == finding["alert_type"],
            Alert.resolved == False,
        )
        .first()
    )
    if existing:
        return existing
    alert = Alert(
        device_id=device_id,
        alert_type=finding["alert_type"],
        message=finding["message"],
        severity=finding["severity"],
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    send_email_notification(alert)
    return alert

def send_email_notification(alert: Alert):
    if not settings.smtp_host or not settings.alert_email_to:
        return
    msg = MIMEText(alert.message)
    msg["Subject"] = f"[{alert.severity.upper()}] {alert.alert_type} - device {alert.device_id}"
    msg["From"] = settings.smtp_user
    msg["To"] = settings.alert_email_to
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
