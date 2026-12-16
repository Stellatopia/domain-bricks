"""Loopback Registry endpoint. All tool reads are denied by default."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from registry import Registry


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == '/health':
            return self.reply(200, {'ok':True})
        self.reply(404, {})

    def reply(self, code, payload):
        body = json.dumps(payload, sort_keys=True).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)


def serve(database,port=0):
    store = Registry(database)
    server = ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.registry = store
    return server


if __name__ == "__main__":
    import sys
    with serve(sys.argv[1],int(sys.argv[2])) as server:
        print(server.server_port,flush=True)
        server.serve_forever()
