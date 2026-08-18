import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app

engine = create_engine("sqlite:///./test_api.db", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_ingestion_requires_api_key():
    response = client.post("/ingestion/readings", json={
        "device_code": "DWLR-TEST",
        "water_level": 10,
        "battery_level": 80,
        "recorded_at": "2026-08-13T10:00:00",
    })
    assert response.status_code == 422

def test_ingestion_rejects_wrong_key():
    response = client.post(
        "/ingestion/readings",
        headers={"X-API-Key": "wrong"},
        json={
            "device_code": "DWLR-TEST",
            "water_level": 10,
            "battery_level": 80,
            "recorded_at": "2026-08-13T10:00:00",
        },
    )
    assert response.status_code == 401

def test_ingestion_creates_device_and_reading():
    response = client.post(
        "/ingestion/readings",
        headers={"X-API-Key": "test-key"},
        json={
            "device_code": "DWLR-TEST",
            "water_level": 10,
            "battery_level": 80,
            "recorded_at": "2026-08-13T10:00:00",
        },
    )
    assert response.status_code == 200
    devices = client.get("/devices").json()
    assert len(devices) == 1
    assert devices[0]["device_code"] == "DWLR-TEST"

def test_alerts_list_empty_initially():
    response = client.get("/alerts")
    assert response.status_code == 200
    assert response.json() == []

def test_resolve_nonexistent_alert_returns_404():
    response = client.post("/alerts/999/resolve")
    assert response.status_code == 404
