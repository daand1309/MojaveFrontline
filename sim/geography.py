"""Shared physical-site map adapter for the Python models and generated game scripts.

The original 54 map sites are stored in research/geography/regions.json; seven Strip and Freeside
sites were historically appended in tools/gen_runtime.py. Keep that construction here so every Python
consumer sees the same 61 sites and stable persisted indices. The strategic regions in sim/data.py are
a separate, coarser layer and are intentionally not inferred from this physical map.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "research/geography/regions.json"

# name, marker, fort, starting garrison, holder, adjacent appended site names
APPENDED_SITES = (
    ("Lucky 38", "13BB17", 5, 24, 3, ("Gomorrah", "The Tops")),
    ("Gomorrah", "13BB1D", 3, 20, 14, ("Lucky 38", "The Tops", "Ultra-Luxe")),
    ("The Tops", "13BADC", 3, 20, 16, ("Lucky 38", "Gomorrah", "Ultra-Luxe")),
    ("Ultra-Luxe", "13BABD", 3, 16, 15, ("Gomorrah", "The Tops")),
    ("Atomic Wrangler", "112780", 1, 12, 6,
     ("Silver Rush", "King's School of Impersonation", "Freeside's East Gate")),
    ("Silver Rush", "111510", 2, 12, 18, ("Atomic Wrangler", "Freeside's East Gate")),
    ("King's School of Impersonation", "11150F", 2, 16, 17,
     ("Atomic Wrangler", "Freeside's East Gate")),
)


def load_regions(path: Path | None = None) -> tuple[list[dict], int]:
    """Return the shared physical map and count of original, save-stable sites.

    Original map rows keep their ordering and numeric neighbour links. New sites are appended only;
    their string links are resolved after appending, and the existing Strip/Freeside map nodes are
    connected to them. Returned data is freshly decoded and may be safely adapted by a caller.
    """
    regions = json.loads((path or MAP).read_text())
    base_count = len(regions)
    names = {row["name"] for row in regions}
    if len(names) != base_count:
        raise ValueError("duplicate site name in base geography map")

    strip = regions[6]
    for i, (name, marker, fort, garrison, owner, near) in enumerate(APPENDED_SITES):
        if name in names:
            raise ValueError(f"appended site already exists in base map: {name}")
        regions.append({
            "name": name,
            "marker": marker,
            "u": round(strip["u"] + 0.002 * (i % 4), 4),
            "v": round(strip["v"] + 0.002 * (i // 4), 4),
            "fort": fort,
            "garrison": garrison,
            "owner": owner,
            "hq": 0,
            "cp": False,
            "near": list(near),
            "ground": [0, 0, 40],
        })
        names.add(name)

    by_name = {row["name"]: i for i, row in enumerate(regions)}
    for row in regions[base_count:]:
        try:
            row["near"] = [by_name[name] for name in row["near"]]
        except KeyError as exc:
            raise ValueError(f"unknown neighbour {exc.args[0]!r} for {row['name']}") from exc

    for index, additions in (
        (6, ("Lucky 38", "Gomorrah", "The Tops", "Ultra-Luxe")),
        (35, ("Atomic Wrangler", "Silver Rush", "King's School of Impersonation")),
    ):
        if index >= base_count:
            raise ValueError(f"base geography map is missing required connector site index {index}")
        region = regions[index]
        region["near"] = list(region["near"]) + [by_name[name] for name in additions]
        for name in additions:
            new_site = regions[by_name[name]]
            if index not in new_site["near"]:
                new_site["near"].append(index)

    # Keep any appended links reciprocal so both map adapters resolve the same neighbourhood graph.
    for index in range(base_count, len(regions)):
        for neighbour in regions[index]["near"]:
            if index not in regions[neighbour]["near"]:
                regions[neighbour]["near"].append(index)

    return regions, base_count
