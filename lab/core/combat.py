"""Effective time-to-kill (eTTK) combat model.

The single currency of the engine: *expected milliseconds to kill one target
at distance d*, including aiming, bullet flight, misses caused by recoil /
spread / human aim error, and reloads.  Every attachment is valued by how many
milliseconds it removes at the distances where its weapon is strong.

Model (per shot i = 1, 2, ...):
  * systematic recoil (the predictable climb) is compensated by the player with
    skill ``k``; the residual of every earlier shot fades out linearly over
    ``lag_s`` seconds (the player re-centres), so drift is bounded and slower
    cadences reset it:  drift_i = (1-k) * a_sys * sum_m max(0, 1 - m*dt/lag)
  * random recoil (direction variation) adds a bounded random walk
  * dispersion (bloom) grows per shot up to a cap and recovers at slow cadence
  * automatics / semis may also be fired at a controlled cadence (tap / burst);
    the fastest of full-auto and the configured tap intervals is used
  * human aim error and optic sway add a constant term
  * shot error is treated as a 2D Gaussian with an offset; the hit chance on a
    circular target of radius R uses the equivalent variance  s^2 + b^2/2
  * expected shots for BTK hits come from an exact DP over the magazine; not
    finishing within one magazine costs a reload and a restart

All tunables live in the game config (``combat`` section) so other games can be
calibrated without touching code.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Sequence

from .schema import Stats

EPS = 1e-9

DEFAULTS = {
    "skill": 0.6,              # fraction of systematic recoil the player compensates
    "lag_s": 0.3,              # time to fully re-centre recoil drift (linear fade)
    "aim_error_deg": 0.10,     # human aim jitter (per-axis sigma)
    "target_radius_m": 0.25,   # upper-torso target radius
    "head_share": 0.0,         # fraction of hits that land on the head
    "hip_max_m": 12.0,         # beyond this, hip-fire is never chosen
    "sprint_share_close": 0.35,  # share of fights started from sprint at 0 m
    "sprint_share_decay_m": 20.0,
    "max_ettk_ms": 4000.0,     # cap so hopeless distances do not dominate
    "tap_intervals_s": [0.12, 0.18, 0.26],  # controlled cadences tried for automatics
    "sway_weight": 0.2,        # how much optic sway scales aim error (adapters may override per class)
    # enemies engaged per magazine, by distance: close fights are short, mid/long fights are sustained
    "targets_per_mag": [[0, 1.3], [20, 1.6], [40, 2.2], [75, 2.8]],
    # weight of ADS time by distance (at range you are usually already aiming)
    "ads_weight": [[0, 1.0], [25, 0.85], [50, 0.6], [90, 0.45]],
}


def interp(curve: Sequence[Sequence[float]], x: float) -> float:
    if not curve:
        return 0.0
    if x <= curve[0][0]:
        return curve[0][1]
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x0 <= x < x1:
            return y1 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return curve[-1][1]


def btk(stats: Stats, d: float, head_share: float = 0.0) -> int:
    m = stats.mult.get("upper_torso", 1.0) * (1 - head_share) + stats.mult.get("head", 1.0) * head_share
    per = interp(stats.dmg, d) * stats.pellets * m
    if per <= 0:
        return 99
    return max(1, math.ceil(100.0 / per - EPS))


def _p_hit(sigma_deg: float, bias_deg: float, d: float, radius: float) -> float:
    var = sigma_deg * sigma_deg + 0.5 * bias_deg * bias_deg
    if var <= 0:
        return 1.0
    s = d * math.tan(math.radians(math.sqrt(var)))
    if s <= 1e-9:
        return 1.0
    return 1.0 - math.exp(-(radius * radius) / (2 * s * s))


def _shot_errors(stats: Stats, fire: str, n: int, P: Dict, hip: bool, interval: float = None):
    """Per-shot (sigma, bias) in degrees for shots 1..n fired every ``interval`` seconds."""
    a = stats.kick_deg
    half = math.radians(stats.kick_var_deg) / 2
    sinc = math.sin(half) / half if half > 1e-9 else 1.0
    a_sys = a * sinc
    rand_var = a * a * max(0.0, 1 - sinc * sinc) / 2       # per-axis variance per shot
    cyc = stats.cycle_s
    dt = max(interval or cyc, cyc)
    lag = 0.0 if fire in ("bolt", "pump") else P["lag_s"]
    # weights of previous shots whose recoil is not yet re-centred (linear fade over lag_s)
    fade = []
    m = 1
    while lag > 0 and m * dt < lag:
        fade.append(1 - m * dt / lag)
        m += 1
    base_aim = P["aim_error_deg"] * max(0.2, 1 + stats.extra.get("sway_weight", P["sway_weight"]) * (stats.sway - 1))
    cone = (stats.spread_hip_deg if hip else stats.spread_ads_deg) / 2
    cap = stats.extra.get("bloom_cap_deg", 10 * stats.bloom_deg)
    bloom_step = stats.bloom_deg * cyc / dt                # slower cadence lets bloom recover
    out = []
    for i in range(1, n + 1):
        prev = fade[: i - 1]
        j = sum(prev)
        j2 = sum(x * x for x in prev)
        bloom = min(bloom_step * (i - 1), cap) if fire not in ("bolt", "pump") else 0.0
        sigma = math.sqrt(base_aim ** 2 + cone ** 2 + bloom ** 2 + rand_var * j2)
        bias = (1 - P["skill"]) * a_sys * j
        out.append((sigma, bias))
    return out


def _expected_shots(ps: List[float], need: int, mag: int, reload_shots: float) -> float:
    """Expected index of the shot that lands the ``need``-th hit."""
    state = [0.0] * need
    state[0] = 1.0
    e_within = 0.0
    done = 0.0
    for i, p in enumerate(ps, start=1):
        fin = state[need - 1] * p
        e_within += i * fin
        done += fin
        for h in range(need - 1, 0, -1):
            state[h] = state[h] * (1 - p) + state[h - 1] * p
        state[0] *= (1 - p)
        if 1 - done < 1e-5:
            break
    q = max(0.0, 1 - done)
    if q >= 0.999:
        return float("inf")
    return (e_within + q * (mag + reload_shots)) / (1 - q)


@dataclass
class Point:
    d: float
    ms: float
    btk: int
    shots: float
    hip: bool
    interval: float = 0.0       # chosen time between shots (s); > cycle means tap / burst fire


def _curve_val(v, d: float) -> float:
    """A parameter may be a constant or a distance curve [[d, value], ...]."""
    if isinstance(v, (int, float)):
        return float(v)
    return interp(v, d)


def ettk_point(stats: Stats, fire: str, d: float, P: Dict, _cache: Dict = None) -> Point:
    need = btk(stats, d, P["head_share"])
    # one magazine is shared by several targets; at mid / long range fights are
    # sustained (no quick target switching) so capacity matters more there
    full_mag = max(1, int(stats.mag))
    mag = max(1, int(full_mag / max(_curve_val(P["targets_per_mag"], d), 1.0)))
    # ADS time matters less at range: you are usually already aiming down a lane
    ads = stats.ads_s * _curve_val(P["ads_weight"], d)
    cyc = stats.cycle_s
    flight = d / max(stats.v0, 1.0)
    sprint = P["sprint_share_close"] * math.exp(-d / P["sprint_share_decay_m"]) * stats.sprint_to_fire_s
    best = None
    modes = [False] + ([True] if stats.hip_ok and d <= P["hip_max_m"] else [])
    cache = _cache if _cache is not None else {}
    taps = [cyc]
    if fire in ("auto", "burst", "semi") and stats.pellets == 1:
        taps += [t for t in P.get("tap_intervals_s", ()) if t > cyc * 1.15]
    for hip, dt in [(h, t) for h in modes for t in (taps if not h else [cyc])]:
        ck = (hip, round(dt, 4))
        if ck not in cache:
            cache[ck] = _shot_errors(stats, fire, full_mag, P, hip, dt)
        errs = cache[ck][:mag]
        if stats.pellets > 1:
            # shotgun: expected damage per trigger pull
            pc = stats.pellet_spread_deg / 2
            m = stats.mult.get("upper_torso", 1.0)
            dmg = interp(stats.dmg, d) * m
            per_shot = []
            for s, b in errs:
                p = _p_hit(math.sqrt(s * s + pc * pc), b, d, P["target_radius_m"])
                per_shot.append(stats.pellets * p * dmg)
            acc, shots = 0.0, None
            for i, v in enumerate(per_shot, start=1):
                acc += v
                if acc >= 100 - EPS:
                    shots = float(i)
                    break
            if shots is None:
                shots = float("inf")
        else:
            ps = [_p_hit(s, b, d, P["target_radius_m"]) for s, b in errs]
            shots = _expected_shots(ps, need, mag, stats.reload_s / dt)
        t0 = (0.0 if hip else ads) + sprint
        ms = (t0 + flight + max(shots - 1, 0) * dt) * 1000 if math.isfinite(shots) else P["max_ettk_ms"]
        ms = min(ms, P["max_ettk_ms"])
        pt = Point(d, ms, need, shots, hip, dt)
        if best is None or pt.ms < best.ms:
            best = pt
    return best


def ettk_curve(stats: Stats, fire: str, dists: Sequence[float], P: Dict) -> List[Point]:
    cache: Dict = {}
    return [ettk_point(stats, fire, d, P, cache) for d in dists]


def params(cfg: Dict) -> Dict:
    P = dict(DEFAULTS)
    P.update((cfg or {}).get("combat", {}))
    return P
