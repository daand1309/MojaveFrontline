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
from atlas import locations, markers         # noqa: E402
from gen_runtime import FACTIONS, regions     # noqa: E402

GAME = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "games/Fallout - New Vegas")
COLOR = {0: "#777", 1: "#c8a45a", 2: "#b3261e", 3: "#3b78c2", 4: "#7a5230", 5: "#3f8f4f"}
# where each war region sits: the map marker its game script renames
WAR_MARKER = {"south_corridor": "Primm", "se_nipton": "Nipton", "e_searchlight": "Camp Searchlight",
              "forlorn": "Camp Forlorn Hope", "novac": "Novac", "vegas_west": "Camp McCarran",
              "vegas_core": "Freeside's North Gate", "nw_redrock": "Red Rock Canyon",
              "ne_nellis": "Nellis Air Force Base", "dam": "Hoover Dam"}
# starting holders for the places the war does not simulate yet
HOLDER_COLOR = {"NCR": "#c8a45a", "LEGION": "#b3261e", "HOUSE": "#3b78c2", "KHANS": "#d9822b",
                "BOOMERS": "#3f8f8f", "INDEPENDENT": "#d46fd4", "PG": "#5b6bd6", "BOS": "#9aa0a6",
                "FIENDS": "#8b4a1c", "FOLLOWERS": "#f2f2f2", "REMNANTS": "#2f2fd0",
                "BRIGHT": "#7fd0d0", "UTOBITHA": "#8e44ad", "DESTROYED": "#555"}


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
    state, tick = {r[0]: (r[6], r[5]) for r in regions()}, None
    path = GAME / "mf_state.txt"
    if path.exists():
        for line in path.read_text(errors="replace").splitlines():
            p = line.split()
            if p[:1] == ["T"]:
                tick = (float(p[1]), float(p[2]))
            elif p[:1] == ["R"]:
                state[int(p[1])] = (int(float(p[2])), float(p[3]))
    return tick, state


def read_events(limit=30):
    path = GAME / "mf_war.log"
    if not path.exists():
        return []
    rows = [line.split() for line in path.read_text(errors="replace").splitlines()]
    return [tuple(int(float(x)) for x in r) for r in rows if len(r) == 4][-limit:][::-1]


def page() -> str:
    tick, state = read_state()
    regs = regions()
    when = f"war tick {tick[0]:g}, game hour {tick[1]:.1f}" if tick else \
        "no state from the game yet - showing the starting map"
    places = markers(GAME)

    def at(name):
        u, v = places[name]
        return round(u * 1024), round(v * 1024)

    svg = ['<image href="/map.png" width="1024" height="1024"/>']
    war = set(WAR_MARKER.values())
    for name, holder, u, v in locations(GAME)[0]:
        if name in war:
            continue
        x, y = round(u * 1024), round(v * 1024)
        svg.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{HOLDER_COLOR[holder]}" stroke="#000">'
                   f'<title>{html.escape(name)}: {holder}</title></circle>'
                   f'<text class="s" x="{x}" y="{y + 15}">{html.escape(name)}</text>')
    for i, rid, name, near, *_ in regs:
        x, y = at(WAR_MARKER[rid])
        svg += [f'<line x1="{x}" y1="{y}" x2="{at(WAR_MARKER[regs[n][1]])[0]}" '
                f'y2="{at(WAR_MARKER[regs[n][1]])[1]}" stroke="#fff" stroke-opacity=".25"/>'
                for n in near if n > i]
    for i, rid, name, *_ in regs:
        owner, garrison = state[i]
        x, y = at(WAR_MARKER[rid])
        svg.append(f'<circle cx="{x}" cy="{y}" r="22" fill="#111" stroke="{COLOR[owner]}" stroke-width="5">'
                   f'<title>{html.escape(name)}</title></circle>')
        if owner:
            svg.append(f'<image href="/icon/{owner}.png" x="{x - 17}" y="{y - 17}" width="34" height="34"/>')
        label = FACTIONS[owner][1] if owner else "unclaimed"
        svg.append(f'<text x="{x}" y="{y + 36}" fill="{COLOR[owner]}">{html.escape(name)}: '
                   f'{label} ({garrison:g})</text>')
    log = "".join(
        f"<li>tick {t}: {FACTIONS[a][1]} {'<b>takes</b>' if won else 'is repelled at'} "
        f"{html.escape(regs[r][2])}</li>" for t, a, r, won in read_events())
    legend = "".join(f'<span style="color:{c}">&#9679; {h}</span> ' for h, c in HOLDER_COLOR.items())
    return (f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="5">'
            f"<title>Mojave Frontlines debug</title><style>body{{background:#181410;color:#e8d9b0;"
            f"font:14px sans-serif;display:flex;gap:16px}}text{{fill:#e8d9b0;text-anchor:middle;"
            f"font:bold 13px sans-serif;paint-order:stroke;stroke:#000;stroke-width:3px}}"
            f"text.s{{font-weight:normal;font-size:10px}}li b{{color:#ff9a4a}}</style>"
            f'<svg viewBox="0 0 1024 1024" style="flex:3;align-self:flex-start;max-height:96vh">'
            f'{"".join(svg)}</svg><div style="flex:1"><h2>Mojave Frontlines</h2><p>{when}</p>'
            f"<p>Large circles: simulated now. Small dots: starting holder only.</p>"
            f"<p>{legend}</p><ul>{log}</ul></div>")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/icon/"):
                emblem = FACTIONS[int(self.path[6:-4])][2]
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
