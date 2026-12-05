"""Exercise the actual gateway HTTP API using a loopback ESP32/cloud stand-in."""
from pathlib import Path
import hashlib
from http.server import ThreadingHTTPServer
import sys
import threading
import time
from urllib.request import urlopen
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.app import Gateway, Handler, request
from simulate import config_for, make_server


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes = {node: make_server(node) for node in ("room",)}
        cls.config = config_for(cls.nodes)
        cls.gateway = Gateway(cls.config, ":memory:")
        cls.gateway.start()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.app = cls.gateway
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.wait_until(lambda: all(row["live"] for row in cls.gateway.snapshots().values()))

    @staticmethod
    def wait_until(condition, timeout=6):
        until = time.monotonic() + timeout
        while not condition():
            if time.monotonic() > until:
                raise AssertionError("condition timed out")
            time.sleep(0.04)

    @classmethod
    def tearDownClass(cls):
        cls.gateway.stop.set()
        for server in [cls.server, *cls.nodes.values()]:
            server.shutdown()
            server.server_close()

    def command(self, method, params):
        return request(self.base + "/api/command",
                       {"node": "room", "command": {"method": method, "params": params}},
                       {"X-Room-Command": "1"})

    def test_01_room_and_unique_samples(self):
        state = request(self.base + "/api/state")
        self.assertEqual({n for n, x in state.items() if x["live"]}, {"room"})
        self.gateway.read_node("room")
        self.gateway.read_node("room")
        with urlopen(self.base + "/samples.csv") as response:
            self.assertIn("temperature,humidity,lightRaw", response.read().decode())
        with self.gateway.lock:
            result = self.gateway.db.execute("SELECT node,boot,seq,count(*) FROM samples GROUP BY node,boot,seq").fetchall()
        self.assertTrue(all(row[-1] == 1 for row in result))

    def test_02_ack_and_rejection(self):
        self.command("setMode", "AUTO")
        with self.assertRaisesRegex(ValueError, "select_manual_first"):
            self.command("setLed", True)
        self.assertEqual(self.command("setMode", "MANUAL")["mode"], "MANUAL")
        self.assertTrue(self.command("setLed", True)["led"])
        self.assertFalse(self.command("setLed", False)["led"])
        self.assertTrue(any(e["kind"] == "gateway_ui" for e in request(self.base + "/api/events")))

    def test_03_version_assignment_validates_sha_before_upload(self):
        image = bytes(range(256)) * 5
        checksum = hashlib.sha256(image).hexdigest()
        statuses = []

        def mock_cloud(node, path, body=None, **kwargs):
            if path.startswith("/firmware?"):
                return image
            statuses.append(body["fw_state"])

        with patch.object(self.gateway, "cloud", side_effect=mock_cloud):
            self.gateway.install_update("room", "SmartRoom-room", "1.0.1", checksum, "SHA256")
            self.assertEqual(statuses, ["DOWNLOADING", "VERIFIED", "UPDATING"])
            statuses.clear()
            self.gateway.install_update("room", "SmartRoom-room", "1.0.1", "0" * 64, "SHA256")
            self.assertEqual(statuses, ["DOWNLOADING", "FAILED"])

    def test_04_offline_and_reconnect(self):
        previous = self.nodes["room"]
        previous.shutdown()
        previous.server_close()
        self.wait_until(lambda: not self.gateway.snapshots()["room"]["live"])
        new = make_server("room")
        self.config["nodes"]["room"]["url"] = f"http://127.0.0.1:{new.server_port}"
        self.nodes["room"] = new
        self.wait_until(lambda: self.gateway.snapshots()["room"]["live"])
        history = self.gateway.history()
        self.assertTrue(any(event["node"] == "room" and event["kind"] == "offline" for event in history))


if __name__ == "__main__":
    unittest.main(verbosity=2)
