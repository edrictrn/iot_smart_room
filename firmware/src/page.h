#pragma once

constexpr char ROOM_PAGE[] = R"WEB(
<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart Room · ESP32</title>
<style>
body{font:17px system-ui;background:#f3f6f4;color:#13251d;margin:0;padding:24px}
main{max-width:760px;margin:auto}article{background:white;border-radius:14px;padding:20px;margin:18px 0}
dl{display:grid;grid-template-columns:1fr 1fr;gap:12px}dd{margin:0;font-weight:bold}
button{font:inherit;background:#185b45;color:white;border:0;border-radius:7px;padding:9px 15px;margin:4px}
button:disabled{opacity:.45} #note{min-height:1.5em}
</style>
<main><h1>Smart Room</h1><p id="node"></p>
<article><h2>Cảm biến và đèn</h2><dl id="metrics"></dl></article>
<article id="controls"><h2>Điều khiển</h2>
<button data-method="setMode" data-value='"AUTO"'>AUTO</button>
<button data-method="setMode" data-value='"MANUAL"'>MANUAL</button>
<button data-method="setLed" data-value="true">Bật đèn</button>
<button data-method="setLed" data-value="false">Tắt đèn</button>
<p id="note" role="status"></p></article></main>
<script>
const byId = id => document.getElementById(id);
let busy = false;
async function refresh(){
  try {
    const response = await fetch('/api/state', {cache:'no-store'});
    if (!response.ok) throw Error('HTTP '+response.status);
    const s = await response.json();
    byId('node').textContent = s.nodeId + ' · firmware ' + s.fwVersion;
    const rows = [['Nhiệt độ',s.temperature === null ? 'Không có dữ liệu' : s.temperature+' °C'],
    ['Độ ẩm',s.humidity === null ? 'Không có dữ liệu' : s.humidity+' %RH'],
    ['Ánh sáng',s.lightRaw+' / 4095'],['Chuyển động',!s.actuator ? '—' : !s.pirReady ? 'Đang ổn định' : s.motion ? 'Có' : 'Không'],
    ['Chế độ',s.actuator ? s.mode : '—'],['Đèn',s.actuator ? (s.led ? 'Bật' : 'Tắt') : '—']];
    byId('metrics').replaceChildren(...rows.flatMap(([key,value])=>{
      const dt = document.createElement('dt'); dt.textContent=key;
      const dd = document.createElement('dd'); dd.textContent=value; return [dt,dd];
    }));
    byId('controls').hidden = !s.actuator;
    for (const button of document.querySelectorAll('button')) {
      button.disabled = busy || (button.dataset.method === 'setLed' && s.mode !== 'MANUAL');
    }
  } catch (error) { byId('node').textContent = 'Mất kết nối với ESP32'; }
}
for (const button of document.querySelectorAll('button')) button.onclick = async () => {
  if (busy) return;
  busy = true;
  try {
    const response = await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json','X-Room-Command':'1'},
      body:JSON.stringify({method:button.dataset.method,params:JSON.parse(button.dataset.value)})});
    const result = await response.json();
    byId('note').textContent = result.ok ? 'Thiết bị đã xác nhận' : (result.error || 'Lệnh thất bại');
  } catch (error) { byId('note').textContent = 'Chưa nhận được xác nhận'; }
  finally { busy = false; await refresh(); }
};
refresh(); setInterval(refresh,2000);
</script></html>
)WEB";
