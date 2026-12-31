"""Checks the tray program's parts without touching the network, the lights or the registry. Run: py test_app.py"""
import json, os, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

import azeroth_aglow as aglow
import azeroth_aglow_app as app

found = [("10.0.0.5", "Desk")]
two = found + [("10.0.0.6", "Shelf")]
assert app.choose("10.0.0.9", find=lambda: 1 / 0) == "10.0.0.9"          # a saved strip is not searched for again
assert app.choose(None, find=lambda: found, ask_user=None) == "10.0.0.5"  # one strip: no question
assert app.choose(None, find=lambda: two, ask_user=lambda f: f[1][0]) == "10.0.0.6"
assert app.choose(None, check=lambda h, t: "x", find=lambda: []) == "wled.local"
assert app.choose(None, check=lambda h, t: None, find=lambda: [], ask_user=lambda f: None) is None
assert app.search(["a", "b"], check=lambda h: "Desk" if h == "b" else None) == [("b", "Desk")]

with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "sub", "settings.json")
    assert app.load(path) == {}
    app.save({"host": "10.0.0.5", "reverse": True}, path)
    assert app.load(path) == {"host": "10.0.0.5", "reverse": True}


class FakeWLED(BaseHTTPRequestHandler):
    posts = []

    def do_GET(self):
        body = json.dumps({"name": "Pretend", "leds": {"count": 30}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.posts.append(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


server = HTTPServer(("127.0.0.1", 0), FakeWLED)
threading.Thread(target=server.serve_forever, daemon=True).start()
host = f"127.0.0.1:{server.server_port}"
assert app.probe(host) == "Pretend"

# with no addon on screen, the lights loop must leave the strip alone, and stop when told
aglow.decode = lambda *a: None
lights = app.Lights()
lights.start(host)
time.sleep(1)
assert lights.thread.is_alive() and lights.status == f"Strip: {host}", lights.status
lights.end()
assert not lights.thread.is_alive() and FakeWLED.posts == []
server.shutdown()

# the icon by the clock appears and goes away
tray = app.Tray("Azeroth Aglow test", lambda: [])
assert tray.hwnd
threading.Timer(1, tray.close).start()
tray.run()
print("all passed")
