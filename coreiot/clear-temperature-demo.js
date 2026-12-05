// Clear the temperature alarm at a lower threshold to avoid cycling.
return msg.nodeOnline === true && msg.dhtValid === true &&
       typeof msg.temperature === "number" && msg.temperature <= 27.5;
