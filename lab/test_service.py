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


class ProcessBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import subprocess
        import sys

        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "registry.db"
        store = Registry(cls.path)
        lab = Path(__file__).parent
        cls.catalog = json.loads((lab / "catalog.json").read_text())
        for row in reversed(cls.catalog):
            store.publish(row, 0)
        cls.keys = {}
        for role in ["both", "inventory", "none", "read_only"]:
            cls.keys[role] = store.enroll(role)
            for row in cls.catalog:
                if role == "both" or (
                    role in ("inventory", "read_only") and row["type"] == "inventory"
                ):
                    store.grant(role, row["id"], "read")
                    if role != "read_only":
                        store.grant(role, row["id"], "invoke")

        def launch():
            proc = subprocess.Popen(
                [sys.executable, str(lab / "service.py"), str(cls.path), "0"],
                stdout=subprocess.PIPE,
                text=True,
            )
            cls.port = int(proc.stdout.readline())

            def stop():
                proc.terminate()
                proc.wait(timeout=5)
                proc.stdout.close()

            return stop

        stop = launch()
        try:
            store.publish(dict(cls.catalog[0], attributes={"warehouse": "W10"}), 1)
        finally:
            stop()
        cls.addClassCleanup(launch())

    def request(self, role, suffix, method="GET"):
        from http.client import HTTPConnection

        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.request(
                method,
                "/tools" + suffix,
                headers={"Authorization": "Bearer " + self.keys[role]},
            )
            r = conn.getresponse()
            return r.status, json.load(r) if method == "GET" else None
        finally:
            conn.close()

    def test_pages(self):
        i, t = [x["id"] for x in self.catalog]
        for case, role, kind, ids in [
            ("DB01", "both", "", [i, t]),
            ("DB02", "inventory", "", [i]),
            ("DB03", "none", "", []),
            ("DB04", "inventory", "&type=ticket", []),
            ("DB05", "both", "&type=ticket", [t]),
        ]:
            with self.subTest(case=case):
                for offset in range(len(ids) + 1):
                    status, data = self.request(
                        role, f"?limit=1&offset={offset}" + kind
                    )
                    self.assertEqual(status, 200)
                    self.assertEqual(data["total"], len(ids))
                    self.assertEqual(
                        [x["id"] for x in data["items"]], ids[offset : offset + 1]
                    )

    def test_DB07_history(self):
        for suffix, version, warehouse in [
            ("", 2, "W10"),
            ("/versions/1", 1, "W9"),
            ("/versions/2", 2, "W10"),
        ]:
            with self.subTest(version=suffix):
                self.assertEqual(
                    self.request("both", "/inventory.lookup" + suffix),
                    (
                        200,
                        dict(
                            self.catalog[0],
                            version=version,
                            attributes={"warehouse": warehouse},
                        ),
                    ),
                )
        self.assertEqual(
            self.request("both", "/inventory.lookup/versions/3"), (404, {})
        )

    def test_DB10_hidden(self):
        for suffix in ["", "/versions/1", "/versions/1/authorize"]:
            self.assertEqual(
                self.request("inventory", "/ticket.lookup" + suffix), (404, {})
            )
        self.assertEqual(self.request("inventory", "/ticket.lookup", "POST")[0], 501)
        self.assertEqual(
            Registry(self.path).read("ticket.lookup"), dict(self.catalog[1], version=1)
        )

    def test_DB11_read_only(self):
        self.assertEqual(self.request("read_only", "/inventory.lookup")[0], 200)
        self.assertEqual(
            self.request("read_only", "/inventory.lookup/versions/2/authorize"),
            (404, {}),
        )
        self.assertEqual(
            self.request("both", "/inventory.lookup/versions/2/authorize"),
            (200, {"allowed": True}),
        )
