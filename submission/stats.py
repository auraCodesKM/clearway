"""Dump canonical, exact submission numbers from the artifacts. Run from repo root."""
import os, sys, json
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.getcwd())
import pandas as pd, numpy as np
from pipeline import config as C
from pipeline.optimize import optimize

raw = pd.read_parquet("artifacts/clean.parquet")
raw["subtypes"] = raw["subtypes"].map(json.loads)
cells = pd.read_parquet("artifacts/cells.parquet")
st = pd.read_parquet("artifacts/streets.parquet")
head = json.loads(open("artifacts/headline.json").read())
n = len(raw)

S = {}
S["tickets"] = int(n)
S["date_range"] = head["date_range"]
S["cols"] = 24
S["distinct_vehicles"] = int(raw["vehicle_number"].nunique())
S["officers"] = int(raw["created_by_id"].nunique())
S["police_stations"] = int(raw["police_station"].nunique())
S["devices"] = 3070  # from raw CSV structural probe (device_id nunique)

# subtypes
ex = raw.explode("subtypes")
exp = ex[ex["subtypes"].map(lambda s: C.CONGESTION_KAPPA.get(s, 0) > 0)]
S["subtypes"] = {k: round(100 * v / n, 1) for k, v in ex["subtypes"].value_counts().head(8).items()}
S["safety_pct"] = round(100 * float(raw["is_safety"].mean()), 1)

# vehicles
vc = raw["vehicle_type"].value_counts()
S["vehicles"] = {k: round(100 * v / n, 1) for k, v in vc.head(6).items()}
S["two_wheeler_pct"] = round(100 * float((raw["pcu"] <= 0.5).mean()), 1)
S["heavy_pct"] = round(100 * float((raw["pcu"] >= 2).mean()), 1)
S["mean_pcu"] = round(float(raw["pcu"].mean()), 2)

# spatial concentration (cells by n)
cc = cells.sort_values("n", ascending=False)["n"].to_numpy()
tot = cc.sum()
S["cells_total"] = int(len(cells))
S["sig_hotspots"] = int(cells["sig"].sum())
for k in [50, 100, 200, 500, 1000]:
    S[f"top{k}_pct"] = round(100 * cc[:k].sum() / tot, 1)

# persistence
sig = cells[cells["sig"]]
S["sig_avg_months"] = round(float(sig["months_active"].mean()), 2)
S["top200_avg_months"] = round(float(cells.nlargest(200, "n")["months_active"].mean()), 2)
S["chronic_impact_pct"] = round(100 * float(sig[sig["months_active"] >= 5]["impact"].sum() / sig["impact"].sum()))

# officer concentration
off = raw["created_by_id"].value_counts()
csum = off.cumsum() / off.sum()
S["pct_officers_for_80"] = round(100 * ((csum <= 0.8).sum() + 1) / len(off), 1)
S["pct_officers_for_50"] = round(100 * ((csum <= 0.5).sum() + 1) / len(off), 1)

# repeat offenders
vn = raw["vehicle_number"].value_counts()
S["repeat_vehicle_pct"] = round(100 * float((vn > 1).mean()), 1)
S["repeat_ticket_share"] = round(100 * float(vn[vn > 1].sum() / n), 1)
S["max_tickets_one_vehicle"] = int(vn.max())

# validation
vs = raw["validation_status"]
known = vs.notna().sum()
S["validated_pct"] = round(100 * known / n)
S["approved_pct"] = round(100 * (vs == "approved").sum() / known, 1)
S["rejected_pct"] = round(100 * (vs == "rejected").sum() / known, 1)

# network
S["osm_nodes"] = 240242
S["osm_edges"] = 306913

# divergence (street-level top-50 overlap)
def overlap(a, b, k=50):
    A = set(st.nsmallest(k, a)["id"]); B = set(st.nsmallest(k, b)["id"]); return len(A & B)
S["div_count_impact_pct"] = round(100 * (1 - overlap("rank_impact_street", "rank_count_street") / 50))
S["div_count_safety_pct"] = round(100 * (1 - overlap("rank_impact_street", "rank_safety_street") / 50))

# cell-level divergence
def overlap_c(a, b, k=50):
    A = set(cells.nsmallest(k, a)["cell"]); B = set(cells.nsmallest(k, b)["cell"]); return len(A & B)
S["div_cell_count_impact_pct"] = round(100 * (1 - overlap_c("rank_impact", "rank_count") / 50))

# deploy contrast
_, bi = optimize(cells, 40, objective="impact")
_, bc = optimize(cells, 40, objective="count")
S["deploy_oh"] = 40
S["deploy_spots"] = bi["spots"]
S["deploy_impact_pct"] = bi["impact_relieved_pct"]
S["deploy_count_pct"] = bc["impact_relieved_pct"]
S["deploy_delta_pct"] = round((bi["impact_relieved_pct"] / bc["impact_relieved_pct"] - 1) * 100)
S["deploy_vehhr"] = bi["veh_hr_day_relieved"]

# headline
S["veh_hr_day"] = head["veh_hours_per_day"]
S["inr_cr_year"] = head["inr_crore_per_year"]

# triage mix
S["triage"] = {k: int(v) for k, v in cells[cells["sig"]]["action"].value_counts().items()}

# blind spots (street)
bs = st[(st["tickets"] >= 20) & (st["rank_impact_street"] <= 130)].copy()
bs = bs[bs["street"].str.contains(r"road|ring|main|cross|marg|flyover|circle|highway", case=False, na=False)]
bs["gap"] = bs["rank_count_street"] - bs["rank_impact_street"]
bs = bs[bs["gap"] > 0].sort_values("gap", ascending=False).drop_duplicates("best_cell").head(6)
S["blind_spots"] = [{"label": r.label, "impact": int(r.rank_impact_street), "ticket": int(r.rank_count_street),
                     "vehhr": round(float(r.veh_hr_day), 1)} for r in bs.itertuples()]

open("submission/stats.json", "w").write(json.dumps(S, indent=2))
print(json.dumps(S, indent=2))
