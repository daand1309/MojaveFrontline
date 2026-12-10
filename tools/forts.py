"""NCR fortifications for war places:  python3 tools/forts.py  (needs the game)

Writes research/geography/forts.json (offsets from the map marker, with each prop set on the terrain) and a
plan picture in research/sites/. Layouts were drawn against that picture; they are not tested in game.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army_group import PLUGIN, SOLDIERS       # noqa: E402
from render_site import render, site          # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "research/geography/forts.json"
# form: (label, width, depth, lift above ground, colour on the plan)
PROPS = {
    "0213F2": ("sandbags", 51, 309, 0, (214, 196, 120)), "05F342": ("barrier", 44, 134, 0, (200, 200, 200)),
    "10C949": ("flag", 120, 120, 329, (230, 60, 50)), "0E849C": ("fire", 63, 61, 0, (255, 150, 30)),
    "0F2174": ("ammo", 40, 60, 0, (90, 160, 90)), "0AD6C9": ("tower", 716, 707, 0, (120, 170, 255)),
    "1384B4": ("tent", 635, 382, 0, (150, 110, 220)),
    "015832": ("table", 92, 64, 24, (150, 100, 60)), "02942E": ("radio", 63, 41, 56, (40, 40, 40)),
    "08D33E": ("cot", 144, 70, 4, (90, 110, 80)),
}
# F Company's command post: the tent, furnished, with a flag beside it
CP_X, CP_Y = -1400, -950
COMMAND_POST = [("1384B4", CP_X, CP_Y, 0), ("015832", CP_X, CP_Y, 0), ("02942E", CP_X, CP_Y, 0),
                ("08D33E", CP_X - 190, CP_Y - 40, 90), ("0F2174", CP_X + 190, CP_Y - 60, 0),
                ("10C949", CP_X + 400, CP_Y + 120, 0)]
# squads of F1 Platoon: (corporal + 4 troopers) at the north block, the south block and beside the command post
SQUAD_SPOTS = [([-480, -360, -240, 240, 360], 590, 0), ([-520, -340, -250, 250, 340], -780, 180),
               ([CP_X - 160, CP_X - 80, CP_X, CP_X + 80, CP_X + 160], CP_Y + 330, 0)]
PLATOON = []
for _s, (_xs, _y, _facing) in enumerate(SQUAD_SPOTS):
    for _i, _x in enumerate(_xs):
        _form = f"{PLUGIN}:{0xA00 + 5 * _s + _i:06X}"              # the first is the corporal
        PROPS[_form] = (SOLDIERS[5 * _s + _i].split()[0][:3], 40, 40, 10, (60, 230, 130))
        PLATOON.append((_form, _x, _y, _facing))
# where the captain stations people: name -> (site, x, y, facing)
POSTS = {"Captain Jinx": ("188 Trading Post", CP_X, CP_Y + 90, 180),          # in the command post
         "Lieutenant Cobbett": ("188 Trading Post", 150, 560, 0),             # north road block
         "Sergeant Dawson": ("188 Trading Post", -150, -720, 180)}            # south road block


def gate(y: int, face: int) -> list:
    """A road block across the north-south road at offset y; face +1 for the north side, -1 for the south."""
    return ([("0213F2", x, y, 90) for x in (-590, -280, 280, 590)] +           # walls, gap in the middle
            [("05F342", -80, y + face * 170, 90), ("05F342", 90, y - face * 150, 90),   # staggered barriers
             ("10C949", -760, y, 0), ("10C949", 760, y, 0),
             ("0E849C", -430, y - face * 140, 0), ("0F2174", 420, y - face * 120, 0)])


# site -> (form, x east, y north, angle) from the map marker
SITES = {"188 Trading Post": gate(680, 1) + gate(-850, -1) + [
    ("0AD6C9", -1500, -150, 90),        # watchtower on the high ground west of the road
]  + COMMAND_POST + PLATOON}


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
        plan += [(who, cx + x, cy + y, 0.0, 50, 50, (60, 200, 255))
                 for who, (at, x, y, _) in POSTS.items() if at == name]
        print(render(name, plan))
    return out


def posts() -> dict:
    """name -> [site, dx, dy, dz, facing], standing on the terrain."""
    out = {}
    for who, (name, dx, dy, facing) in POSTS.items():
        (cx, cy, cz), _, _, terrain = site(name)
        out[who] = [name, dx, dy, round(terrain(cx + dx, cy + dy) - cz) + 10, facing]
    return out


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=1) + "\n")
    OUT.with_name("posts.json").write_text(json.dumps(posts(), indent=1) + "\n")
