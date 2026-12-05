// CoreIOT Rule Engine > Filter > Script, language JavaScript.
if (msg.nodeId !== "room") {
    return false;
}
if (msg.nodeOnline === false && msg.dhtValid === false) {
    return true; // A valid offline status update, with no measurements.
}
if (msg.nodeOnline !== true || typeof msg.dhtValid !== "boolean") {
    return false;
}
if (msg.dhtValid === false) {
    return typeof msg.temperature === "undefined" && typeof msg.humidity === "undefined";
}
return typeof msg.temperature === "number" && isFinite(msg.temperature) &&
       msg.temperature >= -20 && msg.temperature <= 60 &&
       typeof msg.humidity === "number" && isFinite(msg.humidity) &&
       msg.humidity >= 0 && msg.humidity <= 100;
