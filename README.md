# Groundwater Monitor

A backend system that ingests DWLR (Digital Water Level Recorder) sensor readings, detects anomalies (missing data, out-of-range values, statistical drift, flatlines, low battery), raises alerts, and exposes everything through an API and a dashboard.

Modeled on a real SIH problem statement (CGWB — analysis of DWLR data with automated fault/anomaly alerting), scoped down to something one person can build and defend in an interview. Device baselines are seeded from a **real CGWB dataset** of 22,965 groundwater monitoring wells (2013-2022) rather than arbitrary random numbers — see [Real data](#real-data-behind-this-project) below.

## Stack
FastAPI · PostgreSQL · SQLAlchemy · Alembic · APScheduler · Streamlit · Docker

## Architecture
```
Simulated DWLR devices
        │  POST /ingestion/readings  (X-API-Key required)
        ▼
   FastAPI backend  ──►  PostgreSQL (devices, readings, alerts)
        │
        ▼
APScheduler job (every N minutes)
        │  runs 4 anomaly checks per device
        ▼
   Alert created + deduplicated + emailed (optional)
        │
        ▼
   Streamlit dashboard  /  GET /alerts/summary (LLM daily summary)
```

## Project structure
```
groundwater-monitor/
├── analysis/
│   └── build_baselines.py          One-time offline script: raw CGWB CSV -> region_baselines.json
│                                    + trends chart. Not used at runtime.
├── data/
│   └── groundwater_trends.png      Real 2013-2022 depth-to-water-level trend chart by state
├── app/
│   ├── main.py                    FastAPI app, lifespan-managed scheduler startup
│   ├── config.py                  Settings loaded from .env
│   ├── database.py                SQLAlchemy engine/session
│   ├── models.py                  ORM models: Device, Reading, Alert
│   ├── schemas.py                 Pydantic request/response schemas
│   ├── auth.py                    API key dependency for write endpoints
│   ├── timeutils.py                Consistent naive-UTC timestamp helper
│   ├── scheduler.py                APScheduler job that runs anomaly checks
│   ├── routers/
│   │   ├── ingestion.py            POST endpoint for incoming readings (auth required)
│   │   ├── devices.py              Register + list devices, per-device readings
│   │   └── alerts.py               List/resolve alerts, daily summary endpoint
│   └── services/
│       ├── anomaly_detection.py    Missing data, range, z-score drift, flatline, battery
│       ├── alerting.py             Alert creation + dedup + email dispatch
│       └── summary.py              LLM daily summary generator (falls back gracefully)
├── alembic/                        Real schema migrations (not create_all)
├── dashboard/
│   └── streamlit_app.py            Two tabs: live device health/alerts/trends, and the
│                                    real 2013-2022 historical CGWB depth-trend chart
├── scripts/
│   ├── region_baselines.json       Real per-region + per-station water level baselines,
│   │                                derived from the CGWB dataset (2020+ data only)
│   └── simulate_devices.py         Registers 100 devices named after real CGWB monitoring
│                                    stations, posts readings seeded on their real average
│                                    water levels, with injected missing data / drift /
│                                    flatline / low battery
├── tests/
│   ├── conftest.py                 Forces a clean test DB + test API key regardless
│   │                                of the parent shell's environment
│   ├── test_anomaly_detection.py   Unit tests for detection logic
│   └── test_api.py                 Integration tests: auth, ingestion, alerts (TestClient)
├── docker-compose.yml              Postgres + API, migrations run automatically on boot
└── requirements.txt
```

## Setup (tested end-to-end, including on a live Postgres instance)

```bash
cp .env.example .env
# edit .env and set a real INGESTION_API_KEY

docker compose up -d db
pip install -r requirements.txt

alembic upgrade head
uvicorn app.main:app --reload
```

In separate terminals:
```bash
python scripts/simulate_devices.py
streamlit run dashboard/streamlit_app.py
```

Or run the whole thing (API + DB, migrations applied automatically) with:
```bash
docker compose up --build
```

## Running tests
```bash
pytest tests/ -v
```
8 tests: 3 anomaly-detection unit tests, 5 API integration tests (auth enforcement, device/reading creation, alert listing and resolution).

## API reference (core endpoints)
| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/devices` | API key | Register/update a device with region + coordinates |
| GET | `/devices` | — | List all devices |
| GET | `/devices/{id}/readings` | — | Recent readings for a device |
| POST | `/ingestion/readings` | API key | Ingest a sensor reading |
| GET | `/alerts?resolved=false` | — | List alerts, optionally filtered |
| POST | `/alerts/{id}/resolve` | — | Mark an alert resolved |
| GET | `/alerts/summary` | — | Plain-English daily summary (LLM if key set, otherwise a count) |

## Anomaly checks
1. **Missing data** — no reading from a device within `MISSING_DATA_HOURS`
2. **Out-of-range** — reading outside `[WATER_LEVEL_MIN, WATER_LEVEL_MAX]`
3. **Statistical drift** — latest reading is more than `ZSCORE_THRESHOLD` standard deviations from the device's recent rolling average
4. **Flatline** — same exact value repeated `FLATLINE_REPEAT_COUNT` times in a row (sensor stuck)
5. **Low battery** — battery below `BATTERY_LOW_THRESHOLD`

Each is a plain function in `app/services/anomaly_detection.py` — deliberately rule-based/statistical rather than ML, which is a defensible engineering choice at this scale and data volume, and easy to explain and extend in an interview.

## Real data behind this project

Device baselines aren't arbitrary — they're derived from a real, public CGWB dataset:

- **Source:** [CGWB - Changes in Depth to Water Level](https://ckandev.indiadataportal.com/dataset/groundwater/resource/580a8f6e-3d86-4ca7-ac7d-cd5df12b443c) (India Data Portal, sourced from India-WRIS)
- **Coverage:** 22,965 real observation wells across 32 states, quarterly measurements, 2013-2022 (~550K rows)
- **What we did with it:** `analysis/build_baselines.py` is a one-time offline script that reads the raw 65 MB CSV, computes real average water levels per region and per named station (using 2020+ data), and writes a small `scripts/region_baselines.json` (~14 KB). The 65 MB CSV itself is never committed to the repo or shipped to a deployed environment — only that small summary is.
- **Result:** the simulator's 100 devices are named after and seeded from real station data (e.g. `DWLR-MAJHI_RENWAL`, `DWLR-FATEHGARH_SA`), so when the anomaly detector flags a low-battery or flatline fault, it's happening on a device grounded in an actual CGWB monitoring point rather than a made-up number.
- **Separately**, the trends chart (`data/groundwater_trends.png`) plots real average depth-to-water-level by state from 2013-2022 — Punjab's water table visibly deepens over the decade (~14.8m to ~16.3m), matching well-documented groundwater stress in the region. Useful as a standalone portfolio artifact independent of the live pipeline.

To regenerate either from the raw CSV yourself:
```bash
python analysis/build_baselines.py /path/to/cgwb-changes-in-depth-to-water-level.csv
```

## What's deliberately out of scope (and good "what I'd do next" answers)
- No horizontal scaling / message queue (Kafka, SQS) — fine for 100 simulated devices, would matter at 14,000 real ones
- No rate limiting or per-device auth (single shared API key) — real deployment would need per-device credentials
- No user accounts/roles on the dashboard — anyone with the URL can view it
- SMTP alerting is basic — no retry/backoff, no digest batching for high-alert periods
