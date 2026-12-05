"""Local-only ESP32 stand-in with simulated data. Does not contact CoreIOT."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
import math
from pathlib import Path
import tempfile
import threading
import time

START = time.monotonic()
PASSWORD = "smartroom-simulation"
NODES = {"room": 9041}


class SimulatedNode:
    def __init__(self, name):
        self.name = name
        self.mode = "AUTO"
        self.led = False
        self.last_motion = None
        self.boot = 1

    def state(self):
        elapsed = time.monotonic() - START
        step = int(elapsed / 5)
        motion = self.name == "room" and elapsed % 45 < 3
        if motion:
            self.last_motion = elapsed
        if self.mode == "AUTO":
            self.led = self.last_motion is not None and elapsed - self.last_motion < 30
        return {
            "nodeId": self.name, "temperature": round(27.5 + math.sin(step / 4), 1),
            "humidity": 60 + step % 6, "lightRaw": 1400 + step % 450,
            "sampled": True, "dhtValid": True, "sampleSeq": step + 1,
            "bootId": self.boot, "deviceMs": int(elapsed * 1000), "motion": motion,
            "pirReady": True, "actuator": self.name == "room", "mode": self.mode,
            "led": self.led, "fwVersion": "simulation",
        }

    def command(self, cmd):
        method = cmd.get("method")
        if self.name != "room":
            return 400, {"ok": False, "error": "command_not_available"}
        if method == "setMode" and cmd.get("params") in ("AUTO", "MANUAL"):
            self.mode = cmd["params"]
        elif method == "setLed" and type(cmd.get("params")) is bool:
            if self.mode != "MANUAL":
                return 409, {"ok": False, "error": "select_manual_first"}
            self.led = cmd["params"]
        else:
            return 409, {"ok": False, "error": "invalid_command"}
        return 200, {"ok": True, "state": self.state()}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, data):
        payload = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/api/state":
            with self.server.lock:
                return self.send_json(200, self.server.device.state())
        return self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        if self.path == "/api/command" and 1 <= length <= 512:
            command = json.loads(self.rfile.read(length))
            with self.server.lock:
                return self.send_json(*self.server.device.command(command))
        if self.path == "/api/firmware" and 0 < length < 2000000:
            body = self.rfile.read(length)
            image = body.split(b"\r\n\r\n", 1)[-1].rsplit(b"\r\n--", 1)[0]
            if hashlib.sha256(image).hexdigest() != self.headers.get("X-Firmware-SHA256"):
                return self.send_json(400, {"ok": False})
            return self.send_json(202, {"ok": True, "status": "simulated_ack"})
        return self.send_json(404, {"error": "not_found"})

    def log_message(self, *args):
        pass


def make_server(name, port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.device, server.lock = SimulatedNode(name), threading.Lock()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def config_for(servers):
    return {"bind": "127.0.0.1", "port": 8080, "pollSeconds": 0.5, "staleSeconds": 3,
            "coreiotUrl": "https://app.coreiot.io", "otaEnabled": False, "modelPath": "",
            "modelNode": "room",
            "nodes": {name: {"url": f"http://127.0.0.1:{server.server_port}",
                             "lanPassword": PASSWORD, "cloudToken": "", "firmwareTitle": "SmartRoom-" + name}
                      for name, server in servers.items()}}


def main():
    servers = {name: make_server(name, port) for name, port in NODES.items()}
    directory = Path(tempfile.gettempdir()) / "smartroom-simulation"
    directory.mkdir(exist_ok=True)
    config = directory / "config.json"
    config.write_text(json.dumps(config_for(servers), indent=2))
    print(f"MÔ PHỎNG. Ở terminal khác, chạy:\npython3 gateway/app.py --config '{config}' --db '{directory / 'simulation.db'}'")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        for server in servers.values():
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
