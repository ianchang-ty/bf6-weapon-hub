"""Calibrate the combat model against a game's own accuracy stats.

Grid-searches the recoil re-centre time and bloom parameters so that the model's
hit-rate ranking (stock builds, 30 m, first 15 shots) matches the game's panel
"precision" / "control" values as closely as possible (Spearman correlation).

Usage:  python tools/calibrate.py [game] [snapshot]
Needs an adapter whose Stats.extra carries 'precision' and 'control' (BF6 does).
"""
import itertools
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8")

from lab import run  # noqa: E402
from lab.cli import cfg_for, snap_dir  # noqa: E402
from lab.core import combat  # noqa: E402

game = sys.argv[1] if len(sys.argv) > 1 else "bf6"
cfg = cfg_for(game)
snap = snap_dir(game, sys.argv[2] if len(sys.argv) > 2 else None)
ad = run._adapter(game, snap, cfg)
keys = [k for k in ad.keys() if ad.weapon(k).cls in ("ar", "carbine", "smg", "lmg")]
W = {k: ad.weapon(k) for k in keys}


def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i])
    r = [0] * len(v)
    for i, j in enumerate(o):
        r[j] = i
    return r


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    n = len(a)
    return 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))


def avg_p(k, P, d, n=15):
    st = ad.stats(k, run._stock_ids(W[k]))
    errs = combat._shot_errors(st, "auto", n, P, False)
    return sum(combat._p_hit(s, b, d, P["target_radius_m"]) for s, b in errs) / n


ref = {k: ad.stats(k, run._stock_ids(W[k])).extra for k in keys}
prec = [ref[k].get("precision") or 0 for k in keys]
ctl = [ref[k].get("control") or 0 for k in keys]
res = []
for lag, bs, cap in itertools.product([0.16, 0.2, 0.24, 0.3, 0.36], [0.05, 0.1, 0.2], [0.35, 0.6]):
    P = combat.params(cfg)
    P.update(lag_s=lag)
    ad.cfg.setdefault("adapter", {}).update(bloom_scale=bs, bloom_cap_deg=cap)
    acc = [avg_p(k, P, 30) for k in keys]
    acc60 = [avg_p(k, P, 60) for k in keys]
    res.append((spearman(acc, prec), spearman(acc, ctl), lag, bs, cap,
                round(sorted(acc)[len(acc) // 2], 2), round(sorted(acc60)[len(acc60) // 2], 2)))
res.sort(key=lambda r: -(r[0] + r[1]))
print(f"{len(keys)} automatic weapons")
for r in res[:10]:
    print("rho_precision=%.3f rho_control=%.3f lag_s=%s bloom_scale=%s bloom_cap=%s median_hit@30m=%s @60m=%s" % r)
