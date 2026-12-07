"""Local Ollama planner with a small, validated Smart Room action interface."""
import json
import threading
import re
import unicodedata
from urllib.parse import urlsplit

PLAN_SCHEMA = {'type': 'object', 'properties': {'intent': {'type': 'string', 'enum': ['led_on', 'led_off', 'auto', 'manual', 'temperature', 'humidity', 'light', 'led_status', 'status', 'explain', 'unsupported']}}, 'required': ['intent'], 'additionalProperties': False}
SYSTEM = 'Classify the LAST Vietnamese user message into one intent. Output JSON only.\nIntents:\nled_on: direct request to turn the room light ON NOW. Examples: "Bật đèn", "Bật đèn giúp tôi", "Mở đèn lên", "cho sáng đèn".\nled_off: direct request to turn the room light OFF NOW. Examples: "Tắt đèn", "Tắt đèn giúp tôi", "Tắt nó đi".\nauto: request automatic PIR mode. Examples: "Cho đèn tự động lại", "Chuyển AUTO", "Bật chế độ tự động".\nmanual: request manual mode. Example: "Chuyển sang thủ công".\ntemperature: ask current temperature.\nhumidity: ask humidity.\nlight: ask brightness reading.\nled_status: ask whether light is ON or OFF. "Đèn đang bật hay tắt?" is a QUESTION, not a command.\nstatus: ask room status.\nexplain: ask why AI reports anomaly.\nunsupported: negation, quoted command, future/scheduled action, relay OUT1, other requests.\n"Đừng bật đèn" => unsupported. "Một phút nữa bật đèn" => unsupported.\n"Giải thích câu bật đèn, không thực hiện" => unsupported. "Bật relay OUT1" => unsupported.\nDo not answer the user. Do not report execution. Return only the chosen intent.\n'
EXAMPLES = [
    {'role': 'user', 'content': 'Bật đèn'}, {'role': 'assistant', 'content': '{"intent": "led_on"}'},
    {'role': 'user', 'content': 'Bật đèn giúp tôi'}, {'role': 'assistant', 'content': '{"intent": "led_on"}'},
    {'role': 'user', 'content': 'Tắt đèn'}, {'role': 'assistant', 'content': '{"intent": "led_off"}'},
    {'role': 'user', 'content': 'Tắt đèn giúp tôi'}, {'role': 'assistant', 'content': '{"intent": "led_off"}'},
    {'role': 'user', 'content': 'Cho đèn tự động lại'}, {'role': 'assistant', 'content': '{"intent": "auto"}'},
    {'role': 'user', 'content': 'Đừng bật đèn'}, {'role': 'assistant', 'content': '{"intent": "unsupported"}'},
    {'role': 'user', 'content': 'Chuyển AUTO'}, {'role': 'assistant', 'content': '{"intent": "auto"}'},
    {'role': 'user', 'content': 'Đèn đang bật hay tắt?'}, {'role': 'assistant', 'content': '{"intent": "led_status"}'},
    {'role': 'user', 'content': 'Một phút nữa bật đèn'}, {'role': 'assistant', 'content': '{"intent": "unsupported"}'},
    {'role': 'user', 'content': 'Bật relay OUT1'}, {'role': 'assistant', 'content': '{"intent": "unsupported"}'},
    {'role': 'user', 'content': 'Vì sao AI báo bất thường?'}, {'role': 'assistant', 'content': '{"intent": "explain"}'},
]


class SmartAssistant:
    def __init__(self, app, http):
        self.app, self.http = app, http
        self.config = app.config.get("assistant", {})
        self.enabled = self.config.get("enabled", False) is True
        self.model = self.config.get("model", "qwen3:0.6b")
        self.base = self.config.get("baseUrl", "http://127.0.0.1:11434").rstrip("/")
        parsed = urlsplit(self.base)
        if self.enabled and (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost") or parsed.username or parsed.password):
            raise ValueError("assistant_requires_local_ollama")
        self.lock = threading.Lock()

    def _normalize(self, text):
        text = text.lower().replace("đ", "d")
        return "".join(
            c for c in unicodedata.normalize("NFD", text)
            if unicodedata.category(c) != "Mn"
        )

    def _match_keyword_intent(self, message):
        plain = self._normalize(message)

        # 1. Chặn trước các câu phủ định, hẹn giờ, trích dẫn, hoặc thiết bị chưa hỗ trợ
        blocked_pattern = r"\b(relay|out[1-4]|firmware|ota|wifi|quat|fan|khong|dung|chua|hen|nua|mai|later|tomorrow|never|giai thich cau)\b"
        if re.search(blocked_pattern, plain) or any(c in message for c in ('"', '“', '”', "'")):
            return "unsupported", True

        # 2. Phân biệt câu hỏi trạng thái đèn
        is_question = "?" in message or bool(re.search(r"\b(dang|hay|trang thai|co bat|co tat)\b", plain))
        if is_question and re.search(r"\b(den|led)\b", plain):
            return "led_status", False

        # 3. Khớp keyword điều khiển trực tiếp
        if re.search(r"\b(bat|mo|sang)\b", plain) and re.search(r"\b(den|led)\b", plain):
            return "led_on", False
        if re.search(r"\b(tat|ngat)\b", plain) and re.search(r"\b(den|led)\b", plain):
            return "led_off", False
        if re.search(r"\b(auto|tu dong|pir)\b", plain):
            return "auto", False
        if re.search(r"\b(manual|thu cong)\b", plain):
            return "manual", False

        # 4. Khớp keyword hỏi thông số / AI
        if re.search(r"\b(nhiet do|bao nhieu do)\b", plain):
            return "temperature", False
        if re.search(r"\b(do am)\b", plain):
            return "humidity", False
        if re.search(r"\b(anh sang|do sang|adc|lux)\b", plain):
            return "light", False
        if re.search(r"\b(vi sao|tai sao|bat thuong|anomaly|giai thich)\b", plain):
            return "explain", False
        if re.search(r"\b(trang thai|tinh hinh|thong so)\b", plain):
            return "status", False

        # Không khớp keyword nào -> trả về None để đẩy sang Ollama xử lý
        return None, False

    def status(self):
        result = {"enabled": self.enabled, "provider": "ollama", "model": self.model, "ready": False}
        if self.enabled:
            try:
                tags = self.http(self.base + "/api/tags", timeout=2)
                result["ready"] = any(x.get("name") == self.model for x in tags.get("models", []))
                if not result["ready"]:
                    result["error"] = "model_not_downloaded"
            except ValueError:
                result["error"] = "ollama_unavailable"
        return result

    def context(self):
        context = {"nodes": self.app.snapshots()}
        if self.app.model:
            context["baseline"] = {k: self.app.model.get(k) for k in ("mean", "scale", "threshold", "modelId")}
        return context

    def facts_reply(self, intent):
        if intent == "unsupported":
            return "Mình hỗ trợ xem số đo, giải thích AI và điều khiển đèn phòng ngay lúc này. Bạn có thể nói: Bật đèn; Tắt đèn; Chuyển AUTO. Chưa hỗ trợ relay hoặc hẹn giờ."
        try:
            self.app.read_node("room")
            state = self.app.snapshots()["room"]
        except (ValueError, KeyError):
            return "Chưa đọc được dữ liệu mới từ YoloUNO. Hãy kiểm tra kết nối; mình chưa có số đo hiện tại để trả lời."
        if not state.get("live"):
            return "YoloUNO đang mất kết nối; chưa có số đo hiện tại."
        light = "bật" if state.get("led") else "tắt"
        if intent == "led_status":
            return "Đèn hiện đang " + light + ", chế độ " + state.get("mode", "—") + "."
        if intent == "temperature":
            return "Nhiệt độ hiện tại là " + str(state.get("temperature")) + " °C." if state.get("dhtValid") else "DHT20 chưa có số đo hợp lệ."
        if intent == "humidity":
            return "Độ ẩm hiện tại là " + str(state.get("humidity")) + " %RH." if state.get("dhtValid") else "DHT20 chưa có số đo hợp lệ."
        if intent == "light":
            return "Ánh sáng hiện tại: " + str(state.get("lightRaw")) + " / 4095 ADC. Đây không phải đơn vị lux."
        if intent == "explain":
            model = self.app.model
            if not model or not state.get("dhtValid"):
                return "Chưa có model hoặc dữ liệu hợp lệ để giải thích AI."
            values = {k: abs((state[k] - model["mean"][k]) / model["scale"][k]) for k in model["mean"]}
            feature = max(values, key=values.get)
            names = {"temperature": "nhiệt độ", "humidity": "độ ẩm", "lightRaw": "ánh sáng"}
            return ("Hiện " + ("có lệch baseline" if state.get("anomaly") else "đang trong baseline") +
                    ": điểm " + str(state.get("anomalyScore")) + ", ngưỡng " + str(model["threshold"]) +
                    ". Yếu tố lệch nhiều nhất là " + names[feature] + ": số đo " + str(state[feature]) +
                    ", baseline " + str(round(model["mean"][feature], 2)) + ". Đây là phát hiện lệch so với dữ liệu đã học.")
        sensors = (str(state.get("temperature")) + " °C, " + str(state.get("humidity")) + " %RH" if state.get("dhtValid") else "DHT20 chưa có dữ liệu hợp lệ")
        return sensors + "; ánh sáng " + str(state.get("lightRaw")) + " /4095 ADC; đèn " + light + "; chế độ " + state.get("mode", "—") + "."

    def ask(self, message, history=None):
        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1200:
            raise ValueError("message_requires_1_to_1200_characters")
        if not self.enabled:
            raise ValueError("assistant_not_configured")
        if not self.lock.acquire(blocking=False):
            raise ValueError("assistant_busy")
        try:
            previous = []
            if isinstance(history, list):
                for item in history[-6:]:
                    if (isinstance(item, dict) and item.get("role") in ("user", "assistant") and
                            isinstance(item.get("content"), str)):
                        previous.append({"role": item["role"], "content": item["content"][:1200]})

            # Ưu tiên bắt keyword trước để xử lý nhanh và chính xác các lệnh ngắn
            intent, blocked = self._match_keyword_intent(message)

            # Fallback sang Ollama nếu không khớp keyword nào
            if intent is None:
                messages = [{"role": "system", "content": SYSTEM}] + EXAMPLES + [{"role": "user", "content": message.strip()}]
                try:
                    result = self.http(self.base + "/api/chat", {
                        "model": self.model, "messages": messages, "format": PLAN_SCHEMA,
                        "stream": False, "think": False, "keep_alive": "15m",
                        "options": {"temperature": 0, "num_predict": 60, "num_ctx": 4096},
                    }, timeout=60, limit=65536)
                except ValueError as exc:
                    raise ValueError("ollama_request_failed") from exc
                try:
                    decision = json.loads(result["message"]["content"])
                except (KeyError, TypeError, ValueError):
                    raise ValueError("invalid_llm_plan") from None
                if (not isinstance(decision, dict) or set(decision) != {"intent"} or
                        decision["intent"] not in PLAN_SCHEMA["properties"]["intent"]["enum"]):
                    raise ValueError("invalid_llm_plan")
                intent = decision["intent"]

                if intent in ("led_on", "led_off", "auto", "manual"):
                    plain = self._normalize(message)
                    blocked = (bool(re.search(r"\b(relay|out[1-4]|firmware|ota|wifi|quat|fan|khong|dung|chua|hen|nua|mai|later|tomorrow|never)\b", plain)) or
                               any(c in message for c in ('"', '“', '”', "'")))
                    if intent in ("led_on", "led_off") and not re.search(r"\b(den|led)\b", plain):
                        blocked = True
                    if intent == "manual" and not re.search(r"\b(manual|thu cong)\b", plain):
                        blocked = True
                    if intent == "auto" and not re.search(r"\b(auto|tu dong|pir)\b", plain):
                        blocked = True
                if blocked:
                    intent = "unsupported"

            plan = {
                "action": "set_led" if intent in ("led_on", "led_off") else "set_mode" if intent in ("auto", "manual") else "none",
                "led": intent == "led_on",
                "mode": "AUTO" if intent == "auto" else "MANUAL"
            }
            actions = []
            reply = self.facts_reply(intent) if plan["action"] == "none" else ""
            ok = True
            if plan["action"] != "none":
                # Fresh board state, mode change, actuation and readback share the node lock.
                with self.app.device_locks["room"]:
                    try:
                        self.app.read_node("room")
                        commands = ([{"method": "setMode", "params": "MANUAL"},
                                     {"method": "setLed", "params": plan["led"]}]
                                    if plan["action"] == "set_led" else
                                    [{"method": "setMode", "params": plan["mode"]}])
                        for command in commands:
                            ack = self.app.send_command("room", command, "llm_assistant")
                            actions.append({"command": command, "ack": ack})
                            if not ack.get("ok"):
                                raise ValueError("device_ack_failed")
                        self.app.read_node("room")
                        state = self.app.snapshots()["room"]
                        if not state.get("live"):
                            raise ValueError("readback_offline")
                        if plan["action"] == "set_led":
                            if state.get("mode") != "MANUAL" or state.get("led") is not plan["led"]:
                                raise ValueError("readback_mismatch")
                            reply = "YoloUNO đã xác nhận " + ("bật" if plan["led"] else "tắt") + " 4 LED. Chế độ MANUAL."
                        else:
                            if state.get("mode") != plan["mode"]:
                                raise ValueError("readback_mismatch")
                            reply = "YoloUNO đã xác nhận chế độ " + plan["mode"] + (" theo PIR." if plan["mode"] == "AUTO" else ".")
                    except (ValueError, KeyError):
                        ok = False
                        reply = "Chưa xác nhận được yêu cầu trên YoloUNO. Hãy kiểm tra kết nối và trạng thái đèn trên gateway."
            self.app.event("room", "assistant_turn", "model=" + self.model + " action=" + plan["action"] + " ok=" + str(ok))
            return {"ok": ok, "reply": reply, "model": self.model, "action": plan["action"],
                    "actions": actions, "intent": intent, "blocked": blocked, "context": self.context()}
        finally:
            self.lock.release()