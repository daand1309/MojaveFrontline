"""Fortify war places:  python3 tools/forts.py  (needs the game)

Writes research/geography/forts.json and posts.json (offsets from the map marker). Each piece is fitted against
the game's real meshes: it stands on the surface under it (road, deck or terrain) and is moved off anything it
would clip into. Check the result with tools/render3d.py. Not the same as having seen it in game.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army_group import NEW_OFFICERS, PLUGIN, SOLDIERS       # noqa: E402
from atlas import DEFAULT_GAME                # noqa: E402
from esm import records, text                 # noqa: E402
from mesh import model                        # noqa: E402
from render3d import FIGURE, KINDS, rotation, scene   # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "research/geography/forts.json"
SITE, SUBSTATION = "188 Trading Post", "El Dorado Substation"
SANDBAG, BARRIER, BANNER, POLE, FLAG = "0213F2", "05F342", "165AC1", "0F21A3", "13764F"
FIRE, AMMO, TENT, TABLE, RADIO, COT = "0E849C", "0F2174", "1384B4", "015832", "02942E", "08D33E"
# the stair lookout: the tall guard tower model has loose crates and boards hanging around it
TOWER = "17B7B4"
OFFICER_TENT = "128F25"                          # a walled tent with headroom
SHELTER = "13D25E"                               # open roof on four posts, for ground too uneven for walls
# camp life; the benches, bedrolls, campfire and work benches are usable by the player too
CAMPFIRE, SEAT, BEDROLL, WORKBENCH, RELOADING = "13E3FA", "151502", "1347CA", "075005", "15361F"
BIG_CRATE, CRATE, ARMS_CRATE, WATER = "085908", "0E2A08", "137BD9", "10AC4B"


def part(form, x=0, y=0, angle=0, lift=0, solid=True):
    """One object of a unit, relative to the unit's spot. Non-solid parts ride along without a clipping check."""
    return form, x, y, angle, lift, solid


def person(form, angle):
    return [part(form, angle=angle, lift=4)]


LANE, LANE_ALONG = 95, 320      # half width and half length of the way through a road block, kept empty
UPPER = -480            # the highway deck and the high ground, relative to the marker; None = the road below
# road blocks: (name, x, y, level, the axis the road runs along, +1 if the enemy comes from +axis)
GATES = [("north west", -1350, 1050, UPPER, "x", -1), ("north east", 1350, 1050, UPPER, "x", 1),
         ("south west", -1350, -950, UPPER, "x", -1), ("south east", 1350, -950, UPPER, "x", 1),
         ("lower north", 260, 2100, None, "y", 1), ("lower south", 0, -2050, None, "y", -1)]


def road_block(name, x, y, level, axis, out):
    """Two sandbag walls with a gap in the middle, a barrier each side of it, banners, a fire and ammunition."""
    # (along the road towards the enemy, across the road) -> world spot
    at = (lambda a, c: (x + out * a, y + c)) if axis == "x" else (lambda a, c: (x + c, y + out * a))
    turn = 0 if axis == "x" else 90
    across = (lambda dx, dy: abs(dy - y)) if axis == "x" else (lambda dx, dy: abs(dx - x))
    open_gap = lambda dx, dy: across(dx, dy) - 155 > LANE
    units = [("wall", at(0, c), [part(SANDBAG, angle=turn)], level, open_gap) for c in (-260, 260)]
    units += [("barrier", at(a, c), [part(BARRIER, angle=turn)], level, None) for a, c in ((150, -240), (-150, 240))]
    if level is not None:                       # one banner per highway block, on the outer edge
        units.append(("banner", at(0, 470 if y > 0 else -470), [part(BANNER, angle=turn + 90)], level, None))
    units += [("fire", at(-170, -330), [part(FIRE)], level, None),
              ("ammo", at(-130, 320), [part(AMMO, lift=21)], level, None)]
    return units


def layout():
    """[(name, spot, [parts], level, rule)] in the order they are placed; rule(x, y) rejects a spot."""
    # the command post is one rigid unit: the tent and what stands inside it
    units = [("command post", (-1180, -200), [
        part(SHELTER), part(TABLE, lift=24, solid=False), part(RADIO, lift=63, solid=False),
        part("Lieutenant Cobbett", 110, 0, 270, 4, False)], UPPER, None),
        ("command flag", (-1500, 150), [part(POLE), part(FLAG, lift=520)], UPPER, None),
        ("watchtower", (2150, -750), [part(TOWER, angle=90)], UPPER, None)]
    for gate in GATES:
        units += road_block(*gate)
    camp = [("barracks", (-2150, -850), [part(TENT), part(BEDROLL, -150, 0, 0, 0, False),
                                          part(BEDROLL, 60, 0, 0, 0, False), part(AMMO, 220, -80, 0, 21, False)]),
            ("mess fire", (-1900, 520), [part(CAMPFIRE, lift=3)]),
            ("mess bench", (-1900, 650), [part(SEAT)]), ("mess bench", (-1900, 390), [part(SEAT)]),
            ("water", (-2300, 250), [part(WATER)]),
            ("work bench", (-1700, -620), [part(WORKBENCH, lift=17)]),
            ("reloading bench", (-1850, -620), [part(RELOADING)]),
            ("supplies", (-2400, -300), [part(BIG_CRATE)]), ("supplies", (-2380, -80), [part(CRATE)]),
            ("arms crate", (-2420, -520), [part(ARMS_CRATE, lift=60)])]
    units += [(name, spot, parts, UPPER, None) for name, spot, parts in camp]
    units.append(("Sergeant Dawson", (-1200, -950), person("Sergeant Dawson", 270), UPPER, None))
    # F1 Platoon: (spot, level, facing) for each corporal and four privates
    squads = [
        # F1-1 holds the north highway
        [((-1230, 930), UPPER, 270), ((-1230, 1170), UPPER, 270), ((-1230, 860), UPPER, 270),
         ((1230, 930), UPPER, 90), ((1230, 1170), UPPER, 90)],
        # F1-2 holds the south highway
        [((-1230, -1070), UPPER, 270), ((-1230, -830), UPPER, 270), ((-1230, -1140), UPPER, 270),
         ((1230, -1070), UPPER, 90), ((1230, -830), UPPER, 90)],
        # F1-3: reserve at the command post, and one watching each lower road
        [((-1850, 100), UPPER, 90), ((-1750, 100), UPPER, 90), ((-1650, 100), UPPER, 90),
         ((260, 1950), None, 0), ((0, -1900), None, 180)]]
    for s, men in enumerate(squads):
        for i, (spot, level, facing) in enumerate(men):
            units.append((SOLDIERS[5 * s + i], spot, person(f"{PLUGIN}:{0xA00 + 5 * s + i:06X}", facing), level, None))
    return units


class Ground:
    """The place's real surfaces and obstacles."""

    def __init__(self, items):
        self.tris = np.concatenate([t for kind, _, t in items if kind in ("terrain", "vanilla")])
        self.terrain = next(t for kind, _, t in items if kind == "terrain")
        solid = np.concatenate([t for kind, _, t in items if kind in ("vanilla", "local")])
        a, b, c = solid[:, 0], solid[:, 1], solid[:, 2]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        which = np.repeat(np.arange(len(solid)), np.minimum(np.ceil(area / 150).astype(int), 4000))
        r = np.random.default_rng(0).random((len(which), 2))
        r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
        inside = a[which] + r[:, :1] * (b - a)[which] + r[:, 1:] * (c - a)[which]
        self.points = np.concatenate([inside, a, b, c, (a + b) / 2, (b + c) / 2, (c + a) / 2])

    @staticmethod
    def hits(tris, x, y):
        """Heights at which a vertical line through (x, y) crosses the triangles."""
        a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
        det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(det) > 1e-6
        a, b, c, det = a[ok], b[ok], c[ok], det[ok]
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / det
        v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / det
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        return (u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[inside]

    def surface(self, x, y, near, level=None, terrain=None):
        """The surface at (x, y): the one within 90 of an absolute level (None if there is none), or without a
        level the highest no more than 150 above the terrain (not a deck overhead)."""
        if level is not None:
            found = self.hits(near, x, y)
            found = found[np.abs(found - level) <= 90]
            return found.max() if len(found) else None
        under = self.hits(self.terrain_near if terrain is None else terrain, x, y)
        if not len(under):
            return None                       # past the edge of the loaded terrain
        base = under.max()
        found = self.hits(near, x, y)
        return max(base, found[found <= base + 150].max(initial=base))

    def window(self, x, y, reach):
        for name, source in (("tris_near", self.tris), ("terrain_near", self.terrain)):
            lo, hi = source[:, :, :2].min(1), source[:, :, :2].max(1)
            keep = (lo[:, 0] <= x + reach) & (hi[:, 0] >= x - reach) & (lo[:, 1] <= y + reach) & (hi[:, 1] >= y - reach)
            setattr(self, name, source[keep])
            setattr(self, "near_boxes" if name == "tris_near" else "terrain_boxes",
                    (source[keep], lo[keep], hi[keep]))
        p = self.points
        self.points_near = p[(np.abs(p[:, 0] - x) <= reach) & (np.abs(p[:, 1] - y) <= reach)]


def bounds(form, shapes):
    v = shapes[form].reshape(-1, 3)
    return v.min(0), v.max(0)


def corners(x, y, angle, lo, hi):
    pts = np.array([(px, py, 0) for px in (lo[0], hi[0]) for py in (lo[1], hi[1])], float)
    pts = pts @ rotation(0, 0, np.radians(angle)).T + (x, y, 0)
    return pts[:, :2].min(0), pts[:, :2].max(0)


BURIED, FLOATING = 35, 30     # how far the surface may rise into a model, or a model hang over it (a person is 128)


def under(ground, lo, hi, want):
    """Surface heights sampled all over a footprint; None where there is nothing to stand on."""
    steps = lambda a, b: np.linspace(a + 5, b - 5, max(3, int((b - a) // 60) + 1))
    # only the triangles that reach under this footprint, or each sample would scan the whole place
    local = [boxes[0][(boxes[1][:, 0] <= hi[0]) & (boxes[2][:, 0] >= lo[0]) & (boxes[1][:, 1] <= hi[1])
                      & (boxes[2][:, 1] >= lo[1])] for boxes in (ground.near_boxes, ground.terrain_boxes)]
    return [ground.surface(x, y, local[0], want, local[1]) for x in steps(lo[0], hi[0]) for y in steps(lo[1], hi[1])]


def fit(ground, centre, shapes, spot, parts, level, rule, taken):
    """The nearest free (dx, dy, floor) to the wanted spot, or None."""
    big = max(bounds(p[0], shapes)[1][0] - bounds(p[0], shapes)[0][0] for p in parts) > 200
    reach, step = (900, 60) if big else (400, 40)
    steps = range(-reach // step * step, reach + 1, step)
    ground.window(centre[0] + spot[0], centre[1] + spot[1], reach + 500)
    for ox, oy in sorted(((i, j) for i in steps for j in steps), key=lambda o: o[0] ** 2 + o[1] ** 2):
        dx, dy = spot[0] + ox, spot[1] + oy
        if rule and not rule(dx, dy):
            continue
        first = parts[0]
        lo, hi = corners(centre[0] + dx, centre[1] + dy, first[3], *bounds(first[0], shapes))
        want = None if level is None else centre[2] + level
        heights = under(ground, lo, hi, want)
        if None in heights or max(heights) - min(heights) > BURIED + FLOATING:      # off an edge, or too steep
            continue
        floor = (max(heights) + min(heights)) / 2
        boxes = []
        for form, px, py, angle, lift, solid in parts:
            if not solid:
                continue
            blo, bhi = bounds(form, shapes)
            lo, hi = corners(centre[0] + dx + px, centre[1] + dy + py, angle, blo, bhi)
            if lift < 100:                                       # it stands on the ground
                ground_here = under(ground, lo, hi, want)
                if None in ground_here or max(ground_here) - floor > BURIED or floor - min(ground_here) > FLOATING:
                    break
            bottom, top = floor + max(lift + blo[2], 60 if big else 22), floor + lift + bhi[2]   # tents cover pebbles
            p = ground.points_near
            clash = ((p[:, 0] > lo[0] + 4) & (p[:, 0] < hi[0] - 4) & (p[:, 1] > lo[1] + 4) & (p[:, 1] < hi[1] - 4)
                     & (p[:, 2] > bottom) & (p[:, 2] < top)).sum() > (12 if big else 2)
            overlap = any((lo < h - 8).all() and (hi > l + 8).all() and bottom < t and top > b
                          for l, h, b, t in taken)
            if clash or overlap:
                break
            boxes.append((lo, hi, bottom, top))
        else:
            taken += boxes
            return dx, dy, floor
    return None


def substation_layout():
    """Captain Jinx runs F Company from here; the platoon's officers stand outside the command tent."""
    return [("command post", (1120, 2460), [
        part(OFFICER_TENT, angle=90), part(TABLE, lift=24, solid=False), part(RADIO, lift=63, solid=False),
        part(COT, 200, 150, 90, 4, False), part(AMMO, 200, -150, 0, 21, False),
        part("Captain Jinx", -120, 0, 180, 4, False)], None, None),
        ("command flag", (500, 2100), [part(POLE), part(FLAG, lift=520)], None, None),
        ("Lieutenant", (500, 2350), person("F2 lieutenant", 270), None, None),
        ("Sergeant", (500, 2550), person("F2 sergeant", 270), None, None)]


def keep_clear(centre, items, gates=GATES):
    """Boxes (lo, hi, bottom, top) nothing may enter: the lane through each road block and room around NPCs."""
    out = []
    for _, x, y, level, axis, _ in gates:
        half = np.array((LANE_ALONG, LANE) if axis == "x" else (LANE, LANE_ALONG))
        mid = centre[:2] + (x, y)
        z = (centre[2] + level - 100, centre[2] + level + 300) if level is not None else (-np.inf, centre[2] - 700)
        out.append((mid - half, mid + half, *z))
    for kind, _, tris in items:
        if kind == "local":
            v = tris.reshape(-1, 3)
            mid = (v.min(0) + v.max(0))[:2] / 2
            out.append((mid - 180, mid + 180, v[:, 2].min() - 50, v[:, 2].max() + 50))
    return out


# where each team walks, as rough points; each is moved to the nearest spot of the game's walking mesh
ROUTES = {"south": [(-1650, -950), (0, -900), (1650, -950), (0, -900)],
          "north": [(-1500, 250), (-1550, 1050), (0, 950), (1550, 1050), (0, 950)]}


def waypoints(centre, rows) -> dict:
    """{team: [(dx, dy, dz)]} on the highway level, away from anything the mod places."""
    mesh_points, world = [], None
    for rtype, _, subs in records(DEFAULT_GAME / "Data/FalloutNV.esm", {"WRLD"}):
        if rtype == "WRLD":
            world = text(subs, "EDID")
        elif rtype == "NAVM" and world == "WastelandNV":
            v = np.frombuffer(subs["NVVX"][0], "<f4").reshape(-1, 3)
            t = np.frombuffer(subs["NVTR"][0], "<u2").reshape(-1, 8)[:, :3]
            mesh_points.append(v[t].mean(1))
    p = np.concatenate(mesh_points) - centre
    p = p[(np.abs(p[:, :2]) < 3000).all(1) & (np.abs(p[:, 2] - UPPER) <= 90)]
    props = np.array([r[1:3] for r in rows if ":" not in r[0]])
    p = p[(np.linalg.norm(p[:, None, :2] - props[None], axis=2) > 90).all(1)]
    return {team: [[int(c) for c in p[np.argmin(np.linalg.norm(p[:, :2] - spot, axis=1))]] for spot in route]
            for team, route in ROUTES.items()}


def build():
    wanted = {SANDBAG, BARRIER, BANNER, POLE, FLAG, FIRE, AMMO, TOWER, TENT, OFFICER_TENT, SHELTER, TABLE,
              RADIO, COT, CAMPFIRE, SEAT, BEDROLL, WORKBENCH, RELOADING, BIG_CRATE, CRATE, ARMS_CRATE, WATER}
    shapes = {f"{f:06X}": model(text(s, "MODL"))
              for _, f, s in records(DEFAULT_GAME / "Data/FalloutNV.esm", KINDS) if f"{f:06X}" in wanted}
    # the substation's platoon officers, by the names the army group gives them
    f2 = [name for name, post in NEW_OFFICERS if post == SUBSTATION and name != "Captain Jinx"]
    forts, posts = {}, {}
    for site, units, gates in ((SITE, layout(), GATES), (SUBSTATION, substation_layout(), [])):
        centre, items = scene(site)
        ground = Ground(items)
        rows, taken = [], keep_clear(centre, items, gates)
        for name, spot, parts, level, rule in units:
            parts = [(f2[name == "Sergeant"] if p[0].startswith("F2") else p[0], *p[1:]) for p in parts]
            for form, *_ in parts:
                shapes.setdefault(form, FIGURE)              # people
            found = fit(ground, centre, shapes, spot, parts, level, rule, taken)
            if not found:
                print("no free spot, left out:", site, name, spot)
                continue
            dx, dy, floor = found
            if (dx, dy) != spot:
                print(f"{site}: moved {name}: {spot} -> {(dx, dy)}")
            for form, px, py, angle, lift, _ in parts:
                offset = [int(dx + px), int(dy + py), int(round(floor + lift - centre[2]))]
                if form.startswith(("Captain", "Lieutenant", "Sergeant")):
                    posts[form] = [site, *offset, angle]
                else:
                    rows.append([form, *offset, angle])
        forts[site] = rows
        if site == SITE:
            OUT.with_name("patrols.json").write_text(json.dumps(waypoints(centre, rows), indent=1) + "\n")
    return forts, posts


if __name__ == "__main__":
    forts, posts = build()
    OUT.write_text(json.dumps(forts, indent=1) + "\n")
    OUT.with_name("posts.json").write_text(json.dumps(posts, indent=1) + "\n")
