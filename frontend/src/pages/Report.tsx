import { useEffect, useMemo, useState } from "react"
import {
  ScatterChart, Scatter, BarChart, Bar, XAxis, YAxis, ZAxis,
  CartesianGrid, ReferenceLine, Cell as RCell, LabelList, Tooltip,
} from "recharts"
import { TrendingUp, ShieldAlert, Wrench, X, ArrowRight, Repeat } from "lucide-react"
import {
  getOverview, getPlan, getCell,
  type Overview, type Plan, type Cell, type CellDetail,
} from "../lib/api"
import { Logo } from "../components/Logo"
import PlanMap from "../components/PlanMap"
import { num, compact, ordinal } from "../lib/format"
import { PRIORITY, ACTION_STYLE } from "../lib/colors"
import { ChartContainer } from "@/components/ui/chart"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Slider } from "@/components/ui/slider"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"

const ACCENT = "#635bff"
const SLATE = "#cbd3e0"

const pcuColor = (pcu: number) => (pcu <= 0.5 ? "#d3d9e4" : pcu <= 1 ? "#9aa0b4" : ACCENT)

const roadName = (loc: string) => {
  const p = loc.split(",").map((s) => s.trim()).filter(Boolean)
  const first = p[0] || "Hotspot"
  if ((/unnamed|^\d+$/i.test(first)) && p[1]) return p[1]
  return first
}
function dispatchVerb(sub?: string) {
  const s = (sub || "").toUpperCase()
  if (s.includes("MAIN ROAD")) return "Clear carriageway"
  if (s.includes("DOUBLE")) return "Clear double-parking"
  if (s.includes("FOOTPATH")) return "Clear footpath"
  if (s.includes("BUSTOP") || s.includes("SCHOOL") || s.includes("HOSPITAL")) return "Protect access zone"
  if (s.includes("CROSSING") || s.includes("TRAFFIC LIGHT") || s.includes("ZEBRA")) return "Clear junction"
  return "Patrol & clear"
}

export default function Report() {
  const [ov, setOv] = useState<Overview | null>(null)
  const [plan, setPlan] = useState<Plan | null>(null)
  const [oh, setOh] = useState(40)
  const [view, setView] = useState<"priority" | "team">("priority")
  const [selected, setSelected] = useState<string | undefined>()

  useEffect(() => {
    let alive = true
    const t = setTimeout(() => {
      getOverview(oh).then((d) => alive && setOv(d)).catch(() => {})
      getPlan(oh, "impact").then((p) => alive && setPlan(p)).catch(() => {})
    }, 220)
    return () => { alive = false; clearTimeout(t) }
  }, [oh])

  const spots = plan?.spots ?? []
  const stations = useMemo(() => new Set(spots.map((s) => s.police_station)).size, [spots])
  const teams = useMemo(() => {
    const m = new Map<string, Cell[]>()
    spots.forEach((z) => { const a = m.get(z.police_station) ?? []; a.push(z); m.set(z.police_station, a) })
    return [...m.entries()].map(([station, zones]) => ({ station, zones, veh: zones.reduce((s, z) => s + z.veh_hr_day, 0) }))
      .sort((a, b) => b.veh - a.veh)
  }, [spots])
  const selZone = useMemo(() => spots.find((z) => z.cell === selected), [spots, selected])
  const focus = selZone ? { lat: selZone.lat, lon: selZone.lon, zoom: 14 } : null
  const normal = useMemo(() => ov?.scatter.filter((p) => !p.blind) ?? [], [ov])
  const blind = useMemo(() => ov?.scatter.filter((p) => p.blind) ?? [], [ov])
  const delta = ov ? Math.round((ov.deploy.by_impact_pct / ov.deploy.by_count_pct - 1) * 100) : 0

  if (!ov) return <div className="grid min-h-screen place-items-center text-[14px] text-ink-faint">Loading enforcement plan…</div>
  const h = ov.headline

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 flex items-center justify-between bg-canvas/85 px-6 py-3.5 backdrop-blur">
        <Logo />
        <span className="text-[12.5px] font-medium text-ink-faint">Targeted Enforcement System · Bengaluru Traffic Police</span>
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-24">
        {/* ── HERO: the operational answer ── */}
        <section className="pt-10">
          <div className="mb-3 text-[12px] font-semibold uppercase tracking-[0.14em]" style={{ color: ACCENT }}>
            Proactive · impact-targeted dispatch
          </div>
          <h1 className="max-w-3xl text-[38px] font-semibold leading-[1.08] tracking-[-0.03em] text-ink">
            Where Bengaluru should<br />enforce parking today.
          </h1>
          <p className="mt-4 max-w-2xl text-[15.5px] leading-relaxed text-ink-soft">
            Enforcement today is patrol-based and reactive. Clearway turns {compact(h.tickets)} violations into a
            prioritised plan that sends limited officers to the zones choking traffic most — and skips the ones a
            patrol can't fix. Hotspots stay put for <span className="font-medium text-ink">{ov.persistence.avg_months} of 6 months</span>,
            so teams pre-position instead of chasing complaints.
          </p>

          {/* operational control */}
          <Card className="mt-7 border-0 p-5 shadow-card">
            <div className="flex flex-wrap items-center gap-x-8 gap-y-4">
              <div className="min-w-[230px] flex-1">
                <div className="mb-2 flex items-baseline justify-between">
                  <span className="text-[12.5px] font-medium text-ink-soft">Officer-hours available this shift</span>
                  <span className="tnum text-[15px] font-semibold text-ink">{oh} hrs</span>
                </div>
                <Slider value={[oh]} min={4} max={120} step={4} onValueChange={(v) => setOh((v as number[])[0])} />
              </div>
              <div className="grid grid-cols-2 gap-x-7 gap-y-3 sm:grid-cols-4">
                <KPI value={String(ov.deploy.spots)} label="priority zones" />
                <KPI value={String(stations)} label="stations engaged" />
                <KPI value={`${ov.deploy.by_impact_pct}%`} label="congestion cleared" accent />
                <KPI value={num(ov.deploy.veh_hr_day_relieved)} label="veh-hr/day recovered" />
              </div>
            </div>
            <div className="mt-4 flex items-center gap-2 rounded-xl bg-canvas px-3.5 py-2 text-[12.5px] text-ink-soft">
              <TrendingUp size={14} style={{ color: ACCENT }} />
              <span>Same officers deployed by ticket counts (today's method) clear only{" "}
                <span className="font-semibold text-ink">{ov.deploy.by_count_pct}%</span> — this plan clears{" "}
                <span className="font-semibold" style={{ color: ACCENT }}>+{delta}% more congestion</span>.</span>
            </div>
          </Card>
        </section>

        {/* ── THE PLAN (hero artifact) ── */}
        <section className="mt-9">
          <div className="mb-3 flex items-end justify-between">
            <div>
              <h2 className="text-[22px] font-semibold tracking-[-0.02em] text-ink">Today's enforcement plan</h2>
              <p className="text-[13.5px] text-ink-soft">Send officers here, in priority order. Tap a zone for the evidence.</p>
            </div>
            <ToggleGroup value={[view]} onValueChange={(v) => { const m = (v as string[])[0]; if (m) setView(m as any) }}
              className="rounded-lg bg-line-soft p-0.5">
              <ToggleGroupItem value="priority" className="h-8 rounded-md border-0 bg-transparent px-3 text-[12.5px] font-medium text-ink-soft data-[pressed]:bg-paper data-[pressed]:text-ink data-[pressed]:shadow-soft">By priority</ToggleGroupItem>
              <ToggleGroupItem value="team" className="h-8 rounded-md border-0 bg-transparent px-3 text-[12.5px] font-medium text-ink-soft data-[pressed]:bg-paper data-[pressed]:text-ink data-[pressed]:shadow-soft">By station team</ToggleGroupItem>
            </ToggleGroup>
          </div>

          <div className="grid gap-4 lg:grid-cols-[1.05fr_1fr]">
            {/* dispatch list */}
            <Card className="overflow-hidden border-0 shadow-card">
              <ScrollArea className="h-[440px]">
                {view === "priority" ? (
                  <div className="p-2">
                    {spots.slice(0, 16).map((z, i) => (
                      <ZoneRow key={z.cell} z={z} n={i + 1} selected={z.cell === selected} onClick={() => setSelected(z.cell)} />
                    ))}
                  </div>
                ) : (
                  <div className="p-3">
                    {teams.map((t) => (
                      <div key={t.station} className="mb-4">
                        <div className="mb-1 flex items-center justify-between px-1">
                          <span className="text-[12.5px] font-semibold text-ink">{t.station} team</span>
                          <span className="text-[11.5px] text-ink-faint">{t.zones.length} zones · {num(t.veh)} veh-hr/day</span>
                        </div>
                        {t.zones.map((z) => (
                          <ZoneRow key={z.cell} z={z} selected={z.cell === selected} onClick={() => setSelected(z.cell)} />
                        ))}
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </Card>

            {/* map or detail */}
            <Card className="overflow-hidden border-0 shadow-card">
              {selected
                ? <ZoneDetail cell={selected} onClose={() => setSelected(undefined)} />
                : <div className="h-[440px]"><PlanMap zones={spots} selected={selected} onSelect={setSelected} focus={focus} /></div>}
            </Card>
          </div>
        </section>

        {/* ── WHY THESE ZONES (justification) ── */}
        <section className="mt-16">
          <div className="mb-1.5 flex items-center gap-2.5">
            <span className="grid h-6 place-items-center rounded-full bg-ink px-2 text-[11px] font-semibold text-white">WHY</span>
            <span className="text-[12px] font-semibold uppercase tracking-[0.14em] text-ink-faint">The map you don't have today</span>
          </div>
          <h2 className="text-[24px] font-semibold tracking-[-0.02em] text-ink">These zones aren't the ones you ticket most.</h2>
          <p className="mb-5 mt-1.5 max-w-2xl text-[15px] leading-relaxed text-ink-soft">
            A ticket-count heatmap points officers at the wrong streets — {ov.divergence.pct_diff_impact}% of the 50
            worst-congestion streets aren't even in the 50 most-ticketed. We rank by congestion caused, not tickets written.
          </p>

          <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
            <Card className="border-0 p-5 shadow-card">
              <div className="mb-3 flex items-center justify-between">
                <div className="text-[13px] font-medium text-ink">Ticketing vs congestion · every street</div>
                <div className="flex items-center gap-3 text-[11px]">
                  <span className="flex items-center gap-1.5 text-ink-soft"><i className="h-2 w-2 rounded-full" style={{ background: ACCENT }} /> under-ticketed</span>
                  <span className="flex items-center gap-1.5 text-ink-soft"><i className="h-2 w-2 rounded-full" style={{ background: SLATE }} /> consistent</span>
                </div>
              </div>
              <ChartContainer config={{}} className="h-[300px] w-full">
                <ScatterChart margin={{ top: 8, right: 16, bottom: 22, left: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#eceef3" />
                  <XAxis type="number" dataKey="x" domain={[0, 100]} ticks={[0, 50, 100]} tickLine={false} axisLine={{ stroke: "#eceef3" }} tick={{ fontSize: 11, fill: "#8a94a6" }} tickFormatter={(v) => v + "%"} label={{ value: "More ticketed  →", position: "insideBottom", offset: -10, fontSize: 11, fill: "#8a94a6" }} />
                  <YAxis type="number" dataKey="y" domain={[0, 100]} ticks={[0, 50, 100]} tickLine={false} axisLine={{ stroke: "#eceef3" }} tick={{ fontSize: 11, fill: "#8a94a6" }} tickFormatter={(v) => v + "%"} label={{ value: "More congestion  →", angle: -90, position: "insideLeft", offset: 16, fontSize: 11, fill: "#8a94a6" }} />
                  <ZAxis range={[34, 34]} />
                  <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 100, y: 100 }]} stroke="#b9c0cf" strokeDasharray="5 5" />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} content={<ScatterTip />} />
                  <Scatter data={normal} fill={SLATE} fillOpacity={0.7} />
                  <Scatter data={blind} fill={ACCENT} />
                </ScatterChart>
              </ChartContainer>
            </Card>

            <Card className="overflow-hidden border-0 shadow-card">
              <div className="px-5 pb-1 pt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-faint">Worst blind spots · high impact, barely ticketed</div>
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead className="pl-5">Street</TableHead>
                    <TableHead className="text-right">Congestion</TableHead>
                    <TableHead className="pr-5 text-right">Ticket rank</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {ov.blind_spots.slice(0, 6).map((b, i) => (
                    <TableRow key={i} className={i === 0 ? "bg-[#f4f3ff] hover:bg-[#f0eefe]" : ""}>
                      <TableCell className="py-2.5 pl-5">
                        <div className="flex items-center gap-2">
                          <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: PRIORITY[b.priority] }} />
                          <span className="font-medium text-ink">{b.label}</span>
                        </div>
                      </TableCell>
                      <TableCell className="tnum py-2.5 text-right font-semibold" style={{ color: ACCENT }}>#{b.rank_impact}</TableCell>
                      <TableCell className="tnum py-2.5 pr-5 text-right text-ink-soft">#{num(b.rank_count)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <p className="flex items-start gap-2 px-5 py-3 text-[12.5px] leading-snug text-ink-soft">
                <ShieldAlert size={15} className="mt-0.5 shrink-0" style={{ color: ACCENT }} />
                <span><span className="font-semibold text-ink">{ov.blind_spots[0]?.label}</span> is the {ordinal(ov.blind_spots[0]?.rank_impact || 0)} worst choke point — and only the {ordinal(ov.blind_spots[0]?.rank_count || 0)} most ticketed.</span>
              </p>
            </Card>
          </div>

          {/* the PCU reason, compact */}
          <Card className="mt-4 border-0 p-5 shadow-card">
            <div className="grid items-center gap-5 md:grid-cols-[1fr_1.4fr]">
              <div>
                <div className="text-[13px] font-medium text-ink">Why counts mislead</div>
                <p className="mt-1.5 text-[13px] leading-relaxed text-ink-soft">
                  <span className="font-semibold text-ink">{ov.two_wheeler_pct}%</span> of tickets are two-wheelers that barely block a lane (0.5 PCU). Just{" "}
                  <span className="font-semibold text-ink">{ov.heavy_pct}%</span> are buses/trucks (3 PCU). We weight every zone by the road space its vehicles actually steal.
                </p>
              </div>
              <ChartContainer config={{}} className="h-[150px] w-full">
                <BarChart data={ov.vehicles} layout="vertical" margin={{ left: 4, right: 34 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="name" width={104} tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: "#4f566b" }} />
                  <Bar dataKey="pct" radius={[0, 5, 5, 0]} barSize={13}>
                    {ov.vehicles.map((v, i) => <RCell key={i} fill={pcuColor(v.pcu)} />)}
                    <LabelList dataKey="pct" position="right" formatter={(v: any) => `${v}%`} fontSize={10.5} fill="#8a94a6" />
                  </Bar>
                </BarChart>
              </ChartContainer>
            </div>
          </Card>
        </section>

        {/* ── STRUCTURAL REFERRALS ── */}
        <section className="mt-16">
          <div className="mb-1.5 flex items-center gap-2">
            <Wrench size={15} className="text-ink-faint" />
            <span className="text-[12px] font-semibold uppercase tracking-[0.14em] text-ink-faint">Don't send a patrol</span>
          </div>
          <h2 className="text-[22px] font-semibold tracking-[-0.02em] text-ink">Zones a patrol can't fix.</h2>
          <p className="mb-4 mt-1 max-w-2xl text-[14px] text-ink-soft">Chronic, structural congestion that returns the moment officers leave — refer for infrastructure or parking policy instead of burning patrol hours.</p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {ov.referrals.map((r, i) => {
              const a = ACTION_STYLE[r.action]
              return (
                <Card key={i} className="border-0 p-4 shadow-soft">
                  <div className="mb-1.5 flex items-center justify-between">
                    <span className="truncate pr-2 text-[13.5px] font-medium text-ink">{r.label}</span>
                    <Badge className="rounded-full px-2 py-0.5 text-[10.5px] font-medium" style={{ background: a.bg, color: a.fg }}>{a.label}</Badge>
                  </div>
                  <p className="text-[12px] leading-snug text-ink-soft">{r.reason}</p>
                </Card>
              )
            })}
          </div>
        </section>

        {/* ── METHOD ── */}
        <section className="mt-16">
          <div className="mb-3 text-[12px] font-semibold uppercase tracking-[0.14em] text-ink-faint">Method · why you can trust this</div>
          <div className="grid gap-3 md:grid-cols-2">
            <Method q="Detect" a="298,450 GPS-tagged tickets → ~100 m H3 cells. 911 statistically significant hotspots via Getis-Ord Gi* (FDR) or Empirical-Bayes exceedance, persistent across 5.9 of 6 months." />
            <Method q="Quantify" a="impact = occurrence (EB rate) × severity (HCM/IRC capacity-loss × vehicle PCU) × road criticality (OpenStreetMap / MapMyIndia betweenness). No black-box ML." />
            <Method q="Enforce" a="Budgeted maximum-coverage optimisation (greedy submodular, 1−1/e) over patrol-able hotspots, assigned to the covering police station, avoiding redundant deployment within 200 m." />
            <Method q="Honest by design" a="The rupee/vehicle-hour figures are illustrative and ticketed-only; the ranking doesn't depend on them, and every zone traces back to its source tickets." />
          </div>
        </section>

        <footer className="mt-14 border-t border-line pt-6 text-center text-[12px] text-ink-faint">
          Clearway · Bengaluru Traffic Police violation data · road network &amp; maps by <span className="font-medium text-ink-soft">MapMyIndia</span>
        </footer>
      </main>
    </div>
  )
}

/* ---------- pieces ---------- */

function KPI({ value, label, accent }: { value: string; label: string; accent?: boolean }) {
  return (
    <div>
      <div className="tnum text-[24px] font-semibold tracking-tight" style={accent ? { color: ACCENT } : undefined}>{value}</div>
      <div className="text-[11.5px] text-ink-faint">{label}</div>
    </div>
  )
}

function ZoneRow({ z, n, selected, onClick }: { z: Cell; n?: number; selected: boolean; onClick: () => void }) {
  return (
    <button onClick={onClick}
      className="flex w-full items-center gap-3 rounded-xl px-2.5 py-2.5 text-left transition-colors hover:bg-line-soft"
      style={selected ? { background: "var(--color-accent-soft)" } : undefined}>
      <span className="tnum grid h-7 w-7 shrink-0 place-items-center rounded-full text-[12px] font-semibold text-white" style={{ background: PRIORITY[z.priority] || "#c2c8d1" }}>{n ?? "•"}</span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[13.5px] font-medium text-ink">{roadName(z.location)}</span>
        <span className="block truncate text-[11.5px] text-ink-faint">{dispatchVerb(z.dominant_subtype)} · {z.road_class.replace(/_/g, " ")}</span>
      </span>
      <span className="tnum shrink-0 text-right">
        <span className="block text-[13px] font-semibold text-ink">+{num(z.veh_hr_day, 1)}</span>
        <span className="block text-[9.5px] text-ink-faint">veh-hr/day</span>
      </span>
    </button>
  )
}

function ZoneDetail({ cell, onClose }: { cell: string; onClose: () => void }) {
  const [d, setD] = useState<CellDetail | null>(null)
  useEffect(() => { setD(null); getCell(cell).then(setD).catch(() => {}) }, [cell])
  if (!d) return <div className="grid h-[440px] place-items-center text-[13px] text-ink-faint">Loading evidence…</div>
  const a = ACTION_STYLE[d.action]
  return (
    <div className="flex h-[440px] flex-col">
      <div className="flex items-start justify-between gap-2 px-5 pb-3 pt-4">
        <div className="min-w-0">
          <div className="mb-1 flex items-center gap-1.5">
            <Badge className="rounded-full px-2 py-0.5 text-[10.5px] font-semibold text-white" style={{ background: PRIORITY[d.priority] }}>{d.priority}</Badge>
            <Badge className="rounded-full px-2 py-0.5 text-[10.5px] font-medium" style={{ background: a.bg, color: a.fg }}>{dispatchVerb(d.dominant_subtype)}</Badge>
          </div>
          <h3 className="truncate text-[15.5px] font-semibold text-ink">{roadName(d.location)}</h3>
          <p className="truncate text-[11.5px] text-ink-faint">{d.police_station} · {d.road_class.replace(/_/g, " ")}</p>
        </div>
        <button onClick={onClose} className="-mr-1 rounded-full p-1.5 text-ink-faint hover:bg-line-soft hover:text-ink"><X size={16} /></button>
      </div>
      <ScrollArea className="min-h-0 flex-1">
        <div className="space-y-3.5 px-5 pb-5">
          <div className="flex items-center justify-between rounded-2xl bg-canvas px-3.5 py-2.5">
            <div><div className="text-[10px] uppercase tracking-wide text-ink-faint">Congestion</div><div className="tnum text-lg font-semibold" style={{ color: ACCENT }}>{ordinal(d.rank_impact)}</div></div>
            <ArrowRight size={14} className="text-ink-faint" />
            <div className="text-right"><div className="text-[10px] uppercase tracking-wide text-ink-faint">Ticketed</div><div className="tnum text-lg font-semibold text-ink-soft">{ordinal(d.rank_count)}</div></div>
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            <div className="rounded-2xl p-3" style={{ background: "var(--color-accent-soft)" }}>
              <div className="text-[10.5px] font-medium" style={{ color: "var(--color-accent-ink)" }}>If cleared</div>
              <div className="tnum mt-0.5 text-[17px] font-semibold text-ink">+{num(d.veh_hr_day, 1)}</div>
              <div className="text-[10.5px] text-ink-soft">veh-hr/day back</div>
            </div>
            <div className="rounded-2xl bg-[#fdecec] p-3">
              <div className="flex items-center gap-1 text-[10.5px] font-medium text-p1"><Repeat size={11} /> Recurs</div>
              <div className="tnum mt-0.5 text-[17px] font-semibold text-ink">{d.months_active}/6</div>
              <div className="text-[10.5px] text-ink-soft">months active</div>
            </div>
          </div>
          <div>
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-ink-faint">Evidence · {num(d.evidence.tickets)} tickets</div>
            <div className="space-y-1.5">
              {d.evidence.subtypes.slice(0, 4).map((sx) => {
                const mx = d.evidence.subtypes[0]?.count || 1
                return (
                  <div key={sx.name} className="flex items-center gap-2">
                    <div className="w-[116px] shrink-0 truncate text-[11.5px] text-ink-soft">{sx.name.replace("PARKING ", "")}</div>
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-line-soft"><div className="h-full rounded-full" style={{ width: `${(100 * sx.count) / mx}%`, background: ACCENT }} /></div>
                  </div>
                )
              })}
            </div>
            <div className="mt-2 text-[11.5px] text-ink-soft">{d.evidence.two_wheeler_pct}% two-wheeler · {d.evidence.heavy_pct}% heavy · {num(d.approval_rate * 100, 0)}% of tickets upheld</div>
          </div>
        </div>
      </ScrollArea>
    </div>
  )
}

function Method({ q, a }: { q: string; a: string }) {
  return (
    <div className="rounded-2xl bg-paper p-4 shadow-soft">
      <div className="text-[13.5px] font-semibold text-ink">{q}</div>
      <p className="mt-1 text-[12.5px] leading-relaxed text-ink-soft">{a}</p>
    </div>
  )
}

function ScatterTip({ active, payload }: any) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="rounded-lg bg-paper px-3 py-2 text-[12px] shadow-pop">
      <div className="font-medium text-ink">{d.label}</div>
      <div className="mt-0.5 text-ink-soft">Congestion: top {(100 - d.y).toFixed(0)}% · Ticketing: top {(100 - d.x).toFixed(0)}%</div>
    </div>
  )
}
