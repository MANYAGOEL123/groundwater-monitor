import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from pathlib import Path
from app.config import settings

st.set_page_config(page_title="Groundwater Monitor", layout="wide")
st.title("DWLR Groundwater Monitoring Dashboard")

live_tab, history_tab = st.tabs(["Live Monitoring", "Historical Trends (2013-2022)"])

with live_tab:
    devices = requests.get(f"{settings.api_base_url}/devices").json()
    alerts = requests.get(f"{settings.api_base_url}/alerts", params={"resolved": False}).json()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Devices", len(devices))
    col2.metric("Active Alerts", len(alerts))
    col3.metric("Regions Covered", len({d["region"] for d in devices if d["region"]}))

    st.subheader("Active Alerts")
    if alerts:
        st.dataframe(pd.DataFrame(alerts)[["device_id", "alert_type", "message", "severity", "created_at"]])
    else:
        st.success("No active alerts.")

    st.subheader("Device Water Level Trend")
    device_options = {d["device_code"]: d["id"] for d in devices}
    if device_options:
        selected = st.selectbox("Select device", list(device_options.keys()))
        readings = requests.get(f"{settings.api_base_url}/devices/{device_options[selected]}/readings").json()
        if readings:
            df = pd.DataFrame(readings).sort_values("recorded_at")
            fig = px.line(df, x="recorded_at", y="water_level", title=f"{selected} - Water Level")
            st.plotly_chart(fig, use_container_width=True)
            fig2 = px.line(df, x="recorded_at", y="battery_level", title=f"{selected} - Battery Level")
            st.plotly_chart(fig2, use_container_width=True)

with history_tab:
    st.subheader("Real CGWB Groundwater Depth Trends by State")
    st.caption("Source: CGWB - Changes in Depth to Water Level (22,965 wells, 2013-2022). Higher = water table deeper/worse.")
    chart_path = Path(__file__).parent.parent / "data" / "groundwater_trends.png"
    if chart_path.exists():
          st.image(str(chart_path), use_column_width=True)
    else:
        st.warning("Chart not found. Run: python analysis/build_baselines.py <path-to-csv>")

