import pandas as pd, numpy as np, json
pd.set_option("display.width", 200)

CSV = "data/jan to may (PS - 1) police violation_anonymized791b166.csv"
df = pd.read_csv(CSV, dtype=str, low_memory=False)
n = len(df)
print("rows:", n)

# ---------- violation subtypes (multi-label) ----------
def parse_list(x):
    if pd.isna(x): return []
    try: return json.loads(x)
    except Exception: return []
vt = df["violation_type"].map(parse_list)
df["_nvio"] = vt.map(len)
print("\n=== violations-per-ticket distribution ===")
print(df["_nvio"].value_counts().sort_index().to_string())
exploded = vt.explode()
print("\n=== TOP violation subtypes (exploded, share of all tickets) ===")
vc = exploded.value_counts()
for k, v in vc.items():
    print(f"{v:>7} ({100*v/n:5.1f}% of tickets) | {k}")

# safety/access subtypes
SAFETY = ["FOOTPATH","BUS","CROSSING","TRAFFIC LIGHT","TRAFFIC SIGNAL","SCHOOL","HOSPITAL","DISABLED","ZEBRA","JUNCTION"]
is_safety = vt.map(lambda L: any(any(s in v.upper() for s in SAFETY) for v in L))
print(f"\nsafety/access-tagged tickets: {is_safety.sum()} ({100*is_safety.mean():.1f}%)")

# ---------- vehicle types -> PCU (passenger car equivalent) ----------
print("\n=== vehicle_type distribution ===")
print(df["vehicle_type"].value_counts().to_string())
# Indian PCU factors (IRC:106 style, approx) for blocking impact
PCU = {"SCOOTER":0.5,"MOTORCYCLE":0.5,"BIKE":0.5,"BICYCLE":0.3,"AUTO":0.8,"AUTORICKSHAW":0.8,
       "CAR":1.0,"MAXI-CAB":1.4,"VAN":1.4,"JEEP":1.0,"TAXI":1.0,"TEMPO":1.5,
       "MINI-BUS":2.2,"BUS":3.0,"TRUCK":3.0,"LORRY":3.0,"TANKER":3.0,"TRACTOR":3.0,
       "TRAILER":4.0,"LCV":1.5,"HCV":3.5}
def pcu(v):
    if pd.isna(v): return 1.0
    u=v.upper()
    for k,val in PCU.items():
        if k in u: return val
    return 1.0
df["_pcu"]=df["vehicle_type"].map(pcu)
print(f"mean PCU/ticket: {df['_pcu'].mean():.2f}  (CAR=1.0 baseline)")
heavy = df["_pcu"]>=2.0
print(f"heavy vehicles (PCU>=2, bus/truck/tanker): {heavy.sum()} ({100*heavy.mean():.1f}%)")

# ---------- temporal (convert UTC -> IST) ----------
dt = pd.to_datetime(df["created_datetime"], utc=True, errors="coerce").dt.tz_convert("Asia/Kolkata")
print("\n=== temporal (IST) ===")
print("range:", dt.min(), "->", dt.max())
print("\nby month:")
print(dt.dt.to_period("M").value_counts().sort_index().to_string())
print("\nby hour-of-day (IST):")
hod = dt.dt.hour.value_counts().sort_index()
for h,c in hod.items(): print(f"{int(h):02d}:00  {int(c):>6}  {'#'*int(60*c/hod.max())}")
print("\nby weekday (0=Mon):")
print(dt.dt.dayofweek.value_counts().sort_index().to_string())

# ---------- spatial concentration (~110m grid) ----------
lat = pd.to_numeric(df["latitude"], errors="coerce")
lon = pd.to_numeric(df["longitude"], errors="coerce")
print("\n=== spatial ===")
print(f"lat {lat.min():.4f}..{lat.max():.4f}  lon {lon.min():.4f}..{lon.max():.4f}")
cell = (lat.round(3).astype(str)+","+lon.round(3).astype(str))
cc = cell.value_counts()
print(f"distinct ~110m cells: {len(cc)}")
tot = cc.sum()
for topn in [50,100,200,500,1000]:
    print(f"top-{topn:>4} cells = {100*cc.head(topn).sum()/tot:5.1f}% of all violations")

# persistence: among top-200 cells, in how many distinct months active?
df["_cell"]=cell; df["_month"]=dt.dt.to_period("M").astype(str)
nmonths = dt.dt.to_period("M").nunique()
top200=set(cc.head(200).index)
sub=df[df["_cell"].isin(top200)]
mpercell=sub.groupby("_cell")["_month"].nunique()
print(f"\ntotal months in data: {nmonths}; top-200 cells active in avg {mpercell.mean():.2f}/{nmonths} months (min {mpercell.min()})")

# ---------- repeat offenders ----------
print("\n=== repeat offenders ===")
vn = df["vehicle_number"].value_counts()
print(f"distinct vehicles: {len(vn)}; ticketed >1x: {(vn>1).sum()} ({100*(vn>1).mean():.1f}% of vehicles)")
print(f"share of tickets from repeat (>1x) vehicles: {100*vn[vn>1].sum()/n:.1f}%; max for one vehicle: {vn.max()}")

# ---------- officer concentration ----------
print("\n=== officer concentration ===")
off = df["created_by_id"].value_counts()
csum = off.cumsum()/off.sum()
for frac in [0.5,0.8,0.9]:
    k=(csum<=frac).sum()+1
    print(f"{100*frac:.0f}% of tickets written by top {k} officers ({100*k/len(off):.1f}% of {len(off)} officers)")

# ---------- validation ----------
print("\n=== validation_status (incl. null) ===")
print(df["validation_status"].value_counts(dropna=False).to_string())
vs=df["validation_status"]
known=vs.notna().sum()
appr=(vs=="approved").sum(); rej=(vs=="rejected").sum()
print(f"of validated ({known}): approved {100*appr/known:.1f}%, rejected {100*rej/known:.1f}%")

# ---------- scita ----------
print("\n=== data_sent_to_scita ===")
print(df["data_sent_to_scita"].value_counts(dropna=False).to_string())

# ---------- police station top ----------
print("\n=== top 10 police stations ===")
print(df["police_station"].value_counts().head(10).to_string())
