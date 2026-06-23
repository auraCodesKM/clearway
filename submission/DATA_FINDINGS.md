# Clearway — Data Science & Engineering Appendix

How we turned one anonymised CSV into a deployable enforcement system, and everything we measured along the way. All numbers are reproducible from `submission/stats.py` against the pipeline artifacts.

---

## 1. The dataset (interrogated, not assumed)

`jan to may (PS-1) police violation_anonymized*.csv` — **298,450 rows × 24 columns.**

- **Filename trap:** labelled "jan to may" but the data is actually **Nov 10 2023 → Apr 8 2024**. We verified every assumption against the raw bytes.
- 100% Bengaluru GPS (lat 12.80–13.29, lon 77.44–77.77), 100% timestamped (UTC).
- **2,666** officers · **3,070** devices · **54** police stations · **169** junctions · **231,890** distinct vehicles.
- `violation_type` is a **JSON multi-label array** (991 combinations), not a single category.
- **3 columns are 100% empty** — `closed_datetime`, `action_taken_timestamp`, `description`. **There is no speed/dwell/congestion field anywhere.** This is the central difficulty of PS-1: "impact on traffic flow" cannot be read off the data — it must be *modelled*, honestly.

## 2. Enrichment layer (per ticket)

Every ticket was enriched into a clean, typed parquet:
- **Vehicle → PCU** (passenger-car-equivalent, IRC:106): two-wheeler 0.5, auto 0.8, car 1.0, LCV 1.5, bus/truck 2.5–3.0.
- **Violation subtype → capacity-loss κ** (HCM-style): main-road parking 1.0, double-parking 0.9, footpath 0.3, etc.
- **Subtype → safety weight** (vulnerable-user set: footpath, bus-stop/school/hospital, crossing, signal).
- **Validation status → confidence** (approved / rejected / processing).
- **GPS → H3 r10 cell** (~100 m).

## 3. Findings (the intelligence)

### 3.1 Counts ≠ congestion — the moat
- Ranking by ticket count vs by modelled impact: **top-50 streets overlap only 42% (cell-level) / disagree 58% (street-level).**
- Severity-weighting *alone* correlates 0.94 with raw count → not enough on its own. **The real reordering comes from the external road-network criticality layer** (betweenness), which is why MapMyIndia/OSM is load-bearing, not decorative.

### 3.2 The blind spots (high impact, barely ticketed)
| Street | Congestion rank | Ticket rank | Cost (veh-hr/day) |
|---|---|---|---|
| Outer Ring Road, A Narayanapura | **#8** | #1,197 | 23.8 |
| Old Madras Road, K.R Pura | **#20** | #1,142 | 16.8 |
| Kamaraj Road, Shivajinagar | #75 | #1,197 | 16.1 |
| Service Road, Panathur | #112 | #1,197 | 17.9 |

### 3.3 Vehicle physics — why counts mislead
- **46.2%** of tickets are two-wheelers (0.5 PCU, barely block a lane). **29.8%** cars, **12.7%** passenger autos. Only **2.2%** are buses/trucks (3 PCU). Mean **0.81 PCU/ticket**.
- A raw heatmap is dominated by scooters; congestion is driven by the cars and heavy vehicles on arterials.

### 3.4 Spatial concentration & persistence → enforcement can be proactive
- **6,805** occupied H3 cells; **200 cells = 53.3%** of all violations, top-1,000 = 83.8%.
- **911** statistically significant hotspots. Top-200 active **5.93 / 6 months**; significant hotspots average **5.57/6**; **97% of impact is at chronic (≥5-month) cells.** Hotspots are predictable → pre-position, don't react. (This is also why we deliberately use **no deep-learning forecasting** — it would lose to a pivot table.)

### 3.5 Enforcement is a biased sample
- **18.1% of officers write 80%** of all tickets (6.0% write 50%). Counts measure officer routes, not violation reality — so treating counts as ground truth is the core mistake.

### 3.6 Repeat offenders & trust
- **15.3%** of vehicles are repeat-ticketed, accounting for **34.2%** of all tickets (max **55** for one vehicle).
- Of validated tickets, **66.6% approved / 28.7% rejected** → a per-zone confidence signal.

## 4. The methodology (data engineering)

```
data/ CSV → ingest → hotspots → network → impact → streets → artifacts/*.parquet → FastAPI → React UI
```
- **Hotspots:** H3 r10 + **Getis-Ord Gi\*** (PySAL/esda, FDR q<0.05) **OR** **Empirical-Bayes Gamma–Poisson exceedance** P(rate>baseline)>0.95. The *OR* matters — Gi\* finds clustered zones but misses isolated single-cell point hotspots; EB exceedance catches them.
- **Occurrence:** Empirical-Bayes shrinkage so a single fluke ticket can't masquerade as a hotspot.
- **Road criticality:** Bengaluru drive graph from OSMnx (**240,242 nodes / 306,913 edges**); **edge-betweenness** via igraph (distance-cutoff approximation) × road-class hierarchy.
- **Impact:** `eb_rate × (κ × PCU) × criticality`.
- **Triage:** PATROL / INFRASTRUCTURE / POLICY / NO-ACTION (chronic+rising+heavy → policy; chronic physical → infrastructure; else patrol). Significant mix: 791 patrol · 60 policy · 60 infrastructure.
- **Optimisation:** Budgeted maximum-coverage (greedy submodular, **1−1/e** guarantee) + spatial de-duplication; assigned to covering police station.
- **Local AI:** Qwen3-4B via Ollama (temp 0, JSON-in) writes the briefing — narration only; a strict quality gate falls back to a deterministic template. Never scores, ranks or optimises.

## 5. Result

40 officer-hours, deployed by impact, clear **37.6%** of measured congestion vs **31.2%** by ticket counts (**+21%**, ~229 veh-hr/day). City-wide loss ≈ **917 veh-hr/day** (illustrative, ticketed-only).

## 6. What this engine unlocks next

1. **Live calibration** — MapMyIndia speed/flow turns relative impact into measured vehicle-minutes.
2. **Predictive pre-positioning** — persistence + seasonality → forecast shift demand near metros/events.
3. **ANPR / CCTV fusion** — detect violations from cameras → real-time hotspots without manual tickets.
4. **Dynamic kerb pricing & off-street siting** — where spillover is chronic.
5. **Deterrence analytics** — measure repeat-offender recidivism after deployment.
6. **112 / citizen-complaint fusion** — re-rank zones live; close the loop.

> Honest by design: no fabricated congestion minutes; the ranking is independent of the rupee figure; every number traces to its source tickets.
