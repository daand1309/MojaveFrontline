"""Top-down plan of a war place from the game's own placed objects:  python3 tools/render_site.py "188 Trading Post"

Writes research/sites/<name>.png: terrain shading, every placed object's footprint (from its bounds), vanilla
actors, and the mod's planned fortifications. North is up; the grid is 500 game units.
"""
import json
import math
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME                 # noqa: E402
from esm import records, text                  # noqa: E402
from ground import height                      # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RADIUS, SIZE = 2200, 1200


def site(name: str):
    """(centre (x, y, z), objects [(edid, x, y, z, angle, w, d)], actors [(x, y)], terrain(x, y))"""
    marker = next(r for r in json.loads((ROOT / "research/geography/regions.json").read_text())
                  if r["name"] == name)["marker"]
    esm = DEFAULT_GAME / "Data/FalloutNV.esm"
    base = {}
    for _, formid, subs in records(esm, {"STAT", "ACTI", "CONT", "FURN", "MSTT", "SCOL", "DOOR", "LIGH", "TREE"}):
        b = struct.unpack("<6h", subs["OBND"][0]) if "OBND" in subs else (0,) * 6
        base[formid] = (text(subs, "EDID"), b)
    land, refs, actors, world, cell, centre = {}, [], [], None, None, None
    for rtype, formid, subs in records(esm, {"WRLD"}):
        if rtype == "WRLD":
            world = text(subs, "EDID")
        elif world != "WastelandNV":
            continue
        elif rtype == "CELL":
            cell = struct.unpack_from("<ii", subs["XCLC"][0]) if "XCLC" in subs else None
        elif rtype == "LAND" and cell and "VHGT" in subs:
            land[cell] = subs["VHGT"][0]
        elif rtype in ("REFR", "ACHR") and "DATA" in subs:
            x, y, z, _, _, angle = struct.unpack_from("<6f", subs["DATA"][0])
            if f"{formid:06X}" == marker:
                centre = (x, y, z)
            if rtype == "ACHR":
                actors.append((x, y))
            elif "NAME" in subs:
                refs.append((struct.unpack_from("<I", subs["NAME"][0])[0], x, y, z, angle))

    def terrain(x, y):
        grid = (int(x // 4096), int(y // 4096))
        u, v = (x % 4096) / 128, (y % 4096) / 128
        i, j = min(int(u), 31), min(int(v), 31)
        a, b = u - i, v - j
        z = lambda c, r: height(land[grid], c, r)
        return (z(i, j) * (1 - a) * (1 - b) + z(i + 1, j) * a * (1 - b)
                + z(i, j + 1) * (1 - a) * b + z(i + 1, j + 1) * a * b)

    near = lambda x, y: abs(x - centre[0]) < RADIUS and abs(y - centre[1]) < RADIUS
    objects = []
    for form, x, y, z, angle in refs:
        if form in base and near(x, y):
            edid, b = base[form]
            objects.append((edid, x, y, z, angle, b[3] - b[0], b[4] - b[1]))
    return centre, objects, [a for a in actors if near(*a)], terrain


def corners(x, y, angle, w, d):
    c, s = math.cos(angle), math.sin(angle)      # clockwise from north
    return [(x + px * c + py * s, y - px * s + py * c)
            for px, py in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def render(name: str, plan=()) -> Path:
    """plan: [(label, x, y, angle_radians, width, depth, colour)] in world units."""
    centre, objects, actors, terrain = site(name)
    k = SIZE / (2 * RADIUS)
    pix = lambda x, y: ((x - centre[0] + RADIUS) * k, (centre[1] + RADIUS - y) * k)
    img = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(img)
    ground = terrain(*centre[:2])
    for i in range(0, SIZE, 12):
        for j in range(0, SIZE, 12):
            h = terrain(centre[0] - RADIUS + (i + 6) / k, centre[1] + RADIUS - (j + 6) / k)
            v = max(30, min(150, int(80 + (h - ground) / 6)))
            draw.rectangle([i, j, i + 12, j + 12], fill=(v, int(v * .85), int(v * .65)))
    for edid, x, y, z, angle, w, d in sorted(objects, key=lambda o: o[3]):
        if w * d == 0 or w > 3000 or d > 3000:
            continue
        e = edid.lower()
        colour = ((55, 55, 60) if "road" in e or "hwy" in e or "overpass" in e else
                  (150, 90, 60) if "shack" in e or "build" in e or "trailer" in e or "wall" in e or "house" in e else
                  None if any(t in e for t in ("grass", "rock", "bush", "tree", "joshua", "debris", "trash")) else
                  (190, 170, 120))
        if colour:
            draw.polygon([pix(*p) for p in corners(x, y, angle, w, d)], outline=colour,
                         fill=colour if colour[0] < 100 else None)
    for x, y in actors:
        px, py = pix(x, y)
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(90, 220, 90))
    for label, x, y, angle, w, d, colour in plan:
        draw.polygon([pix(*p) for p in corners(x, y, angle, w, d)], fill=colour, outline=(0, 0, 0))
        draw.text(pix(x, y), label, fill=(255, 255, 255))
    draw.text((8, 8), f"{name} - north up - square = 500 units", fill=(255, 255, 255))
    for n in range(-4, 5):
        gx, gy = pix(centre[0] + n * 500, centre[1] + n * 500)
        draw.line([(gx, 0), (gx, 8)], fill=(255, 255, 255))
        draw.line([(0, gy), (8, gy)], fill=(255, 255, 255))
    mx, my = pix(*centre[:2])
    draw.ellipse([mx - 5, my - 5, mx + 5, my + 5], outline=(255, 255, 0), width=2)
    out = ROOT / "research/sites" / (name.replace(" ", "_") + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


if __name__ == "__main__":
    site_name = sys.argv[1] if len(sys.argv) > 1 else "188 Trading Post"
    centre, objects, actors, _ = site(site_name)
    print("marker", [round(v) for v in centre], len(objects), "objects", len(actors), "actors")
    for key in ("road", "hwy", "overpass", "bridge", "shack", "stall", "sand", "barr"):
        hits = [o for o in objects if key in o[0].lower()]
        print(key, len(hits), [(o[0], round(o[1] - centre[0]), round(o[2] - centre[1]), round(o[3] - centre[2]),
                                 round(math.degrees(o[4]))) for o in hits[:6]])
    print(render(site_name))
