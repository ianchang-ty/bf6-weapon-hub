"""Aggregate insights for the guide / landing page (game-agnostic, computed from results)."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean, median
from typing import Dict, List

AUTO = ("ar", "carbine", "smg", "lmg")
CLS_ORDER = ["ar", "carbine", "smg", "lmg", "dmr", "sniper", "shotgun", "sidearm"]


def _cls_sorted(keys):
    return sorted(keys, key=lambda c: CLS_ORDER.index(c) if c in CLS_ORDER else 99)


def budget_alloc(W: List[Dict]) -> List[Dict]:
    """Average points per slot in the best builds, per class (incl. reserved optics)."""
    by = defaultdict(list)
    for w in W:
        by[w["cls"]].append(w)
    out = []
    for c in _cls_sorted(by):
        ws = by[c]
        slots = defaultdict(float)
        for w in ws:
            for it in w["best"]["items"]:
                slots[it["slot_name"]] += it["cost"]
        n = len(ws)
        bud = mean(w["budget"] for w in ws)
        res = mean(w["reserved"] for w in ws)
        used = mean(w["best"]["cost"] for w in ws)
        parts = sorted(((k, v / n) for k, v in slots.items()), key=lambda t: -t[1])
        out.append({"cls": c, "cls_name": ws[0]["cls_name"], "n": n, "budget": bud, "reserved": res,
                    "parts": [(k, round(v, 1)) for k, v in parts], "unused": round(bud - res - used, 1)})
    return out


def attachment_types(W: List[Dict], k: int = 10) -> Dict:
    good, bad, free = defaultdict(list), defaultdict(list), Counter()
    has_free = 0
    for w in W:
        if w["cls"] not in AUTO:
            continue
        f = False
        for s in w["swaps"]:
            key = (s["slot_name"], s["type"] or s["name"])
            if s["kind"] == "buy" and s["yield"]:
                good[key].append(s["yield"])
            elif s["kind"] == "bad" and s["d_cost"] > 0:
                bad[key].append(s["d_ms"])
            elif s["kind"] == "free":
                free[key] += 1
                f = True
        has_free += f
    n_auto = sum(1 for w in W if w["cls"] in AUTO)
    top = sorted(((k_, mean(v), len(v)) for k_, v in good.items() if len(v) >= 4), key=lambda t: -t[1])[:k]
    worst = sorted(((k_, mean(v), len(v)) for k_, v in bad.items() if len(v) >= 4), key=lambda t: -t[1])[:6]
    return {"top": top, "worst": worst, "free": free.most_common(6), "has_free": has_free, "n_auto": n_auto}


def diminishing(W: List[Dict]) -> Dict:
    """Share of the full upgrade-path gain reached after spending a fraction of the *extra* points
    (points beyond the factory build).  Free swaps cost 0 and count from the start."""
    fr = (0.0, 0.25, 0.5, 0.75)
    acc = {f: [] for f in fr}
    for w in W:
        if w["cls"] not in AUTO or not w["path"]:
            continue
        total = sum(p["gain_ms"] for p in w["path"])
        extra_total = sum(max(p["d_cost"], 0) for p in w["path"])
        if total <= 0:
            continue
        for f in fr:
            spent, g = 0.0, 0.0
            for p in w["path"]:
                spent += max(p["d_cost"], 0)
                if spent <= f * extra_total + 1e-9:
                    g += p["gain_ms"]
                else:
                    break
            acc[f].append(g / total)
    return {f"{int(f * 100)}": round(100 * mean(v)) for f, v in acc.items() if v}


def mags(W: List[Dict]) -> Dict:
    bigger = smaller = same = 0
    compact_close = 0
    n = 0
    for w in W:
        if w["cls"] not in AUTO or not w.get("mags"):
            continue
        n += 1
        ch = next((m for m in w["mags"] if m["chosen"]), None)
        st = next((m for m in w["mags"] if m["stock"]), None)
        if ch and st:
            bigger += ch["mag"] > st["mag"]
            smaller += ch["mag"] < st["mag"]
            same += ch["mag"] == st["mag"]
        close = [m for m in w["mags"] if "近" in m["band_ms"]]
        if close:
            fastest = min(close, key=lambda m: m["band_ms"]["近"])
            compact_close += fastest["mag"] <= min(m["mag"] for m in w["mags"]) + 1
    return {"n": n, "bigger": bigger, "smaller": smaller, "same": same, "compact_close": compact_close}


def stability(W: List[Dict]) -> Dict:
    tot = st = 0
    for w in W:
        for it in w["best"]["items"]:
            if not it["stock"]:
                tot += 1
                st += it["stable"]
    return {"stable_pct": round(100 * st / tot) if tot else 0}


def class_rules(W: List[Dict]) -> List[Dict]:
    by = defaultdict(list)
    for w in W:
        by[w["cls"]].append(w)
    out = []
    for c in _cls_sorted(by):
        ws = by[c]
        bands = Counter(w["profile"]["best_band"] for w in ws)
        slot_mode = {}
        for w in ws:
            for it in w["best"]["items"]:
                slot_mode.setdefault(it["slot_name"], Counter())[it["type"] or it["name"]] += 1
        common = []
        for sn, cnt in slot_mode.items():
            t, k = cnt.most_common(1)[0]
            if k >= max(2, len(ws) // 3):
                common.append((sn, t, k))
        common.sort(key=lambda t: -t[2])
        cores = [w["profile"]["core"] for w in ws if w["profile"]["core"][0] is not None]
        core = [int(median(c[0] for c in cores)), int(median(c[1] for c in cores))] if cores else [None, None]
        out.append({"cls": c, "cls_name": ws[0]["cls_name"], "n": len(ws), "bands": bands.most_common(),
                    "core": core, "common": common[:5],
                    "top": [w["name"] for w in sorted(ws, key=lambda w: w["best"]["score"])[:3]]})
    return out


def fire_style(W: List[Dict], dists: List[float]) -> List[Dict]:
    """Per class: up to which distance hip-fire wins, and where tap/burst beats full-auto."""
    by = defaultdict(list)
    for w in W:
        if "hip" in w["best"]:
            by[w["cls"]].append(w)
    out = []
    for c in _cls_sorted(by):
        ws = by[c]
        hip_max = []
        for w in ws:
            hd = [d for d, h in zip(dists, w["best"]["hip"]) if h]
            hip_max.append(max(hd) if hd else 0)
        tap_from = []
        tap_iv = []
        for w in ws:
            cyc = w["best"].get("cycle") or 0
            t = [(d, iv) for d, iv in zip(dists, w["best"]["interval"]) if iv > cyc * 1.15]
            if t:
                tap_from.append(t[0][0])
                tap_iv.extend(iv for _, iv in t)
        out.append({"cls": c, "cls_name": ws[0]["cls_name"], "n": len(ws),
                    "hip_share": round(100 * sum(1 for h in hip_max if h > 0) / len(ws)),
                    "hip_max": int(median(hip_max)) if hip_max else 0,
                    "tap_share": round(100 * len(tap_from) / len(ws)),
                    "tap_from": int(median(tap_from)) if tap_from else None,
                    "tap_iv": round(median(tap_iv), 2) if tap_iv else None})
    return out


def build(res: Dict) -> Dict:
    W = res["weapons"]
    return {"alloc": budget_alloc(W), "types": attachment_types(W), "dim": diminishing(W), "mags": mags(W),
            "stab": stability(W), "rules": class_rules(W), "fire": fire_style(W, res["meta"]["distances"]),
            "gains": [w["best"]["gain_pct"] for w in W if w["cls"] in AUTO],
            "facts": res["meta"].get("facts", {})}
