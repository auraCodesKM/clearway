// Typed access to the Clearway API. In dev, /api is proxied to :8000 (vite.config).

export type RankMode = "impact" | "count" | "safety"

export interface Cell {
  cell: string
  lat: number
  lon: number
  n: number
  impact: number
  safety_score: number
  rank_count: number
  rank_impact: number
  rank_safety: number
  priority: "P1" | "P2" | "P3" | "—"
  action: "PATROL" | "INFRASTRUCTURE" | "POLICY" | "NO_ACTION"
  action_reason?: string
  confidence: number
  confidence_label: "High" | "Medium" | "Low"
  mean_pcu: number
  mean_kappa: number
  veh_hr_day: number
  trend: "up" | "down" | "flat"
  months_active: number
  approval_rate: number
  location: string
  police_station: string
  dominant_subtype: string
  road_class: string
  criticality: number
  sig: boolean
  safety_share: number
  heavy_share: number
  tw_share: number
  eb_rate: number
  mean_bu: number
  deploy_order?: number
  cum_impact_pct?: number
}

export interface Evidence {
  tickets: number
  monthly: { month: string; count: number }[]
  subtypes: { name: string; count: number }[]
  vehicles: { name: string; count: number; pcu: number }[]
  validation: { status: string; count: number }[]
  two_wheeler_pct: number
  heavy_pct: number
  sample_ids: string[]
}

export interface CellDetail extends Cell {
  math: { eb_rate: number; severity_bu: number; criticality: number; impact: number }
  evidence: Evidence
  inr_year?: number
  veh_min_day?: number
  n_safety?: number
}

export interface Street {
  id: string
  street: string
  area: string
  label: string
  tickets: number
  n_cells: number
  impact: number
  safety_score: number
  veh_hr_day: number
  lat: number
  lon: number
  priority: Cell["priority"]
  action: Cell["action"]
  best_cell: string
  rank_impact: number
  rank_count: number
  rank_impact_street: number
  rank_count_street: number
  rank_safety_street: number
}

export interface StreetDetail extends Street {
  evidence: Evidence
  cells: Cell[]
}

export interface Headline {
  tickets: number
  hotspots_significant: number
  cells_total: number
  window_days: number
  date_range: string
  veh_hours_per_day: number
  inr_crore_per_year: number
  assumptions: { DELAY_MIN_PER_IMPACT_UNIT: number; VALUE_OF_TIME_INR_PER_HR: number; note: string }
  crit_source: string
}

export interface PlanSummary {
  officer_hours: number
  spots: number
  minutes_per_spot: number
  impact_relieved: number
  impact_relieved_pct: number
  veh_hr_day_relieved: number
  total_sig_hotspots: number
  objective: RankMode
}

export interface Plan {
  summary: PlanSummary
  spots: Cell[]
}

export interface Brief {
  brief: string
  source: string
  facts: {
    officer_hours: number
    objective: RankMode
    spots: number
    impact_relieved_pct: number
    naive_ticket_plan_relieved_pct: number
    veh_hr_day_relieved: number
    veh_hours_per_day: number
    top_spot: string
    top_rank_impact: number
    blind_spot: string
    blind_rank_impact: number
    blind_rank_count: number
  }
}

export interface Overview {
  headline: Headline
  persistence: { avg_months: number; chronic_impact_pct: number }
  referrals: { label: string; action: Cell["action"]; reason: string; veh_hr_day: number; road_class: string }[]
  deploy: { officer_hours: number; spots: number; by_impact_pct: number; by_count_pct: number; veh_hr_day_relieved: number }
  divergence: { pct_diff_impact: number; pct_diff_safety: number }
  scatter: { x: number; y: number; blind: boolean; label: string }[]
  blind_spots: { label: string; rank_impact: number; rank_count: number; veh_hr_day: number; tickets: number; action: Cell["action"]; priority: Cell["priority"] }[]
  vehicles: { name: string; count: number; pct: number; pcu: number }[]
  two_wheeler_pct: number
  heavy_pct: number
  subtypes: { name: string; count: number; pct: number }[]
}

const j = async (url: string) => {
  const r = await fetch(url)
  if (!r.ok) throw new Error(`${url} -> ${r.status}`)
  return r.json()
}

export const getHeadline = (): Promise<Headline> => j("/api/headline")
export const getCells = (rank: RankMode, limit = 300): Promise<{ cells: Cell[] }> =>
  j(`/api/cells?rank=${rank}&limit=${limit}&sig_only=true`)
export const getCell = (cell: string): Promise<CellDetail> => j(`/api/cell/${cell}`)
export const searchStreets = (q: string, rank: RankMode = "impact", limit = 40): Promise<{ streets: Street[] }> =>
  j(`/api/streets?q=${encodeURIComponent(q)}&rank=${rank}&limit=${limit}`)
export const getStreet = (id: string): Promise<StreetDetail> => j(`/api/street/${id}`)
export const getPlan = (officerHours: number, objective: RankMode = "impact"): Promise<Plan> =>
  j(`/api/plan?officer_hours=${officerHours}&objective=${objective}`)
export const getBrief = (officerHours: number, objective: RankMode = "impact"): Promise<Brief> =>
  j(`/api/brief?officer_hours=${officerHours}&objective=${objective}`)
export const getOverview = (officerHours = 40): Promise<Overview> =>
  j(`/api/overview?officer_hours=${officerHours}`)

// Static index for instant landing-page search (no API roundtrip per keystroke).
let _streets: Street[] | null = null
export const allStreets = async (): Promise<Street[]> => {
  if (_streets) return _streets
  _streets = await j("/streets.json")
  return _streets!
}

export const MAPPLS_KEY: string = (import.meta.env.VITE_MAPPLS_KEY as string) || ""
