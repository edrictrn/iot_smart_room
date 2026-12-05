// CoreIOT Rule Engine > Filter > Script, language JavaScript.
return msg.nodeOnline === true && msg.dhtValid === true &&
       typeof msg.temperature === "number" && msg.temperature > 28;
