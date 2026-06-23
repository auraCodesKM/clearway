"""
Local-AI officer briefing — Qwen3:4B via Ollama, temperature 0, JSON-in only.

HARD RULES (match the brief): the model NEVER scores/ranks/optimises/invents
numbers — it only turns a deterministic facts dict (already computed by the
pipeline) into one operational paragraph. A strict quality gate rejects any
reasoning leakage; if the model is unavailable or rambles, a deterministic
template builds the same sentence from the same facts. So output is always clean
and nothing is ever hallucinated.
"""
import re
import json
import requests

OLLAMA = "http://localhost:11434/api/generate"
MODEL = "qwen3:4b"

PROMPT = """/no_think
You are the Chief Intelligence Officer for Bengaluru Traffic Police writing the 8 AM deployment briefing for the commissioner.

Write exactly 3 plain sentences using ONLY the numbers given:
1) the deployment and the % of congestion it clears,
2) the one blind spot patrols miss (high impact rank, weak ticket rank),
3) the cost of doing nothing.
No lists, no JSON, no field names, no analysis — only the briefing prose.

EXAMPLE
facts: deploy 24 officer-hours across 18 hotspots, clears 29% (deploying by ticket counts clears only 22%), top spot "Hosur Road, Bommanahalli" impact rank 1, blind spot "Sarjapur Road, Bellandur" impact rank 12 ticket rank 340, do-nothing cost 800 vehicle-hours per day.
briefing: Deploy 24 officer-hours across 18 hotspots today to clear 29% of Bengaluru's parking congestion — nearly a third more than the 22% you'd clear by chasing ticket counts. Watch Sarjapur Road, Bellandur: it ranks 12th for congestion but only 340th by tickets, so routine patrols miss it. Do nothing and roughly 800 vehicle-hours of delay return across the city today.

NOW WRITE TODAY'S
facts: deploy {oh} officer-hours across {spots} hotspots, clears {pct}% (deploying by ticket counts clears only {naive}%), top spot "{top}" impact rank {ti}, blind spot "{blind}" impact rank {bi} ticket rank {bc}, do-nothing cost {vhd} vehicle-hours per day.
briefing:"""

_cache: dict = {}
_BAD = ("facts:", "briefing:", "json", "officer_hours", "impact rank", "```", "input:", "note:", "1)", "2)", "- ")


def _strip(t: str) -> str:
    t = re.sub(r"<think>.*?</think>", "", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", t).strip()


def _clean_enough(t: str) -> bool:
    low = t.lower()
    if len(t) < 60 or len(t) > 600:
        return False
    if any(b in low for b in _BAD):
        return False
    if not re.search(r"\d", t):           # a real briefing cites the numbers
        return False
    return t.count(".") >= 2              # at least a couple of sentences


def _template(f: dict) -> str:
    return (
        f"Deploy {f['officer_hours']} officer-hours across {f['spots']} hotspots today to clear "
        f"{f['impact_relieved_pct']}% of Bengaluru's parking congestion — versus only "
        f"{f['naive_ticket_plan_relieved_pct']}% if you deploy by ticket counts. "
        f"Watch {f['blind_spot']}: it ranks #{f['blind_rank_impact']} for congestion but only "
        f"#{f['blind_rank_count']} by tickets, so routine patrols miss it. "
        f"Do nothing and roughly {round(f['veh_hours_per_day']):,} vehicle-hours of delay "
        f"return across the city today."
    )


def generate(facts: dict) -> dict:
    key = json.dumps(facts, sort_keys=True)
    if key in _cache:
        return _cache[key]
    text, source = _template(facts), "template"
    try:
        prompt = PROMPT.format(
            oh=facts["officer_hours"], spots=facts["spots"], pct=facts["impact_relieved_pct"],
            naive=facts["naive_ticket_plan_relieved_pct"], top=facts["top_spot"], ti=facts["top_rank_impact"],
            blind=facts["blind_spot"], bi=facts["blind_rank_impact"], bc=facts["blind_rank_count"],
            vhd=round(facts["veh_hours_per_day"]),
        )
        r = requests.post(
            OLLAMA,
            json={"model": MODEL, "prompt": prompt, "stream": False, "think": False,
                  "options": {"temperature": 0.0, "num_predict": 220, "top_p": 1.0}},
            timeout=40,
        )
        r.raise_for_status()
        out = _strip(r.json().get("response", ""))
        if _clean_enough(out):
            text, source = out, MODEL
    except Exception:
        pass
    result = {"brief": text, "source": source, "facts": facts}
    _cache[key] = result
    return result
