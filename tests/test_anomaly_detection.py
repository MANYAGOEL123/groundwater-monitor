from datetime import datetime
from app.services.anomaly_detection import check_out_of_range, check_low_battery
from app.models import Reading
from app.timeutils import utcnow

def make_reading(water_level, battery_level):
    return Reading(water_level=water_level, battery_level=battery_level, recorded_at=utcnow())

def test_out_of_range_flagged():
    reading = make_reading(200, 80)
    result = check_out_of_range(reading, "DWLR-0001")
    assert result is not None
    assert result["alert_type"] == "out_of_range"

def test_normal_reading_not_flagged():
    reading = make_reading(15, 80)
    result = check_out_of_range(reading, "DWLR-0001")
    assert result is None

def test_low_battery_flagged():
    reading = make_reading(15, 10)
    result = check_low_battery(reading, "DWLR-0001")
    assert result is not None
    assert result["alert_type"] == "low_battery"
