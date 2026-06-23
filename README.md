# Clearway — AI-driven parking intelligence for targeted enforcement

> **Gridlock Hackathon 2.0 · PS-1** — *"How can AI-driven parking intelligence detect illegal-parking hotspots and quantify their impact on traffic flow to enable targeted enforcement?"*

Partners: **Flipkart · Bengaluru Traffic Police · MapMyIndia**

---

## The one idea

> **A ticket-count map is a map of where scooters get caught — not where traffic dies.**
> Clearway turns 298,450 parking tickets into the one ranked, traceable list a DCP can act on tomorrow — and proves the street choking Bengaluru most is *not* the street they ticket most.

The problem statement itself names the gap: *"No heatmap of parking violations vs. congestion impact."* A heatmap is the baseline. Clearway is the correction.

## Why the count map lies (all measured from the data)

| Finding | Evidence |
|---|---|
| Counts are dominated by two-wheelers | **46%** of tickets are scooters/motorcycles (PCU ≈ 0.5 — barely block a lane). Cars 30%, heavy/bus/truck only **1.7%**. |
| There is **no traffic-flow field** in the data | `closed_datetime`, `action_taken_timestamp`, `description` are **100% empty**. So we *refuse to fabricate* absolute congestion — we model relative impact transparently. |
| Hotspots don't move | 7,814 cells; top-200 = 50% of violations; top-200 active **5.93 / 6 months** → forecasting is trivial; *not* the contribution. |
| Enforcement is a biased sample | **Top 18% of officers write 80%** of tickets — counts measure where officers go, not where violations are. |
| Severity ≠ frequency | Footpath / bus-stop / school / crossing blocks = only **2.6%** of tickets but a different danger entirely. |

## The reveal (what the demo shows)

- **42%** of the top-50 *impact* list is **not** in the top-50 *count* list.
- **78%** of the top-50 *safety* list is **not** in the count list.
- **Outer Ring Road, A Narayanapura** — only **22 tickets (#1,197 by count)** but **#8 by impact**: invisible on a heatmap, 8th-worst choke point in the city.
- The single most-ticketed street (Subedar Chatram Road, 4,723 tickets) is only **#7** by impact.

## The engine (defensible, no buzzwords)

```
impact = occurrence (Empirical-Bayes Gamma–Poisson rate)
       × severity   (HCM/IRC capacity-loss κ × vehicle PCU)
       × criticality(OSM/MapMyIndia road-class × edge-betweenness)
```

- **Hotspots**: H3 r10 cells, significance via **Getis-Ord Gi\*** (FDR q<0.05) **OR** EB exceedance P(rate>baseline)>0.95 (the OR catches isolated point-hotspots Gi* misses). → **911 significant hotspots**.
- **Criticality**: real Bengaluru drive network (240k nodes / 307k edges) — a block on the Outer Ring Road cascades more than the same block on a lane.
- **Deployment**: greedy **budgeted-maximum-coverage** (1−1/e guarantee), avoids redundant patrols within 200 m. *40 officer-hours → 80 spots → 37.6% of city impact relieved.*
- **Triage**: every hotspot is classed **Patrol / Infrastructure / Policy / Monitor**.
- **Honesty**: the ₹/veh-hour headline is explicitly *illustrative, ticketed-only*, driven by two on-screen assumptions (value-of-time, delay/event). **The ranking does not depend on them.** Every number on a hotspot traces back to its source tickets.

## Architecture

```
data/  raw CSV  ──►  pipeline/  ──►  artifacts/*.parquet + json  ──►  api/ (FastAPI)  ──►  frontend/ (Vite+React+deck.gl)
                     ingest → hotspots → network → impact → streets
```

- **pipeline/** — pandas · h3 · scipy · esda/libpysal (Gi*) · OSMnx + igraph (network) · OR-Tools
- **api/** — FastAPI, read-only over artifacts; only live compute is the patrol optimizer
- **frontend/** — Vite · React · TypeScript · Tailwind v4 · deck.gl (H3 hexes + pins) · framer-motion · react-router

## Run

```bash
./run.sh build     # one-time: rebuild artifacts from data/ (~3 min, downloads OSM network)
./run.sh           # start API :8000 + UI :5173  →  open http://localhost:5173
```

Python env: `uv venv --python 3.12 .venv` then `uv pip install -r requirements` (see `pipeline/`). To enable MapMyIndia map tiles, add `VITE_MAPPLS_KEY=...` to `frontend/.env`.

## 90-second demo script

1. **Landing** — "Which street do you want back?" → *"298k tickets, 911 hotspots, 917 vehicle-hours/day lost."* Search **Outer Ring Road** → open a street.
2. **Street truth line** — *"This is Bengaluru's #1 worst choke point, but only #32 by tickets."* Scroll: evidence, vehicle mix, the why, the recommendation — all traceable.
3. **Operations console** — the **money moment**: the map and list are on **Traffic impact**. Toggle to **Most ticketed** → *"this is the heatmap everyone builds."* Toggle back to **Traffic impact** → the pins **jump from the centre out to the arterials**. *"Same data. Completely different orders. We built the one that matches reality."*
4. **Safety** toggle → a near-totally different map. *"And these endanger pedestrians, buses and ambulances."*
5. **Deployment planner** — drag officer-hours → *"40 hours clears 80 hotspots and wins back 37.6% of the city's impact — here's exactly where to send them tomorrow."*

## Honest limitations

There is no ground-truth congestion in the data, so impact is a *relative, transparent model*, not a measured absolute — validated by the method's stability (hotspots are 99% persistent) and by full traceability to source tickets. With MapMyIndia live speed/flow, the relative model upgrades to calibrated minutes.
