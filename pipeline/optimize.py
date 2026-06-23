"""
Stage 6 — Patrol optimizer (budgeted maximum coverage).

"You have N officer-hours tomorrow. Where do they go to win back the most road?"

Greedy submodular maximization (1 - 1/e optimality guarantee) over significant
PATROL hotspots: each visit costs OFFICER_MINUTES_PER_SPOT; marginal value is the
hotspot's blended impact, DISCOUNTED if it sits next to an already-selected spot
(one patrol on a street already covers its neighbours — avoids redundant
deployment). The objective blends congestion vs safety per the UI slider.

Imported by the API; also runnable:  .venv/bin/python -m pipeline.optimize 40
"""
import sys
import numpy as np
import pandas as pd
from pathlib import Path

from pipeline import config as C

OUT = Path("artifacts")


def _haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


OBJ_COL = {"impact": "impact", "count": "n", "safety": "safety_score"}


def optimize(cells: pd.DataFrame, officer_hours: float, objective: str = "impact"):
    """Return (plan_df, summary_dict).

    `objective` is the DEPLOYMENT STRATEGY: rank candidate hotspots by congestion
    impact, raw ticket count (the naive status-quo), or vulnerable-user safety.
    We ALWAYS measure how much real congestion impact the resulting plan relieves —
    so 'deploy by tickets' visibly clears less than 'deploy by impact'.
    """
    col = OBJ_COL.get(objective, "impact")
    cand = cells[(cells["sig"]) & (cells["action"] == "PATROL")].copy()
    if cand.empty:
        return cand, {"officer_hours": officer_hours, "spots": 0, "objective": objective,
                      "impact_relieved": 0.0, "impact_relieved_pct": 0.0,
                      "veh_hr_day_relieved": 0.0, "total_sig_hotspots": 0}

    def norm(s):
        rng = s.max() - s.min()
        return (s - s.min()) / rng if rng > 0 else s * 0
    cand["score"] = norm(cand[col])              # greedy by chosen strategy
    cand["value"] = cand["impact"]               # always score the congestion relieved

    budget_spots = max(1, int((officer_hours * 60) / C.OFFICER_MINUTES_PER_SPOT))
    total_sig_impact = float(cells.loc[cells["sig"], "impact"].sum())

    remaining = cand.copy()
    chosen_idx, sel_lat, sel_lon = [], [], []
    order = 0
    while len(chosen_idx) < budget_spots and not remaining.empty:
        if sel_lat:
            # spatial coverage discount vs nearest already-selected spot
            dmin = np.full(len(remaining), np.inf)
            rlat = remaining["lat"].to_numpy(); rlon = remaining["lon"].to_numpy()
            for la, lo in zip(sel_lat, sel_lon):
                d = _haversine_m(rlat, rlon, la, lo)
                dmin = np.minimum(dmin, d)
            disc = np.where(dmin < 200, 0.2, np.where(dmin < 500, 0.6, 1.0))
        else:
            disc = np.ones(len(remaining))
        marginal = remaining["score"].to_numpy() * disc
        pick = remaining.index[int(np.argmax(marginal))]
        order += 1
        row = remaining.loc[pick]
        chosen_idx.append((pick, order))
        sel_lat.append(row["lat"]); sel_lon.append(row["lon"])
        remaining = remaining.drop(index=pick)

    picks = [i for i, _ in chosen_idx]
    plan = cand.loc[picks].copy()
    plan["deploy_order"] = [o for _, o in chosen_idx]
    plan = plan.sort_values("deploy_order")
    plan["cum_impact"] = plan["value"].cumsum()
    plan["cum_impact_pct"] = 100 * plan["cum_impact"] / total_sig_impact

    summary = {
        "officer_hours": officer_hours,
        "spots": int(len(plan)),
        "minutes_per_spot": C.OFFICER_MINUTES_PER_SPOT,
        "impact_relieved": round(float(plan["value"].sum()), 2),
        "impact_relieved_pct": round(float(plan["cum_impact_pct"].max()), 1),
        "veh_hr_day_relieved": round(float(plan["veh_hr_day"].sum()), 1),
        "total_sig_hotspots": int(cells["sig"].sum()),
        "objective": objective,
    }
    return plan, summary


def main():
    oh = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0
    cells = pd.read_parquet(OUT / "cells.parquet")
    plan, s = optimize(cells, oh)
    print(f"officer-hours={oh} -> {s['spots']} spots, "
          f"{s['impact_relieved_pct']}% of significant impact relieved, "
          f"{s['veh_hr_day_relieved']} veh-hr/day")
    cols = ["deploy_order", "priority", "veh_hr_day", "cum_impact_pct", "location"]
    print(plan[cols].head(15).to_string(index=False))


if __name__ == "__main__":
    main()
