"""Game-agnostic data model.

Every game adapter converts its own data into these structures. The core
(combat model, range profile, optimizer, reports) only ever sees these types,
which is what makes the engine reusable across shooters.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass
class Option:
    """One attachment choice inside a slot. ``id=None`` means "leave empty"."""
    id: Optional[str]
    name: str
    cost: float = 0.0
    unlock: Optional[int] = None      # unlock level / rank if the game exposes it
    type: str = ""
    stock: bool = False                # part of the factory build


@dataclass
class Slot:
    id: str
    name: str
    options: List[Option]
    required: bool = False             # a required slot can never be empty


@dataclass
class Weapon:
    key: str
    name: str
    cls: str                            # class id, e.g. ar / smg / lmg / sniper
    cls_name: str
    budget: float                       # total attachment budget (points, slots, money...)
    reserved: float                     # budget held back for slots we do not optimise (e.g. optics)
    slots: List[Slot]
    stock: List[str]                    # factory build attachment ids
    fire: str = "auto"                  # auto | semi | burst | bolt | pump
    extra: Dict = field(default_factory=dict)


@dataclass
class Stats:
    """Physical stats of one weapon + build, in SI-ish units.

    Angles are in degrees, times in seconds, distances in metres.
    Anything the adapter cannot provide should be left at its neutral default.
    """
    dmg: Sequence[Tuple[float, float]]          # damage falloff curve [(distance, damage_per_pellet)]
    mult: Dict[str, float]                       # body-part multipliers (needs 'upper_torso', 'head')
    rpm: float
    mag: int
    reload_s: float
    v0: float                                    # muzzle velocity m/s
    ads_s: float                                 # time to aim down sights
    pellets: int = 1
    kick_deg: float = 0.0                        # recoil per shot, magnitude
    kick_var_deg: float = 0.0                    # random spread of the recoil direction (full cone)
    kick_dir_deg: float = 0.0                    # mean recoil direction (0 = straight up)
    bloom_deg: float = 0.0                       # ADS dispersion growth per shot (effective)
    spread_ads_deg: float = 0.0                  # first-shot ADS cone
    spread_hip_deg: float = 3.0                  # hip-fire cone
    pellet_spread_deg: float = 0.0               # shotgun pellet cone
    sprint_to_fire_s: float = 0.2
    ads_move_mult: float = 0.5                   # move speed while aiming (fraction of walk)
    sway: float = 1.0                            # optic sway multiplier (1 = neutral)
    hip_ok: bool = True                          # weapon can realistically hip-fire
    extra: Dict = field(default_factory=dict)

    @property
    def cycle_s(self) -> float:
        return 60.0 / max(self.rpm, 1e-6)


def build_cost(weapon: Weapon, ids: Sequence[Optional[str]]) -> float:
    cost_of = {o.id: o.cost for s in weapon.slots for o in s.options if o.id}
    return sum(cost_of.get(i, 0.0) for i in ids if i)


def by_slot(weapon: Weapon, ids: Sequence[Optional[str]]) -> Dict[str, Optional[str]]:
    """Map a flat id list to {slot_id: option_id}."""
    owner = {o.id: s.id for s in weapon.slots for o in s.options if o.id}
    out: Dict[str, Optional[str]] = {s.id: None for s in weapon.slots}
    for i in ids:
        if i and i in owner:
            out[owner[i]] = i
    return out


def option_index(weapon: Weapon) -> Dict[str, Tuple[Slot, Option]]:
    return {o.id: (s, o) for s in weapon.slots for o in s.options if o.id}
