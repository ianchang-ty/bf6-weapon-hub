"""Battlefield 6 adapter: BF6 Tracker export -> generic Weapon / Stats."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import urllib.request
from typing import Dict, List, Optional, Tuple

from ...core.schema import Option, Slot, Stats, Weapon
from . import gunsmith as G

GAME_ID = "bf6"
SOURCE = "https://battlefield6tracker.com"
REQUIRED = {"barrel", "magazine", "ammo"}
FIXED_SLOTS = {"sight"}                      # optics are personal preference: keep stock, reserve cost
QUALITATIVE = {"DLC 枪栓", "测距仪", "防眩光涂层", "扩口弹匣井"}
NOT_MODELLED = {"测距仪", "防眩光涂层"}
SLOT_CN = {
    "muzzle": "枪口", "barrel": "枪管", "rightrail": "右导轨", "leftrail": "左导轨",
    "bottomrail": "下挂", "toprail": "上导轨", "sight": "瞄具",
    "secondarysight": "副瞄具", "magazine": "弹匣", "ammo": "弹药", "ergonomic": "人体工学",
}
FIRE = {"全自动": "auto", "半自动": "semi", "点射": "burst"}


# --------------------------------------------------------------------------- fetch
def fetch(dest_root: str) -> str:
    """Download the current export into ``dest_root/<build>/``; returns that dir."""
    ua = {"User-Agent": "Mozilla/5.0 (fps-loadout-lab; personal research)"}

    def get(url: str) -> bytes:
        return urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=30).read()

    idx_raw = get(f"{SOURCE}/data/weapons/index.json")
    idx = json.loads(idx_raw)
    out = os.path.join(dest_root, idx["build"])
    os.makedirs(os.path.join(out, "w"), exist_ok=True)
    open(os.path.join(out, "index.json"), "wb").write(idx_raw)
    v = idx["v"]
    open(os.path.join(out, "tables.json"), "wb").write(get(f"{SOURCE}/data/weapons/tables.json?v={v}"))

    def one(k: str) -> Tuple[str, int]:
        p = os.path.join(out, "w", f"{k}.json")
        if os.path.exists(p) and os.path.getsize(p) > 1000:
            return k, 0
        data = get(f"{SOURCE}/data/weapons/w/{k}.json?v={v}")
        open(p, "wb").write(data)
        return k, len(data)

    with cf.ThreadPoolExecutor(4) as ex:            # be polite to the source
        list(ex.map(one, [w["key"] for w in idx["weapons"]]))
    return out


# --------------------------------------------------------------------------- load
class BF6:
    game_id = GAME_ID
    QUALITATIVE = NOT_MODELLED

    def __init__(self, snapshot_dir: str, cfg: Dict):
        self.snap = snapshot_dir
        self.cfg = cfg
        G.use(snapshot_dir)
        self.meta = {"date": G.INDEX["date"], "build": G.INDEX["build"], "source": SOURCE}
        self.raw: Dict[str, Dict] = {}

    def keys(self) -> List[str]:
        return [w["key"] for w in G.INDEX["weapons"] if w.get("clsId") != "pickup"]

    def weapon(self, key: str) -> Weapon:
        rw = self.raw.get(key) or G.load(key)
        self.raw[key] = rw
        stock = list(rw.get("default_build") or [])
        sset = set(stock)
        slots, fixed, reserved, notes = [], [], 0.0, []
        sniper = rw["clsId"] == "sniper"
        for s in rw.get("slots", []):
            sid = s["id"]
            if sid in FIXED_SLOTS:
                st = next((o for o in s["opts"] if o["id"] in sset), None)
                if st:
                    fixed.append(st["id"])
                reserved += st["cost"] if st else 10
                continue
            if sid == "secondarysight" and not sniper:
                st = next((o for o in s["opts"] if o["id"] in sset), None)
                if st:
                    fixed.append(st["id"])
                    reserved += st["cost"]
                continue
            opts, seen = [], {}
            for o in s["opts"]:
                cn = (o.get("cn") or "").strip()
                if not cn or (o["cost"] <= 0 and o["id"] not in sset):
                    continue
                mods = rw["mods"].get(o["id"]) or []
                ammo = (rw.get("ammo") or {}).get(o["id"]) or {}
                qual = cn if cn in QUALITATIVE else ""
                if not mods and not ammo and not qual and o["id"] not in sset:
                    continue
                sig = json.dumps({"m": mods, "a": ammo, "q": qual}, sort_keys=True, ensure_ascii=False)
                if sig in seen:            # identical effect: keep the cheaper / stock one
                    prev = seen[sig]
                    if o["cost"] < prev.cost or (o["cost"] == prev.cost and o["id"] in sset):
                        opts[opts.index(prev)] = seen[sig] = self._opt(o, sset)
                    continue
                seen[sig] = self._opt(o, sset)
                opts.append(seen[sig])
            if sid not in REQUIRED:
                opts.append(Option(None, "（空）", 0.0))
            slots.append(Slot(sid, SLOT_CN.get(sid, sid), opts, required=sid in REQUIRED))
        fire = "bolt" if rw.get("bolt") else FIRE.get(rw.get("fire"), "auto")
        if rw["clsId"] == "shotgun" and fire == "semi" and (rw.get("rof") or 999) < 120:
            fire = "pump"
        return Weapon(
            key=key, name=rw["name"], cls=rw["clsId"], cls_name=rw["cls"],
            budget=float(rw.get("budget", 100)), reserved=reserved, slots=slots, stock=stock, fire=fire,
            extra={"fixed_ids": fixed, "notes": notes, "en": rw.get("en")},
        )

    @staticmethod
    def _opt(o: Dict, sset) -> Option:
        return Option(o["id"], o["cn"].strip(), float(o["cost"]), None, o.get("type", ""), o["id"] in sset)

    # ----------------------------------------------------------------------- evaluate
    def stats(self, key: str, ids: List[str]) -> Stats:
        rw = self.raw[key]
        o = G.compute(rw, ids)
        c = self.cfg.get("adapter", {})
        names = {p["id"]: (p.get("cn") or "").strip() for s in rw["slots"] for p in s["opts"]}
        cns = {names.get(i, "") for i in ids}
        fire = "bolt" if rw.get("bolt") else FIRE.get(o["fire"], "auto")
        rpm = o["rpm"]
        reload_s = o["reloadTac"] or o["reloadEmpty"] or 2.5
        extra = {"bloom_cap_deg": c.get("bloom_cap_deg", 1.2), "control": o["control"],
                 "precision": o["precision"], "hipfire": o["hipfire"], "mobility": o["mobility"]}
        sw = c.get("sway_weight_by_class", {}).get(rw["clsId"])
        if sw is not None:
            extra["sway_weight"] = sw
        if fire == "bolt" and "DLC 枪栓" not in cns:
            # without the straight-pull bolt the scope drops after every shot
            rpm = 60.0 / (60.0 / rpm + (o["adsTime"] or 0.3))
        return Stats(
            dmg=o["dmg"], mult=o["mult"], pellets=o["pellets"], rpm=rpm, mag=int(o["mag"] or 1),
            reload_s=reload_s, v0=o["v0"] or 500, ads_s=o["adsTime"] or 0.3,
            kick_deg=o["recAds"]["amount"], kick_var_deg=o["recAds"]["var"], kick_dir_deg=o["recAds"]["dir"],
            bloom_deg=(o["disp_adsS_inc"] or 0) * c.get("bloom_scale", 0.25),
            spread_ads_deg=o.get("spread_ads") or 0.05,
            spread_hip_deg=o["hip_spread"] if o["hip_spread"] is not None else 4.0,
            pellet_spread_deg=rw.get("pellet_disp") or 0.0,
            sprint_to_fire_s=o["sprintFire"] if o["sprintFire"] is not None else 0.2,
            ads_move_mult=o["adsMove"] or 0.5, sway=o["sway"] or 1.0,
            hip_ok=rw["clsId"] not in ("sniper", "dmr"), extra=extra,
        )

    def fire_mode(self, key: str, ids: List[str]) -> str:
        rw = self.raw[key]
        if rw.get("bolt"):
            return "bolt"
        o = G.compute(rw, ids)
        f = FIRE.get(o["fire"], "auto")
        if rw["clsId"] == "shotgun" and f == "semi" and o["rpm"] < 120:
            return "pump"
        return f

    # ----------------------------------------------------------------------- facts for the guide page
    def facts(self) -> Dict:
        """Median stance / movement spread of automatic weapons (degrees), straight from the export."""
        from statistics import median
        keys = {
            "ads_stand": "MinMaxDispersion.Zoomed.Standing.Stationary.MinAngle",
            "ads_move": "MinMaxDispersion.Zoomed.Standing.Moving.MinAngle",
            "ads_jump": "MinMaxDispersion.Zoomed.Standing.JumpingSprinting.MinAngle",
            "ads_crouch": "MinMaxDispersion.Zoomed.Crouching.Stationary.MinAngle",
            "hip_stand": "MinMaxDispersion.Unzoomed.Standing.Stationary.MinAngle",
            "hip_move": "MinMaxDispersion.Unzoomed.Standing.Moving.MinAngle",
            "hip_jump": "MinMaxDispersion.Unzoomed.Standing.JumpingSprinting.MinAngle",
            "hip_crouch": "MinMaxDispersion.Unzoomed.Crouching.Stationary.MinAngle",
            "hip_prone": "MinMaxDispersion.Unzoomed.Prone.Stationary.MinAngle",
        }
        vals = {k: [] for k in keys}
        for k in self.keys():
            rw = self.raw.get(k) or G.load(k)
            self.raw[k] = rw
            if rw.get("clsId") not in ("ar", "carbine", "smg", "lmg"):
                continue
            for name, t in keys.items():
                v = rw["t"].get(t)
                if isinstance(v, (int, float)):
                    vals[name].append(v)
        return {k: round(median(v), 3) for k, v in vals.items() if v}
