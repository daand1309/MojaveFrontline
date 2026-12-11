"""Lay out the guards of the Strip's casinos and Freeside's powers:  python3 tools/casinos.py  (needs the game)

Writes research/geography/casinos.json: three guards (two at the Atomic Wrangler) in front of each place's
outside door, fitted to the real meshes of TheStripWorldNew / FreesideWorld like the NCR garrisons (tools/garrison.py).
The guards are mod-added generic people (plugin records 0xC20+), not named characters.
Left out: Lucky 38 (House uses securitrons and none is a usable base record).
Not the same as having seen it in game.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from army_group import PLUGIN                                       # noqa: E402
from atlas import DEFAULT_GAME                                      # noqa: E402
from esm import records                                             # noqa: E402
from forts import OUT, Ground, fit, keep_clear, person              # noqa: E402
from garrison import walking_mesh                                   # noqa: E402
from gen_runtime import GUARD_FORMS, STRIP                          # noqa: E402
from render3d import FIGURE, scene                                  # noqa: E402

CASINOS = OUT.with_name("casinos.json")
WORLD = {"Gomorrah": "TheStripWorldNew", "The Tops": "TheStripWorldNew", "Ultra-Luxe": "TheStripWorldNew",
         "Silver Rush": "FreesideWorld", "King's School of Impersonation": "FreesideWorld", "Atomic Wrangler": "FreesideWorld"}
MEN = {"Atomic Wrangler": 2}


def headings() -> dict:
    """{marker form id: the door's heading in radians}"""
    wanted = {m for _, m, *_ in STRIP}
    out = {}
    for kind, formid, subs in records(DEFAULT_GAME / "Data/FalloutNV.esm", {"WRLD"}):
        if kind == "REFR" and f"{formid:06X}" in wanted and "DATA" in subs:
            out[f"{formid:06X}"] = struct.unpack_from("<6f", subs["DATA"][0])[5]
    return out


def build() -> dict:
    turn = headings()
    out, meshes = {}, {}
    for name, marker, *_ in STRIP:
        if name not in GUARD_FORMS:
            continue
        form = f"{PLUGIN}:{GUARD_FORMS[name]:06X}"
        world = WORLD[name]
        mesh = meshes.setdefault(world, walking_mesh(world))
        centre, items = scene(name, marker, world)
        near = mesh[(np.abs(mesh[:, :2] - centre[:2]) < 1800).all(1)] - centre
        if not len(near):
            print("no walking mesh, left out:", name)
            continue
        near = near[np.abs(near[:, 2] - np.median(near[:, 2])) <= 200]
        ground, taken, rows = Ground(items), keep_clear(centre, items, []), []
        shapes = {form: FIGURE}
        heading = turn[marker]
        front = np.array((math.sin(heading), math.cos(heading)))        # which side of the door is the street?
        # shortcut: the side with the nearer walkable ground is taken to be the outside
        side = max((1, -1), key=lambda d: -np.linalg.norm(near[:, :2] - front * d * 260, axis=1).min())
        away = front * side
        across = np.array((away[1], -away[0]))
        angle = int(round(math.degrees(math.atan2(away[0], away[1])))) % 360
        for k in range(MEN.get(name, 3)):
            want = away * 260 + across * (150 * (k - (MEN.get(name, 3) - 1) / 2))
            spot = near[np.argmin(np.linalg.norm(near[:, :2] - want, axis=1))]
            found = fit(ground, centre, shapes, (int(spot[0]), int(spot[1])), person(form, angle), int(spot[2]), None, taken)
            if found:
                rows.append([form, int(found[0]), int(found[1]), int(round(found[2] - centre[2] + 4)), angle])
        out[name] = rows
        print(name, len(rows), "guards", flush=True)
    return out


if __name__ == "__main__":
    CASINOS.write_text(json.dumps(build(), indent=1) + "\n")
