# Instructions to Run — Clearway

**Prerequisites:** macOS/Linux · [uv](https://docs.astral.sh/uv/) (Python manager) · Node.js 18+ · ~2 GB disk. Optional: [Ollama](https://ollama.com) for the local-AI briefing.

## 1. Backend setup (one-time)
```bash
cd clearway
uv venv --python 3.12 .venv
uv pip install -r requirements.txt          # pandas, h3, osmnx, igraph, esda, ortools, fastapi…
```

## 2. Build the intelligence artifacts (one-time, ~3 min)
```bash
./run.sh build
# runs: ingest → hotspots (Gi*/Empirical-Bayes) → network (downloads Bengaluru OSM graph) → impact → streets
# outputs artifacts/*.parquet + headline.json
```
*(Artifacts are already included, so you can skip this and go straight to step 3.)*

## 3. Run the app
```bash
./run.sh
```
- API → http://localhost:8000  ·  UI → **http://localhost:5173**
- `run.sh` frees stale ports, starts FastAPI + Vite, and stays up while the terminal is open.

**Manual alternative (two terminals):**
```bash
.venv/bin/python -m uvicorn api.main:app --port 8000      # terminal 1
npm install --prefix frontend && npm run dev --prefix frontend   # terminal 2
```

## 4. (Optional) Local-AI shift briefing
```bash
ollama pull qwen3:4b      # the /api/brief endpoint uses it at temperature 0; falls back to a deterministic template if absent
```

## 5. (Optional) MapMyIndia basemap tiles
Add `VITE_MAPPLS_KEY=<your key>` to `frontend/.env` and refresh. Without it the app uses the CARTO light basemap; MapMyIndia is still the road-network source for the impact engine.

## What to look at
1. **Hero** — the shift enforcement plan + officer-hours dial → live KPIs.
2. **Today's enforcement plan** — toggle *By priority / By station team*; click any zone for traceable evidence.
3. **Why these zones** — the ticketing-vs-congestion scatter + blind-spots table.
4. **Zones a patrol can't fix** — structural referrals.
