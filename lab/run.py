"""Pipeline: snapshot -> per-weapon profile, swap yields, best build, upgrade path."""
from __future__ import annotations

import concurrent.futures as cf
import os
from typing import Dict, List

from .core import combat, optimize, profile
from .core.schema import Weapon

_W = {}   # per-process adapter cache


def _adapter(game: str, snap: str, cfg: Dict):
    key = (game, snap)
    if key not in _W:
        from .adapters import get
        _W[key] = get(game, cfg)(snap, cfg)
    return _W[key]


def _curve(ad, w: Weapon, ids: List[str], dists, P) -> List[combat.Point]:
    st = ad.stats(w.key, ids)
    return combat.ettk_curve(st, ad.fire_mode(w.key, ids), dists, P)


def _stock_ids(w: Weapon, ch=None) -> List[str]:
    ch = ch or optimize.stock_choice(w)
    return list(w.extra.get("fixed_ids", [])) + [v for v in ch.values() if v]


def _level_filter(w: Weapon, level):
    """Drop options not yet unlocked at ``level`` (only when the game exposes unlock levels)."""
    if level is None:
        return w
    for s in w.slots:
        s.options = [o for o in s.options if o.stock or o.unlock is None or o.unlock <= level]
    return w


def _stock_job(args):
    game, snap, cfg, key = args
    ad = _adapter(game, snap, cfg)
    w = ad.weapon(key)
    P = combat.params(cfg)
    dists = cfg.get("distances", profile.DEFAULT_DISTS)
    pts = _curve(ad, w, _stock_ids(w), dists, P)
    return key, w.cls, [p.ms for p in pts]


def _weapon_job(args):
    game, snap, cfg, key, wts = args
    ad = _adapter(game, snap, cfg)
    w = _level_filter(ad.weapon(key), cfg.get("player_level"))
    dists = cfg.get("distances", profile.DEFAULT_DISTS)
    P = combat.params(cfg)

    def make_scorer(PP, ww=None):
        ww = wts if ww is None else ww

        def f(ids):
            pts = combat.ettk_curve(ad.stats(key, ids), ad.fire_mode(key, ids), dists, PP)
            return sum(wi * p.ms for wi, p in zip(ww, pts) if wi > 0)
        return optimize.Scorer(w, f)

    sc = make_scorer(P)
    base = optimize.stock_choice(w)
    swaps = optimize.swap_table(w, sc, base)
    best, best_v = optimize.optimise(w, sc, singles=swaps)
    cands = optimize._candidates(w, swaps, base, top=8)
    path = optimize.upgrade_path(w, sc, cands=cands)
    contrib = optimize.contribution(w, sc, best)

    # sensitivity over player skill
    variants = {}
    for sk in cfg.get("sensitivity", {}).get("skill", [0.35, 0.85]):
        PP = dict(P, skill=sk)
        s2 = make_scorer(PP)
        b2, v2 = optimize.optimise(w, s2, pair_moves=False)
        variants[str(sk)] = {k: v for k, v in b2.items()}
    stable = {}
    for sid, oid in best.items():
        stable[sid] = all(v.get(sid) == oid for v in variants.values())

    names = {o.id: (s.name, o.name, o.cost, o.type) for s in w.slots for o in s.options if o.id}
    fixed_names = []
    rw = ad.raw[key]
    for s in rw["slots"]:
        for o in s["opts"]:
            if o["id"] in w.extra.get("fixed_ids", []):
                fixed_names.append({"slot": s["id"], "name": o["cn"], "cost": o["cost"]})

    def items(ch):
        out = []
        for s in w.slots:
            oid = ch[s.id]
            if oid:
                sn, on, c, t = names[oid]
                out.append({"slot": s.id, "slot_name": sn, "id": oid, "name": on, "cost": c, "type": t,
                            "stock": oid in w.stock, "stable": stable.get(s.id, False)})
        return out

    stock_pts = _curve(ad, w, _stock_ids(w), dists, P)
    mags = _mag_compare(ad, w, sc, best, dists, P, cfg)
    best_pts = _curve(ad, w, _stock_ids(w, best), dists, P)
    st0 = ad.stats(key, _stock_ids(w))
    st1 = ad.stats(key, _stock_ids(w, best))
    stock_v = sc(base)
    qual = sorted({o.name for s in w.slots for o in s.options if o.name in getattr(ad, "QUALITATIVE", set())})

    # playstyle builds: the same weapon optimised for one distance band only
    pri = profile.prior(dists, cfg)
    bands = {b[0]: b for b in cfg.get("bands", profile.DEFAULT_BANDS)}
    roles = []
    for rname, rbands in cfg.get("roles", []):
        mask = [p if any(bands[b][1] <= d < bands[b][2] for b in rbands if b in bands) else 0.0
                for d, p in zip(dists, pri)]
        s = sum(mask)
        if s <= 0:
            continue
        sr = make_scorer(P, [m / s for m in mask])
        br, vr = optimize.optimise(w, sr, pair_moves=False)
        v0 = sr(base)
        roles.append({"name": rname, "bands": rbands, "score": round(vr, 1), "stock_score": round(v0, 1),
                      "gain_pct": round(100 * (v0 - vr) / v0, 1) if v0 else 0,
                      "cost": sr.price(br), "items": items(br), "same_as_best": br == best})
    return {
        "key": key, "name": w.name, "cls": w.cls, "cls_name": w.cls_name, "fire": w.fire,
        "budget": w.budget, "reserved": w.reserved, "fixed": fixed_names,
        "weights": [round(x, 4) for x in wts],
        "stock": {"score": round(stock_v, 1), "cost": sc.price(base), "items": items(base),
                  "curve": [round(p.ms) for p in stock_pts], "btk": [p.btk for p in stock_pts],
                  "stats": _summ(st0)},
        "best": {"score": round(best_v, 1), "cost": sc.price(best), "items": items(best),
                 "curve": [round(p.ms) for p in best_pts], "btk": [p.btk for p in best_pts],
                 "hip": [1 if p.hip else 0 for p in best_pts],
                 "interval": [round(p.interval, 3) for p in best_pts],
                 "cycle": round(st1.cycle_s, 4),
                 "stats": _summ(st1),
                 "gain_ms": round(stock_v - best_v, 1),
                 "gain_pct": round(100 * (stock_v - best_v) / stock_v, 1) if stock_v else 0},
        "swaps": swaps, "contribution": contrib, "path": path, "mags": mags,
        "variants": variants, "qualitative": qual, "roles": roles,
    }


def _mag_compare(ad, w: Weapon, sc, best, dists, P, cfg) -> List[Dict]:
    """Every magazine on top of the best build: capacity vs handling, per distance band."""
    slot = next((s for s in w.slots if s.id == cfg.get("mag_slot", "magazine")), None)
    if not slot:
        return []
    pri = profile.prior(dists, cfg)
    bands = cfg.get("bands", profile.DEFAULT_BANDS)
    lim = cfg.get("mag_penalty_limits", {"ads_s": 0.05, "reload_ratio": 1.25})
    budget = w.budget - w.reserved
    stock_mag = optimize.stock_choice(w)[slot.id]
    rows, ref = [], None
    for o in slot.options:
        if not o.id:
            continue
        ch = dict(best)
        ch[slot.id] = o.id
        ids = _stock_ids(w, ch)
        st = ad.stats(w.key, ids)
        pts = combat.ettk_curve(st, ad.fire_mode(w.key, ids), dists, P)
        band_ms = {}
        for name, a, b in bands:
            sel = [(p.ms, q) for d, p, q in zip(dists, pts, pri) if a <= d < b]
            if sel:
                band_ms[name] = round(sum(m * q for m, q in sel) / sum(q for _, q in sel))
        row = {"id": o.id, "name": o.name, "cost": o.cost, "mag": st.mag, "ads": round(st.ads_s, 3),
               "reload": round(st.reload_s, 2), "band_ms": band_ms, "score": round(sc(ch), 1),
               "fits": sc.price(ch) <= budget + 1e-9, "chosen": o.id == best[slot.id], "stock": o.id == stock_mag}
        rows.append(row)
        if o.id == stock_mag:
            ref = row
    ref = ref or rows[0] if rows else None
    for r in rows:
        heavy = ref and (r["ads"] - ref["ads"] > lim["ads_s"] + 1e-9 or
                         r["reload"] > ref["reload"] * lim["reload_ratio"] + 1e-9)
        r["heavy"] = bool(heavy)
    rows.sort(key=lambda r: r["mag"])
    return rows


def _summ(st) -> Dict:
    e = st.extra
    r = lambda v, n=0: None if v is None else round(v, n)
    return {"rpm": r(st.rpm), "mag": st.mag, "v0": r(st.v0), "ads": r(st.ads_s, 3),
            "kick": r(st.kick_deg, 3), "kick_var": r(st.kick_var_deg, 1),
            "control": r(e.get("control")), "precision": r(e.get("precision")),
            "hipfire": r(e.get("hipfire")), "mobility": r(e.get("mobility"))}


def run(game: str, snap: str, cfg: Dict, workers: int = 0, only: List[str] = None) -> Dict:
    ad = _adapter(game, snap, cfg)
    keys = only or ad.keys()
    dists = cfg.get("distances", profile.DEFAULT_DISTS)
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    pri = profile.prior(dists, cfg)
    beta = cfg.get("profile", {}).get("beta", 4.0)

    with cf.ProcessPoolExecutor(workers) as ex:
        stock = list(ex.map(_stock_job, [(game, snap, cfg, k) for k in ad.keys()]))
    by_cls: Dict[str, Dict[str, List[float]]] = {}
    for k, c, curve in stock:
        by_cls.setdefault(c, {})[k] = curve
    groups = cfg.get("profile", {}).get("peer_groups", {})
    ref = {}
    for c in by_cls:
        peers = {}
        for g in groups.get(c, [c]):
            peers.update(by_cls.get(g, {}))
        ref[c] = profile.class_median(peers)
    wts = {k: profile.weights(curve, ref[c], pri, beta) for k, c, curve in stock}

    with cf.ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_weapon_job, [(game, snap, cfg, k, wts[k]) for k in keys]))
    bands = cfg.get("bands", profile.DEFAULT_BANDS)
    for r in res:
        r["profile"] = profile.summarize(dists, r["weights"], bands)
    return {"meta": dict(ad.meta, game=game, distances=dists, prior=[round(x, 4) for x in pri],
                         bands=bands, combat=combat.params(cfg),
                         facts=ad.facts() if hasattr(ad, "facts") else {}),
            "class_ref": {c: [round(x) for x in v] for c, v in ref.items()},
            "weapons": res}
