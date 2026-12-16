import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from registry import Registry
from service import serve
from test_registry import READ, SEARCH


class Access(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.sqlite"
        self.store = Registry(self.path)
        self.key = self.store.enroll("reader")
        self.stranger = self.store.enroll("stranger")
        for item in [READ, SEARCH, dict(READ, id="a.hidden"), dict(READ, id="z.last")]:
            self.store.publish(item, 0)
        for item in ["tool.read", "z.last", "tool.search"]:
            self.store.grant("reader", item, "read")
        self.store.grant("reader", "tool.read", "invoke")
        self.start()

    def start(self):
        server = serve(self.path)
        t = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        t.start()
        self.addCleanup(server.server_close)
        self.addCleanup(t.join)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}/tools"

    def get(self, path, key=None):
        try:
            with urlopen(
                Request(
                    self.url + path,
                    headers={"Authorization": "Bearer " + (key or self.key)},
                ),
                timeout=3,
            ) as response:
                return response.status, json.load(response)
        except HTTPError as e:
            with e:
                return e.code, json.load(e)

    def test_visible_pages(self):
        self.assertEqual(
            self.get("?type=lookup&limit=1&offset=0"),
            (200, {"items": [dict(READ, version=1)], "total": 2}),
        )
        self.assertEqual(
            self.get("?type=lookup&limit=1&offset=1")[1]["items"][0]["id"], "z.last"
        )
        self.assertEqual(self.get("?type=search")[1]["total"], 1)
        self.assertEqual(self.get("", self.stranger)[1], {"total": 0, "items": []})
        self.assertEqual(self.get("/a.hidden"), self.get("/missing"))
        self.assertEqual(self.get("/tool.read", self.stranger)[0], 404)
        self.assertEqual(self.get("", "invalid")[0], 401)
        for q in [
            "?offset=-1",
            "?limit=0",
            "?type=lookup&type=lookup",
            "?subject=admin",
        ]:
            self.assertEqual(self.get(q)[0], 400)

    def test_fresh_grants(self):
        check = "/tool.read/versions/1/authorize"
        self.assertEqual(self.get(check), (200, {"allowed": True}))
        self.assertEqual(self.get(check, self.stranger)[0], 404)
        self.assertEqual(self.get("/tool.search/versions/1/authorize")[0], 404)
        self.store.publish(dict(READ, attributes={"max_length": 4}), 1)
        self.assertEqual(self.get(check)[0], 404)
        self.assertEqual(self.get("/tool.read/versions/1")[1], dict(READ, version=1))
        self.assertEqual(self.get("/tool.read")[1]["version"], 2)
        check = "/tool.read/versions/2/authorize"
        self.assertEqual(self.get(check)[0], 200)
        self.store.grant("reader", "tool.read", "invoke", False)
        self.assertEqual(self.get(check)[0], 404)
        self.store.grant("reader", "tool.read", "read", False)
        self.assertEqual(self.get("/tool.read/versions/1")[0], 404)
        self.assertEqual(self.get("")[1]["total"], 2)

    def test_real_restart(self):
        import os
        import subprocess
        import sys

        for _ in range(2):
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-u",
                    str(Path(__file__).with_name("service.py")),
                    str(self.path),
                    "0",
                ],
                stdout=subprocess.PIPE,
                text=True,
                env={"PATH": os.environ["PATH"]},
            )
            try:
                port = int(proc.stdout.readline())
                self.url = f"http://127.0.0.1:{port}/tools"
                self.assertEqual(self.get("/tool.read")[1], dict(READ, version=1))
                self.assertEqual(self.get("?type=lookup")[1]["total"], 2)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                proc.stdout.close()

    def test_read_grant_is_mandatory(self):
        self.store.grant("stranger", "tool.read", "invoke")
        self.assertEqual(
            self.get("/tool.read/versions/1/authorize", self.stranger)[0], 404
        )
        self.assertEqual(self.get("/tool.read/versions/1", self.stranger)[0], 404)
        self.assertEqual(self.get("?offset=99")[1], {"items": [], "total": 3})
        for q in ["?offset=00", "?limit=101", "?limit=", "?type=write", "?offset=%2B1"]:
            self.assertEqual(self.get(q)[0], 400)
