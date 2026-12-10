"""Browser view of the war running in the game:  python3 tools/dashboard.py ["<game folder>"]

Reads mf_state.txt and mf_war.log (written by ln_mf_war.txt) and serves a page on
http://127.0.0.1:8765. Read-only. Faction emblems come from your own game archive.
"""
import html
import io
import struct
import sys
import zlib
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_runtime import (COMMANDS, FACTIONS, GAUNTLET, INDEX, LEADERS, MAIN_HOST, PHASES, REGIONS,   # noqa: E402
                         RESOURCES, ROUTES, RUIN, UNITS)

GAME = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "games/Fallout - New Vegas")
COLOR = {0: "#555", 1: "#c8a45a", 2: "#b3261e", 3: "#3b78c2", 4: "#d9822b", 5: "#3f8f8f", 6: "#d46fd4",
         7: "#5b6bd6", 8: "#8b4a1c", 9: "#9aa0a6", 10: "#f2f2f2", 11: "#2f2fd0", 12: "#7fd0d0", 13: "#8e44ad"}


@lru_cache
def texture(want: str) -> bytes:
    """Read one texture (by file name) out of the texture BSA and convert it to PNG."""
    from PIL import Image
    with open(GAME / "Data/Fallout - Textures2.bsa", "rb") as f:
        _, _, _, flags, nfolders, nfiles, _, name_len, _ = struct.unpack("<4sIIIIIIII", f.read(36))
        folders = [struct.unpack("<QII", f.read(16)) for _ in range(nfolders)]
        records = []
        for _, count, _ in folders:
            f.read(f.read(1)[0])
            records += [struct.unpack("<QII", f.read(16)) for _ in range(count)]
        names = f.read(name_len).split(b"\0")
        _, size, offset = records[names.index(want.encode())]
        compressed = bool(flags & 4) != bool(size & 0x40000000)
        f.seek(offset)
        data = f.read(size & 0x3FFFFFFF)
        if flags & 0x100:
            data = data[data[0] + 1:]
        if compressed:
            data = zlib.decompress(data[4:])
    out = io.BytesIO()
    Image.open(io.BytesIO(data)).save(out, "PNG")
    return out.getvalue()


def read_state():
    state, tick = {i: (r["owner"], r["garrison"]) for i, r in enumerate(REGIONS)}, None
    path = GAME / "mf_state.txt"
    if path.exists():
        for line in path.read_text(errors="replace").splitlines():
            p = line.split()
            if p[:1] == ["T"]:
                tick = (float(p[1]), float(p[2]), int(float(p[3])) if len(p) > 3 else 0)
            elif p[:1] == ["R"]:
                state[int(p[1])] = (int(float(p[2])), float(p[3]))
    return tick, state


def read_stores() -> dict:
    """{faction: [at home, waiting, recruits, supplies, morale, places cut off, fallen]} from the game."""
    path = GAME / "mf_state.txt"
    rows = [line.split() for line in path.read_text(errors="replace").splitlines()] if path.exists() else []
    return {int(p[1]): [round(float(x)) for x in p[2:9]] for p in rows if p[:1] == ["F"] and len(p) == 9}


def route_lines(state, at) -> list:
    """The supply routes: green while convoys get through, red from the first lost place outward."""
    out = []
    for f, route in ROUTES.items():
        reached = set()
        for i, parent in route:
            forced = REGIONS[i]["name"] in GAUNTLET[f]          # convoys push through, at a price
            if (state[i][0] == f or forced) and (parent is None or parent in reached):
                reached.add(i)
            if parent is not None:
                color = ("#ff9a2a" if forced and state[i][0] not in (0, f) else COLOR[f]) if i in reached else "#ff2a2a"
                dash = "" if i in reached else ' stroke-dasharray="6 6"'
                out.append(f'<line x1="{at[parent][0]}" y1="{at[parent][1]}" x2="{at[i][0]}" y2="{at[i][1]}" '
                           f'stroke="{color}" stroke-width="5" stroke-opacity=".8"{dash}/>')
    return out


def read_events(limit=30):
    path = GAME / "mf_war.log"
    if not path.exists():
        return []
    rows = [line.split() for line in path.read_text(errors="replace").splitlines()]
    return [tuple(int(float(x)) for x in r) for r in rows if len(r) == 4][-limit:][::-1]


def read_orders(limit=12):
    path = GAME / "mf_ops.log"
    return path.read_text(errors="replace").split("\n")[-limit - 1:][::-1] if path.exists() else []


def unit_men(state) -> list:
    """Manpower by unit: (army, commander, unit, men now, men at the start, places held, places)."""
    def at_start(i):
        name = REGIONS[i]["name"]
        return 0 if name == RUIN else MAIN_HOST.get(name, REGIONS[i]["garrison"])

    units = [(f, COMMANDS[k][1], leader, places) for f, k, _, leader, places in UNITS]
    units.append((2, "Legate Lanius", "main host", [INDEX[name] for name in MAIN_HOST]))
    return [(f, boss, leader, round(sum(state[i][1] for i in places if state[i][0] == f)),
             sum(at_start(i) for i in places if REGIONS[i]["owner"] == f),
             sum(state[i][0] == f for i in places), len(places)) for f, boss, leader, places in units]


def units_table(state) -> str:
    rows = "".join(
        f'<tr style="color:{COLOR[f]}"><td>{boss}</td><td>{leader}</td><td>{men} / {start}</td>'
        f"<td>{held} / {total}</td></tr>" for f, boss, leader, men, start, held, total in unit_men(state))
    return f"<h3>Units</h3><table><tr><th>Command</th><th>Unit</th><th>Men</th><th>Places</th></tr>{rows}</table>"


def stores_table() -> str:
    stores = read_stores()
    if not stores:
        return "<h3>Stores</h3><p>none reported by the game yet</p>"
    names = ["at home", "waiting at the gate", "recruits", "supplies", "morale", "places cut off", "fallen"]
    head = "".join(f"<th>{FACTIONS[f][0]}</th>" for f in stores)
    rows = "".join(f"<tr><td>{name}</td>" + "".join(f"<td>{stores[f][n]}</td>" for f in stores) + "</tr>"
                   for n, name in enumerate(names))
    gates = ", ".join(f"{FACTIONS[f][0]}: {RESOURCES[f]['gate']}" for f in RESOURCES)
    return f"<h3>Stores</h3><table><tr><th></th>{head}</tr>{rows}</table><p>Gates - {gates}</p>"


def page() -> str:
    tick, state = read_state()
    when = f"war tick {tick[0]:g}, game hour {tick[1]:.1f}, {PHASES[tick[2]]}" if tick else \
        "no state from the game yet - showing the starting map"
    at = [(round(r["u"] * 1024), round(r["v"] * 1024)) for r in REGIONS]
    svg = ['<image href="/map.png" width="1024" height="1024"/>']
    svg += [f'<line x1="{at[i][0]}" y1="{at[i][1]}" x2="{at[n][0]}" y2="{at[n][1]}" stroke="#fff" '
            f'stroke-opacity=".18"/>' for i, r in enumerate(REGIONS) for n in r["near"] if n > i]
    svg += route_lines(state, at)
    held = {}
    for i, place in enumerate(REGIONS):
        owner, garrison = state[i]
        (x, y), name = at[i], html.escape(place["name"])
        label = FACTIONS[owner][0] if owner else "unclaimed"
        held[owner] = held.get(owner, 0) + 1
        svg.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#111" stroke="{COLOR[owner]}" stroke-width="4">'
                   f'<title>{name}: {label}, garrison {garrison:g}</title></circle>')
        if place["hq"]:
            who = ", ".join(sorted({n for n, _ in LEADERS.get(place["hq"], [])})) or "headquarters"
            svg.append(f'<path d="M{x + 8} {y - 4}v-24h20l-6 7 6 7h-20" fill="{COLOR[place["hq"]]}" stroke="#fff">'
                       f'<title>{FACTIONS[place["hq"]][0]} HQ: {html.escape(who)}</title></path>')
        if place["cp"]:
            svg.append(f'<rect x="{x - 15}" y="{y - 15}" width="30" height="30" fill="none" stroke="#fff" '
                       f'stroke-width="2" stroke-dasharray="5 3"><title>checkpoint: {name}</title></rect>')
        if owner and FACTIONS[owner][1]:
            svg.append(f'<image href="/icon/{owner}.png" x="{x - 9}" y="{y - 9}" width="18" height="18"/>')
        svg.append(f'<text x="{x}" y="{y + 22}" fill="{COLOR[owner]}">{name}</text>')
    log = "".join(
        f"<li>tick {t}: {FACTIONS[a][0]} {'<b>takes</b>' if won else 'is repelled at'} "
        f"{html.escape(REGIONS[r]['name'])}</li>" for t, a, r, won in read_events())
    legend = "".join(f'<span style="color:{COLOR[f]}">&#9679; {FACTIONS[f][0] if f else "unclaimed"} {n}</span> '
                     for f, n in sorted(held.items(), key=lambda kv: -kv[1]))
    return (f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="5">'
            f"<title>Mojave Frontlines debug</title><style>body{{background:#181410;color:#e8d9b0;"
            f"font:14px sans-serif;display:flex;gap:16px}}text{{text-anchor:middle;"
            f"font:10px sans-serif;paint-order:stroke;stroke:#000;stroke-width:3px}}li b{{color:#ff9a4a}}</style>"
            f'<svg viewBox="0 0 1024 1024" style="flex:3;align-self:flex-start;max-height:96vh">'
            f'{"".join(svg)}</svg><div style="flex:1"><h2>Mojave Frontlines</h2><p>{when}</p>'
            f"<p>{legend}</p>{stores_table()}{units_table(state)}<h3>Orders</h3><ul>"
            f'{"".join(f"<li>{html.escape(line)}</li>" for line in read_orders() if line.strip())}</ul>'
            f"<h3>Battles</h3><ul>{log}</ul></div>")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/icon/"):
                emblem = FACTIONS[int(self.path[6:-4])][1]
                body, kind = texture(f"reputations_{emblem}.dds"), "image/png"
            elif self.path == "/map.png":
                body, kind = texture("wasteland_nv_1024_no_map.dds"), "image/png"
            else:
                body, kind = page().encode(), "text/html; charset=utf-8"
        except Exception as e:   # show the problem instead of dropping the connection
            self.send_error(500, str(e)[:200])
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    print("dashboard on http://127.0.0.1:8765  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
