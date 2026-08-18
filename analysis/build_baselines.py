"""
One-time offline script. Run this yourself if you want to regenerate
scripts/region_baselines.json or data/groundwater_trends.png from the
raw CGWB CSV. Not used at runtime by the API or simulator.

Usage:
    python analysis/build_baselines.py /path/to/cgwb-changes-in-depth-to-water-level.csv
"""
import sys
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

REGIONS = ["Rajasthan", "Bihar", "Punjab", "Maharashtra", "Tamil Nadu"]
OUTPUT_JSON = Path(__file__).parent.parent / "scripts" / "region_baselines.json"
OUTPUT_CHART = Path(__file__).parent.parent / "data" / "groundwater_trends.png"

def build_baselines(df: pd.DataFrame):
    recent = df[df["date"] >= "2020-01-01"]
    baselines = {}
    for region in REGIONS:
        sub = recent[recent["state_name"] == region]
        stations = (
            sub.groupby("station_name")
            .agg(latitude=("latitude", "first"), longitude=("longitude", "first"), avg_level=("currentlevel", "mean"))
            .reset_index()
        )
        stations = stations[(stations["avg_level"] > 0) & (stations["avg_level"] < 50)]
        sample = stations.sample(n=min(20, len(stations)), random_state=42)
        baselines[region] = {
            "region_avg_level": round(sub["currentlevel"].mean(), 2),
            "region_std_level": round(sub["currentlevel"].std(), 2),
            "stations": [
                {
                    "station_name": row.station_name,
                    "latitude": round(row.latitude, 5),
                    "longitude": round(row.longitude, 5),
                    "avg_level": round(row.avg_level, 2),
                }
                for row in sample.itertuples()
            ],
        }
    return baselines

def build_trends_chart(df: pd.DataFrame):
    df = df.copy()
    df["year"] = df["date"].dt.year
    yearly = (
        df[df["state_name"].isin(REGIONS) & (df["year"] < 2023)]
        .groupby(["year", "state_name"])["currentlevel"]
        .mean()
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    for region in REGIONS:
        sub = yearly[yearly["state_name"] == region]
        ax.plot(sub["year"], sub["currentlevel"], marker="o", label=region)
    ax.set_xlabel("Year")
    ax.set_ylabel("Avg Depth to Water Level (m bgl)")
    ax.set_title("CGWB Groundwater Depth Trends by State (2013-2022)\nHigher = water table is deeper/worse")
    ax.legend()
    ax.grid(alpha=0.3)
    ax.invert_yaxis()
    plt.tight_layout()
    OUTPUT_CHART.parent.mkdir(exist_ok=True)
    plt.savefig(OUTPUT_CHART, dpi=150)

def main():
    if len(sys.argv) < 2:
        print("Usage: python analysis/build_baselines.py <path-to-csv>")
        sys.exit(1)
    df = pd.read_csv(sys.argv[1])
    df["date"] = pd.to_datetime(df["date"])
    baselines = build_baselines(df)
    OUTPUT_JSON.parent.mkdir(exist_ok=True)
    with open(OUTPUT_JSON, "w") as f:
        json.dump(baselines, f, indent=2)
    print(f"Wrote {OUTPUT_JSON}")
    build_trends_chart(df)
    print(f"Wrote {OUTPUT_CHART}")

if __name__ == "__main__":
    main()
