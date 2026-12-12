"""MOJAVE FRONTLINES - reference simulation kernel (v0.1).

Normative specification for the FNV script runtime kernel (see MASTER_ARCHITECTURE.md).
The port MUST reproduce these rules at the rules level: same
inputs -> same outcomes, same ordering, same event sequence numbers.

Design constraints (D-003..D-006):
  * one authoritative state blob, JSON-shaped (dicts/lists/ints/floats/strs only)
  * deterministic RNG carried inside the state
  * bounded collections
  * every mutation emits an event with a monotonic sequence number
"""

from __future__ import annotations

import json
import math
from typing import Any

SCHEMA_VERSION = 1

TICKS_PER_DAY = 4          # one tick = 6 in-game hours
CAP_EVENTS = 256           # D-005
CAP_CMDS = 120
CAP_OPS = 32
CAP_REGIONS = 200
CAP_FACTIONS = 32

CONTROL_OWNER = 50
CONTROL_CONTESTED = 30

OP_MARCH_TICKS = 2              # order issued -> battle resolved
OCCUPATION_TICKS = 56           # a captured region cannot be re-assaulted for 14 days
OCCUPATION_STRENGTH_COST = 0.20 # share of committed strength spent securing captured ground


# --------------------------------------------------------------------------- rng

class Rng:
    """LCG (Numerical Recipes constants). State is 32-bit, saved with the world."""

    __slots__ = ("state",)

    def __init__(self, state: int = 1) -> None:
        self.state = state & 0xFFFFFFFF

    def next(self) -> int:
        self.state = (self.state * 1664525 + 1013904223) & 0xFFFFFFFF
        return self.state

    def f(self) -> float:
        return self.next() / 4294967296.0

    def roll(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self.f()

    def pick(self, seq: list[Any]) -> Any:
        return seq[int(self.f() * len(seq)) % len(seq)]


# ------------------------------------------------------------------ state schema

def new_state(seed: int) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "seed": seed,
        "tick": 0,
        "day": 0.0,
        "rng": (seed ^ 0x9E3779B9) & 0xFFFFFFFF,
        "seq": 0,
        "factions": {},   # id -> faction
        "regions": {},    # id -> region
        "cmds": {},       # id -> commander
        "ops": [],        # list of operations (bounded)
        "events": [],     # bounded ring buffer
        "flags": {},
    }


def faction(fid: str, form: str, name: str, strength: float, morale: int,
            supply: int, manpower: int, alignment: str, major: bool = False,
            aggr: float = 0.55) -> dict:
    return {
        "id": fid, "form": form, "name": name, "alignment": alignment, "major": major,
        "aggr": aggr,
        "strength": round(strength, 3), "peak": round(strength, 3),
        "morale": morale, "supply": supply,
        "manpower": manpower, "manpower_peak": manpower,
        "alive": True, "relations": {}, "history": [],
    }


def region(rid: str, name: str, value: int, neighbours: list[str],
           control: dict[str, int], fort: int = 0, supply_link: bool = True) -> dict:
    return {
        "id": rid, "name": name, "value": value, "neighbours": list(neighbours),
        "control": dict(control), "fort": fort, "supply_link": supply_link,
        "garrison": 0, "owner": None, "contested": False, "last_change": 0.0,
    }


def commander(cid: str, name: str, fid: str, tier: int, region: str,
              loyalty: int, experience: int, superior: str | None = None) -> dict:
    return {
        "id": cid, "name": name, "faction": fid, "tier": tier, "region": region,
        "loyalty": loyalty, "experience": experience, "alive": True,
        "superior": superior, "subs": [], "history": [],
    }
