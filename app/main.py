from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.routers import ingestion, devices, alerts
from app.scheduler import start_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield

app = FastAPI(title="Groundwater Monitor", lifespan=lifespan)
app.include_router(ingestion.router)
app.include_router(devices.router)
app.include_router(alerts.router)

@app.get("/health")
def health():
    return {"status": "ok"}
