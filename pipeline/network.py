"""
Stage 3 — Road-network criticality (THE differentiator).

A blocked lane on an arterial that carries cross-city traffic cascades far more
than the same block on a residential lane. We measure this two ways and combine:
  * Road-class hierarchy (OSM 'highway' tag): arterial > collector > local.
  * Edge betweenness centrality: how many shortest paths ride this road —
    i.e. how load-bearing it is for the network. (Distance-cutoff approximation
    via igraph for speed.)

criticality = road_class_weight x (0.4 + 0.6 x betweenness_percentile)

This is what turns "where are tickets dense" into "which blockages choke the city".
Graceful fallback (so the demo never dies): if OSM/Overpass is unavailable we
derive road class from the address text and use a neutral betweenness.

Run:  .venv/bin/python -m pipeline.network
"""
import warnings
import numpy as np
import pandas as pd
from pathlib import Path

from pipeline import config as C

warnings.filterwarnings("ignore")
OUT = Path("artifacts")
GRAPHML = OUT / "blr_drive.graphml"


def _hw(val):
    """OSM 'highway' can be a list; take the most-major class present."""
    if isinstance(val, list):
        return min(val, key=lambda h: -C.ROAD_CLASS_WEIGHT.get(h, 0.0)) if val else "unclassified"
    return val or "unclassified"


def text_road_class(loc: str) -> str:
    """Fallback road class inferred from the address string."""
    s = (loc or "").lower()
    if "ring road" in s or "highway" in s or "nh-" in s:
        return "trunk"
    if "main road" in s or "100 feet" in s or "80 feet" in s or "feet road" in s:
        return "primary"
    if "road" in s:
        return "secondary"
    if "cross" in s or "main" in s:
        return "tertiary"
    return "residential"


def build_graph(cells: pd.DataFrame):
    import osmnx as ox
    ox.settings.use_cache = True
    ox.settings.log_console = False
    if GRAPHML.exists():
        print("  loading cached graph", GRAPHML)
        return ox.load_graphml(GRAPHML)
    pad = 0.01
    w, s = cells["lon"].min() - pad, cells["lat"].min() - pad
    e, n = cells["lon"].max() + pad, cells["lat"].max() + pad
    print(f"  downloading drive network bbox W{w:.3f} S{s:.3f} E{e:.3f} N{n:.3f} ...")
    try:                                   # OSMnx >=2.0 signature
        G = ox.graph_from_bbox(bbox=(w, s, e, n), network_type="drive")
    except TypeError:                      # older signature
        G = ox.graph_from_bbox(north=n, south=s, east=e, west=w, network_type="drive")
    ox.save_graphml(G, GRAPHML)
    return G


def edge_betweenness(G):
    """Distance-cutoff edge betweenness via igraph (fast). Returns dict[(u,v)]->b."""
    import networkx as nx
    import igraph as ig
    Gu = nx.Graph()
    for u, v, d in G.edges(data=True):
        L = float(d.get("length", 1.0))
        hw = _hw(d.get("highway"))
        if Gu.has_edge(u, v):
            if L < Gu[u][v]["length"]:
                Gu[u][v].update(length=L, highway=hw)
        else:
            Gu.add_edge(u, v, length=L, highway=hw)
    nodes = list(Gu.nodes)
    nidx = {x: i for i, x in enumerate(nodes)}
    edges = list(Gu.edges)
    elist = [(nidx[u], nidx[v]) for u, v in edges]
    wts = [Gu[u][v]["length"] for u, v in edges]
    print(f"  graph: {len(nodes):,} nodes / {len(edges):,} edges -> igraph betweenness (cutoff 3km)")
    gg = ig.Graph(n=len(nodes), edges=elist, directed=False)
    eb = gg.edge_betweenness(weights=wts, cutoff=3000)
    betw = {}
    for (u, v), b in zip(edges, eb):
        betw[(u, v)] = b
        betw[(v, u)] = b
    return betw, Gu


def main():
    cells = pd.read_parquet(OUT / "cells.parquet")
    lats = cells["lat"].to_numpy()
    lons = cells["lon"].to_numpy()

    road_class = None
    betw_pct = None
    source = "osm"
    try:
        import osmnx as ox
        G = build_graph(cells)
        betw, _ = edge_betweenness(G)
        ne = ox.distance.nearest_edges(G, X=lons, Y=lats)   # list of (u,v,key)
        rc, bw = [], []
        for (u, v, k) in ne:
            try:
                hw = _hw(G[u][v][k].get("highway"))
            except Exception:
                hw = "unclassified"
            rc.append(hw)
            bw.append(betw.get((u, v), 0.0))
        road_class = pd.Series(rc, index=cells.index)
        b = pd.Series(bw, index=cells.index)
        betw_pct = b.rank(pct=True)                          # robust to skew
        print(f"  snapped {len(cells):,} cells to nearest road edge")
    except Exception as ex:
        source = "fallback-text"
        print(f"  [!] OSM unavailable ({type(ex).__name__}: {ex}); using address-text fallback")
        road_class = cells["location"].map(text_road_class)
        betw_pct = pd.Series(0.5, index=cells.index)         # neutral

    rc_w = road_class.map(lambda h: C.ROAD_CLASS_WEIGHT.get(h, C.ROAD_CLASS_DEFAULT))
    cells["road_class"] = road_class.values
    cells["roadclass_w"] = rc_w.values
    cells["betw_pct"] = betw_pct.values
    cells["criticality"] = (rc_w * (0.4 + 0.6 * betw_pct)).values
    cells["crit_source"] = source

    cells.to_parquet(OUT / "cells.parquet", index=False)
    print(f"\nwrote criticality into {OUT/'cells.parquet'} (source={source})")
    print("  road-class distribution of cells:")
    print(cells["road_class"].value_counts().head(10).to_string())
    print(f"  criticality range {cells['criticality'].min():.3f}..{cells['criticality'].max():.3f}")


if __name__ == "__main__":
    main()
