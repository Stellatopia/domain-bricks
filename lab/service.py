"""Loopback Registry endpoint. All tool reads are denied by default."""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from urllib.parse import urlsplit

from paging import parse_page
from registry import Registry


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            return self.reply(200, {"ok": True})
        headers = self.headers.get_all("Authorization", [])
        if len(headers) != 1 or not headers[0].startswith("Bearer "):
            return self.reply(401, {})
        key = headers[0][7:]
        try:
            if url.path == "/tools":
                payload = self.server.registry.scoped(key, page=parse_page(url.query))
            else:
                match = re.fullmatch(
                    r"/tools/([^/]+)(?:/versions/([1-9][0-9]*)(/authorize)?)?", url.path
                )
                if not match or url.query:
                    return self.reply(404, {})
                tool, version, action = match.groups()
                payload = self.server.registry.scoped(
                    key,
                    tool=tool,
                    version=int(version) if version else None,
                    authorize=bool(action),
                )
        except PermissionError:
            return self.reply(401, {})
        except ValueError:
            return self.reply(400, {})
        self.reply(200, payload) if payload is not None else self.reply(404, {})

    def reply(self, code, payload):
        body = json.dumps(payload, sort_keys=True).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


class LoopbackServer(ThreadingHTTPServer):
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


def serve(database, port=0):
    store = Registry(database)
    server = LoopbackServer(("127.0.0.1", port), Handler)
    server.registry = store
    return server


if __name__ == "__main__":
    import sys

    with serve(sys.argv[1], int(sys.argv[2])) as server:
        print(server.server_port, flush=True)
        server.serve_forever()
