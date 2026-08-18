from datetime import timedelta
from sqlalchemy.orm import Session
from app.models import Alert
from app.config import settings
from app.timeutils import utcnow

def generate_daily_summary(db: Session) -> str:
    since = utcnow() - timedelta(hours=24)
    alerts = db.query(Alert).filter(Alert.created_at >= since).all()
    if not alerts:
        return "No anomalies detected in the last 24 hours."
    if not settings.anthropic_api_key:
        return f"{len(alerts)} anomalies detected in the last 24 hours across {len({a.device_id for a in alerts})} devices."
    from anthropic import Anthropic
    client = Anthropic(api_key=settings.anthropic_api_key)
    alert_lines = "\n".join(f"- device {a.device_id}: {a.alert_type} - {a.message}" for a in alerts)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"Summarize these groundwater sensor alerts from the last 24 hours in 3-4 plain-English sentences for a non-technical field officer:\n{alert_lines}",
        }],
    )
    return response.content[0].text
