"""
Stage 2 — Hotspots: H3 aggregation + Empirical-Bayes occurrence + Gi* significance.

Why this and not a heatmap:
  * Empirical-Bayes Gamma-Poisson shrinks tiny-sample cells toward the city
    baseline, so a single fluke ticket can't masquerade as a hotspot.
  * Significance = Getis-Ord Gi* (spatial clustering, FDR-controlled) OR EB
    exceedance P(rate > baseline) > 0.95. The OR matters: Gi* finds clustered
    zones but misses isolated single-cell point hotspots; EB exceedance catches
    those. Together they answer "is this a real, defensible hotspot?"

Run:  .venv/bin/python -m pipeline.hotspots
"""
import json
import io
import warnings
import contextlib
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats
import h3

warnings.filterwarnings("ignore")

from pipeline import config as C

OUT = Path("artifacts")


def empirical_bayes(counts: np.ndarray):
    """Gamma-Poisson EB via method of moments. Returns (eb_rate, exceedance, prior)."""
    m = counts.mean()
    v = counts.var(ddof=1)
    if v > m:                      # overdispersed (always true here) -> real prior
        beta = m / (v - m)
        alpha = m * beta
    else:                          # degenerate fallback: weak shrinkage
        alpha, beta = m * 1e6, 1e6
    a_post = alpha + counts        # posterior shape per cell
    b_post = beta + 1.0            # posterior rate (exposure = 1 period)
    eb_rate = a_post / b_post
    # P(lambda_i > city mean m): survival fn of posterior Gamma at m
    exceedance = stats.gamma.sf(m, a=a_post, scale=1.0 / b_post)
    return eb_rate, exceedance, (alpha, beta, m)


def getis_ord(df: pd.DataFrame):
    """Gi* z-scores + FDR-significant hotspot flag, using H3 ring-1 adjacency."""
    try:
        from libpysal.weights import W
        from esda.getisord import G_Local
    except Exception as e:
        print("  [Gi*] libpysal/esda unavailable, skipping:", e)
        return np.zeros(len(df)), np.ones(len(df)), np.zeros(len(df), bool)

    cells = df["cell"].tolist()
    cellset = set(cells)
    idx = {c: i for i, c in enumerate(cells)}
    neighbors, weights = {}, {}
    for c in cells:
        nb = [n for n in h3.grid_disk(c, 1) if n != c and n in cellset]
        neighbors[idx[c]] = [idx[n] for n in nb]
        weights[idx[c]] = [1.0] * len(nb)
    y = df["n"].to_numpy(float)
    # libpysal/esda emit per-island stdout noise + benign divide warnings; mute them
    with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        w = W(neighbors, weights, silence_warnings=True)
        w.transform = "r"
        g = G_Local(y, w, star=True, seed=42)     # analytical inference
    z = np.nan_to_num(g.Zs)
    # one-sided (hot) p-values from z, then Benjamini-Hochberg FDR
    p_hot = stats.norm.sf(z)
    order = np.argsort(p_hot)
    n = len(p_hot)
    ranked = p_hot[order]
    thresh = (np.arange(1, n + 1) / n) * C.GISTAR_FDR_Q
    passed = ranked <= thresh
    cutoff = np.where(passed)[0].max() + 1 if passed.any() else 0
    sig = np.zeros(n, bool)
    if cutoff > 0:
        sig[order[:cutoff]] = True
    sig = sig & (z > 0)
    return z, p_hot, sig


def monthly_trend(g: pd.DataFrame, months: list[str]) -> float:
    """Normalized slope of monthly counts in [-1,1]-ish (per-cell, robust to scale)."""
    counts = g["month"].value_counts().reindex(months, fill_value=0).to_numpy(float)
    if counts.sum() < 4 or len(months) < 2:
        return 0.0
    x = np.arange(len(counts))
    slope = np.polyfit(x, counts, 1)[0]
    return float(slope / (counts.mean() + 1e-9))


def main():
    df = pd.read_parquet(OUT / "clean.parquet")
    df["subtypes"] = df["subtypes"].map(json.loads)
    print(f"loaded {len(df):,} tickets")

    df["cell"] = [h3.latlng_to_cell(lat, lon, C.H3_RES)
                  for lat, lon in zip(df["lat"], df["lon"])]
    months = sorted(df["month"].dropna().unique().tolist())
    n_months = len(months)
    print(f"  {df['cell'].nunique():,} occupied H3 r{C.H3_RES} cells; {n_months} months")

    g = df.groupby("cell")
    agg = g.agg(
        n=("id", "size"),
        n_validated=("validated", "sum"),
        n_approved=("approved", "sum"),
        mean_kappa=("kappa", "mean"),
        mean_pcu=("pcu", "mean"),
        sum_bu=("block_unit", "sum"),
        mean_bu=("block_unit", "mean"),
        n_safety=("is_safety", "sum"),
        safety_sum=("safety_w", "sum"),
        months_active=("month", "nunique"),
    )
    agg["approval_rate"] = (agg["n_approved"] / agg["n_validated"].replace(0, np.nan)).fillna(0.0)
    agg["safety_share"] = agg["n_safety"] / agg["n"]
    agg["heavy_share"] = g.apply(lambda x: (x["pcu"] >= 2).mean(), include_groups=False)
    agg["tw_share"] = g.apply(lambda x: (x["pcu"] <= 0.5).mean(), include_groups=False)

    # centroids
    cents = {c: h3.cell_to_latlng(c) for c in agg.index}
    agg["lat"] = [cents[c][0] for c in agg.index]
    agg["lon"] = [cents[c][1] for c in agg.index]

    # representative name + police station (mode)
    def mode_or(s):
        m = s.mode()
        return m.iloc[0] if len(m) else None
    agg["location"] = g["location"].apply(mode_or)
    agg["police_station"] = g["police_station"].apply(mode_or)

    # dominant subtype (exploded)
    ex = df[["cell", "subtypes"]].explode("subtypes")
    ex = ex[ex["subtypes"].map(lambda s: C.CONGESTION_KAPPA.get(s, 0) > 0)]
    dom = ex.groupby("cell")["subtypes"].agg(mode_or)
    agg["dominant_subtype"] = dom

    # monthly trend per cell
    agg["trend_slope"] = g.apply(lambda x: monthly_trend(x, months), include_groups=False)
    agg["trend"] = pd.cut(agg["trend_slope"], [-np.inf, -0.05, 0.05, np.inf],
                          labels=["down", "flat", "up"]).astype(str)

    agg = agg.reset_index()

    # --- Empirical-Bayes occurrence ---
    eb_rate, exceedance, prior = empirical_bayes(agg["n"].to_numpy(float))
    agg["eb_rate"] = eb_rate
    agg["eb_exceedance"] = exceedance
    print(f"  EB prior: alpha={prior[0]:.3f} beta={prior[1]:.3f} city-mean={prior[2]:.2f}/cell")

    # --- Getis-Ord Gi* ---
    z, p_hot, gi_sig = getis_ord(agg)
    agg["gi_z"] = z
    agg["gi_p"] = p_hot
    agg["gi_sig"] = gi_sig

    # significant hotspot = clustered (Gi*) OR isolated point exceedance
    agg["sig"] = agg["gi_sig"] | (agg["eb_exceedance"] > C.EB_SIG_THRESHOLD)

    agg.to_parquet(OUT / "cells.parquet", index=False)
    print(f"\nwrote {OUT/'cells.parquet'}  ({len(agg):,} cells)")
    print(f"  significant hotspots: {int(agg['sig'].sum()):,} "
          f"(Gi* {int(agg['gi_sig'].sum()):,} | EB-exceedance {int((agg['eb_exceedance']>C.EB_SIG_THRESHOLD).sum()):,})")
    print(f"  cells >=5.92/6 mo persistent among top-200 by n: ", end="")
    top200 = agg.nlargest(200, "n")
    print(f"{top200['months_active'].mean():.2f} avg months active")


if __name__ == "__main__":
    main()
