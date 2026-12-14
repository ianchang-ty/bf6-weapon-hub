"""Advantage-range profile: where is this weapon's *body* (stock build) strong?

For every weapon we compare its stock eTTK curve with the median curve of its
class.  The ratio ``median / own`` (>1 = faster than peers) raised to ``beta``
and multiplied by an engagement-distance prior gives a distance weight w(d).
Attachments are then judged by the eTTK they save where w(d) is large, so a
close-range gun is never "optimised" for 80 m.
"""
from __future__ import annotations

import math
from statistics import median
from typing import Dict, List, Sequence

DEFAULT_DISTS = [3, 6, 10, 15, 20, 25, 30, 40, 50, 60, 75, 90, 110, 130, 150]
DEFAULT_BANDS = [["近", 0, 15], ["中近", 15, 35], ["中", 35, 60], ["远", 60, 100], ["超远", 100, 1000]]


def bin_widths(dists: Sequence[float]) -> List[float]:
    out = []
    for i, d in enumerate(dists):
        lo = 0.0 if i == 0 else (dists[i - 1] + d) / 2
        hi = d + (d - lo) if i == len(dists) - 1 else (d + dists[i + 1]) / 2
        out.append(hi - lo)
    return out


def prior(dists: Sequence[float], cfg: Dict) -> List[float]:
    """Log-normal engagement-distance prior (configurable per game / map pool)."""
    p = (cfg or {}).get("range_prior", {})
    med = p.get("median_m", 28.0)
    sig = p.get("sigma", 0.85)
    floor = p.get("floor", 0.04)        # keep every distance slightly relevant
    w = bin_widths(dists)
    dens = []
    for d, bw in zip(dists, w):
        x = max(d, 0.5)
        f = math.exp(-((math.log(x) - math.log(med)) ** 2) / (2 * sig * sig)) / (x * sig * math.sqrt(2 * math.pi))
        dens.append(f * bw)
    s = sum(dens)
    dens = [v / s for v in dens]
    dens = [(1 - floor) * v + floor / len(dens) for v in dens]
    return dens


def class_median(curves: Dict[str, List[float]]) -> List[float]:
    keys = list(curves)
    n = len(curves[keys[0]])
    return [median(curves[k][i] for k in keys) for i in range(n)]


def weights(own: Sequence[float], ref: Sequence[float], pri: Sequence[float], beta: float = 4.0) -> List[float]:
    raw = []
    for o, r, p in zip(own, ref, pri):
        adv = (r / o) if o > 0 else 1.0
        raw.append(p * adv ** beta)
    s = sum(raw) or 1.0
    return [v / s for v in raw]


def summarize(dists: Sequence[float], w: Sequence[float], bands=None) -> Dict:
    bands = bands or DEFAULT_BANDS
    cum, lo, mid, hi = 0.0, None, None, None
    for d, v in zip(dists, w):
        cum += v
        if lo is None and cum >= 0.15:
            lo = d
        if mid is None and cum >= 0.5:
            mid = d
        if hi is None and cum >= 0.85:
            hi = d
    share = {}
    for name, a, b in bands:
        share[name] = round(sum(v for d, v in zip(dists, w) if a <= d < b), 3)
    best_band = max(share, key=share.get)
    return {"core": [lo, hi], "median": mid, "band_share": share, "best_band": best_band}
