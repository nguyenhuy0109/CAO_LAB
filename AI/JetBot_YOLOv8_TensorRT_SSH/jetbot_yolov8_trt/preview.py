"""Small localhost-only MJPEG viewer for use through an SSH tunnel (Python 3.6)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

PAGE = b'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JetBot camera</title><style>
body{margin:0;padding:24px;background:#101820;color:#e9f1f5;font:16px system-ui}
main{max-width:1000px;margin:auto}h1{font-size:24px}img{width:100%;background:#172733;border-radius:8px}
pre{white-space:pre-wrap;color:#a9d1e6}a{color:#89c8ff}
</style><main><h1>JetBot camera</h1><p>Live image from your JetBot</p>
<img src="/stream.mjpg" alt="Waiting for camera frames">
<p><a href="/snapshot.jpg" target="_blank">Snapshot</a> &middot;
<a href="/detections.json" target="_blank">Detection data</a></p><pre id="status">Waiting...</pre>
<script>setInterval(async()=>{try{let d=await(await fetch('/detections.json',{cache:'no-store'})).json();
document.getElementById('status').textContent=JSON.stringify(d,null,2)}catch(e){}},1000)</script></main></html>'''


class FrameHub:
    def __init__(self):
        self.condition = threading.Condition()
        self.serial = 0
        self.jpeg = None
        self.details = {"status": "waiting for frames"}
        self.closed = False

    def update(self, jpeg, details):
        with self.condition:
            self.serial += 1
            self.jpeg, self.details = jpeg, details
            self.condition.notify_all()

    def wait(self, previous=-1):
        with self.condition:
            self.condition.wait_for(lambda: self.closed or
                                    (self.jpeg is not None and self.serial != previous), timeout=5)
            return self.serial, self.jpeg, self.closed

    def close(self):
        with self.condition:
            self.closed = True
            self.condition.notify_all()


class ThreadedServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_server(hub, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, data, mime, status=200):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            try:
                if self.path == "/":
                    self.reply(PAGE, "text/html; charset=utf-8")
                elif self.path == "/detections.json":
                    with hub.condition:
                        data = json.dumps(hub.details, ensure_ascii=False, allow_nan=False).encode("utf-8")
                    self.reply(data, "application/json; charset=utf-8")
                elif self.path == "/snapshot.jpg":
                    _, jpeg, _ = hub.wait()
                    if jpeg is None:
                        self.reply(b"No frame yet", "text/plain", 503)
                    else:
                        self.reply(jpeg, "image/jpeg")
                elif self.path == "/stream.mjpg":
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    previous = -1
                    while True:
                        serial, jpeg, closed = hub.wait(previous)
                        if closed:
                            break
                        if jpeg is None or serial == previous:
                            continue
                        previous = serial
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " +
                                         str(len(jpeg)).encode("ascii") + b"\r\n\r\n" + jpeg + b"\r\n")
                        self.wfile.flush()
                else:
                    self.reply(b"Not found", "text/plain", 404)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
    server = ThreadedServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.2})
    thread.daemon = True
    thread.start()
    return server

