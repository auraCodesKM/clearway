"""
Stage 1 — Ingest & enrich.

Turns the raw 298k-row ticket CSV into one clean, typed, enriched parquet that
every downstream stage reads. Every enrichment is traceable to config.py.

Run:  .venv/bin/python -m pipeline.ingest
"""
import json
import pandas as pd
import numpy as np
from pathlib import Path

from pipeline import config as C

CSV = "data/jan to may (PS - 1) police violation_anonymized791b166.csv"
OUT = Path("artifacts")
OUT.mkdir(exist_ok=True)


def parse_list(x):
    if not isinstance(x, str):
        return []
    try:
        v = json.loads(x)
        return [str(s).strip().upper() for s in v] if isinstance(v, list) else []
    except Exception:
        return []


def main():
    print("reading", CSV)
    df = pd.read_csv(CSV, dtype=str, low_memory=False)
    n0 = len(df)
    print(f"  {n0:,} raw rows")

    # --- coordinates ---
    df["lat"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["lon"] = pd.to_numeric(df["longitude"], errors="coerce")
    lat0, lat1, lon0, lon1 = C.BLR_BBOX
    in_blr = df["lat"].between(lat0, lat1) & df["lon"].between(lon0, lon1)
    df = df[in_blr].copy()
    print(f"  {len(df):,} rows inside Bengaluru bbox ({n0 - len(df):,} dropped)")

    # --- time (stored as +00; keep UTC, derive IST fields for reference only) ---
    t = pd.to_datetime(df["created_datetime"], utc=True, errors="coerce")
    ist = t.dt.tz_convert("Asia/Kolkata")
    df["created_utc"] = t
    df["date"] = ist.dt.date.astype("string")
    df["month"] = ist.dt.strftime("%Y-%m").astype("string")
    df["dow"] = ist.dt.dayofweek
    df["hour_ist"] = ist.dt.hour

    # --- violations (multi-label) ---
    df["subtypes"] = df["violation_type"].map(parse_list)
    df["n_subtypes"] = df["subtypes"].map(len)

    # --- enrichment from config (the defensible weights) ---
    df["pcu"] = df["vehicle_type"].map(C.pcu)
    df["kappa"] = df["subtypes"].map(C.kappa)
    df["safety_w"] = df["subtypes"].map(C.safety)
    # per-ticket congestion blocking unit = capacity-loss x vehicle size
    df["block_unit"] = df["kappa"] * df["pcu"]
    df["is_parking"] = df["kappa"] > 0
    df["is_safety"] = df["safety_w"] > 0

    # --- validation / trust ---
    vs = df["validation_status"].str.lower()
    df["approved"] = (vs == "approved")
    df["rejected"] = (vs == "rejected")
    df["validated"] = vs.notna()

    # --- identifiers kept for traceability ---
    keep = [
        "id", "lat", "lon", "location", "police_station", "junction_name",
        "created_utc", "date", "month", "dow", "hour_ist",
        "vehicle_type", "subtypes", "n_subtypes",
        "pcu", "kappa", "safety_w", "block_unit", "is_parking", "is_safety",
        "validation_status", "approved", "rejected", "validated",
        "created_by_id", "vehicle_number", "data_sent_to_scita",
    ]
    out = df[keep].reset_index(drop=True)

    # subtypes is a list column -> store as JSON string for parquet portability
    out["subtypes"] = out["subtypes"].map(lambda L: json.dumps(L))
    path = OUT / "clean.parquet"
    out.to_parquet(path, index=False)

    # --- quick sanity report ---
    print(f"\nwrote {path}  ({len(out):,} rows)")
    print(f"  date range (IST): {df['date'].min()} -> {df['date'].max()}")
    print(f"  parking tickets : {df['is_parking'].mean()*100:.1f}%")
    print(f"  safety tickets  : {df['is_safety'].mean()*100:.1f}%")
    print(f"  mean PCU        : {df['pcu'].mean():.2f}")
    print(f"  mean kappa      : {df['kappa'].mean():.2f}")
    print(f"  mean block_unit : {df['block_unit'].mean():.3f}")
    print(f"  approved/rejected/validated: "
          f"{df['approved'].mean()*100:.0f}% / {df['rejected'].mean()*100:.0f}% / {df['validated'].mean()*100:.0f}%")


if __name__ == "__main__":
    main()
