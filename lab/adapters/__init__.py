"""Game adapter registry.

* ``bf6``  - Battlefield 6 (online source, full gunsmith port)
* any other game whose ``configs/<game>.json`` says ``"adapter": "table"`` uses
  the generic JSON table adapter, so a new shooter needs data, not code.
"""
from __future__ import annotations


def get(game: str, cfg: dict = None):
    if game == "bf6":
        from .bf6.adapter import BF6
        return BF6
    if (cfg or {}).get("adapter_type", "table") == "table":
        from .table.adapter import TableGame
        return TableGame
    raise KeyError(f"unknown game adapter: {game}")


def fetcher(game: str):
    if game == "bf6":
        from .bf6.adapter import fetch
        return fetch
    return None
