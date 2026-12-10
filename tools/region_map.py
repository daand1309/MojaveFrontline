"""Draw the four command regions on the game's own world map:  python3 tools/region_map.py

Output goes to research/sites/3d/regions.png and is not committed: it is drawn on the game's map picture.
Each point of the map belongs to the region of its nearest place.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from dashboard import texture                  # noqa: E402
from sim.command import REGION, region_of      # noqa: E402

TINT = {"Colonel Moore": (230, 80, 60), "Colonel Hsu": (70, 140, 240), "Colonel Everett": (240, 190, 40),
        "Colonel Gatlin": (80, 200, 110)}
# where each region's title fits without covering place names, on the 1600 pixel map
LABEL = {"Colonel Moore": (1330, 300), "Colonel Hsu": (420, 220), "Colonel Everett": (1390, 1480),
         "Colonel Gatlin": (320, 1180)}


def draw(size: int = 1600) -> Image.Image:
    places = json.loads((ROOT / "research/geography/regions.json").read_text())
    owner = region_of()
    base = np.array(Image.open(io.BytesIO(texture("wasteland_nv_1024_no_map.dds"))).convert("RGB")
                    .resize((size, size)), float)
    at = np.array([(p["u"] * size, p["v"] * size) for p in places])
    y, x = np.mgrid[0:size, 0:size]
    nearest = np.argmin([(x - px) ** 2 + (y - py) ** 2 for px, py in at], axis=0)
    colonels = list(TINT)
    area = np.array([colonels.index(owner[p["name"]]) for p in places])[nearest]
    base = base * 0.62 + np.array([TINT[c] for c in colonels], float)[area] * 0.38
    edge = np.zeros_like(area, bool)
    edge[1:] |= area[1:] != area[:-1]
    edge[:, 1:] |= area[:, 1:] != area[:, :-1]
    for shift in (1, 2):
        edge[shift:] |= edge[:-shift]
        edge[:, shift:] |= edge[:, :-shift]
    base[edge] = 20
    img = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(img)
    small, big = ImageFont.load_default(15), ImageFont.load_default(34)
    outline = {"fill": "white", "stroke_width": 3, "stroke_fill": "black", "anchor": "mm"}
    for p, (px, py) in zip(places, at):
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=TINT[owner[p["name"]]], outline="black", width=2)
        d.text((px, py + 15), p["name"], font=small, **outline)
    for i, colonel in enumerate(colonels):
        d.text(tuple(np.array(LABEL[colonel]) * size / 1600), f"{REGION[colonel].upper()}\n{colonel}", font=big, align="center", **outline)
    return img


if __name__ == "__main__":
    out = ROOT / "research/sites/3d/regions.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    draw().save(out)
    print(out)
