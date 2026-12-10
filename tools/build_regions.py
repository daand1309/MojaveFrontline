"""Write research/geography/regions.json from the atlas (needs the game):  python3 tools/build_regions.py

The first ten entries keep the order of the original war slice, so saves made with it stay valid.
Neighbours are the three closest places on the map. That is geography, not a navmesh check:
no soldier route may be assumed from it.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME, locations     # noqa: E402
from esm import records, text                 # noqa: E402
from ground import offsets                    # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "research/geography/regions.json"
# short name by war index (0 = unclaimed); order of the first five matches the original slice
HOLDER = ["DESTROYED", "NCR", "LEGION", "HOUSE", "KHANS", "BOOMERS", "INDEPENDENT", "PG", "FIENDS",
          "BOS", "FOLLOWERS", "REMNANTS", "BRIGHT", "UTOBITHA"]
# marker name, fort, base garrison, starting holder - exactly as the first slice had them
FIRST = [("Primm", 1, 24, 1), ("Nipton", 0, 16, 2), ("Camp Searchlight", 1, 24, 1),
         ("Camp Forlorn Hope", 2, 32, 1), ("Novac", 1, 24, 0), ("Camp McCarran", 2, 32, 1),
         ("Freeside's North Gate", 5, 40, 3), ("Red Rock Canyon", 3, 24, 4),
         ("Nellis Air Force Base", 4, 24, 5), ("Hoover Dam", 3, 40, 1)]
RENAME = {"Freeside's North Gate": "The Strip"}
# faction index -> the place its leader sits (the Fort has no Mojave marker; Cottonwood Cove leads to it)
HQ = {"Hoover Dam": 1, "Cottonwood Cove": 2, "Freeside's North Gate": 3, "Red Rock Canyon": 4,
      "Nellis Air Force Base": 5, "NCR Correctional Facility": 7, "Hidden Valley": 9, "Follower's Outpost": 10,
      "Remnants Bunker": 11, "REPCONN Test Site": 12, "Black Mountain": 13,
      "South Vegas Ruins East Entrance": 8}   # Vault 3 is not on the Mojave map

# road chokepoints, chosen by eye from the map (not a navmesh check): where soldiers can later be posted
CHECKPOINTS = {"Mojave Outpost", "Primm", "Nipton", "Sloan", "Novac", "188 Trading Post", "Boulder City",
               "Freeside's East Gate"}


def marker_ids(game=DEFAULT_GAME) -> dict:
    out, world = {}, None
    for rtype, formid, subs in records(game / "Data/FalloutNV.esm", {"WRLD"}):
        if rtype == "WRLD":
            world = text(subs, "EDID")
        elif rtype == "REFR" and "XMRK" in subs and world == "WastelandNV":
            out.setdefault(text(subs, "FULL"), f"{formid:06X}")
    return out


def build() -> list:
    places = {name: (holder, u, v) for name, holder, u, v in locations()[0]}
    ids = marker_ids()
    first = {name for name, *_ in FIRST}
    rows = FIRST + [(n, 0, 16, HOLDER.index(h)) for n, (h, _, _) in places.items() if n not in first]
    out = [{"name": RENAME.get(n, n), "marker": ids[n], "u": round(places[n][1], 4),
            "v": round(places[n][2], 4), "fort": fort, "garrison": g, "owner": HQ.get(n, owner), "hq": HQ.get(n, 0), "cp": n in CHECKPOINTS}
           for n, fort, g, owner in rows]

    def dist(a, b):
        return (out[a]["u"] - out[b]["u"]) ** 2 + (out[a]["v"] - out[b]["v"]) ** 2

    links = [set() for _ in out]
    for a in range(len(out)):
        for b in sorted((b for b in range(len(out)) if b != a), key=lambda b: dist(a, b))[:3]:
            links[a].add(b)
            links[b].add(a)
    while True:   # join any islands through their closest pair
        seen, todo = {0}, [0]
        while todo:
            for n in links[todo.pop()] - seen:
                seen.add(n)
                todo.append(n)
        if len(seen) == len(out):
            break
        a, b = min(((a, b) for a in seen for b in range(len(out)) if b not in seen), key=lambda p: dist(*p))
        links[a].add(b)
        links[b].add(a)
    for place, near in zip(out, links):
        place["near"] = sorted(near)
    ground = offsets(DEFAULT_GAME / "Data/FalloutNV.esm", {p["name"]: p["marker"] for p in out})
    for place in out:
        place["ground"] = list(ground[place["name"]])
    return out


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print(len(data), "regions ->", OUT)
