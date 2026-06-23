import type { RankMode, Cell } from "./api"

export const PRIORITY: Record<string, string> = {
  P1: "#e5484d",
  P2: "#f0901f",
  P3: "#5b677a",
  "—": "#c2c8d1",
}

export const ACTION_STYLE: Record<string, { label: string; fg: string; bg: string }> = {
  PATROL: { label: "Patrol", fg: "#1d4ed8", bg: "#eaf0ff" },
  INFRASTRUCTURE: { label: "Infrastructure", fg: "#9a5b00", bg: "#fdf0dc" },
  POLICY: { label: "Policy", fg: "#7c3aed", bg: "#f2ecfe" },
  NO_ACTION: { label: "Monitor", fg: "#64748b", bg: "#eef1f4" },
}

// Each mode gets its OWN hue so toggling visibly re-paints the whole map.
const RAMPS: Record<RankMode, [number, number, number][]> = {
  // count = neutral slate-blue ("just where we look")
  count: [[226, 232, 240], [148, 173, 209], [79, 121, 173], [38, 78, 134]],
  // impact = heat (amber -> deep red) ("where the city actually chokes")
  impact: [[254, 235, 200], [247, 178, 98], [233, 107, 57], [183, 33, 33]],
  // safety = alert violet/magenta ("where people are endangered")
  safety: [[237, 222, 251], [199, 152, 240], [158, 84, 214], [112, 35, 158]],
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t

export function rampColor(mode: RankMode, t: number, alpha = 200): [number, number, number, number] {
  const stops = RAMPS[mode]
  const x = Math.max(0, Math.min(1, t)) * (stops.length - 1)
  const i = Math.floor(x)
  const f = x - i
  const c0 = stops[i]
  const c1 = stops[Math.min(i + 1, stops.length - 1)]
  return [lerp(c0[0], c1[0], f), lerp(c0[1], c1[1], f), lerp(c0[2], c1[2], f), alpha]
}

export const rankValue = (c: Cell, mode: RankMode): number =>
  mode === "impact" ? c.impact : mode === "count" ? c.n : c.safety_score

export const rankPosition = (c: Cell, mode: RankMode): number =>
  mode === "impact" ? c.rank_impact : mode === "count" ? c.rank_count : c.rank_safety

export const MODE_META: Record<RankMode, { label: string; verb: string; caption: string; unit: string }> = {
  count: {
    label: "By tickets",
    verb: "tickets",
    caption: "Status quo — deploy where officers write the most tickets.",
    unit: "tickets",
  },
  impact: {
    label: "By impact",
    verb: "congestion",
    caption: "Clearway — deploy where parking actually chokes traffic.",
    unit: "veh-hr/day",
  },
  safety: {
    label: "By safety",
    verb: "danger",
    caption: "Protect pedestrians, buses & ambulances first.",
    unit: "safety index",
  },
}
