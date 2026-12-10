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
from gen_runtime import FACTIONS, regions     # noqa: E402

GAME = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "games/Fallout - New Vegas")
COLOR = {0: "#777", 1: "#c8a45a", 2: "#b3261e", 3: "#3b78c2", 4: "#7a5230", 5: "#3f8f4f"}
# schematic positions, not game coordinates
POS = {"south_corridor": (170, 520), "se_nipton": (360, 560), "e_searchlight": (600, 520),
       "forlorn": (590, 370), "novac": (380, 420), "vegas_west": (170, 300), "vegas_core": (360, 230),
       "nw_redrock": (130, 100), "ne_nellis": (560, 100), "dam": (690, 260)}


@lru_cache
def icon(name: str) -> bytes:
    """Read one emblem out of the texture BSA and convert it to PNG."""
    from PIL import Image
    want = f"reputations_{name}.dds"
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
    svg = [f'<line x1="{POS[a[1]][0]}" y1="{POS[a[1]][1]}" x2="{POS[regs[n][1]][0]}" '
           f'y2="{POS[regs[n][1]][1]}" stroke="#444"/>' for a in regs for n in a[3] if n > a[0]]
    for i, rid, name, *_ in regs:
        owner, garrison = state[i]
        x, y = POS[rid]
        svg.append(f'<circle cx="{x}" cy="{y}" r="34" fill="#111" stroke="{COLOR[owner]}" stroke-width="6"/>')
        if owner:
            svg.append(f'<image href="/icon/{owner}.png" x="{x - 26}" y="{y - 26}" width="52" height="52"/>')
        label = FACTIONS[owner][1] if owner else "unclaimed"
        svg.append(f'<text x="{x}" y="{y + 54}">{html.escape(name)}</text>'
                   f'<text x="{x}" y="{y + 70}" fill="{COLOR[owner]}">{label} · garrison {garrison:g}</text>')
    log = "".join(
        f"<li>tick {t}: {FACTIONS[a][1]} {'<b>takes</b>' if won else 'is repelled at'} "
        f"{html.escape(regs[r][2])}</li>" for t, a, r, won in read_events())
    return (f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2">'
            f"<title>Mojave Frontlines debug</title><style>body{{background:#181410;color:#e8d9b0;"
            f"font:14px sans-serif;display:flex;gap:24px}}text{{fill:#e8d9b0;text-anchor:middle;"
            f"font:13px sans-serif}}li b{{color:#ff9a4a}}</style><svg viewBox=\"0 0 800 660\" style=\"flex:1;max-width:800px;align-self:flex-start\">"
            f'{"".join(svg)}</svg><div><h2>Mojave Frontlines</h2><p>{when}</p><ul>{log}</ul></div>')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/icon/"):
                body, kind = icon(FACTIONS[int(self.path[6:-4])][2]), "image/png"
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
