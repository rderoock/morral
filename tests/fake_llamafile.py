"""Stands in for llamafile --server in tests: same flags, same /health and streamed chat API."""
import os
import json
import sys
from http.server import BaseHTTPRequestHandler
from socketserver import ThreadingMixIn, UnixStreamServer

args = sys.argv[1:]
sock = args[args.index("--host") + 1]
assert sock.endswith(".sock") and "--port" not in args          # no network port, ever
assert "--server" in args and "--confine-reads" in args and "-m" in args
loras = args[args.index("--lora-scaled") + 1].split(",") if "--lora-scaled" in args else []
for item in loras:
    path, _, scale = item.rpartition(":")
    assert scale == "0.0", item                     # every add-on starts switched off
    data = open(path, "rb").read()
    assert data[:4] == b"GGUF", path
    if b"CRASH" in data:                             # what llamafile 0.10.7 does on the CI fixture: dies without a word
        os._exit(139)


class Server(ThreadingMixIn, UnixStreamServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.send_response(200 if self.path == "/health" else 404)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        user = body["messages"][1]["content"]
        system = body["messages"][0]["content"]
        on = [x["id"] for x in body.get("lora", []) if x["scale"] > 0]
        reply = f"<think>\n\n</think>\n\nECO: {user[:60]} | {system[:20]}" + (f" | ADDON {on[0]}" if on else "")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for i in range(0, len(reply), 7):
            chunk = {"choices": [{"delta": {"content": reply[i:i + 7]}}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")


Handler.address_string = lambda self: "local"
Server(sock, Handler).serve_forever()
