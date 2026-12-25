"""The control page for a phone on the same network."""

from __future__ import annotations

import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>PaverBot</title><style>*{box-sizing:border-box}body{margin:0;background:#f1efe8;color:#22291f;font:17px/1.45 system-ui,sans-serif}
main{max-width:560px;margin:auto;padding:16px;padding-bottom:calc(16px + env(safe-area-inset-bottom))}h1{font-size:23px;margin:0 0 10px}
img{width:100%;aspect-ratio:130/64;background:#cfd9d7;border-radius:12px;display:block;object-fit:cover}#say{min-height:50px;margin:12px 0 4px;font-weight:600}
.bar{height:12px;background:#d3dedc;border-radius:6px;overflow:hidden;margin-top:12px}.bar i{display:block;height:100%;width:0;background:#2b6b45}
button{font:600 19px system-ui;border:0;border-radius:12px;padding:16px;width:100%;color:#fff;background:#2b6b45;margin-top:10px}
#stop{background:#c62f22;padding:26px}#two{display:grid;grid-template-columns:1fr 1fr;gap:10px}button:disabled{opacity:.45}small{color:#4d6663}</style>
<main><h1>PaverBot</h1><img id=v alt="What the robot sees"><div class=bar><i id=b></i></div><div id=say role=status>Connecting</div>
<button id=stop>STOP</button><div id=two><button id=go>Start</button><button id=hold>Pause</button></div>
<p><small id=n></small></p><p><small>Safety glasses on? Every edge blocked? Children and pets 10 ft away? Never reach under it or tip it up while it runs. Press the red button first.</small></p></main>
<script>
const $=i=>document.getElementById(i),key=location.hash.slice(1),head={'X-PaverBot-Key':key};let bad='';
const post=p=>fetch(p,{method:'POST',headers:head}).then(async r=>{const j=await r.json();bad=r.ok?'':j.error}).catch(()=>{$('say').textContent="Can't reach the robot. Press its red button."});
$('stop').onclick=()=>post('/stop');$('go').onclick=()=>post('/start');$('hold').onclick=()=>post('/pause');
async function tick(){try{const r=await fetch('/state',{headers:head});if(r.status===403){$('say').textContent='Open the full link that the robot printed.';return}const s=await r.json();
$('b').style.width=100*s.done+'%';const on=s.state==='working';
$('say').textContent=bad||s.message||(on?(s.brush?`Brushing joint ${s.line} of ${s.lines}`:`Moving along, joint ${s.line} of ${s.lines}`):'Ready. Put the robot over the first crossing.');
$('n').textContent=on?`Brush ${s.amps} A. ${Math.abs(s.off)} mm off the joint.`:'';$('go').textContent=s.state==='paused'?'Go on':'Start';
$('go').disabled=on||s.state==='finished'||s.state==='stopped';$('hold').disabled=!on;
const f=await fetch('/view.jpg',{headers:head});if(f.ok){const u=URL.createObjectURL(await f.blob());$('v').onload=()=>URL.revokeObjectURL(u);$('v').src=u}}
catch(e){$('say').textContent="Can't reach the robot. Press its red button."}setTimeout(tick,500)}tick()</script></html>"""


def picture(job) -> bytes:
    """What the camera sees, with the line that the robot is following."""
    import cv2
    c, img = job.cfg, cv2.cvtColor(job.view, cv2.COLOR_GRAY2BGR)
    h, w = img.shape[:2]
    k = c.px_per_mm
    top, low = (w / 2 + k * (-job.d + (c.camera_ahead + f) * job.psi) for f in (h / 2 / k, -h / 2 / k))
    cv2.line(img, (round(top), 0), (round(low), h), (90, 200, 40), 2, cv2.LINE_AA)
    return cv2.imencode(".jpg", img)[1].tobytes()


def serve(job, host="0.0.0.0", port=8080, key=None):
    """Every request needs the random key in the printed link, so that nobody else on the network can drive the robot."""
    key = key or secrets.token_urlsafe(8)
    page = PAGE.encode()
    actions = {"/start": job.start, "/stop": job.stop, "/pause": job.pause}

    class H(BaseHTTPRequestHandler):
        timeout = 20

        def _send(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _ok(self):
            if secrets.compare_digest(self.headers.get("X-PaverBot-Key", "").encode(), key.encode()):
                return True
            self._send(403, {"error": "key"})
            return False

        def do_GET(self):
            if self.path == "/":
                self._send(200, page, "text/html; charset=utf-8")
            elif not self._ok():
                return
            elif self.path == "/state":
                self._send(200, job.report())
            elif self.path == "/view.jpg" and job.view is not None:
                self._send(200, picture(job), "image/jpeg")
            else:
                self._send(404, {"error": "?"})

        def do_POST(self):
            if not self._ok():
                return
            act = actions.get(self.path)
            if not act:
                return self._send(404, {"error": "?"})
            try:
                act()
                self._send(200, {})
            except (ValueError, RuntimeError, OSError, TimeoutError) as e:
                self._send(409, {"error": str(e)})

        def log_message(self, *a):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request, client_address):
            if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
                super().handle_error(request, client_address)

    return Server((host, port), H), key
