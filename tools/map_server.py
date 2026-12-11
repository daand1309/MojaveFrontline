"""Live war map in the browser:  python3 tools/map_server.py ["<game folder>"]  then open http://127.0.0.1:8765

Reads mf_state.txt (who holds each place) and mf_alive.txt (a heartbeat the war script rewrites about once a second
while a save is being played) from the game folder. No heartbeat for 30 s (menu, paused, quit) -> the map clears.
The map picture is drawn from your own game files and stays on your machine. Not tested against a running game.
"""
import io
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas import DEFAULT_GAME                       # noqa: E402
import gen_runtime as g                              # noqa: E402

STALE = 30
OWNER = lambda o: g.FACTIONS[o][0] if o in g.FACTIONS else "Unclaimed"
PLACES = [[r["name"], r["u"], r["v"], i] for i, r in enumerate(g.REGIONS) if "u" in r]
PAGE = """<!doctype html><meta charset=utf-8><title>Mojave Frontlines</title>
<style>body{margin:0;background:#1b1b1b;color:#ddd;font:13px sans-serif}#m{position:relative;width:min(96vw,150vh);aspect-ratio:1;margin:auto;background:#2a2620 url(base.png) center/100% 100%;border:1px solid #555}
.d{position:absolute;width:12px;height:12px;border-radius:50%;transform:translate(-50%,-50%);border:1px solid #000}
.t{position:absolute;transform:translate(8px,-50%);font-size:11px;white-space:nowrap;text-shadow:0 0 3px #000}
#k{position:fixed;right:8px;top:8px;background:#000a;padding:6px}#k i{display:inline-block;width:10px;height:10px;margin-right:5px}
#s{position:fixed;left:8px;top:8px;background:#000a;padding:6px}</style>
<div id=s>no save loaded</div><div id=m></div><div id=k></div><script>
const P=__P__,pal=["#4a90d9","#c0392b","#f1c40f","#8e44ad","#27ae60","#e67e22","#16a085","#7f8c8d","#d35400","#e84393","#95a5a6","#1abc9c","#b8860b","#6c5ce7","#fd79a8","#00b894","#636e72","#fff"],C={};
async function go(){let r;try{r=await (await fetch('state')).json()}catch(e){r={alive:false}}
const m=document.getElementById('m'),k=document.getElementById('k'),s=document.getElementById('s');
if(!r.alive){m.innerHTML='';k.innerHTML='';s.textContent='no save loaded';return}
s.textContent='war tick '+r.tick;let h='';
for(const [n,u,v,i] of P){const o=r.holders[i];if(!o)continue;if(!(o[0] in C))C[o[0]]=pal[Object.keys(C).length%pal.length];
h+=`<div class=d title="${n} - ${o[0]}, garrison ${o[1]}" style="left:${u*100}%;top:${v*100}%;background:${C[o[0]]}"></div><div class=t style="left:${u*100}%;top:${v*100}%">${n}</div>`}
m.innerHTML=h;k.innerHTML='<b>Holders</b><br>'+Object.entries(C).map(([o,c])=>`<i style="background:${c}"></i>${o}`).join('<br>')}
go();setInterval(go,2000)
</script>"""


def state(game: Path) -> dict:
    alive, snap = game / "mf_alive.txt", game / "mf_state.txt"
    if not alive.exists() or not snap.exists() or time.time() - alive.stat().st_mtime > STALE:
        return {"alive": False}
    out, tick = {}, 0
    for line in snap.read_text().splitlines():          # T tick .. / R index owner garrison / F ..
        w = line.split()
        if not w:
            continue
        if w[0] == "T":
            tick = int(float(w[1]))
        elif w[0] == "R":
            out[int(w[1])] = [OWNER(int(float(w[2]))), int(float(w[3]))]
    return {"alive": True, "tick": tick, "holders": out}


def base_png() -> bytes:
    import region_map as r
    from PIL import Image
    buf = io.BytesIO()
    Image.open(io.BytesIO(r.texture("wasteland_nv_1024_no_map.dds"))).convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def serve(game: Path, port: int = 8765) -> None:
    png = base_png()

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            kind, body = {"/": ("text/html", PAGE.replace("__P__", json.dumps(PLACES)).encode()), "/base.png": ("image/png", png),
                          "/state": ("application/json", json.dumps(state(game)).encode())}.get(self.path, (None, None))
            self.send_response(200 if body else 404)
            if body:
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body or b"")

        def log_message(self, *a):
            pass

    HTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    serve(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_GAME)
