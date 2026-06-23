"""
Clearway API — serves the precomputed intelligence to the frontend.

Everything here is read-only over the pipeline artifacts; the only live compute is
the patrol optimizer (so the officer-hour / safety sliders feel instant). Every
endpoint is built for TRACEABILITY: the cell/street detail returns the actual
ticket evidence behind every number.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import h3

from pipeline import config as C
from pipeline.optimize import optimize
from api.brief import generate as gen_brief

ART = Path("artifacts")
app = FastAPI(title="Clearway")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

# ---- load artifacts once ----
CELLS = pd.read_parquet(ART / "cells.parquet")
STREETS = pd.read_parquet(ART / "streets.parquet")
HEADLINE = json.loads((ART / "headline.json").read_text())
RAW = pd.read_parquet(ART / "clean.parquet")
RAW["subtypes"] = RAW["subtypes"].map(json.loads)
RAW["cell"] = [h3.latlng_to_cell(la, lo, C.H3_RES) for la, lo in zip(RAW["lat"], RAW["lon"])]
RAWG = RAW.groupby("cell")

LIST_FIELDS = [
    "cell", "lat", "lon", "n", "impact", "safety_score",
    "rank_count", "rank_impact", "rank_safety", "priority", "action",
    "confidence", "confidence_label", "mean_pcu", "mean_kappa", "veh_hr_day",
    "trend", "months_active", "approval_rate", "location", "police_station",
    "dominant_subtype", "road_class", "criticality", "sig", "safety_share",
    "heavy_share", "tw_share", "eb_rate", "mean_bu",
]
RANK_COL = {"impact": "rank_impact", "count": "rank_count", "safety": "rank_safety"}


def _clean(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else round(float(v), 4)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def _records(df):
    cols = [c for c in LIST_FIELDS if c in df.columns]
    return [{k: _clean(r[k]) for k in cols} for _, r in df.iterrows()]


def _evidence(cells_list):
    """Traceable evidence aggregated over one or more H3 cells."""
    keys = [c for c in cells_list if c in RAWG.groups]
    if not keys:
        return {}
    sub = pd.concat([RAWG.get_group(k) for k in keys])
    months = sorted(sub["month"].dropna().unique())
    monthly = sub["month"].value_counts().reindex(months, fill_value=0)
    subt = sub.explode("subtypes")
    subt = subt[subt["subtypes"].map(lambda s: C.CONGESTION_KAPPA.get(s, 0) > 0 or C.SAFETY_WEIGHT.get(s, 0) > 0)]
    veh = sub["vehicle_type"].value_counts().head(8)
    vstat = sub["validation_status"].fillna("unvalidated").value_counts()
    return {
        "tickets": int(len(sub)),
        "monthly": [{"month": m, "count": int(monthly[m])} for m in months],
        "subtypes": [{"name": k, "count": int(v)} for k, v in subt["subtypes"].value_counts().head(8).items()],
        "vehicles": [{"name": k, "count": int(v), "pcu": C.pcu(k)} for k, v in veh.items()],
        "validation": [{"status": k, "count": int(v)} for k, v in vstat.items()],
        "two_wheeler_pct": round(100 * float((sub["pcu"] <= 0.5).mean()), 1),
        "heavy_pct": round(100 * float((sub["pcu"] >= 2).mean()), 1),
        "sample_ids": sub["id"].head(6).tolist(),
    }


@app.get("/api/headline")
def headline():
    return HEADLINE


@app.get("/api/cells")
def cells(rank: str = "impact", limit: int = 300, sig_only: bool = True):
    df = CELLS[CELLS["sig"]] if sig_only else CELLS
    df = df.sort_values(RANK_COL.get(rank, "rank_impact")).head(limit)
    return {"rank": rank, "count": len(df), "cells": _records(df)}


@app.get("/api/cell/{cell}")
def cell_detail(cell: str):
    row = CELLS[CELLS["cell"] == cell]
    if row.empty:
        return {"error": "not found"}
    r = row.iloc[0]
    rec = {k: _clean(r[k]) for k in CELLS.columns if k in LIST_FIELDS or k in
           ("action_reason", "trend_slope", "betw_pct", "roadclass_w", "inr_year", "veh_min_day", "n_safety")}
    rec["math"] = {
        "eb_rate": _clean(r["eb_rate"]), "severity_bu": _clean(r["mean_bu"]),
        "criticality": _clean(r["criticality"]), "impact": _clean(r["impact"]),
    }
    rec["evidence"] = _evidence([cell])
    return rec


@app.get("/api/streets")
def streets(q: str = "", rank: str = "impact", limit: int = 40):
    df = STREETS
    if q:
        ql = q.lower()
        m = df["label"].str.lower().str.contains(ql, na=False)
        df = df[m]
    col = {"impact": "impact", "count": "tickets", "safety": "safety_score"}.get(rank, "impact")
    df = df.sort_values(col, ascending=False).head(limit)
    drop = [c for c in ["cells"] if c in df.columns]
    out = df.drop(columns=drop)
    return {"count": len(out), "streets": [{k: _clean(v) for k, v in row.items()}
                                           for row in out.to_dict(orient="records")]}


@app.get("/api/street/{sid}")
def street_detail(sid: str):
    row = STREETS[STREETS["id"] == sid]
    if row.empty:
        return {"error": "not found"}
    r = row.iloc[0]
    cells_list = list(r["cells"])
    member = CELLS[CELLS["cell"].isin(cells_list)].sort_values("impact", ascending=False)
    rec = {k: _clean(r[k]) for k in r.index if k != "cells"}
    rec["evidence"] = _evidence(cells_list)
    rec["cells"] = _records(member)
    return rec


@app.get("/api/plan")
def plan(officer_hours: float = 40.0, objective: str = "impact"):
    plan_df, summary = optimize(CELLS, officer_hours, objective=objective)
    cols = [c for c in LIST_FIELDS + ["deploy_order", "cum_impact_pct", "action_reason"] if c in plan_df.columns]
    spots = [{k: _clean(r[k]) for k in cols} for _, r in plan_df.iterrows()]
    return {"summary": {k: _clean(v) for k, v in summary.items()}, "spots": spots}


def _area(loc: str) -> str:
    parts = [p.strip() for p in str(loc).split(",") if p.strip()]
    if not parts:
        return "Unknown"
    a = parts[0]
    b = next((p for i, p in enumerate(parts) if i > 0 and not
              any(w in p.lower() for w in ("bengaluru", "bangalore", "karnataka", "pin", "india"))), None)
    return f"{a}, {b}" if b and b != a else a


@app.get("/api/brief")
def brief(officer_hours: float = 40.0, objective: str = "impact"):
    """Deterministic 8 AM CIO briefing. The LLM only narrates these computed facts."""
    _, smart = optimize(CELLS, officer_hours, objective=objective)
    _, naive = optimize(CELLS, officer_hours, objective="count")  # status-quo contrast
    top = CELLS.sort_values("rank_impact").iloc[0]
    cand = CELLS[CELLS["rank_impact"] <= 40]
    blind = cand.sort_values("rank_count").iloc[-1]   # high impact, fewest tickets
    facts = {
        "officer_hours": int(officer_hours),
        "objective": objective,
        "spots": smart["spots"],
        "impact_relieved_pct": smart["impact_relieved_pct"],
        "naive_ticket_plan_relieved_pct": naive["impact_relieved_pct"],
        "veh_hr_day_relieved": smart["veh_hr_day_relieved"],
        "veh_hours_per_day": HEADLINE["veh_hours_per_day"],
        "top_spot": _area(top["location"]),
        "top_rank_impact": int(top["rank_impact"]),
        "blind_spot": _area(blind["location"]),
        "blind_rank_impact": int(blind["rank_impact"]),
        "blind_rank_count": int(blind["rank_count"]),
    }
    return gen_brief(facts)


@app.get("/api/overview")
def overview(officer_hours: float = 40.0):
    """One call that returns every finding the report presents (all deterministic)."""
    _, by_impact = optimize(CELLS, officer_hours, objective="impact")
    _, by_count = optimize(CELLS, officer_hours, objective="count")
    st = STREETS

    def overlap(col_a, col_b, k=50):
        A = set(st.nsmallest(k, col_a)["id"]); B = set(st.nsmallest(k, col_b)["id"])
        return len(A & B)
    ov_ci = overlap("rank_impact_street", "rank_count_street")
    ov_cs = overlap("rank_impact_street", "rank_safety_street")

    # scatter: ticketing percentile (x) vs congestion-impact percentile (y).
    # If tickets measured congestion, every point would sit on the y=x diagonal.
    m = st[st["tickets"] >= 15].copy()
    m["tp"] = (m["tickets"].rank(pct=True) * 100).round(1)
    m["ip"] = (m["impact"].rank(pct=True) * 100).round(1)
    m = m.nlargest(500, "impact")
    scatter = [{
        "x": float(r.tp), "y": float(r.ip),
        "blind": bool(r.ip - r.tp > 25),
        "label": r.label,
    } for r in m.itertuples()]

    # blind spots: high congestion impact, badly under-ticketed.
    # keep clean ROAD names (not POIs) and one row per physical spot.
    road_re = r"road|ring|main|cross|marg|flyover|circle|highway|\bnh\b"
    bs = st[(st["tickets"] >= 20) & (st["rank_impact_street"] <= 130)].copy()
    bs = bs[bs["street"].str.contains(road_re, case=False, na=False)]
    bs["gap"] = bs["rank_count_street"] - bs["rank_impact_street"]
    bs = bs[bs["gap"] > 0].sort_values("gap", ascending=False).drop_duplicates("best_cell").head(7)
    blind = [{
        "label": r.label, "rank_impact": int(r.rank_impact_street), "rank_count": int(r.rank_count_street),
        "veh_hr_day": round(float(r.veh_hr_day), 1), "tickets": int(r.tickets),
        "action": r.action, "priority": r.priority,
    } for r in bs.itertuples()]

    # vehicle mix (city-wide) -> the PCU argument
    n = len(RAW)
    vc = RAW["vehicle_type"].value_counts().head(6)
    vehicles = [{"name": k, "count": int(v), "pct": round(100 * v / n, 1), "pcu": C.pcu(k)} for k, v in vc.items()]
    tw = round(100 * float((RAW["pcu"] <= 0.5).mean()), 1)
    heavy = round(100 * float((RAW["pcu"] >= 2).mean()), 1)

    # violation subtype mix
    ex = RAW.explode("subtypes")
    ex = ex[ex["subtypes"].map(lambda x: C.CONGESTION_KAPPA.get(x, 0) > 0)]
    sub = ex["subtypes"].value_counts().head(6)
    subtypes = [{"name": k, "count": int(v), "pct": round(100 * v / n, 1)} for k, v in sub.items()]

    # proactive case: hotspots are persistent, so enforcement can be pre-positioned
    sigc = CELLS[CELLS["sig"]]
    persistence = {
        "avg_months": round(float(sigc["months_active"].mean()), 1),
        "chronic_impact_pct": round(100 * float(sigc[sigc["months_active"] >= 5]["impact"].sum() / sigc["impact"].sum())),
    }
    # structural referrals: zones patrols won't fix (need infrastructure / policy)
    ref = CELLS[(CELLS["sig"]) & (CELLS["action"].isin(["INFRASTRUCTURE", "POLICY"]))].nlargest(6, "impact")
    referrals = [{
        "label": _area(r.location), "action": r.action, "reason": r.action_reason,
        "veh_hr_day": round(float(r.veh_hr_day), 1), "road_class": r.road_class,
    } for r in ref.itertuples()]

    return {
        "headline": HEADLINE,
        "persistence": persistence,
        "referrals": referrals,
        "deploy": {
            "officer_hours": officer_hours, "spots": by_impact["spots"],
            "by_impact_pct": by_impact["impact_relieved_pct"], "by_count_pct": by_count["impact_relieved_pct"],
            "veh_hr_day_relieved": by_impact["veh_hr_day_relieved"],
        },
        "divergence": {
            "pct_diff_impact": round(100 * (1 - ov_ci / 50)),
            "pct_diff_safety": round(100 * (1 - ov_cs / 50)),
        },
        "scatter": scatter, "blind_spots": blind,
        "vehicles": vehicles, "two_wheeler_pct": tw, "heavy_pct": heavy, "subtypes": subtypes,
    }


@app.get("/api/health")
def health():
    return {"ok": True, "cells": len(CELLS), "streets": len(STREETS), "tickets": int(CELLS["n"].sum())}
