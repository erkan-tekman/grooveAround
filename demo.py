"""Local-only prototype with synthetic metadata and no external delivery."""
import json
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from player import Player, Track

WEB = Path(__file__).parent / "web"
PLAYER = Player([Track("a1","A","Opening Track","Demo Artist",150),
                 Track("a2","A","Second Track","Demo Artist",195),
                 Track("b1","B","The Other Side","Demo Artist",180),
                 Track("b2","B","Final Track","Demo Artist",240)],
                edition_id="demo-edition",copy_id="demo-copy")
LOCK = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def send(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)

    def json(self,data,status=200):
        self.send(json.dumps(data).encode(),"application/json",status)

    def do_GET(self):
        if self.path=="/api/status":
            with LOCK:
                self.json(PLAYER.status())
        elif self.path=="/api/tracks":
            self.json({"tracks":[asdict(t) for t in PLAYER.tracks]})
        else:
            routes={"/":("index.html","text/html"),"/around.css":("around.css","text/css"),
                    "/player.css":("player.css","text/css"),"/app.js":("app.js","text/javascript")}
            if self.path not in routes:
                self.json({"error":"Not found"},404); return
            name,mime=routes[self.path]
            self.send((WEB/name).read_bytes(),mime)

    def do_POST(self):
        if self.path!="/api/control": self.json({"error":"Not found"},404); return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=4096: raise ValueError("Invalid request length")
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict): raise ValueError("Expected object")
            with LOCK:
                action=data.get("action")
                if action=="play": PLAYER.play()
                elif action=="stop": PLAYER.stop()
                elif action=="select": PLAYER.select(data["track_id"])
                elif action=="seek": PLAYER.seek(float(data["position"]))
                else: raise ValueError("Unknown action")
                self.json(PLAYER.status())
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            self.json({"error":str(e)},400)

def observe():
    while not DONE.wait(.5):
        with LOCK:
            PLAYER.tick()
            # Demo deliberately discards output. No calls to Last.fm or crateAround.
            PLAYER.drain()

DONE=threading.Event()
if __name__=="__main__":
    threading.Thread(target=observe,daemon=True).start()
    try:
        ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()
    finally:
        DONE.set()
