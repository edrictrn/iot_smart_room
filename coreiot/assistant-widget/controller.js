// CoreIOT control/RPC widget. No localhost fetch, CORS token or external resources.
var root, input, send, mic, reconnect, speak, messages, note, connection;
var ready=false, busy=false, listening=false, recognition=null, subscription=null;
function controls(){
  if(!send)return;
  send.disabled=!ready||busy||listening;
  input.disabled=busy;
  reconnect.disabled=busy;
  mic.disabled=busy||!recognition;
}
function addMessage(role,text){
  var p=document.createElement('p');p.className=role;
  p.textContent=(role==='user'?'Bạn: ':'Trợ lý: ')+text;
  messages.appendChild(p);messages.scrollTop=messages.scrollHeight;
}
function unpack(response){
  return typeof response==='string'?JSON.parse(response):response;
}
function completed(){
  busy=false;controls();
  if(self.ctx.controlApi&&typeof self.ctx.controlApi.completedCommand==='function')self.ctx.controlApi.completedCommand();
}
function speakText(text){
  if(!speak.checked||!window.speechSynthesis)return;
  var u=new SpeechSynthesisUtterance(text);u.lang='vi-VN';
  var voices=window.speechSynthesis.getVoices();
  for(var i=0;i<voices.length;i++){if(voices[i].lang.indexOf('vi')===0){u.voice=voices[i];break;}}
  window.speechSynthesis.cancel();window.speechSynthesis.speak(u);
}
function checkConnection(){
  if(busy)return;
  if(!self.ctx.controlApi||!self.ctx.defaultSubscription||!self.ctx.defaultSubscription.rpcEnabled){
    ready=false;connection.textContent='Chưa chọn thiết bị. Sửa widget và chọn SmartRoom-room làm Target device.';controls();return;
  }
  busy=true;connection.textContent='Đang kiểm tra Gateway và LLM trên Mac…';controls();
  subscription=self.ctx.controlApi.sendTwoWayCommand('assistantStatus',{},60000).subscribe(
    function(response){
      try{var r=unpack(response);ready=r.ok===true&&r.ready===true;
        connection.textContent=ready?'Sẵn sàng · '+r.model+' trên Mac · qua CoreIOT RPC':'Gateway chưa kết nối được LLM. Kiểm tra Ollama/model trên Mac.';
      }catch(e){ready=false;connection.textContent='Phản hồi Gateway chưa hợp lệ. Kiểm tra đã cập nhật Gateway hỗ trợ assistantStatus.';}
      completed();
    },function(){ready=false;connection.textContent='Chưa nhận được phản hồi. Giữ Mac chạy Gateway và kiểm tra Target device là SmartRoom-room.';completed();}
  );
}
function sendMessage(){
  var message=input.value.trim();if(!message||!ready||busy||listening)return;
  busy=true;controls();addMessage('user',message);note.textContent='LLM đang xử lý qua Gateway…';
  subscription=self.ctx.controlApi.sendTwoWayCommand('assistantChat',{message:message},60000).subscribe(
    function(response){
      try{var r=unpack(response);
        if(!r||typeof r.reply!=='string')throw Error('invalid_reply');
        addMessage('assistant',r.reply);input.value='';
        note.textContent=r.action&&r.action!=='none'?(r.ok?'Đã có ACK và trạng thái đọc lại từ YoloUNO.':'Chưa xác nhận được thao tác trên YoloUNO.'):'Phản hồi từ Gateway qua CoreIOT.';
        speakText(r.reply);
      }catch(e){note.textContent='Chưa nhận được câu trả lời hợp lệ từ Gateway.';}
      completed();
    },function(){note.textContent='Không nhận được phản hồi đúng hạn. Kiểm tra trạng thái đèn trước khi gửi lại yêu cầu.';completed();}
  );
}
self.onInit=function(){
  var host=self.ctx.$container[0]||self.ctx.$container;
  root=host.querySelector('.smartroom-assistant');
  input=root.querySelector('.assistant-input');send=root.querySelector('.assistant-send');
  mic=root.querySelector('.assistant-mic');reconnect=root.querySelector('.assistant-reconnect');
  speak=root.querySelector('.assistant-speak');messages=root.querySelector('.assistant-messages');
  note=root.querySelector('.assistant-note');connection=root.querySelector('.assistant-connection');
  send.onclick=sendMessage;reconnect.onclick=checkConnection;
  var Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(Recognition){
    recognition=new Recognition();recognition.lang='vi-VN';recognition.continuous=false;recognition.interimResults=true;
    recognition.onstart=function(){listening=true;mic.textContent='Dừng nghe';note.textContent='Đang nghe…';controls();};
    recognition.onresult=function(event){var text='';for(var i=0;i<event.results.length;i++)text+=event.results[i][0].transcript+' ';input.value=text.trim().slice(0,1200);note.textContent='Kiểm tra lời nhận dạng rồi nhấn Gửi.';};
    recognition.onerror=function(event){
      var errors={'not-allowed':'Chưa có quyền micro. Cho phép app.coreiot.io dùng micro trong Chrome/macOS.','audio-capture':'Không truy cập được micro.','no-speech':'Chưa nghe được lời nói.','network':'Dịch vụ nhận dạng giọng nói mất kết nối. Có thể nhập chữ.'};
      note.textContent=errors[event.error]||'Nhận dạng chưa thành công; có thể nhập chữ.';
    };
    recognition.onend=function(){listening=false;mic.textContent='🎙 Micro';controls();};
    mic.onclick=function(){try{if(listening)recognition.stop();else{if(window.speechSynthesis)window.speechSynthesis.cancel();recognition.start();}}catch(e){note.textContent='Micro chưa sẵn sàng. Thử lại hoặc nhập chữ.';}};
  }else{note.textContent='Trình duyệt chưa hỗ trợ nhận dạng. Dùng Chrome hoặc nhập chữ.';}
  if(!window.speechSynthesis)speak.disabled=true;
  speak.onchange=function(){if(!speak.checked&&window.speechSynthesis)window.speechSynthesis.cancel();};
  checkConnection();
};
self.onDestroy=function(){
  if(subscription&&subscription.unsubscribe)subscription.unsubscribe();
  if(recognition){recognition.onend=null;recognition.onerror=null;recognition.onresult=null;recognition.abort();}
  if(send)send.onclick=null;if(mic)mic.onclick=null;if(reconnect)reconnect.onclick=null;if(speak)speak.onchange=null;
};
self.typeParameters=function(){return {singleEntity:true,dataKeysOptional:true};};
