"""Poll the ESP32 nodes and bridge acknowledged commands with CoreIOT."""
import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import logging
import math
from pathlib import Path
import re
import sqlite3
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

try:
    from .tasmota import TasmotaRelay
except ImportError:
    from tasmota import TasmotaRelay

try:
    from .assistant import SmartAssistant
except ImportError:
    from assistant import SmartAssistant

ROOT = Path(__file__).resolve().parent
FW_LIMIT = 0x1D0000
RPC_WAIT_MS = 15000
RPC_BUTTONS = {
    "roomAuto": ("setMode", "AUTO"),
    "roomManual": ("setMode", "MANUAL"),
    "roomLedOn": ("setLed", True),
    "roomLedOff": ("setLed", False),
}
LOG = logging.getLogger("smart-room")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(url, body=None, headers=None, timeout=3, limit=32768, binary=False):
    headers = dict(headers or {})
    if isinstance(body, dict):
        body = json.dumps(body, allow_nan=False).encode()
        headers["Content-Type"] = "application/json"
    try:
        with build_opener(NoRedirect).open(Request(url, data=body, headers=headers), timeout=timeout) as response:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("response_too_large")
            if binary:
                return data
            return json.loads(data) if data else None
    except HTTPError as exc:
        if binary:
            exc.close()
            raise ValueError(f"http_{exc.code}") from None
        error = f"http_{exc.code}"
        with exc:
            try:
                parsed = json.loads(exc.read(4096))
                if isinstance(parsed, dict) and isinstance(parsed.get("error"), str):
                    error = parsed["error"]
            except (ValueError, OSError):
                pass
        raise ValueError(error) from None
    except (URLError, TimeoutError, OSError) as exc:
        raise ValueError(type(exc).__name__) from None


def valid_command(command):
    if not isinstance(command, dict):
        return False
    method, params = command.get("method"), command.get("params")
    return (method == "setMode" and params in ("AUTO", "MANUAL") or
            method == "setLed" and type(params) is bool)


def newer_firmware_version(current, candidate):
    """Only install a strictly newer numeric x.y.z release automatically."""
    def parse(value):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
            return None
        return tuple(map(int, value.split(".")))
    old, new = parse(current), parse(candidate)
    return old is not None and new is not None and new > old


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def safe_metrics(state):
    fields = ("temperature", "humidity", "lightRaw", "dhtValid", "sampleSeq", "bootId",
              "motion", "pirReady", "mode", "led", "fwVersion", "actuator", "sampled",
              "ledPin", "kind", "relayStates", "relayChannel", "relaySource", "sourceReady")
    return {key: state[key] for key in fields if state.get(key) is not None}


class Gateway:
    def __init__(self, config, db_path):
        self.config = config
        self.nodes = config["nodes"]
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.assistant = SmartAssistant(self, request)
        self.device_locks = {name: threading.RLock() for name in self.nodes}
        self.states = {name: {"live": False, "lastSeen": None} for name in self.nodes}
        self.last_seen = {}
        self.samples = {}
        self.relays = {name: TasmotaRelay(name, cfg, lambda url: request(url, timeout=3))
                       for name, cfg in self.nodes.items() if cfg.get("protocol") == "tasmota"}
        for name, relay in self.relays.items():
            if relay.config.get("sourceNode", "room") not in self.nodes:
                raise ValueError("relay_source_not_configured")
        self.model = None
        if config.get("modelPath"):
            self.model = json.loads(Path(config["modelPath"]).read_text())
            names = {"temperature", "humidity", "lightRaw"}
            if (self.model.get("node") != config.get("modelNode") or set(self.model["mean"]) != names or set(self.model["scale"]) != names or
                any(not math.isfinite(self.model["mean"][k]) or
                    not math.isfinite(self.model["scale"][k]) or self.model["scale"][k] <= 0
                    for k in names) or not math.isfinite(self.model["threshold"]) or self.model["threshold"] < 0):
                raise ValueError("invalid_anomaly_model")
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, time TEXT NOT NULL, node TEXT NOT NULL,
                kind TEXT NOT NULL, detail TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS samples (
                time TEXT NOT NULL, node TEXT NOT NULL, boot INTEGER NOT NULL, seq INTEGER NOT NULL,
                temperature REAL NOT NULL, humidity REAL NOT NULL, lightRaw REAL NOT NULL,
                PRIMARY KEY(node, boot, seq));
        """)

    def event(self, node, kind, detail):
        with self.lock, self.db:
            self.db.execute("INSERT INTO events(time,node,kind,detail) VALUES (?,?,?,?)",
                            (now_iso(), node, kind, str(detail)[:500]))
        LOG.info("%s %s %s", node, kind, detail)

    def lan(self, node, path, body=None, headers=None, timeout=2):
        cfg = self.nodes[node]
        secret = base64.b64encode(f"room:{cfg['lanPassword']}".encode()).decode()
        return request(cfg["url"].rstrip("/") + path, body,
                       {"Authorization": f"Basic {secret}", **(headers or {})}, timeout)

    def cloud(self, node, path, body=None, timeout=4, **options):
        token = quote(self.nodes[node]["cloudToken"], safe="")
        return request(self.config["coreiotUrl"].rstrip("/") + "/api/v1/" + token + path,
                       body, timeout=timeout, **options)

    def read_node(self, node):
        with self.device_locks[node]:
            if node in self.relays:
                state = self.relays[node].read()
                if self.relays[node].mode == "AUTO":
                    state = self.sync_relay(node)
                state["sourceReady"] = self.relay_source(node)[1]
            else:
                state = self.lan(node, "/api/state")
            self.update_state(node, state)

    def update_state(self, node, state):
        if not isinstance(state, dict) or state.get("nodeId") != node:
            raise ValueError("node_id_mismatch")
        fields = safe_metrics(state)
        fields.update(self.evaluate_model(node, state))
        with self.lock, self.db:
            previous = self.states[node]
            self.last_seen[node] = time.monotonic()
            self.states[node] = {"live": True, "lastSeen": now_iso(), **fields}
            if "anomaly" in fields and previous.get("anomaly") != fields["anomaly"]:
                self.event(node, "ai_state", f"anomaly={fields['anomaly']} score={fields['anomalyScore']} threshold={fields['anomalyThreshold']}")
            if not previous["live"]:
                self.event(node, "reachable", "Node state received")
            if previous.get("led") != fields.get("led") and fields.get("actuator"):
                self.event(node, "led_state", f"led={fields.get('led')} mode={fields.get('mode')}")
            if fields.get("dhtValid") and fields.get("sampled"):
                boot, seq = fields["bootId"], fields["sampleSeq"]
                sample_key = (boot, seq)
                if self.samples.get(node) != sample_key:
                    self.samples[node] = sample_key
                    self.db.execute("INSERT OR IGNORE INTO samples VALUES (?,?,?,?,?,?,?)",
                                    (now_iso(), node, boot, seq, fields["temperature"],
                                     fields["humidity"], fields["lightRaw"]))

    def relay_source(self, node):
        source = self.relays[node].config.get("sourceNode", "room")
        with self.lock:
            state = dict(self.states[source])
            age = time.monotonic() - self.last_seen.get(source, -math.inf)
        ready = bool(state.get("live") and state.get("pirReady") and age < self.config["staleSeconds"])
        return state, ready

    def sync_relay(self, node):
        relay = self.relays[node]
        state, ready = self.relay_source(node)
        desired = bool(ready and state.get("led"))
        if relay.outputs[relay.channel-1] is not desired:
            observed = relay.write(desired)
            self.event(node, "relay_follow", f"OUT{relay.channel}={desired} sourceReady={ready}")
        else:
            observed = relay.state()
        observed["sourceReady"] = ready
        return observed

    def relay_command(self, node, command):
        if not isinstance(command, dict):
            raise ValueError("invalid_command")
        relay = self.relays[node]
        relay.read()
        method, params = command.get("method"), command.get("params")
        if method == "setMode" and params in ("AUTO", "MANUAL"):
            if params == "AUTO" and not self.relay_source(node)[1]:
                raise ValueError("source_offline_or_pir_warming_up")
            # Commit AUTO only after the first synchronized output is confirmed.
            if params == "AUTO":
                state = self.sync_relay(node)
            else:
                state = relay.state()
            relay.mode = params
            state["mode"] = params
        elif method == "setRelay" and isinstance(params, dict):
            if type(params.get("channel")) is not int or params["channel"] != relay.channel:
                raise ValueError("relay_channel_not_configured")
            if relay.mode != "MANUAL":
                raise ValueError("select_manual_first")
            state = relay.write(params.get("on"))
        else:
            raise ValueError("invalid_command")
        state["sourceReady"] = self.relay_source(node)[1]
        return state

    def send_command(self, node, command, source):
        start = time.monotonic()
        try:
            if node not in self.nodes:
                raise ValueError("invalid_command")
            with self.device_locks[node]:
                if node in self.relays:
                    state = self.relay_command(node, command)
                else:
                    if not valid_command(command):
                        raise ValueError("invalid_command")
                    ack = self.lan(node, "/api/command", command, {"X-Room-Command": "1"})
                    if not isinstance(ack, dict) or ack.get("ok") is not True:
                        raise ValueError("missing_device_ack")
                    state = ack.get("state")
                self.update_state(node, state)
            result = {"ok": True, "mode": state["mode"], "led": state["led"]}
            if node in self.relays:
                result["relayStates"] = state["relayStates"]
        except (ValueError, KeyError) as exc:
            result = {"ok": False, "error": str(exc)}
        result["gatewayMs"] = round((time.monotonic() - start) * 1000, 1)
        method = command.get("method", "?") if isinstance(command, dict) else "?"
        self.event(node, source, f"{method} {result}")
        return result

    def snapshots(self):
        with self.lock:
            return {name: dict(state) for name, state in self.states.items()}

    def history(self):
        with self.lock:
            rows = self.db.execute("SELECT time,node,kind,detail FROM events ORDER BY id DESC LIMIT 50")
            return [dict(zip(("time", "node", "kind", "detail"), row)) for row in rows]

    def export_samples(self):
        with self.lock:
            rows = self.db.execute("SELECT time,node,boot,seq,temperature,humidity,lightRaw FROM samples ORDER BY time").fetchall()
        content = io.StringIO()
        writer = csv.writer(content)
        writer.writerow(("time", "node", "boot", "seq", "temperature", "humidity", "lightRaw", "split", "label"))
        writer.writerows((*row, "", "") for row in rows)
        return content.getvalue()

    def evaluate_model(self, node, state):
        if not self.model or node != self.config.get("modelNode") or not state.get("dhtValid"):
            return {}
        means, scales = self.model["mean"], self.model["scale"]
        score = max(abs((state[key] - means[key]) / scales[key]) for key in means)
        return {"anomalyScore": round(score, 3), "anomaly": score > self.model["threshold"],
                "anomalyThreshold": self.model["threshold"], "anomalyModel": self.model.get("modelId", "normal-baseline-v1")}

    def poll_loop(self, node):
        while not self.stop.is_set():
            try:
                self.read_node(node)
            except (ValueError, KeyError):
                with self.lock:
                    age = time.monotonic() - self.last_seen.get(node, -math.inf)
                    if age >= self.config["staleSeconds"] and self.states[node]["live"]:
                        self.states[node]["live"] = False
                        self.event(node, "offline", "No verified state before stale deadline")
            self.stop.wait(self.config["pollSeconds"])

    def publish_loop(self, node):
        previous = None
        published_at = 0.0
        while not self.stop.is_set():
            state = self.snapshots()[node]
            telemetry = {"nodeId": node, "nodeOnline": state["live"]}
            if not state["live"]:
                telemetry["dhtValid"] = False
            if state["live"]:
                telemetry.update(safe_metrics(state))
                telemetry.update(self.evaluate_model(node, state))
            for relay_node, relay in self.relays.items():
                if relay.config.get("sourceNode", "room") == node:
                    observed = self.snapshots()[relay_node]
                    telemetry["relayOnline"] = observed["live"]
                    telemetry["relayMode"] = observed.get("mode", "MANUAL")
                    telemetry["relayChannel"] = relay.channel
                    if observed["live"] and observed.get("relayStates"):
                        telemetry["relayOn"] = observed["relayStates"][relay.channel-1]
            try:
                if telemetry != previous or time.monotonic() - published_at >= 10:
                    self.cloud(node, "/telemetry", telemetry)
                    self.event(node, "cloud_telemetry", f"HTTP accepted online={telemetry['nodeOnline']} seq={telemetry.get('sampleSeq')}")
                    previous, published_at = telemetry, time.monotonic()
            except ValueError as exc:
                LOG.warning("%s cloud telemetry %s", node, exc)
            self.stop.wait(self.config["pollSeconds"])

    def rpc_loop(self, node):
        while not self.stop.is_set():
            try:
                rpc = self.cloud(node, f"/rpc?timeout={RPC_WAIT_MS}", timeout=20)
                if not isinstance(rpc, dict):
                    self.stop.wait(0.5)
                    continue
                rpc_id = rpc.get("id")
                if type(rpc_id) is not int or rpc_id < 0:
                    raise ValueError("invalid_rpc_id")
                method = rpc.get("method")
                if not isinstance(method, str):
                    method = ""
                if method in RPC_BUTTONS:
                    forwarded, params = RPC_BUTTONS[method]
                    rpc = {"method": forwarded, "params": params}
                if method in ("assistantChat", "assistantStatus"):
                    try:
                        if node != "room": raise ValueError("assistant_room_only")
                        if method == "assistantStatus":
                            result = {"ok": True, **self.assistant.status()}
                        else:
                            params = rpc.get("params")
                            if not isinstance(params, dict): raise ValueError("invalid_assistant_params")
                            result = self.assistant.ask(params.get("message"))
                    except ValueError as exc:
                        result = {"ok": False, "error": str(exc), "reply": "Trợ lý chưa xử lý được yêu cầu. Kiểm tra Gateway và Ollama trên Mac."}
                    self.event(node, "assistant_cloud_rpc", method + " ok=" + str(result.get("ok")))
                elif method == "getState":
                    state = self.snapshots()[node]
                    result = {"ok": state["live"], "mode": state.get("mode"), "led": state.get("led")}
                else:
                    result = self.send_command(node, rpc, "coreiot_rpc")
                self.cloud(node, f"/rpc/{rpc_id}", result)
            except ValueError as exc:
                if str(exc) not in ("http_408", "http_504", "TimeoutError"):
                    LOG.warning("%s cloud RPC %s", node, exc)
                self.stop.wait(1)

    def start(self):
        jobs = []
        for node, cfg in self.nodes.items():
            jobs.append((self.poll_loop, node))
            if cfg.get("cloudToken"):
                jobs.extend(((self.publish_loop, node), (self.rpc_loop, node)))
                if self.config.get("otaEnabled") and node not in self.relays:
                    jobs.append((self.ota_loop, node))
        threads = []
        for function, node in jobs:
            thread = threading.Thread(target=function, args=(node,), name=f"{node}-{function.__name__}", daemon=True)
            thread.start()
            threads.append(thread)
        return threads

    def ota_state(self, node, state, **fields):
        self.event(node, "ota", f"{state} {fields}")
        observed = self.snapshots()[node]
        payload = {"nodeId": node, "nodeOnline": observed["live"], "dhtValid": False}
        if observed["live"]:
            payload.update(safe_metrics(observed))
        payload.update({"fw_state": state, **fields})
        self.cloud(node, "/telemetry", payload)

    def ota_loop(self, node):
        reported_version = None
        last_attempt = None
        last_ignored = None
        while not self.stop.is_set():
            state = self.snapshots()[node]
            current = state.get("fwVersion")
            try:
                if state["live"] and current:
                    title = self.nodes[node].get("firmwareTitle", "")
                    attrs = self.cloud(node, "/attributes?sharedKeys=fw_title,fw_version,fw_checksum,fw_checksum_algorithm")
                    shared = (attrs or {}).get("shared", {})
                    assigned_title = shared.get("fw_title")
                    aliases = self.nodes[node].get("firmwareTitleAliases", [])
                    allowed_titles = {title} | {a for a in aliases if isinstance(a, str) and a}
                    matching_title = bool(title and assigned_title in allowed_titles)
                    report_title = assigned_title if matching_title else title
                    target_running = matching_title and shared.get("fw_version") == current
                    if current != reported_version:
                        self.cloud(node, "/attributes", {"current_fw_title": report_title, "current_fw_version": current})
                        self.ota_state(node, "UPDATED" if target_running or (last_attempt and current == last_attempt[1]) else "IDLE",
                                       current_fw_version=current)
                        reported_version = current
                    version, checksum = shared.get("fw_version"), shared.get("fw_checksum")
                    if assigned_title and not matching_title:
                        ignored = (assigned_title, current, str(version))
                        if ignored != last_ignored:
                            self.event(node, "ota_assignment_ignored", f"title={assigned_title}: not in configured firmware titles")
                            last_ignored = ignored
                    if matching_title and version != current and not newer_firmware_version(current, version):
                        ignored = (current, str(version))
                        if ignored != last_ignored:
                            self.event(node, "ota_assignment_ignored", f"current={current} target={version}: requires newer x.y.z version")
                            last_ignored = ignored
                    if (matching_title and newer_firmware_version(current, version)
                            and (assigned_title, version, checksum) != last_attempt):
                        self.install_update(node, assigned_title, version, checksum, shared.get("fw_checksum_algorithm"))
                        last_attempt = (assigned_title, version, checksum)
            except ValueError as exc:
                LOG.warning("%s OTA %s", node, exc)
            self.stop.wait(30)

    def install_update(self, node, title, version, checksum, algorithm):
        if str(algorithm).upper().replace("-", "").replace("_", "") != "SHA256" or not re.fullmatch(r"[a-fA-F0-9]{64}", str(checksum)):
            self.ota_state(node, "FAILED", otaError="invalid_sha256_metadata")
            return
        try:
            self.ota_state(node, "DOWNLOADING", fw_version=version)
            image = self.cloud(node, "/firmware?" + urlencode({"title": title, "version": version}),
                               timeout=30, limit=FW_LIMIT, binary=True)
            if not image or hashlib.sha256(image).hexdigest() != checksum.lower():
                raise ValueError("checksum_mismatch")
            self.ota_state(node, "VERIFIED", fw_version=version)
            boundary = "smartroom-" + uuid4().hex
            begin = (f'--{boundary}\r\nContent-Disposition: form-data; name="firmware"; filename="firmware.bin"\r\n'
                     "Content-Type: application/octet-stream\r\n\r\n").encode()
            end = f"\r\n--{boundary}--\r\n".encode()
            with self.device_locks[node]:
                ack = self.lan(node, "/api/firmware", begin + image + end, {
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "X-Firmware-SHA256": checksum.lower(),
                }, timeout=30)
            if not isinstance(ack, dict) or not ack.get("ok"):
                raise ValueError("missing_ota_ack")
            self.ota_state(node, "UPDATING", fw_version=version)
        except ValueError as exc:
            self.ota_state(node, "FAILED", otaError=str(exc))


class Handler(BaseHTTPRequestHandler):
    def send_data(self, code, kind, data):
        if isinstance(data, (dict, list)):
            data = json.dumps(data, allow_nan=False).encode()
        elif isinstance(data, str):
            data = data.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        app = self.server.app
        if self.path == "/":
            return self.send_data(200, "text/html; charset=utf-8", (ROOT / "dashboard.html").read_bytes())
        if self.path == "/api/assistant":
            return self.send_data(200, "application/json", app.assistant.status())
        if self.path == "/api/state":
            return self.send_data(200, "application/json", app.snapshots())
        if self.path == "/api/events":
            return self.send_data(200, "application/json", app.history())
        if self.path == "/samples.csv":
            return self.send_data(200, "text/csv; charset=utf-8", app.export_samples())
        return self.send_data(404, "application/json", {"error": "not_found"})

    def do_POST(self):
        if self.path == "/api/assistant" and self.headers.get("X-Room-Command") == "1":
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers.get("Host", ""):
                return self.send_data(403, "application/json", {"ok": False, "error": "invalid_origin"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 16384: raise ValueError("invalid_length")
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict): raise ValueError("invalid_message")
                result = self.server.app.assistant.ask(body.get("message"), body.get("history"))
                return self.send_data(200, "application/json", result)
            except ValueError as exc:
                return self.send_data(400, "application/json", {"ok": False, "error": str(exc)})
        if self.path != "/api/command" or self.headers.get("X-Room-Command") != "1":
            return self.send_data(404, "application/json", {"error": "not_found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 512:
                raise ValueError("invalid_length")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or not isinstance(body.get("node"), str):
                raise ValueError("missing_node")
        except ValueError as exc:
            return self.send_data(400, "application/json", {"ok": False, "error": str(exc)})
        result = self.server.app.send_command(body["node"], body.get("command"), "gateway_ui")
        return self.send_data(200 if result["ok"] else 409, "application/json", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--db", type=Path, default=ROOT / "smartroom.db")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if config["pollSeconds"] <= 0 or config["staleSeconds"] <= config["pollSeconds"]:
        parser.error("staleSeconds must be greater than a positive pollSeconds")
    if not config["nodes"]:
        parser.error("configure at least one node")
    for node, cfg in config["nodes"].items():
        if urlsplit(cfg["url"]).scheme != "http":
            parser.error(f"{node}: configure an HTTP LAN URL")
        if cfg.get("protocol") != "tasmota" and len(cfg.get("lanPassword", "")) < 8:
            parser.error(f"{node}: configure an eight-character node password")
    if any(cfg.get("cloudToken") for cfg in config["nodes"].values()) and urlsplit(config["coreiotUrl"]).scheme != "https":
        parser.error("cloud tokens require an HTTPS CoreIOT URL")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    app = Gateway(config, args.db)
    server = ThreadingHTTPServer((config["bind"], config["port"]), Handler)
    server.app = app
    app.start()
    print(f"Gateway UI http://{config['bind']}:{config['port']}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        app.stop.set()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
