# Prompt — generate a designed Clearway deck (Gamma / Canva Magic / Claude artifacts)

A ready-made deck is included (`Clearway_Pitch_Deck.pptx`). If you want a more designed version, paste the prompt below into **Gamma.app** ("Paste in text"), **Canva Magic Design**, or **Claude** (ask for an HTML/React slide artifact), and attach the four charts in `submission/assets/` (scatter.png, vehicles.png, deploy.png, concentration.png).

---

**PROMPT:**

> Design a 14-slide investor-grade pitch deck for **"Clearway — Targeted Parking-Enforcement Intelligence for Bengaluru Traffic Police"**, a hackathon solution (Flipkart × Bengaluru Traffic Police × MapMyIndia).
>
> **Visual style:** clean, premium, Stripe/Linear aesthetic. Light backgrounds (#F6F8FB / white) with a few full-bleed deep-navy (#1A1A2E) statement slides. Single accent colour **blurple #635BFF**. Generous whitespace, large confident headlines (Inter/Geist-style sans), tabular numerals for stats, soft shadows not heavy borders, restrained iconography. No clip-art, no gradients-everywhere, no clutter.
>
> **Narrative arc & slide content (use these exact numbers):**
> 1. **Title** — "Clearway — Targeted Enforcement System for Bengaluru Traffic Police." Subtitle: AI parking intelligence that turns 298,450 violations into a proactive, impact-prioritised enforcement plan. Footer: Gridlock Hackathon 2.0 · PS-1.
> 2. **The problem** — enforcement is patrol-based & reactive; no map of violations vs congestion impact; impossible to prioritise zones (54 stations, 169 junctions).
> 3. **The insight (full-navy statement)** — "A ticket-count map is a map of where scooters get caught — not where traffic dies."
> 4. **The data** — 298,450 violations · 24 columns · Nov 2023–Apr 2024 · 2,666 officers · 54 stations · 231,890 vehicles. We enriched each with vehicle PCU, capacity-loss κ, validation, H3 cell.
> 5. **Finding 1: counts ≠ congestion** — 58% of the 50 worst-congestion streets aren't in the 50 most-ticketed. (Use scatter.png.)
> 6. **Finding 2: blind spots** — Outer Ring Road A Narayanapura = #8 congestion / #1,197 tickets; Old Madras Road #20 / #1,142. (Table.)
> 7. **Finding 3: vehicle physics** — 46% of tickets are two-wheelers (0.5 PCU) that barely block; only 2.2% buses/trucks. (Use vehicles.png.)
> 8. **Finding 4: predictable & biased** — 200 cells = 53% of violations; top-200 active 5.9/6 months (pre-position, don't react); 18% of officers write 80% of tickets. (Use concentration.png.)
> 9. **The engine (full-navy)** — Detect → Quantify → Enforce. Gi*/Empirical-Bayes → 911 hotspots; impact = occurrence × (HCM κ × PCU) × road betweenness (240,242-node MapMyIndia/OSM graph); budgeted max-coverage optimisation (1−1/e). No black-box ML.
> 10. **The product** — one operational screen: today's enforcement plan, ranked zones assigned to station teams with actions. (Screenshot.)
> 11. **Impact** — 40 officer-hours: by impact clears 37.6% vs 31.2% by tickets = +21%, ~229 veh-hr/day. (Use deploy.png.)
> 12. **What we build next (full-navy)** — live MapMyIndia speed calibration; predictive pre-positioning; ANPR/CCTV fusion; dynamic paid-parking pricing; deterrence measurement; 112/citizen fusion.
> 13. **Why it wins** — operational not analytical; defensible every step; honest (no fabricated congestion minutes; ranking independent of rupee figure; fully traceable); MapMyIndia-native.
> 14. **Closing (full-navy)** — "Stop patrolling. Start targeting." + demo/repo links.
>
> Keep each slide to one idea, one headline, max ~25 words of body. Make the numbers the hero.
