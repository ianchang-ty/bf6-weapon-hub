"""Generic table adapter: describe any shooter in one JSON file.

Use this to bring a new game in without writing code.  Snapshot layout:

    data/raw/<game>/<version>/weapons.json

Format (see examples/table_game/weapons.json for a full sample):

    {
      "meta": {"date": "2026-12-01", "source": "manual"},
      "weapons": [{
        "key": "ar1", "name": "Rifle A", "cls": "ar", "cls_name": "突击步枪",
        "budget": 5, "reserved": 0, "fire": "auto",
        "base":  { <Stats fields: dmg, mult, rpm, mag, reload_s, v0, ads_s, kick_deg, ...> },
        "stock": ["ar1_mag30"],
        "slots": [{"id": "muzzle", "name": "枪口", "required": false,
                   "options": [{"id": "comp", "name": "补偿器", "cost": 1, "unlock": 12,
                                "mods": {"kick_deg": ["*", 0.85], "ads_s": ["+", 0.01]}}]}]
      }]
    }

``mods`` operators: "*" multiply, "+" add, "=" set.  ``cost`` can be points
(BF-style budget), 1 per attachment (5-slot systems) or a price.
"""
from __future__ import annotations

import copy
import json
import os
from typing import Dict, List

from ...core.schema import Option, Slot, Stats, Weapon

FIELDS = set(Stats.__dataclass_fields__)


class TableGame:
    QUALITATIVE = set()

    def __init__(self, snapshot_dir: str, cfg: Dict):
        self.cfg = cfg
        doc = json.load(open(os.path.join(snapshot_dir, "weapons.json"), encoding="utf-8"))
        m = doc.get("meta", {})
        self.meta = {"date": m.get("date", os.path.basename(snapshot_dir)),
                     "build": os.path.basename(snapshot_dir), "source": m.get("source", "table")}
        self.doc = {w["key"]: w for w in doc["weapons"]}
        self.raw = {}
        self._mods = {}
        for k, w in self.doc.items():
            for s in w["slots"]:
                for o in s["options"]:
                    self._mods[(k, o["id"])] = o.get("mods", {})
            # minimal "raw" view used by reports for fixed parts
            self.raw[k] = {"slots": []}

    def keys(self) -> List[str]:
        return list(self.doc)

    def weapon(self, key: str) -> Weapon:
        w = self.doc[key]
        slots = []
        for s in w["slots"]:
            opts = [Option(o["id"], o["name"], float(o.get("cost", 1)), o.get("unlock"), o.get("type", ""),
                           o["id"] in w.get("stock", [])) for o in s["options"]]
            if not s.get("required"):
                opts.append(Option(None, "（空）", 0.0))
            slots.append(Slot(s["id"], s.get("name", s["id"]), opts, bool(s.get("required"))))
        return Weapon(key, w["name"], w.get("cls", "other"), w.get("cls_name", w.get("cls", "")),
                      float(w.get("budget", 5)), float(w.get("reserved", 0)), slots, list(w.get("stock", [])),
                      w.get("fire", "auto"), extra={"fixed_ids": []})

    def stats(self, key: str, ids: List[str]) -> Stats:
        base = copy.deepcopy(self.doc[key]["base"])
        for i in ids:
            for f, (op, v) in self._mods.get((key, i), {}).items():
                if op == "*":
                    base[f] = base.get(f, 0) * v
                elif op == "+":
                    base[f] = base.get(f, 0) + v
                elif op == "=":
                    base[f] = v
        extra = {k: v for k, v in base.items() if k not in FIELDS}
        st = Stats(**{k: v for k, v in base.items() if k in FIELDS})
        st.extra.update(extra)
        st.mag = int(round(st.mag))
        return st

    def fire_mode(self, key: str, ids: List[str]) -> str:
        return self.doc[key].get("fire", "auto")
