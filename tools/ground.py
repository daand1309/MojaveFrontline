"""Where a character can stand at a war place, as an offset from its map marker.

Map markers hang in the air (up to thousands of units), so spawning at one drops people to their death.
A hand-placed vanilla actor close by marks walkable ground; otherwise the terrain heightmap is used.
"""
import struct

from esm import records, text

NEAR = 600                     # take a vanilla actor's spot if it is this close to the marker
ON_STRUCTURE = {"Hoover Dam"}  # the terrain is far below the walkway: always take an actor's spot


def height(vhgt: bytes, column: int, row: int) -> float:
    """Terrain height at one of the 33x33 vertices (128 units apart) of a cell's LAND record."""
    offset = struct.unpack_from("<f", vhgt)[0]
    grid = struct.unpack_from("<1089b", vhgt, 4)
    z = offset + sum(grid[r * 33] for r in range(row + 1))
    z += sum(grid[row * 33 + c] for c in range(1, column + 1))
    return z * 8


def offsets(esm, markers: dict) -> dict:
    """{name: (dx, dy, dz)} for markers = {name: marker formid hex} in the Mojave worldspace."""
    spots, actors, land = {}, [], {}
    wanted = {formid: name for name, formid in markers.items()}
    world, cell = None, None
    for rtype, formid, subs in records(esm, {"WRLD"}):
        if rtype == "WRLD":
            world = text(subs, "EDID")
        elif world != "WastelandNV":
            continue
        elif rtype == "CELL":
            cell = struct.unpack_from("<ii", subs["XCLC"][0]) if "XCLC" in subs else None
        elif rtype == "LAND" and cell and "VHGT" in subs:
            land[cell] = subs["VHGT"][0]
        elif rtype == "REFR" and f"{formid:06X}" in wanted:
            spots[wanted[f"{formid:06X}"]] = struct.unpack_from("<fff", subs["DATA"][0])
        elif rtype == "ACHR":
            actors.append(struct.unpack_from("<fff", subs["DATA"][0]))

    out = {}
    for name, (x, y, z) in spots.items():
        near = min(actors, key=lambda a: (a[0] - x) ** 2 + (a[1] - y) ** 2)
        if name in ON_STRUCTURE or (near[0] - x) ** 2 + (near[1] - y) ** 2 <= NEAR ** 2:
            target = near
        else:
            grid = (int(x // 4096), int(y // 4096))
            column, row = round((x % 4096) / 128), round((y % 4096) / 128)
            target = (x, y, height(land[grid], column, row))
        out[name] = tuple(round(t - m) for t, m in zip(target, (x, y, z)))
    return out
