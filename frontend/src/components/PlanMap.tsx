import { useEffect, useMemo, useState } from "react"
import DeckGL from "@deck.gl/react"
import { TileLayer } from "@deck.gl/geo-layers"
import { BitmapLayer, ScatterplotLayer, TextLayer } from "@deck.gl/layers"
import type { Cell } from "../lib/api"
import { PRIORITY } from "../lib/colors"

const BLR = { longitude: 77.5946, latitude: 12.9716, zoom: 10.6, pitch: 0, bearing: 0 }
const CARTO = "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png"

const rgb = (hex: string): [number, number, number] =>
  [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)]

function basemap() {
  return new TileLayer({
    id: "basemap", data: CARTO, minZoom: 0, maxZoom: 19, tileSize: 256, onTileError: () => {},
    renderSubLayers: (props: any) => {
      const { boundingBox } = props.tile
      return new BitmapLayer(props, {
        data: null, image: props.data,
        bounds: [boundingBox[0][0], boundingBox[0][1], boundingBox[1][0], boundingBox[1][1]],
      } as any)
    },
  })
}

// Clean dispatch map: ONLY the plan zones as numbered priority markers. No clutter.
export default function PlanMap({ zones, selected, onSelect, focus }: {
  zones: Cell[]; selected?: string; onSelect: (c: string) => void; focus?: { lat: number; lon: number; zoom?: number } | null
}) {
  const [view, setView] = useState<any>(BLR)
  useEffect(() => {
    if (focus) setView((v: any) => ({ ...v, longitude: focus.lon, latitude: focus.lat, zoom: focus.zoom ?? 14, transitionDuration: 700 }))
  }, [focus])

  const markers = useMemo(() => zones.map((c, i) => ({ ...c, _pin: i + 1 })), [zones])

  const layers = [
    basemap(),
    new ScatterplotLayer<any>({
      id: "ring", data: markers.filter((d) => d.cell === selected),
      getPosition: (d) => [d.lon, d.lat], getRadius: 22, radiusUnits: "pixels",
      filled: false, stroked: true, getLineColor: [99, 91, 255, 140], getLineWidth: 2, lineWidthUnits: "pixels",
    }),
    new ScatterplotLayer<any>({
      id: "pins", data: markers, getPosition: (d) => [d.lon, d.lat],
      getRadius: (d) => (d.cell === selected ? 16 : 13), radiusUnits: "pixels",
      getFillColor: (d) => [...rgb(PRIORITY[d.priority] || "#5b677a"), 255],
      stroked: true, getLineColor: (d) => (d.cell === selected ? [99, 91, 255, 255] : [255, 255, 255, 255]),
      getLineWidth: (d) => (d.cell === selected ? 3 : 2), lineWidthUnits: "pixels",
      pickable: true, onClick: (info) => info.object && onSelect(info.object.cell),
      updateTriggers: { getRadius: [selected], getLineColor: [selected], getLineWidth: [selected] },
      transitions: { getRadius: { duration: 250 } } as any,
    }),
    new TextLayer<any>({
      id: "nums", data: markers, getPosition: (d) => [d.lon, d.lat], getText: (d) => String(d._pin),
      getSize: 12, getColor: [255, 255, 255, 255], fontFamily: "Geist Variable, Inter, sans-serif",
      fontWeight: 700, getTextAnchor: "middle", getAlignmentBaseline: "center",
      pickable: true, onClick: (info) => info.object && onSelect(info.object.cell),
    }),
  ]

  return (
    <div className="relative h-full w-full overflow-hidden">
      <DeckGL viewState={view} onViewStateChange={(e: any) => setView(e.viewState)} controller={true} layers={layers}
        style={{ position: "absolute", inset: 0 }}
        getCursor={({ isHovering }) => (isHovering ? "pointer" : "grab")}
        getTooltip={({ object }: any) => object && object.location ? {
          html: `<b>${String(object.location).split(",").slice(0, 2).join(",")}</b>`,
          style: { background: "white", color: "#1a1a2e", fontSize: "12px", padding: "6px 9px", borderRadius: "7px", boxShadow: "0 6px 22px rgba(0,0,0,.14)" },
        } : null} />
    </div>
  )
}
