"""How every placed object sits on the ground:  python3 tools/seating.py  (needs the game)

For each prop in forts.json and works.json it samples the surface under the whole footprint and reports how far the surface
rises into the model (buried) and how far the model hangs over it (floating). Exit 1 if anything is bad.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME                # noqa: E402
from esm import records, text                 # noqa: E402
from forts import (BURIED, FLOATING, OUT, SITE, UPPER, Ground, bounds, corners, layout,    # noqa: E402
                   substation_layout, under)
from mesh import model                        # noqa: E402
from render3d import KINDS, scene             # noqa: E402

def measure(ground, form, x, y, angle, floor, shapes, level):
    """(buried, floating) for an object whose intended ground height is `floor`."""
    lo, hi = corners(x, y, angle, *bounds(form, shapes))
    found = [h for h in under(ground, lo, hi, level) if h is not None]
    return max(found) - floor, floor - min(found)


def main() -> int:
    forts = json.loads(OUT.read_text())
    wanted = {r[0] for rows in forts.values() for r in rows if ":" not in r[0]}
    wanted |= {r[0] for kinds in json.loads(OUT.with_name("works.json").read_text()).values()
               for rows in kinds.values() for r in rows}
    names, shapes = {}, {}
    for _, f, s in records(DEFAULT_GAME / "Data/FalloutNV.esm", KINDS):
        if f"{f:06X}" in wanted:
            names[f"{f:06X}"], shapes[f"{f:06X}"] = text(s, "EDID"), model(text(s, "MODL"))
    # how far each model's origin is meant to be above the ground it stands on
    lift = {p[0]: p[4] for unit in layout() + substation_layout() for p in unit[2]}
    works = json.loads(OUT.with_name("works.json").read_text())       # the captains' works sit by the same rules
    for site, kinds in works.items():
        forts[site] = [row for rows in kinds.values() for row in rows]
    bad = 0
    for site, rows in forts.items():
        centre, items = scene(site)
        ground = Ground(items)
        for form, dx, dy, dz, angle in rows:
            if form not in shapes or names[form] in ("Table02", "HamRadio01", "NVNCRFlagSTATIC"):   # not on the ground
                continue
            x, y = centre[0] + dx, centre[1] + dy
            ground.window(x, y, 900)
            level = centre[2] + UPPER if site == SITE and abs(dz - UPPER) < 150 else None
            buried, floating = measure(ground, form, x, y, angle, centre[2] + dz - lift.get(form, 0), shapes, level)
            if buried > BURIED or floating > FLOATING:
                bad += 1
                print(f"{site}: {names[form]} at {dx},{dy}: buried {buried:.0f}, floating {floating:.0f}")
    print(bad, "badly seated")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
