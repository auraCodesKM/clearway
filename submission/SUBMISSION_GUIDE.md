# Submission guide — paste this into each field

| Form field | What to use |
|---|---|
| **Title** | From `TITLE.txt` → *Clearway — Targeted Parking-Enforcement Intelligence for Bengaluru Traffic Police* |
| **Description** | Paste `DESCRIPTION.md` (the editor supports headings, bold, lists — paste and it formats). |
| **Presentation** | Upload `Clearway_Pitch_Deck.pptx` (or export it to PDF). For a fancier version use `PPT_DESIGN_PROMPT.md`. |
| **Demo Link** | See **Demo options** below (record a 2-min screen video → upload → paste the link). |
| **Repository URL** | Your GitHub repo URL (see **Push to GitHub** below). |
| **Source Code** | Upload `clearway_source.zip` (created by `submission/make_zip.sh`). |
| **Instructions to Run** | Paste `INSTRUCTIONS_TO_RUN.md`. |
| **Custom Attachment** | Optional: upload `DATA_FINDINGS.md` (the data-science appendix) — strong differentiator. |

---

## Demo options (the form needs a working demo *link*)
The app runs locally, so produce a shareable link one of these ways:

1. **Recommended — screen recording (fastest, reliable):** run `./run.sh`, open http://localhost:5173, record a 2-minute walkthrough (Loom / QuickTime / `Cmd-Shift-5`). Upload to **YouTube (unlisted)** or **Google Drive (anyone-with-link)** and paste that URL. Script: hero plan → officer-hours dial → By priority/By station team → click a zone (evidence) → "why these zones" scatter → "zones a patrol can't fix".
2. **Deploy (optional):** frontend → Vercel/Netlify; backend (FastAPI) → Render/Railway/Fly. Set the frontend `/api` proxy to the deployed backend URL. (Heavier; the recording is enough for judging.)

## Push to GitHub (for Repository URL)
A local git repo is already initialised and committed. Then:
```bash
gh repo create clearway --public --source=. --remote=origin --push
# or, manually:
# git remote add origin https://github.com/<you>/clearway.git
# git push -u origin main
```
`.gitignore` already excludes node_modules, .venv, the 230 MB OSM graph and .env.

## Final checklist
- [ ] Title + Description pasted
- [ ] `Clearway_Pitch_Deck.pptx` uploaded
- [ ] Demo video link added
- [ ] GitHub repo pushed + URL added
- [ ] `clearway_source.zip` uploaded
- [ ] Instructions pasted
- [ ] (optional) `DATA_FINDINGS.md` attached
