"""Lay out captains' field works:  python3 tools/works.py  (needs the game)

Writes research/geography/works.json: for each place the NCR's companies look after, a checkpoint across the
nearest stretch of road and a watch post, as offsets from the map marker. Pieces are fitted to the game's real
meshes like the forts (tools/forts.py). Not the same as having seen it in game.

Left out: places that already have forts, and Hoover Dam.
shortcut: where no straight road piece is near, the checkpoint faces along the line of the supply route.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from forts import (AMMO, FIRE, FLAG, LANE, OUT, POLE, SANDBAG, BARRIER, TOWER, Ground, fit, keep_clear,   # noqa: E402
                   part)
from gen_runtime import FORTS, INDEX, NCR, REGIONS, ROUTES, UNITS      # noqa: E402
from mesh import model                                                 # noqa: E402
from render3d import KINDS, scene, world                               # noqa: E402

WORKS = OUT.with_name("works.json")
ROAD_NEAR = 2500        # how far from its marker a place's road may be
SKIP = {"Hoover Dam"}


def places() -> dict:
    """{name: has a road} for the places NCR companies look after."""
    road = dict(ROUTES[NCR])
    own = sorted({i for f, _, _, _, names in UNITS if f == NCR for i in names})
    return {REGIONS[i]["name"]: i in road for i in own if REGIONS[i]["name"] not in {*FORTS, *SKIP}}


def road_line(name, centre, items):
    """(middle, unit direction) of the road by this place."""
    best = None
    for kind, label, tris in items:
        if kind == "vanilla" and "road" in label.lower() and "str" in label.lower() and "wave" not in label.lower():
            v = tris.reshape(-1, 3)[:, :2]
            mid = (v.min(0) + v.max(0)) / 2
            distance = np.linalg.norm(mid - centre[:2])
            if distance < ROAD_NEAR and (best is None or distance < best[0]):
                values, vectors = np.linalg.eigh(np.cov((v - mid).T))
                best = distance, mid, vectors[:, np.argmax(values)]        # the long way of the piece
    if best:
        return best[1], best[2]
    parent = dict(ROUTES[NCR])[INDEX[name]]                                # the gate looks down its first road
    other = next(i for i, p in ROUTES[NCR] if p == INDEX[name]) if parent is None else parent
    towards = np.array(world()[4][REGIONS[other]["marker"]][:2]) - centre[:2]
    return centre[:2], towards / np.linalg.norm(towards)


def checkpoint(name, centre, items):
    """Sandbags either side of a way through, a barrier before and behind it, a flag, a fire and ammunition."""
    mid, along = road_line(name, centre, items)
    side = np.array((along[1], -along[0]))
    turn = int(round(math.degrees(math.atan2(along[0], along[1])) - 90)) % 360

    def at(a, c):
        spot = mid + along * a + side * c - centre[:2]
        return int(spot[0]), int(spot[1])

    off_lane = lambda dx, dy: abs(float((centre[:2] + (dx, dy) - mid) @ side)) - 155 > LANE
    return [("wall", at(0, c), [part(SANDBAG, angle=turn)], None, off_lane) for c in (-260, 260)] + [
        ("barrier", at(a, c), [part(BARRIER, angle=turn)], None, None) for a, c in ((150, -240), (-150, 240))] + [
        ("flag", at(0, 460), [part(POLE), part(FLAG, lift=520)], None, None),
        ("fire", at(-170, -380), [part(FIRE)], None, None),
        ("ammo", at(-130, 380), [part(AMMO, lift=21)], None, None)]


def watch_post(name, centre):
    x, y = 700, 700                                         # beside the place, not on top of it
    return [("tower", (x, y), [part(TOWER, angle=90)], None, None),
            ("fire", (x - 300, y), [part(FIRE)], None, None)]


def shapes_for(forms):
    base = world()[0]
    return {form: model(base[int(form, 16)][1]) for form in forms}


def build() -> dict:
    shapes = shapes_for((SANDBAG, BARRIER, POLE, FLAG, FIRE, AMMO, TOWER))
    out = {}
    for name, has_road in places().items():
        centre, items = scene(name)
        ground = Ground(items)
        taken = keep_clear(centre, items, [])
        kinds = ([("Kp", checkpoint(name, centre, items))] if has_road else []) + [("Wp", watch_post(name, centre))]
        for kind, units in kinds:
            rows = []
            for what, spot, parts, level, rule in units:
                found = fit(ground, centre, shapes, spot, parts, level, rule, taken)
                if not found:
                    print("left out:", name, kind, what)
                    continue
                dx, dy, floor = found
                rows += [[form, int(dx + px), int(dy + py), int(round(floor + lift - centre[2])), angle]
                         for form, px, py, angle, lift, _ in parts]
            out.setdefault(name, {})[kind] = rows
        print(name, {kind: len(rows) for kind, rows in out[name].items()}, flush=True)
    return out


if __name__ == "__main__":
    WORKS.unlink(missing_ok=True)                    # scene() would otherwise treat old works as obstacles
    WORKS.write_text(json.dumps(build(), indent=1) + "\n")
