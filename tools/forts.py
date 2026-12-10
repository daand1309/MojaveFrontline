"""NCR fortifications for war places:  python3 tools/forts.py  (needs the game)

Writes research/geography/forts.json (offsets from the map marker, with each prop set on the terrain) and a
plan picture in research/sites/. Layouts were drawn against that picture; they are not tested in game.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_site import render, site          # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "research/geography/forts.json"
# form: (label, width, depth, lift above ground, colour on the plan)
PROPS = {
    "0213F2": ("sandbags", 51, 309, 0, (214, 196, 120)), "05F342": ("barrier", 44, 134, 0, (200, 200, 200)),
    "10C949": ("flag", 120, 120, 329, (230, 60, 50)), "0E849C": ("fire", 63, 61, 0, (255, 150, 30)),
    "0F2174": ("ammo", 40, 60, 0, (90, 160, 90)), "0AD6C9": ("tower", 716, 707, 0, (120, 170, 255)),
    "1384B4": ("tent", 635, 382, 0, (150, 110, 220)),
}


def gate(y: int, face: int) -> list:
    """A road block across the north-south road at offset y; face +1 for the north side, -1 for the south."""
    return ([("0213F2", x, y, 90) for x in (-590, -280, 280, 590)] +           # walls, gap in the middle
            [("05F342", -80, y + face * 170, 90), ("05F342", 90, y - face * 150, 90),   # staggered barriers
             ("10C949", -760, y, 0), ("10C949", 760, y, 0),
             ("0E849C", -430, y - face * 140, 0), ("0F2174", 420, y - face * 120, 0)])


# site -> (form, x east, y north, angle) from the map marker
SITES = {"188 Trading Post": gate(680, 1) + gate(-850, -1) + [
    ("0AD6C9", -1500, -150, 90),        # watchtower on the high ground west of the road
    ("1384B4", -1400, -950, 0),         # barracks tent below it
]}


def build() -> dict:
    out = {}
    for name, layout in SITES.items():
        (cx, cy, cz), _, _, terrain = site(name)
        rows, plan = [], []
        for form, dx, dy, angle in layout:
            label, w, d, lift, colour = PROPS[form]
            x, y = cx + dx, cy + dy
            rows.append([form, dx, dy, round(terrain(x, y) + lift - cz), angle])
            plan.append((label, x, y, math.radians(angle), w, d, colour))
        out[name] = rows
        print(render(name, plan))
    return out


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=1) + "\n")
