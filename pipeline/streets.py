"""
Stage 5 — Searchable street index ("Which street do you want back?").

Parses road + area names out of the free-text `location` field, assigns every
ticket to its H3 cell, and aggregates the cell-level impact up to a street so the
landing-page search returns a real, ranked, traceable result per street.

Run:  .venv/bin/python -m pipeline.streets
"""
import json
import re
import numpy as np
import pandas as pd
from pathlib import Path
import h3

from pipeline import config as C

OUT = Path("artifacts")
FRONT = Path("frontend/public")


def clean(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    return s


def parse_location(loc: str):
    """'18th Main Road, Block 2, Koramangala, Bengaluru, Karnataka...' -> (street, area)."""
    if not isinstance(loc, str) or not loc.strip():
        return None, None
    parts = [clean(p) for p in loc.split(",") if clean(p)]
    if not parts:
        return None, None
    street = parts[0]
    area = None
    for i, p in enumerate(parts):
        if re.search(r"bengaluru|bangalore|bengalooru", p, re.I):
            if i >= 1:
                area = parts[i - 1]
            break
    if area is None:
        area = parts[2] if len(parts) > 2 else (parts[1] if len(parts) > 1 else "")
    # drop pin/state noise
    area = re.sub(r"\bpin\b.*", "", area, flags=re.I).strip(" .-")
    return street, area


def main():
    df = pd.read_parquet(OUT / "clean.parquet")[["location", "lat", "lon"]]
    cells = pd.read_parquet(OUT / "cells.parquet").set_index("cell")

    df["cell"] = [h3.latlng_to_cell(la, lo, C.H3_RES) for la, lo in zip(df["lat"], df["lon"])]
    sp = df["location"].map(parse_location)
    df["street"] = [s for s, _ in sp]
    df["area"] = [a for _, a in sp]
    df = df.dropna(subset=["street"])
    df["key"] = (df["street"].str.lower() + "|" + df["area"].fillna("").str.lower())

    rows = []
    for key, g in df.groupby("key"):
        ucells = [c for c in g["cell"].unique() if c in cells.index]
        if not ucells:
            continue
        sub = cells.loc[ucells]
        # display name = most common original spelling
        street = g["street"].mode().iloc[0]
        area = (g["area"].mode().iloc[0] if g["area"].notna().any() else "")
        best = sub.loc[sub["impact"].idxmax()]
        rows.append({
            "id": re.sub(r"[^a-z0-9]+", "-", key).strip("-")[:80],
            "street": street,
            "area": area,
            "label": f"{street}, {area}".strip(", "),
            "tickets": int(g.shape[0]),
            "n_cells": len(ucells),
            "impact": round(float(sub["impact"].sum()), 2),
            "safety_score": round(float(sub["safety_score"].sum()), 2),
            "veh_hr_day": round(float(sub["veh_hr_day"].sum()), 1),
            "lat": round(float(best["lat"]), 6),
            "lon": round(float(best["lon"]), 6),
            "priority": best["priority"],
            "action": best["action"],
            "best_cell": best.name,
            "rank_impact": int(sub["rank_impact"].min()),
            "rank_count": int(sub["rank_count"].min()),
            "cells": ucells,
        })

    idx = pd.DataFrame(rows)
    idx["rank_impact_street"] = idx["impact"].rank(ascending=False, method="min").astype(int)
    idx["rank_count_street"] = idx["tickets"].rank(ascending=False, method="min").astype(int)
    idx["rank_safety_street"] = idx["safety_score"].rank(ascending=False, method="min").astype(int)
    idx = idx.sort_values("impact", ascending=False).reset_index(drop=True)

    OUT.mkdir(exist_ok=True)
    idx.to_parquet(OUT / "streets.parquet", index=False)
    # lightweight JSON for the frontend search (drop the heavy cells list)
    light = idx.drop(columns=["cells"]).to_dict(orient="records")
    FRONT.mkdir(parents=True, exist_ok=True)
    (FRONT / "streets.json").write_text(json.dumps(light))
    (OUT / "streets_full.json").write_text(idx.to_json(orient="records"))

    print(f"wrote {len(idx):,} street entries -> artifacts/streets.parquet + frontend/public/streets.json")
    print("\n  TOP 8 STREETS BY IMPACT:")
    for _, r in idx.head(8).iterrows():
        print(f"    {r['rank_impact_street']:>3}. {r['label'][:48]:48} "
              f"impact={r['impact']:>9.1f}  tickets={r['tickets']:>5}  "
              f"count-rank #{r['rank_count_street']}  [{r['priority']}]")


if __name__ == "__main__":
    main()
