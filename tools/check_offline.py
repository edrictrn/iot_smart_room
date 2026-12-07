"""Validate gateway behavior without opening network sockets."""
from pathlib import Path
import hashlib
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.app import Gateway, valid_command
from simulate import SimulatedNode, config_for


class OfflineGateway(unittest.TestCase):
    def setUp(self):
        self.gateway = Gateway(config_for({}), ":memory:")
        self.addCleanup(self.gateway.db.close)
        self.gateway.nodes.update({"room": {}})
        self.gateway.device_locks.update({n: threading.RLock() for n in self.gateway.nodes})
        self.gateway.states.update({n: {"live": False, "lastSeen": None} for n in self.gateway.nodes})
        self.nodes = {n: SimulatedNode(n) for n in self.gateway.nodes}

    def fake_lan(self, node, path, body=None, headers=None, timeout=2):
        device = self.nodes[node]
        if path == "/api/state":
            return device.state()
        if path == "/api/command":
            self.assertEqual(headers["X-Room-Command"], "1")
            status, result = device.command(body)
            if status != 200:
                raise ValueError(result["error"])
            return result
        if path == "/api/firmware":
            content = body.split(b"\r\n\r\n", 1)[-1].rsplit(b"\r\n--", 1)[0]
            self.assertEqual(hashlib.sha256(content).hexdigest(), headers["X-Firmware-SHA256"])
            return {"ok": True}
        raise AssertionError(path)

    def test_room_and_deduplicated_samples(self):
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan):
            self.gateway.read_node("room")
            self.gateway.read_node("room")
            self.gateway.read_node("room")
        self.assertTrue(all(state["live"] for state in self.gateway.snapshots().values()))
        self.assertEqual(len(self.gateway.export_samples().splitlines()), 2)

    def test_input_types_and_ack(self):
        self.assertFalse(valid_command({"method": "setLed", "params": 1}))
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan):
            cmd = lambda method, params: self.gateway.send_command("room", {"method": method, "params": params}, "test")
            self.assertEqual(cmd("setLed", True)["error"], "select_manual_first")
            self.assertTrue(cmd("setMode", "MANUAL")["ok"])
            self.assertTrue(cmd("setLed", True)["led"])
            self.assertFalse(cmd("setLed", False)["led"])
            self.assertEqual(cmd("setMode", "AUTO")["mode"], "AUTO")
        self.assertEqual(sum(event["kind"] == "test" for event in self.gateway.history()), 5)

    def test_offline_and_reconnect(self):
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan):
            self.gateway.read_node("room")
        self.gateway.last_seen["room"] -= 60
        with patch.object(self.gateway, "lan", side_effect=ValueError("offline")), patch.object(
                self.gateway.stop, "is_set", side_effect=[False, True]), patch.object(self.gateway.stop, "wait"):
            self.gateway.poll_loop("room")
        self.assertFalse(self.gateway.snapshots()["room"]["live"])
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan):
            self.gateway.read_node("room")
        self.assertTrue(self.gateway.snapshots()["room"]["live"])

    def test_cloud_rpc_returns_device_ack(self):
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan), patch.object(
                self.gateway, "cloud", side_effect=[{"id": 7, "method": "setMode", "params": "MANUAL"}, None]) as cloud, patch.object(
                self.gateway.stop, "is_set", side_effect=[False, True]):
            self.gateway.rpc_loop("room")
        args = cloud.call_args.args
        self.assertEqual(args[:2], ("room", "/rpc/7"))
        self.assertEqual(args[2]["mode"], "MANUAL")

    def test_cloud_assistant_rpc_routes_to_real_assistant_and_replies(self):
        rpc = {"id": 21, "method": "assistantChat", "params": {"message": "Bật đèn giúp tôi"}}
        reply = {"ok": True, "reply": "Device confirmed", "actions": []}
        with patch.object(self.gateway, "cloud", side_effect=[rpc, None]) as cloud, patch.object(
                self.gateway.assistant, "ask", return_value=reply) as assistant, patch.object(
                self.gateway, "send_command") as direct, patch.object(
                self.gateway.stop, "is_set", side_effect=[False, True]):
            self.gateway.rpc_loop("room")
        assistant.assert_called_once_with("Bật đèn giúp tôi")
        direct.assert_not_called()
        self.assertEqual(cloud.call_args.args, ("room", "/rpc/21", reply))

    def test_cloud_assistant_invalid_params_returns_error_without_actuation(self):
        rpc = {"id": 22, "method": "assistantChat", "params": "bad"}
        with patch.object(self.gateway, "cloud", side_effect=[rpc, None]) as cloud, patch.object(
                self.gateway.assistant, "ask") as assistant, patch.object(
                self.gateway.stop, "is_set", side_effect=[False, True]):
            self.gateway.rpc_loop("room")
        assistant.assert_not_called()
        self.assertFalse(cloud.call_args.args[2]["ok"])
        self.assertEqual(cloud.call_args.args[:2], ("room", "/rpc/22"))

    def test_ai_transition_and_invalid_sensor(self):
        self.gateway.config["modelNode"] = "room"
        self.gateway.model = {"mean": {"temperature": 27, "humidity": 45, "lightRaw": 3600},
                              "scale": {"temperature": .5, "humidity": 1, "lightRaw": 20}, "threshold": 3}
        state = self.nodes["room"].state()
        state.update(temperature=27, humidity=45, lightRaw=3600, dhtValid=True)
        self.gateway.update_state("room", state)
        self.assertFalse(self.gateway.snapshots()["room"]["anomaly"])
        state["lightRaw"] = 2000
        self.gateway.update_state("room", state)
        self.gateway.update_state("room", state)
        self.assertTrue(self.gateway.snapshots()["room"]["anomaly"])
        self.assertEqual(sum(e["kind"] == "ai_state" for e in self.gateway.history()), 2)
        state["dhtValid"] = False
        self.gateway.update_state("room", state)
        self.assertNotIn("anomalyScore", self.gateway.snapshots()["room"])

    def test_ota_status_survives_room_validation(self):
        with patch.object(self.gateway, "cloud") as cloud:
            self.gateway.ota_state("room", "DOWNLOADING", fw_version="1.2.1")
        payload = cloud.call_args.args[2]
        self.assertEqual(payload["nodeId"], "room")
        self.assertFalse(payload["nodeOnline"])
        self.assertFalse(payload["dhtValid"])
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan):
            self.gateway.read_node("room")
        with patch.object(self.gateway, "cloud") as cloud:
            self.gateway.ota_state("room", "UPDATED", current_fw_version="1.2.1")
        payload = cloud.call_args.args[2]
        self.assertTrue(payload["nodeOnline"])
        self.assertIn("temperature", payload)
        self.assertEqual(payload["fw_state"], "UPDATED")

    def test_ota_loop_blocks_downgrade_but_accepts_new_release(self):
        self.gateway.nodes["room"]["firmwareTitle"] = "SmartRoom-room"
        for current, candidate, install in [
            ("1.3.1", "1.2.1", False), ("1.3.1", "1.3.1", False),
            ("1.3.1", "1.3.2", True), ("1.9.9", "1.10.0", True),
            ("1.10.0", "1.9.9", False), ("1.3.1", "latest", False),
            ("unknown", "1.3.2", False), ("1.3.1", None, False),
        ]:
            with self.subTest(current=current, candidate=candidate):
                snapshot = {"room": {"live": True, "fwVersion": current}}
                shared = {"shared": {"fw_title": "SmartRoom-room", "fw_version": candidate,
                                     "fw_checksum": "a" * 64, "fw_checksum_algorithm": "SHA256"}}
                with patch.object(self.gateway, "snapshots", return_value=snapshot), patch.object(
                        self.gateway, "cloud", return_value=shared), patch.object(
                        self.gateway, "ota_state"), patch.object(self.gateway, "install_update") as update, patch.object(
                        self.gateway.stop, "is_set", side_effect=[False, True]), patch.object(self.gateway.stop, "wait"):
                    self.gateway.ota_loop("room")
                if install:
                    update.assert_called_once_with("room", "SmartRoom-room", candidate, "a" * 64, "SHA256")
                else:
                    update.assert_not_called()

    def test_ota_title_aliases_use_assigned_title_and_reject_unknown(self):
        self.gateway.nodes["room"].update(firmwareTitle="Update", firmwareTitleAliases=["SmartRoom-room", "Smart_Room Update"])
        for title in ["Update", "SmartRoom-room", "Smart_Room Update", "other-device"]:
            with self.subTest(title=title):
                snapshot = {"room": {"live": True, "fwVersion": "1.3.1"}}
                shared = {"shared": {"fw_title": title, "fw_version": "1.3.2", "fw_checksum": "a" * 64, "fw_checksum_algorithm": "SHA256"}}
                with patch.object(self.gateway, "snapshots", return_value=snapshot), patch.object(self.gateway, "cloud", return_value=shared), patch.object(self.gateway, "ota_state"), patch.object(self.gateway, "install_update") as update, patch.object(self.gateway.stop, "is_set", side_effect=[False, True]), patch.object(self.gateway.stop, "wait"):
                    self.gateway.ota_loop("room")
                if title == "other-device":
                    update.assert_not_called()
                else:
                    update.assert_called_once_with("room", title, "1.3.2", "a" * 64, "SHA256")

    def test_ota_sha256_before_lan_upload(self):
        image = bytes(range(200)) * 8
        digest = hashlib.sha256(image).hexdigest()
        with patch.object(self.gateway, "lan", side_effect=self.fake_lan) as lan, patch.object(
                self.gateway, "cloud", side_effect=[None, image, None, None]):
            self.gateway.install_update("room", "SmartRoom-room", "1.0.1", digest, "SHA-256")
        self.assertEqual(lan.call_count, 1)
        with patch.object(self.gateway, "lan") as lan, patch.object(
                self.gateway, "cloud", side_effect=[None, image, None]) as cloud:
            self.gateway.install_update("room", "SmartRoom-room", "1.0.1", "0" * 64, "SHA256")
        lan.assert_not_called()
        self.assertEqual(cloud.call_args.args[2]["fw_state"], "FAILED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
