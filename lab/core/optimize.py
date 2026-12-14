"""Budget-constrained build search and swap-yield analysis (game-agnostic).

Outputs per weapon:
  * swap table   : every single-slot change from the stock build with
                   delta eTTK (ms), delta cost and yield (ms saved per cost unit)
  * best build   : additive k-best knapsack -> exact re-scoring -> local search
                   (single + paired slot moves)
  * contribution : what each part of the best build is worth (ms lost if
                   reverted to stock)
  * upgrade path : greedy highest-yield-first order from the stock build, i.e.
                   what to unlock / equip first while levelling
"""
from __future__ import annotations

import itertools
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .schema import Option, Weapon

Choice = Dict[str, Optional[str]]


class Scorer:
    """Caches weighted eTTK (ms, lower is better) for a weapon's builds."""

    def __init__(self, weapon: Weapon, score_ids: Callable[[List[str]], float]):
        self.weapon = weapon
        self._f = score_ids
        self.cache: Dict[Tuple, float] = {}
        self.fixed = list(weapon.extra.get("fixed_ids", []))
        self.cost = {o.id: o.cost for s in weapon.slots for o in s.options if o.id}

    def ids(self, ch: Choice) -> List[str]:
        return self.fixed + [v for v in ch.values() if v]

    def __call__(self, ch: Choice) -> float:
        key = tuple(sorted((k, v or "") for k, v in ch.items()))
        if key not in self.cache:
            self.cache[key] = self._f(self.ids(ch))
        return self.cache[key]

    def price(self, ch: Choice) -> float:
        return sum(self.cost.get(v, 0.0) for v in ch.values() if v)


def stock_choice(w: Weapon) -> Choice:
    st = set(w.stock)
    ch: Choice = {}
    for s in w.slots:
        hit = next((o.id for o in s.options if o.id in st), None)
        if hit is None and s.required:
            hit = min((o for o in s.options if o.id), key=lambda o: o.cost).id
        ch[s.id] = hit
    return ch


def _opt(w: Weapon, sid: str, oid: Optional[str]) -> Option:
    s = next(s for s in w.slots if s.id == sid)
    return next(o for o in s.options if o.id == oid)


def swap_table(w: Weapon, sc: Scorer, base: Choice) -> List[Dict]:
    b = sc(base)
    bc = sc.price(base)
    rows = []
    for s in w.slots:
        for o in s.options:
            if o.id == base[s.id]:
                continue
            if o.id is None and s.required:
                continue
            ch = dict(base)
            ch[s.id] = o.id
            dm = sc(ch) - b
            dc = sc.price(ch) - bc
            rows.append({
                "slot": s.id, "slot_name": s.name, "id": o.id, "name": o.name, "type": o.type,
                "cost": o.cost, "d_cost": dc, "d_ms": round(dm, 2),
                "yield": round(-dm / dc, 3) if dc > 0 else None,
                "kind": _kind(dm, dc),
            })
    rows.sort(key=lambda r: (r["d_ms"], r["cost"], str(r["id"])))
    return rows


def _kind(dm: float, dc: float) -> str:
    if dm < -0.5 and dc <= 0:
        return "free"          # faster and not more expensive
    if dm < -0.5:
        return "buy"           # faster, costs budget
    if dm > 0.5 and dc < 0:
        return "save"          # slower but frees budget
    if dm > 0.5:
        return "bad"
    return "neutral"


def _candidates(w: Weapon, singles: List[Dict], base: Choice, top: int = 6) -> Dict[str, List[Optional[str]]]:
    """Per slot: stock, empty, cheapest, best-by-delta and per-slot Pareto set."""
    out: Dict[str, List[Optional[str]]] = {}
    for s in w.slots:
        rows = [r for r in singles if r["slot"] == s.id]
        keep = {base[s.id]}
        if not s.required:
            keep.add(None)
        rows_sorted = sorted(rows, key=lambda r: r["d_ms"])
        for r in rows_sorted[:top]:
            keep.add(r["id"])
        # Pareto in (cost, d_ms)
        best_ms = float("inf")
        for r in sorted(rows, key=lambda r: (r["cost"], r["d_ms"])):
            if r["d_ms"] < best_ms - 0.25:
                keep.add(r["id"])
                best_ms = r["d_ms"]
        cost_of = {o.id: o.cost for o in s.options}
        valid = [k for k in keep if k is None or k in cost_of]
        # deterministic order: stock first, then cheaper, then id -> ties resolve the same way every run
        out[s.id] = sorted(valid, key=lambda k: (k != base[s.id], cost_of.get(k, 0.0), str(k)))
    return out


def _kbest_additive(w: Weapon, cands, delta, cost, budget: float, k: int = 30) -> List[Choice]:
    """k-best combinations under the additive approximation (DP over slots)."""
    states: List[Tuple[float, float, Choice]] = [(0.0, 0.0, {})]
    for s in w.slots:
        nxt = []
        for tot, c, ch in states:
            for oid in cands[s.id]:
                cc = c + cost(oid)
                if cc > budget + 1e-9:
                    continue
                d = dict(ch)
                d[s.id] = oid
                nxt.append((tot + delta(s.id, oid), cc, d))
        # keep the k best for every cost level to preserve diversity
        nxt.sort(key=lambda t: t[0])
        seen: Dict[float, int] = {}
        states = []
        for t in nxt:
            n = seen.get(t[1], 0)
            if n < k:
                states.append(t)
                seen[t[1]] = n + 1
        states = states[: k * 25]
    states.sort(key=lambda t: t[0])
    return [ch for _, _, ch in states[:k]]


def optimise(w: Weapon, sc: Scorer, budget: Optional[float] = None, pair_moves: bool = True,
             singles: Optional[List[Dict]] = None) -> Tuple[Choice, float]:
    base = stock_choice(w)
    budget = (w.budget - w.reserved) if budget is None else budget
    singles = singles if singles is not None else swap_table(w, sc, base)
    cands = _candidates(w, singles, base)
    dmap = {(r["slot"], r["id"]): r["d_ms"] for r in singles}
    delta = lambda sid, oid: 0.0 if oid == base[sid] else dmap.get((sid, oid), 0.0)
    cost = lambda oid: sc.cost.get(oid, 0.0) if oid else 0.0

    pool = _kbest_additive(w, cands, delta, cost, budget)
    if sc.price(base) <= budget:
        pool.append(dict(base))
    best, best_v = None, float("inf")
    for ch in pool:
        v = sc(ch)
        if v < best_v:
            best, best_v = ch, v
    if best is None:
        best, best_v = dict(base), sc(base)

    improved = True
    while improved:
        improved = False
        for s in w.slots:
            for oid in cands[s.id]:
                if oid == best[s.id]:
                    continue
                ch = dict(best)
                ch[s.id] = oid
                if sc.price(ch) > budget + 1e-9:
                    continue
                v = sc(ch)
                if v < best_v - 1e-6:
                    best, best_v, improved = ch, v, True
        if not improved and pair_moves:
            short = {sid: sorted(c, key=lambda o: delta(sid, o))[:4] for sid, c in cands.items()}
            for a, b in itertools.combinations([s.id for s in w.slots], 2):
                for oa in short[a]:
                    for ob in short[b]:
                        if oa == best[a] and ob == best[b]:
                            continue
                        ch = dict(best)
                        ch[a], ch[b] = oa, ob
                        if sc.price(ch) > budget + 1e-9:
                            continue
                        v = sc(ch)
                        if v < best_v - 1e-6:
                            best, best_v, improved = ch, v, True
    return best, best_v


def contribution(w: Weapon, sc: Scorer, best: Choice) -> List[Dict]:
    base = stock_choice(w)
    v0 = sc(best)
    out = []
    for s in w.slots:
        oid = best[s.id]
        if oid == base[s.id]:
            continue
        ch = dict(best)
        ch[s.id] = base[s.id]
        lost = sc(ch) - v0
        o = _opt(w, s.id, oid)
        out.append({"slot": s.id, "slot_name": s.name, "id": oid, "name": o.name if oid else "（空）",
                    "cost": o.cost if oid else 0, "ms": round(lost, 2),
                    "per_pt": round(lost / o.cost, 3) if oid and o.cost > 0 else None})
    out.sort(key=lambda r: -r["ms"])
    return out


def upgrade_path(w: Weapon, sc: Scorer, budget: Optional[float] = None, min_gain_ms: float = 1.0,
                 cands: Optional[Dict[str, List[Optional[str]]]] = None, max_steps: int = 14) -> List[Dict]:
    """Greedy: free wins first, then the highest ms-per-cost move that still fits."""
    budget = (w.budget - w.reserved) if budget is None else budget
    cur = stock_choice(w)
    cur_v = sc(cur)
    path = []
    for _ in range(max_steps):
        best_move, best_key = None, None
        for s in w.slots:
            opts = cands[s.id] if cands else [o.id for o in s.options]
            for oid in opts:
                if oid == cur[s.id] or (oid is None and s.required):
                    continue
                ch = dict(cur)
                ch[s.id] = oid
                price = sc.price(ch)
                if price > budget + 1e-9:
                    continue
                gain = cur_v - sc(ch)
                if gain < min_gain_ms:
                    continue
                dc = price - sc.price(cur)
                key = (1, gain) if dc <= 0 else (0, gain / dc)
                if best_key is None or key > best_key:
                    best_key, best_move = key, (s, oid, ch, gain, dc, price)
        if not best_move:
            break
        s, oid, ch, gain, dc, price = best_move
        o = _opt(w, s.id, oid)
        cur, cur_v = ch, cur_v - gain
        path.append({"slot": s.id, "slot_name": s.name, "id": oid, "name": o.name if oid else "（拆除）",
                     "cost": o.cost if oid else 0, "d_cost": dc, "gain_ms": round(gain, 2),
                     "yield": round(gain / dc, 3) if dc > 0 else None, "total_cost": price,
                     "score": round(cur_v, 1)})
    return path
