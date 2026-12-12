"""Live war map in the browser:  python3 tools/map_server.py [<game folder>]

Reads the game's site-indexed ``mf_state.txt`` plus ``mf_alive.txt`` heartbeat. The read-only
``/catalog`` endpoint serves authored map/command/strategic-region metadata; ``/state`` keeps
its existing game-snapshot shape. Run locally at http://127.0.0.1:8766 (override with ``MF_MAP_PORT``). No game testing claimed.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME                       # noqa: E402
import gen_runtime as g                              # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sim.command import ORG, region_of                    # noqa: E402
from sim.data import REGIONS as STRATEGIC_REGIONS         # noqa: E402
from sim.site_regions import (                            # noqa: E402
    CROSSWALK_SCHEMA_VERSION,
    SITE_REGION_BASIS,
    SITE_TO_STRATEGIC_REGION,
)

STALE = 30
FACTION_COLORS = {
    0: "#858585", 1: "#d6b95f", 2: "#c43c35", 3: "#427fc1", 4: "#dc852e",
    5: "#379a91", 6: "#d46fd4", 7: "#646fd0", 8: "#a65a22", 9: "#aeb4bb",
    10: "#f0f0e8", 11: "#4545c7", 12: "#7fd0d0", 13: "#a94fc2", 14: "#d14991",
    15: "#9c7835", 16: "#db7644", 17: "#57a85d", 18: "#73a0dd",
}
OWNER = lambda o: g.FACTIONS[o][0] if o in g.FACTIONS else ("Unclaimed" if o == 0 else f"Unknown ({o})")


def _site_sectors() -> dict[str, list[dict]]:
    """Return faction-scoped sectors; a site can belong to more than one faction's sector."""
    by_site: dict[str, list[dict]] = {}
    for faction, (_, colonels) in ORG.items():
        for colonel, companies in colonels:
            for captain, site_names in companies:
                for site_name in site_names:
                    by_site.setdefault(site_name, []).append({
                        "faction": faction,
                        "captain": captain,
                        "colonel": colonel,
                    })
    return by_site


@lru_cache(maxsize=1)
def catalog() -> dict:
    """Static read-only catalog with a stable digest; contains no live war-state values."""
    colonels = region_of()
    sectors = _site_sectors()
    sites = []
    for index, row in enumerate(g.REGIONS):
        if "u" not in row or "v" not in row:
            continue
        name = row["name"]
        strategic_id = SITE_TO_STRATEGIC_REGION[name]
        sites.append({
            "index": index,
            "name": name,
            "u": row["u"],
            "v": row["v"],
            "near": list(row["near"]),
            "ncr_colonel": colonels.get(name),
            "sectors": sectors.get(name, []),
            "strategic_region": {
                "id": strategic_id,
                "basis": SITE_REGION_BASIS[name],
            },
        })
    regions = [{
        "id": row["id"],
        "name": row["name"],
        "neighbours": list(row["neighbours"]),
    } for row in STRATEGIC_REGIONS]
    factions = [{
        "id": 0,
        "short": "Unclaimed",
        "color": FACTION_COLORS[0],
    }] + [{
        "id": faction_id,
        "short": faction[0],
        "color": FACTION_COLORS.get(faction_id, "#777777"),
    } for faction_id, faction in sorted(g.FACTIONS.items())]
    data = {
        "schema_version": 1,
        "crosswalk_schema_version": CROSSWALK_SCHEMA_VERSION,
        "source": "game snapshot plus static authored catalogs; command assignments are reference-model metadata",
        "sites": sites,
        "strategic_regions": regions,
        "factions": factions,
    }
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {**data, "catalog_hash": digest}


def state(game: Path) -> dict:
    """Read the game snapshot. Keep the legacy {alive,tick,holders} API intact."""
    alive, snap = game / "mf_alive.txt", game / "mf_state.txt"
    if not alive.exists() or not snap.exists() or time.time() - alive.stat().st_mtime > STALE:
        return {"alive": False}
    out, tick = {}, 0
    for line in snap.read_text(errors="replace").splitlines():   # T tick .. / R index owner garrison / F ..
        w = line.split()
        if not w:
            continue
        try:
            if w[0] == "T" and len(w) >= 2:
                tick = int(float(w[1]))
            elif w[0] == "R" and len(w) >= 4:
                owner_id = int(float(w[2]))
                out[int(w[1])] = [OWNER(owner_id), int(float(w[3]))]
        except (ValueError, OverflowError):
            # The game rewrites this file in place; skip a torn or partial record.
            continue
    return {"alive": True, "tick": tick, "holders": out}


def base_png() -> bytes:
    import region_map as r
    from PIL import Image
    buf = io.BytesIO()
    Image.open(io.BytesIO(r.texture("wasteland_nv_1024_no_map.dds"))).convert("RGB").save(buf, "PNG")
    return buf.getvalue()


PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Mojave Frontlines</title>
<style>
body{margin:0;background:#1b1b1b;color:#ddd;font:13px sans-serif}
#m{position:relative;width:min(96vw,150vh);aspect-ratio:1;margin:48px auto 0;background:#2a2620 url(base.png) center/100% 100%;border:1px solid #555}
.d{position:absolute;width:12px;height:12px;border-radius:50%;transform:translate(-50%,-50%);border:1px solid #000}
.t{position:absolute;transform:translate(8px,-50%);font-size:11px;white-space:nowrap;text-shadow:0 0 3px #000}
#k{position:fixed;right:8px;top:8px;background:#000c;padding:8px;line-height:1.5;max-height:45vh;overflow:auto}
#k i{display:inline-block;width:10px;height:10px;margin-right:5px}
#s{position:fixed;left:8px;top:8px;background:#000c;padding:8px;max-width:44vw}
</style>
<div id=s>Loading map catalog…</div><div id=m></div><div id=k></div><script>
let catalogData=null;
const colorByOwner={};
function node(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
function render(snapshot){const m=document.getElementById('m'),k=document.getElementById('k'),s=document.getElementById('s');
if(!catalogData){s.textContent='map catalog unavailable';m.replaceChildren();k.replaceChildren();return}
if(!snapshot.alive){s.textContent='no live game snapshot · catalog metadata only';m.replaceChildren();k.replaceChildren();return}
s.textContent='Game snapshot (debug view) · war tick '+snapshot.tick+' · command/zone fields are catalog metadata; provisional zones are estimates';
m.replaceChildren();const held={};
for(const site of catalogData.sites){const h=snapshot.holders[site.index];if(!h)continue;const owner=h[0],garrison=h[1],color=colorByOwner[owner]||'#777777',zone=site.strategic_region;
held[owner]=(held[owner]||0)+1;
const dot=node('div','d');dot.style.left=(site.u*100)+'%';dot.style.top=(site.v*100)+'%';dot.style.background=color;
const region=catalogData.strategic_regions.find(r=>r.id===zone.id);
const sectorText=site.sectors.length?site.sectors.map(x=>{const f=catalogData.factions.find(y=>y.id===x.faction);return (f?f.short:'Faction '+x.faction)+' / '+x.captain+' ('+x.colonel+')'}).join('; '):'none';
const commandText='Reference command model — NCR colonel: '+(site.ncr_colonel||'unassigned')+' · Captain sectors: '+sectorText;
dot.title=site.name+' — '+owner+', garrison '+garrison+' (debug game snapshot) · '+commandText+' · Strategic region: '+(region?region.name:zone.id)+' ['+zone.id+']'+(zone.basis==='provisional'?' · PROVISIONAL':' · anchor');
m.append(dot);const label=node('div','t',site.name);label.style.left=(site.u*100)+'%';label.style.top=(site.v*100)+'%';m.append(label)}
k.append(node('b','', 'Holders (game snapshot)'));k.append(document.createElement('br'));
for(const [owner,count] of Object.entries(held)){const row=node('div');const swatch=node('i');swatch.style.background=colorByOwner[owner]||'#777777';row.append(swatch,document.createTextNode(owner+' ('+count+')'));k.append(row)}
}
async function go(){try{if(!catalogData){const c=await fetch('/catalog',{cache:'no-store'});if(!c.ok)throw Error('catalog HTTP '+c.status);catalogData=await c.json();for(const f of catalogData.factions)colorByOwner[f.short]=f.color}
const r=await fetch('/state',{cache:'no-store'});if(!r.ok)throw Error('state HTTP '+r.status);render(await r.json())}catch(e){document.getElementById('s').textContent='map unavailable: '+e.message}}
go();setInterval(go,2000)
</script>"""


def make_handler(game: Path):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/":
                kind, body = "text/html; charset=utf-8", PAGE.encode()
            elif path == "/base.png":
                kind, body = "image/png", base_png()
            elif path == "/state":
                kind, body = "application/json", json.dumps(state(game)).encode()
            elif path == "/catalog":
                kind, body = "application/json", json.dumps(catalog()).encode()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store" if path == "/state" else "no-cache")
            self.end_headers()
            self.wfile.write(body)

        def _method_not_allowed(self):
            self.send_response(405)
            self.send_header("Allow", "GET")
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_HEAD = _method_not_allowed
        do_OPTIONS = _method_not_allowed
        do_POST = _method_not_allowed
        do_PUT = _method_not_allowed
        do_PATCH = _method_not_allowed
        do_DELETE = _method_not_allowed

        def log_message(self, *args):
            pass

    return H


def serve(game: Path, port: int = 8766) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(game))
    server.serve_forever()


if __name__ == "__main__":
    game = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_GAME
    port = int(sys.argv[2]) if len(sys.argv) > 2 else int(os.environ.get("MF_MAP_PORT", "8766"))
    serve(game, port)
