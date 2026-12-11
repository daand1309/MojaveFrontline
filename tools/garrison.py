"""Give each company its soldiers:  python3 tools/garrison.py  (needs the game)

Writes research/geography/garrison.json: for every place where platoon officers stand, the captain's spot (inside an
NCR building, or a command tent where there is none), each sergeant's guard with three troopers, and the ring the
lieutenants walk. Spots are fitted to the game's meshes like the forts. Not the same as having seen it in game.

Left out: places that already have forts, and Hoover Dam.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from army_group import LEGION_DECANI, NEW_OFFICERS, PLUGIN                              # noqa: E402
from atlas import DEFAULT_GAME                                                          # noqa: E402
from esm import records, text                                                           # noqa: E402
from forts import (OFFICER_TENT, OUT, Ground, fit, keep_clear, part, person,            # noqa: E402
                   substation_layout)
from mesh import model                                                                  # noqa: E402
from render3d import FIGURE, KINDS, scene                                               # noqa: E402

GARRISON = OUT.with_name("garrison.json")
TROOPER = f"{PLUGIN}:000B00"
SKIP = {"188 Trading Post", "El Dorado Substation", "Hoover Dam"}
# the interior side of the front door of the NCR's own building at these places
INSIDE = {"Mojave Outpost": "1437B9", "Camp Forlorn Hope": "13FD69", "HELIOS One": "0D7F0C"}


def doors() -> dict:
    """{interior door: (where one arrives, heading, as offsets from that door)}"""
    refs = {}
    wanted = set(INSIDE.values())
    for kind, formid, subs in records(DEFAULT_GAME / "Data/FalloutNV.esm", {"CELL", "WRLD"}):
        if kind == "REFR":
            refs[f"{formid:06X}"] = (struct.unpack_from("<fff", subs["DATA"][0]), subs.get("XTEL", [None])[0])
    out = {}
    for _, tel in refs.values():
        if tel and (door := f"{struct.unpack_from('<I', tel)[0]:06X}") in wanted:
            x, y, z, _, _, heading = struct.unpack_from("<6f", tel, 4)
            at = refs[door][0]
            out[door] = ((x - at[0], y - at[1], z - at[2]), heading)
    return out


def walking_mesh(worldspace: str = "WastelandNV") -> np.ndarray:
    points, world = [], None
    for kind, _, subs in records(DEFAULT_GAME / "Data/FalloutNV.esm", {"WRLD"}):
        if kind == "WRLD":
            world = text(subs, "EDID")
        elif kind == "NAVM" and world == worldspace:
            v = np.frombuffer(subs["NVVX"][0], "<f4").reshape(-1, 3)
            t = np.frombuffer(subs["NVTR"][0], "<u2").reshape(-1, 8)[:, :3]
            points.append(v[t].mean(1))
    return np.concatenate(points)


def build() -> dict:
    by_place = {}
    for name, post in NEW_OFFICERS:
        if post not in SKIP:
            by_place.setdefault(post, []).append(name)
    tent = next(u for u in substation_layout() if u[0] == "command post")[2]
    wanted = {p[0] for p in tent if p[0] != "Captain Jinx"}
    shapes = {f"{f:06X}": model(text(s, "MODL"))
              for _, f, s in records(DEFAULT_GAME / "Data/FalloutNV.esm", KINDS) if f"{f:06X}" in wanted}
    mesh, arrive = walking_mesh(), doors()
    out = {"posts": {}, "props": {}, "rings": {}}
    for site, names in sorted(by_place.items()):
        rank = lambda r: [n for n in names if n.startswith(r)]
        centre, items = scene(site)
        near = mesh[(np.abs(mesh[:, :2] - centre[:2]) < 1800).all(1)] - centre
        if not len(near):
            print("no walking mesh, left out:", site)
            continue
        near = near[np.abs(near[:, 2] - np.median(near[:, 2])) <= 200]       # one level, not roofs or ditches
        snap = lambda x, y: near[np.argmin(np.linalg.norm(near[:, :2] - (x, y), axis=1))]
        ground, rows = Ground(items), []
        taken = keep_clear(centre, items, [])

        def stand(what, want, parts):
            spot = snap(*want)
            for p in parts:
                shapes.setdefault(p[0], FIGURE)
            found = fit(ground, centre, shapes, (int(spot[0]), int(spot[1])), parts, int(spot[2]), None, taken)
            if not found:
                print("no free spot, left out:", site, what)
                return None
            return found[0], found[1], found[2] - centre[2]

        for n, boss in enumerate(rank("Colonel") + rank("Captain")):
            if site in INSIDE:
                (x, y, z), heading = arrive[INSIDE[site]]
                step = 130 + 110 * n                                        # a few paces in from the door
                out["posts"][boss] = [site, int(x + step * math.sin(heading)), int(y + step * math.cos(heading)),
                                      int(z), int(math.degrees(heading) + 180) % 360, INSIDE[site]]
                continue
            parts = [(boss if p[0] == "Captain Jinx" else p[0], *p[1:]) for p in tent]
            if found := stand(boss, (-500 + 900 * n, -600), parts):
                for form, px, py, angle, lift, _ in parts:
                    at = [int(found[0] + px), int(found[1] + py), int(round(found[2] + lift))]
                    if form == boss:
                        out["posts"][boss] = [site, *at, angle]
                    else:
                        rows.append([form, *at, angle])
        sergeants = rank("Sergeant")
        for k, sergeant in enumerate(sergeants):
            turn = 2 * math.pi * (k + 0.25) / len(sergeants)
            facing = int(math.degrees(math.atan2(math.sin(turn), math.cos(turn)))) % 360     # outward
            base = (750 * math.sin(turn), 750 * math.cos(turn))
            side = (math.cos(turn), -math.sin(turn))
            for who, across, back in ((sergeant, 0, 0), (TROOPER, -140, 0), (TROOPER, 140, 0), (TROOPER, 0, -150)):
                want = (base[0] + across * side[0] + back * math.sin(turn),
                        base[1] + across * side[1] + back * math.cos(turn))
                if found := stand(who, want, person(who, facing)):
                    at = [int(found[0]), int(found[1]), int(round(found[2] + 4))]
                    if who == TROOPER:
                        rows.append([TROOPER, *at, facing])
                    else:
                        out["posts"][sergeant] = [site, *at, facing]
        if rank("Lieutenant"):
            route = [[int(c) for c in snap(x, y)] for x, y in ((-900, 900), (900, 900), (900, -900), (-900, -900))]
            out["rings"][site] = {"route": route, "who": rank("Lieutenant")}
        out["props"][site] = rows
        print(site, len(rows), "pieces and men", flush=True)
    out["legion"] = {}
    for n, (name, site) in enumerate(LEGION_DECANI):
        centre, items = scene(site)
        near = mesh[(np.abs(mesh[:, :2] - centre[:2]) < 1800).all(1)] - centre
        if not len(near):
            print("no walking mesh, left out:", site)
            continue
        near = near[np.abs(near[:, 2] - np.median(near[:, 2])) <= 200]
        spot = near[np.argmin(np.linalg.norm(near[:, :2] - (0, -400), axis=1))]
        form = f"{PLUGIN}:{0xC10 + n:06X}"
        shapes[form] = FIGURE
        found = fit(Ground(items), centre, shapes, (int(spot[0]), int(spot[1])), person(form, 180), int(spot[2]),
                    None, keep_clear(centre, items, []))
        if found:
            out["legion"][site] = [[form, int(found[0]), int(found[1]), int(round(found[2] - centre[2] + 4)), 180]]
            print(site, name, flush=True)
    return out


if __name__ == "__main__":
    GARRISON.write_text(json.dumps(build(), indent=1) + "\n")
