# Clearway — Targeted Parking-Enforcement Intelligence

**Clearway turns 298,450 real Bengaluru parking violations into a proactive, impact-prioritised enforcement plan — and proves the city is currently ticketing the wrong streets.**

It is not a dashboard to explore. It is an operational system a BTP control room opens each shift: it tells officers **where to go, why, what to do, and what it's worth** — and which zones a patrol can't fix at all.

---

## The problem (PS-1: Parking-Induced Congestion)

On-street and spillover parking near commercial areas, metros and events chokes carriageways and intersections. Today:
- **Enforcement is patrol-based and reactive** — officers roam or chase complaints.
- **There is no map of violations vs. congestion impact** — only of where tickets get written.
- **Zones can't be prioritised** — 54 stations, 169 junctions, limited officers, no way to rank.

## The core insight

> **A ticket-count map is a map of where scooters get caught — not where traffic dies.**

So we stopped counting tickets and started **pricing congestion**.

---

## What we found in the data (measured, not assumed)

We interrogated all **298,450** geo-tagged violations (24 columns, Nov 2023–Apr 2024, 2,666 officers, 54 stations, 231,890 vehicles) and found:

- **Counts ≠ congestion.** **58%** of the 50 worst-congestion streets are **not** in the 50 most-ticketed. Ranking by impact reorders enforcement completely.
- **The blind spots are dramatic.** *Outer Ring Road, A Narayanapura* is the **#8** worst congesting parking spot in Bengaluru — and only the **#1,197** most ticketed. *Old Madras Road, K.R Pura*: #20 impact / #1,142 tickets.
- **Why counts mislead: vehicle physics.** **46%** of tickets are two-wheelers that take 0.5 PCU and barely block a lane; only **2.2%** are buses/trucks (3 PCU). Congestion is cars + heavy vehicles on arterials — so we weight every zone by the road space its vehicles actually steal (IRC:106 PCU × HCM capacity-loss).
- **Hotspots don't move.** Parking is extreme­ly concentrated (**200 cells = 53%** of all violations) and **persistent** — the top-200 hotspots are active **5.9 of 6 months**. Enforcement can be *pre-positioned*, not reactive.
- **Enforcement is a biased sample.** **18% of officers write 80%** of all tickets — counts measure where officers go, not where violations are.
- **A trust signal exists.** 58% of tickets are validated; **29% are rejected** — so we down-weight low-confidence zones.

## How it works — Detect → Quantify → Enforce

1. **Detect.** 298,450 tickets → ~100 m H3 cells. Significance via **Getis-Ord Gi\*** (FDR-controlled) **or** **Empirical-Bayes** Gamma–Poisson exceedance → **911 statistically significant hotspots**.
2. **Quantify.** `impact = occurrence (EB rate) × severity (HCM capacity-loss κ × vehicle PCU) × road criticality (edge-betweenness on the real 240,242-node / 306,913-edge Bengaluru road graph from OpenStreetMap / MapMyIndia)`. No black-box ML.
3. **Enforce.** **Budgeted maximum-coverage optimisation** (greedy submodular, 1−1/e guarantee) over patrol-able hotspots, assigned to the **police station** that covers each zone, avoiding redundant deployment within 200 m. Plus a triage: zones that need **infrastructure or policy**, not patrols.

## The product

A single operational screen:
- **Today's enforcement plan** — ranked zones with a concrete action (Clear carriageway / junction / footpath / Patrol & clear) and expected relief, viewable **by priority** or **by station team**.
- **Why these zones** — the count-vs-impact proof, in plain sight.
- **Zones a patrol can't fix** — structural referrals for infrastructure / paid-parking policy.
- **Every number is traceable** — drill any zone to its source tickets, validation rate and recurrence.
- A local **Qwen3-4B** model (temperature 0) writes the shift briefing — narrating the deterministic numbers only, never scoring.

## Impact

With just **40 officer-hours**, deploying **by impact clears 37.6%** of the city's measured parking congestion — versus only **31.2%** the same officers clear by chasing ticket counts: **+21% more road won back, ~229 vehicle-hours/day**. City-wide, ticketed illegal parking costs an estimated **~917 vehicle-hours/day** (illustrative, ticketed-only).

## What we can build on top (this is a platform)

Live congestion calibration with MapMyIndia speed APIs · predictive shift-by-shift pre-positioning near metros & events · ANPR/CCTV violation detection for real-time hotspots · dynamic paid-parking pricing & off-street siting · deterrence measurement (repeat-offender recidivism) · 112/citizen-complaint fusion.

## Honest by design

We **refuse to fabricate** congestion minutes (the data has no speed/flow ground truth). The rupee/vehicle-hour headline is explicitly illustrative and slider-driven; **the ranking never depends on it**; every zone traces back to its source tickets.

**Stack:** pandas · H3 · PySAL/esda · OSMnx · igraph · scikit-learn · OR-Tools · FastAPI · React + TypeScript + Tailwind + shadcn/ui + deck.gl + Recharts · Ollama (Qwen3-4B). Road network & maps by **MapMyIndia**.
