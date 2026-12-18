"""Optional publication API. The original read-only service stays read-only."""

import json

from registry import Conflict, Registry
from service import Handler, LoopbackServer


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate")
    return dict(pairs)


class ChangeHandler(Handler):
    def do_POST(self):
        self.connection.settimeout(5)
        if self.path not in ("/propose", "/decide", "/history", "/revisions"):
            return self.reply(404, {})
        auth = self.headers.get_all("Authorization", [])
        if len(auth) != 1 or not auth[0].startswith("Bearer "):
            return self.reply(401, {})
        key = auth[0][7:]
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if (
                len(lengths) != 1
                or self.headers.get("Transfer-Encoding")
                or self.headers.get_content_type() != "application/json"
            ):
                raise ValueError()
            length = int(lengths[0])
            if not 1 <= length <= 65536:
                raise ValueError()
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError()
            obj = json.loads(raw.decode(), object_pairs_hook=unique)
            json.dumps(obj, ensure_ascii=False, allow_nan=False).encode()
            if type(obj) is not dict:
                raise ValueError()
            db = self.server.registry
            if self.path == "/propose" and set(obj) == {"definition", "expected"}:
                value = db.propose(key, **obj)
            elif self.path == "/decide" and set(obj) == {"proposal", "decision"}:
                value = db.decide(key, **obj)
            elif self.path == "/revisions" and set(obj) == {"tool"}:
                value = db.revisions(key, **obj)
            elif self.path == "/history" and set(obj) == {"tool"}:
                value = db.proposals(key, **obj)
            else:
                raise ValueError()
        except (TypeError, ValueError, RecursionError, TimeoutError):
            return self.reply(400, {})
        except PermissionError:
            return self.reply(403, {})
        except Conflict:
            return self.reply(409, {})
        self.reply(200, value)


def serve(path, port):
    server = LoopbackServer(("127.0.0.1", port), ChangeHandler)
    server.registry = Registry(path)
    return server
