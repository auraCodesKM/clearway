"""
Stage 4 — Impact fusion, triage & ranked artifacts.

Brings the three signals together into the one model the whole product stands on:

    impact = occurrence(EB rate) x severity(kappa x PCU) x criticality(network)

and produces the THREE rankings whose disagreement is the entire pitch:
  * by COUNT     — what every other team shows (a scooter map)
  * by IMPACT    — what actually chokes the city
  * by SAFETY    — where vulnerable users (peds/transit/emergency) are endangered

Plus per-cell: confidence, priority (P1/P2/P3), triage action, and an explicit,
assumption-driven (never faked) vehicle-minute / rupee headline.

Run:  .venv/bin/python -m pipeline.impact
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path

from pipeline import config as C

OUT = Path("artifacts")
N_DAYS = 150  # Nov 10 2023 -> Apr 8 2024 observation window (~150 days)

PHYSICAL_SUBTYPES = {
    "PARKING ON FOOTPATH", "PARKING IN A MAIN ROAD", "DOUBLE PARKING",
    "PARKING NEAR ROAD CROSSING", "PARKING OPPOSITE TO ANOTHER PARKED VEHICLE",
}


def triage(row, vol_median):
    if not row["sig"]:
        return "NO_ACTION", "Not a statistically significant hotspot — insufficient evidence to deploy."
    chronic = row["months_active"] >= 5
    rising = row["trend"] == "up"
    heavy_vol = row["n"] >= vol_median
    physical = (row["dominant_subtype"] in PHYSICAL_SUBTYPES) or (row["safety_share"] > 0.10)
    if chronic and rising and heavy_vol:
        return "POLICY", "Chronic, rising and high-volume — demand exceeds legal supply; needs paid-parking / supply policy, not just patrols."
    if chronic and physical:
        return "INFRASTRUCTURE", "Chronic physical / vulnerable-user obstruction — bollards, no-parking markings or barriers will outlast any patrol."
    return "PATROL", "Recurring, enforceable hotspot — targeted patrol clears it and deters return."


def main():
    c = pd.read_parquet(OUT / "cells.parquet")
    if "criticality" not in c.columns:
        raise SystemExit("run pipeline.network first (criticality missing)")

    # ---- the core model ----
    c["impact"] = c["eb_rate"] * c["mean_bu"] * c["criticality"]
    # safety score: acute-harm violation weight, lightly lifted by road criticality
    c["safety_score"] = c["safety_sum"] * (0.5 + 0.5 * c["criticality"])

    # ---- three rankings (1 = worst) ----
    c["rank_count"] = c["n"].rank(ascending=False, method="min").astype(int)
    c["rank_impact"] = c["impact"].rank(ascending=False, method="min").astype(int)
    c["rank_safety"] = c["safety_score"].rank(ascending=False, method="min").astype(int)

    # ---- confidence: data sufficiency + human-validation approval ----
    c["confidence"] = (0.5 * np.minimum(1.0, c["n"] / 200.0)
                       + 0.5 * c["approval_rate"]).clip(0, 1)
    c["confidence_label"] = pd.cut(c["confidence"], [-1, 0.45, 0.7, 2],
                                   labels=["Low", "Medium", "High"]).astype(str)

    # ---- priority among significant hotspots, by impact percentile ----
    sig = c["sig"]
    pct = c.loc[sig, "impact"].rank(pct=True)
    prio = pd.Series("P3", index=c.index)
    prio.loc[pct[pct > 0.90].index] = "P1"
    prio.loc[pct[(pct > 0.70) & (pct <= 0.90)].index] = "P2"
    prio.loc[~sig] = "—"
    c["priority"] = prio

    # ---- triage ----
    vol_median = c.loc[sig, "n"].median()
    actions = c.apply(lambda r: triage(r, vol_median), axis=1)
    c["action"] = [a[0] for a in actions]
    c["action_reason"] = [a[1] for a in actions]

    # ---- explicit, assumption-driven impact quantification (NEVER faked) ----
    # per-cell daily vehicle-minutes lost = (blocking events/day) x delay/event x network factor
    c["veh_min_day"] = (c["sum_bu"] / N_DAYS) * C.DELAY_MIN_PER_IMPACT_UNIT * (0.5 + 0.5 * c["criticality"])
    c["veh_hr_day"] = c["veh_min_day"] / 60.0
    c["inr_year"] = c["veh_hr_day"] * C.VALUE_OF_TIME_INR_PER_HR * 365.0

    c.to_parquet(OUT / "cells.parquet", index=False)

    # ---- headline.json (the on-screen number, with assumptions attached) ----
    total_vehhr = float(c["veh_hr_day"].sum())
    headline = {
        "tickets": int(c["n"].sum()),
        "hotspots_significant": int(sig.sum()),
        "cells_total": int(len(c)),
        "window_days": N_DAYS,
        "date_range": "2023-11-10 to 2024-04-08",
        "veh_hours_per_day": round(total_vehhr, 0),
        "inr_crore_per_year": round(float(c["inr_year"].sum()) / 1e7, 1),
        "assumptions": {
            "DELAY_MIN_PER_IMPACT_UNIT": C.DELAY_MIN_PER_IMPACT_UNIT,
            "VALUE_OF_TIME_INR_PER_HR": C.VALUE_OF_TIME_INR_PER_HR,
            "note": "Illustrative, ticketed-only, assumption-driven. No fabricated absolute congestion — figure scales transparently with the two sliders above. Ranking does not depend on these.",
        },
        "crit_source": str(c["crit_source"].iloc[0]),
    }
    (OUT / "headline.json").write_text(json.dumps(headline, indent=2))

    # ---- the reveal: how different are the three lists? ----
    def overlap(a, b, k=50):
        A = set(c.nsmallest(k, a)["cell"]); B = set(c.nsmallest(k, b)["cell"])
        return len(A & B)
    print(f"wrote impact into cells.parquet + headline.json")
    print(f"  veh-hours/day (illustrative): {total_vehhr:,.0f}  | INR {headline['inr_crore_per_year']} Cr/yr")
    print(f"  action mix: " + ", ".join(f"{k}={v}" for k, v in c['action'].value_counts().items()))
    print(f"  priority mix: " + ", ".join(f"{k}={v}" for k, v in c['priority'].value_counts().items()))
    print("\n  THE REVEAL (top-50 overlap):")
    print(f"    count vs impact : {overlap('rank_count','rank_impact')}/50 overlap "
          f"=> {100*(1-overlap('rank_count','rank_impact')/50):.0f}% of the impact list is NOT the count list")
    print(f"    count vs safety : {overlap('rank_count','rank_safety')}/50 overlap "
          f"=> {100*(1-overlap('rank_count','rank_safety')/50):.0f}% of the safety list is NOT the count list")

    # the demo line: a TOP-impact spot that the count map badly under-ranks
    top25 = c[c["rank_impact"] <= 25].copy()
    star = top25.nlargest(1, "rank_count").iloc[0]
    print(f"\n  HEADLINE EXAMPLE: '{str(star['location'])[:62]}'")
    print(f"    impact-rank #{int(star['rank_impact'])}  but only ticket-rank #{int(star['rank_count'])}  "
          f"(road={star['road_class']}, pcu={star['mean_pcu']:.2f}, crit={star['criticality']:.2f})")


if __name__ == "__main__":
    main()
