"""Lay out the NCR Logistics Corps' wagons at Camp McCarran:  python3 tools/depot.py  (needs the game)

Writes research/geography/depot.json: three groups of two cart-and-driver pairs, fitted to the game's meshes like the
forts and kept clear of the garrison pieces. The runtime shows more groups the fewer convoys have been lost.
The cart is the game's own NVWoodCart static (10A713); drivers are the mod's NCR Trooper. Not the same as having seen it in game.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from army_group import PLUGIN                                                           # noqa: E402
from atlas import DEFAULT_GAME                                                          # noqa: E402
from esm import records, text                                                           # noqa: E402
from forts import OUT, Ground, fit, keep_clear, part, person                             # noqa: E402
from mesh import model                                                                  # noqa: E402
from render3d import FIGURE, KINDS, scene                                               # noqa: E402

DEPOT, SITE, CART = OUT.with_name("depot.json"), "Camp McCarran", "10A713"
TROOPER = f"{PLUGIN}:000B00"
GATE = [(r[1], r[2]) for r in json.loads(OUT.with_name("works.json").read_text())["Camp McCarran"]["Kp"]]   # checkpoint props


def build() -> dict:
    shapes = {f"{f:06X}": model(text(s, "MODL"))
              for _, f, s in records(DEFAULT_GAME / "Data/FalloutNV.esm", KINDS) if f"{f:06X}" == CART}
    shapes[TROOPER] = FIGURE
    centre, items = scene(SITE)
    ground, taken = Ground(items), keep_clear(centre, items, [])
    for rows in json.loads(OUT.with_name("garrison.json").read_text())["props"].get(SITE, []):
        x, y, z = centre[0] + rows[1], centre[1] + rows[2], centre[2] + rows[3]
        taken.append((np.array((x - 120, y - 120)), np.array((x + 120, y + 120)), z - 60, z + 200))
    out = {}
    for n in range(6):
        turn = 2 * math.pi * (n + 0.5) / 6
        want = (1500 * math.sin(turn), 1500 * math.cos(turn))
        facing = int(math.degrees(turn) + 90) % 360
        found = fit(ground, centre, shapes, (int(want[0]), int(want[1])), [part(CART, angle=facing)], -87, None, taken)   # shortcut: one floor level for the whole depot
        if not found:
            print("no free spot, left out: wagon", n)
            continue
        if min(math.hypot(found[0] - x, found[1] - y) for x, y in GATE) < 650:
            print("too close to the gate, left out: wagon", n)         # a cart parked in the road looked like a tent in the gate
            continue
        side = (math.cos(turn) * 170, -math.sin(turn) * 170)
        rows = [[CART, int(found[0]), int(found[1]), int(found[2] - centre[2]), facing]]
        driver = fit(ground, centre, shapes, (int(found[0] + side[0]), int(found[1] + side[1])), person(TROOPER, facing),
                     int(found[2] - centre[2]), None, taken)
        if driver:
            rows.append([TROOPER, int(driver[0]), int(driver[1]), int(round(driver[2] - centre[2] + 4)), facing])
        out.setdefault(f"Lc{n // 2 + 1}", []).extend(rows)
        print("wagon", n, len(rows), "pieces", flush=True)
    return out


if __name__ == "__main__":
    DEPOT.write_text(json.dumps(build(), indent=1) + "\n")
