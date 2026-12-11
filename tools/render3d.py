"""3D pictures of a war place from the game's own models:  python3 tools/render3d.py "188 Trading Post"

Terrain, vanilla objects and the mod's props are the real meshes (flat shaded, no textures). People are plain
figures. Output goes to research/sites/3d/ and is not committed: it is drawn from the game's assets.
"""
import json
import struct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME                 # noqa: E402
from esm import records, text                  # noqa: E402
from ground import height                      # noqa: E402
from mesh import model                         # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RADIUS = 3600
KINDS = {"STAT", "ACTI", "CONT", "FURN", "MSTT", "SCOL", "DOOR", "LIGH", "TERM", "MISC"}
COLOURS = {"terrain": (176, 148, 112), "vanilla": (135, 128, 118), "prop": (225, 190, 70),
           "officer": (70, 170, 255), "soldier": (80, 220, 120), "local": (200, 90, 90)}


def rotation(rx, ry, rz):
    """The game's reference rotation: radians, clockwise positive."""
    c, s = np.cos([rx, ry, rz]), np.sin([rx, ry, rz])
    x = np.array([[1, 0, 0], [0, c[0], s[0]], [0, -s[0], c[0]]])
    y = np.array([[c[1], 0, -s[1]], [0, 1, 0], [s[1], 0, c[1]]])
    z = np.array([[c[2], s[2], 0], [-s[2], c[2], 0], [0, 0, 1]])
    return x @ y @ z


def box(x0, y0, z0, x1, y1, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)]
    return v[[i for a, b, c, d in quads for i in ((a, b, c), (a, c, d))]]


FIGURE = np.concatenate([box(-14, -9, 0, -3, 9, 62), box(3, -9, 0, 14, 9, 62), box(-18, -11, 62, 18, 11, 108),
                         box(-9, -9, 110, 9, 9, 128)])


@lru_cache(maxsize=None)
def world(worldspace: str = "WastelandNV"):
    """(base objects, land, placed objects, people, positions by form id) of one worldspace, read once.
    The default is the Mojave; the Strip is TheStripWorldNew and Freeside FreesideWorld."""
    esm = DEFAULT_GAME / "Data/FalloutNV.esm"
    base = {f: (text(s, "EDID"), text(s, "MODL")) for _, f, s in records(esm, KINDS)}
    land, refs, people, spots, world_name, cell = {}, [], [], {}, None, None
    for rtype, formid, subs in records(esm, {"WRLD"}):
        if rtype == "WRLD":
            world_name = text(subs, "EDID")
        elif world_name != worldspace:
            continue
        elif rtype == "CELL":
            cell = struct.unpack_from("<ii", subs["XCLC"][0]) if "XCLC" in subs else None
        elif rtype == "LAND" and cell and "VHGT" in subs:
            land[cell] = subs["VHGT"][0]
        elif rtype in ("REFR", "ACHR") and "DATA" in subs:
            data = struct.unpack_from("<6f", subs["DATA"][0])
            spots[f"{formid:06X}"] = data[:3]
            if rtype == "ACHR":
                people.append(data)
            elif "NAME" in subs:
                scale = struct.unpack_from("<f", subs["XSCL"][0])[0] if "XSCL" in subs else 1.0
                refs.append((struct.unpack_from("<I", subs["NAME"][0])[0], data, scale))
    return base, land, refs, people, spots


def scene(name: str, marker: str | None = None, worldspace: str = "WastelandNV"):
    """(marker position, [(kind, label, triangles in world space)]). Places added later (the Strip's casinos)
    pass their own marker and worldspace."""
    marker = marker or next(r for r in json.loads((ROOT / "research/geography/regions.json").read_text())
                            if r["name"] == name)["marker"]
    base, land, refs, people, spots = world(worldspace)
    centre = np.array(spots[marker])

    near = lambda p: abs(p[0] - centre[0]) < RADIUS and abs(p[1] - centre[1]) < RADIUS
    items = []
    for form, data, scale in refs:
        if form in base and base[form][1] and near(data) and "marker" not in base[form][0].lower():   # invisible
            tris = model(base[form][1])
            if len(tris):
                items.append(("vanilla", base[form][0], (tris * scale) @ rotation(*data[3:]).T + data[:3]))
    items += [("local", "NPC", FIGURE @ rotation(0, 0, d[5]).T + d[:3]) for d in people if near(d)]

    lo = ((centre[:2] - RADIUS) // 128).astype(int)
    steps = 2 * RADIUS // 128 + 1

    def vertex(i, j):
        x, y = i * 128, j * 128
        cx, cy = i // 32, j // 32
        return (x, y, height(land[cx, cy], i - cx * 32, j - cy * 32))

    ground = []
    for i in range(lo[0], lo[0] + steps):
        for j in range(lo[1], lo[1] + steps):
            a, b, c, d = vertex(i, j), vertex(i + 1, j), vertex(i + 1, j + 1), vertex(i, j + 1)
            ground += [(a, b, c), (a, c, d)]
    items.append(("terrain", "ground", np.array(ground, float)))

    place = lambda dx, dy, dz, deg, tris: tris @ rotation(0, 0, np.radians(deg)).T + centre + (dx, dy, dz)
    forts = json.loads((ROOT / "research/geography/forts.json").read_text()).get(name, [])
    works = ROOT / "research/geography/works.json"
    if works.exists():
        forts = forts + [row for rows in json.loads(works.read_text()).get(name, {}).values() for row in rows]
    for form, dx, dy, dz, deg in forts:
        mod, _, formid = form.rpartition(":")
        if mod:
            items.append(("soldier", form, place(dx, dy, dz, deg, FIGURE)))
        else:
            edid, path = base[int(formid, 16)]
            items.append(("prop", edid, place(dx, dy, dz, deg, model(path))))
    posts = json.loads((ROOT / "research/geography/posts.json").read_text())
    items += [("officer", who, place(dx, dy, dz, deg, FIGURE))
              for who, (at, dx, dy, dz, deg) in posts.items() if at == name]
    return centre, items


def draw(items, target, half: float, azimuth: float, elevation: float, size=(1600, 1000)) -> Image.Image:
    """Orthographic view looking at target from the given compass azimuth (degrees) and height angle."""
    a, e = np.radians(azimuth), np.radians(elevation)
    toward = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])     # from target to eye
    right = np.array([-np.cos(a), np.sin(a), 0.0])
    up = np.cross(toward, right)
    axes = np.array([right, up, toward])
    w, h = size[0] * 2, size[1] * 2                  # drawn twice as large, then smoothed down
    k = w / (2 * half)
    img = np.zeros((h, w, 3), np.uint8) + np.array((120, 150, 185), np.uint8)
    depth = np.full((h, w), -np.inf)
    light = np.array([-0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    for kind, _, tris in items:
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        shade = 0.45 + 0.55 * np.abs(n @ light)
        view = (tris - target) @ axes.T
        sx, sy = view[..., 0] * k + w / 2, h / 2 - view[..., 1] * k
        seen = (sx.max(1) >= 0) & (sx.min(1) < w) & (sy.max(1) >= 0) & (sy.min(1) < h)
        colour = np.array(COLOURS[kind], float)
        for i in np.flatnonzero(seen):
            (x0, x1, x2), (y0, y1, y2) = sx[i], sy[i]
            det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(det) < 1e-9:
                continue
            left, right_ = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 2, w)
            top, bottom = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 2, h)
            px = np.arange(left, right_) + .5
            py = np.arange(top, bottom)[:, None] + .5
            l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / det
            l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / det
            l2 = 1 - l0 - l1
            z = l0 * view[i, 0, 2] + l1 * view[i, 1, 2] + l2 * view[i, 2, 2]
            hit = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (z > depth[top:bottom, left:right_])
            depth[top:bottom, left:right_][hit] = z[hit]
            img[top:bottom, left:right_][hit] = (colour * shade[i]).astype(np.uint8)
    return Image.fromarray(img).resize(size, Image.LANCZOS)


# view name -> (offset from the marker, half width in game units, azimuth, elevation)
VIEWS = {"overview": ((0, 0, -600), 2800, 200, 45), "from_above": ((0, 0, -500), 3000, 180, 89.9),
         "north_west_block": ((-1350, 1050, -430), 800, 140, 30), "south_east_block": ((1350, -950, -430), 800, 220, 30),
         "command_post": ((-1900, -150, -430), 750, 140, 30)}


def render(name: str) -> list:
    centre, items = scene(name)
    folder = ROOT / "research/sites/3d"
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    posts = json.loads((ROOT / "research/geography/posts.json").read_text())
    views = VIEWS
    if name != "188 Trading Post":          # whole place, and the command post up close
        x, y, z = next(p[1:4] for p in posts.values() if p[0] == name)
        views = {"overview": ((x / 2, y / 2, z), 2600, 200, 45), "command_post": ((x, y, z), 900, 220, 30)}
    for view, (offset, half, azimuth, elevation) in views.items():
        img = draw(items, centre + offset, half, azimuth, elevation)
        ImageDraw.Draw(img).text((10, 10), f"{name} - {view} - yellow: mod props, blue: officers, green: squads, "
                                           "red: game NPCs, grey: the game's own objects", fill=(0, 0, 0))
        out.append(folder / f"{name.replace(' ', '_')}_{view}.png")
        img.save(out[-1])
    return out


if __name__ == "__main__":
    print(*render(sys.argv[1] if len(sys.argv) > 1 else "188 Trading Post"), sep="\n")
