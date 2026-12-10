"""Draw each army's regions on the game's own world map:  python3 tools/region_map.py

Output goes to research/sites/3d/regions_<army>.png and is not committed: it is drawn on the game's map picture.
Each point of the map belongs to the region of its nearest place. The NCR's map also shows its supply road.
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
from gen_runtime import NCR, ROUTES            # noqa: E402
from sim.command import REGION, region_of      # noqa: E402

PLACES = json.loads((ROOT / "research/geography/regions.json").read_text())
RED, BLUE, GOLD, GREEN = (230, 80, 60), (70, 140, 240), (240, 190, 40), (80, 200, 110)
# where each region's title fits without covering place names, on a 1600 pixel map
NCR_TITLES = {"Colonel Moore": (1330, 300, RED), "Colonel Hsu": (420, 220, BLUE),
              "Colonel Everett": (1390, 1480, GOLD), "Colonel Gatlin": (320, 1180, GREEN)}
LEGION_ZONES = {          # everything not listed is Vulpes's ground behind NCR lines
    "Legate Lanius": ["The Fort", "Legate's Camp"],
    "Aurelius of Phoenix": ["Cottonwood Cove", "Legion Raid Camp", "Nipton", "Camp Searchlight", "Ranger Station Echo",
                            "Mojave Outpost", "Primm", "NCR Correctional Facility", "Powder Ganger Camp North",
                            "Powder Ganger Camp South", "Powder Ganger Camp East", "Powder Ganger Camp West",
                            "Goodsprings"],
    "Dead Sea": ["Nelson", "Techatticup Mine", "Camp Forlorn Hope", "Novac", "Ranger Station Charlie", "HELIOS One",
                 "REPCONN Test Site", "Black Mountain", "Hidden Valley", "El Dorado Substation", "188 Trading Post",
                 "Boulder City", "Hoover Dam", "Ranger Station Delta", "Ranger Station Alpha"],
}
LEGION_NAMES = {"Legate Lanius": "ACROSS THE RIVER", "Aurelius of Phoenix": "SOUTHERN RAIDING GROUND",
                "Dead Sea": "COLORADO FRONT", "Vulpes Inculta": "BEHIND NCR LINES"}
LEGION_TITLES = {"Legate Lanius": (1390, 930, RED), "Aurelius of Phoenix": (420, 1200, GOLD),
                 "Dead Sea": (1330, 1480, GREEN), "Vulpes Inculta": (420, 220, BLUE)}


def draw(owner: dict, titles: dict, names: dict, route=(), size: int = 1600) -> Image.Image:
    base = np.array(Image.open(io.BytesIO(texture("wasteland_nv_1024_no_map.dds"))).convert("RGB")
                    .resize((size, size)), float)
    at = np.array([(p["u"] * size, p["v"] * size) for p in PLACES])
    y, x = np.mgrid[0:size, 0:size]
    nearest = np.argmin([(x - px) ** 2 + (y - py) ** 2 for px, py in at], axis=0)
    leaders = list(titles)
    area = np.array([leaders.index(owner[p["name"]]) for p in PLACES])[nearest]
    base = base * 0.62 + np.array([titles[c][2] for c in leaders], float)[area] * 0.38
    edge = np.zeros_like(area, bool)
    edge[1:] |= area[1:] != area[:-1]
    edge[:, 1:] |= area[:, 1:] != area[:, :-1]
    for shift in (1, 2):
        edge[shift:] |= edge[:-shift]
        edge[:, shift:] |= edge[:, :-shift]
    base[edge] = 20
    img = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(img)
    for i, parent in route:
        if parent is not None:
            d.line([tuple(at[parent]), tuple(at[i])], fill=(255, 255, 255), width=5)
    small, big = ImageFont.load_default(15), ImageFont.load_default(34)
    outline = {"fill": "white", "stroke_width": 3, "stroke_fill": "black", "anchor": "mm"}
    for p, (px, py) in zip(PLACES, at):
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=titles[owner[p["name"]]][2], outline="black", width=2)
        d.text((px, py + 15), p["name"], font=small, **outline)
    for leader, (tx, ty, _) in titles.items():
        d.text((tx * size / 1600, ty * size / 1600), f"{names[leader]}\n{leader}", font=big, align="center", **outline)
    return img


def legion_zones() -> dict:
    listed = {place: leader for leader, places in LEGION_ZONES.items() for place in places}
    return {p["name"]: listed.get(p["name"], "Vulpes Inculta") for p in PLACES}


if __name__ == "__main__":
    out = ROOT / "research/sites/3d"
    out.mkdir(parents=True, exist_ok=True)
    draw(region_of(), NCR_TITLES, {c: r.upper() for c, r in REGION.items()}, ROUTES[NCR]).save(out / "regions_ncr.png")
    draw(legion_zones(), LEGION_TITLES, LEGION_NAMES).save(out / "regions_legion.png")
    print(out)
