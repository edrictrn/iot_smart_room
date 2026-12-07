// No browser or hardware: verify widget events, RPC payloads, errors and cleanup.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const script=fs.readFileSync('coreiot/assistant-widget/controller.js','utf8');
function setup(options={}){
 const elements={};
 for(const name of ['input','send','mic','reconnect','speak','messages','note','connection'])elements[name]={value:'',checked:false,disabled:false,textContent:'',children:[],appendChild(p){this.children.push(p);}};
 const root={querySelector(selector){return elements[selector.replace('.assistant-','')];}};
 const calls=[];let completed=0,unsubscribed=0;
 const controlApi={completedCommand(){completed++;},sendTwoWayCommand(method,params,timeout){
  calls.push({method,params,timeout});return {subscribe(ok,error){
   if(options.error)error({});else ok(method==='assistantStatus'?{ok:true,ready:options.ready!==false,model:'test-llm'}:{ok:true,action:'set_led',reply:'YoloUNO đã xác nhận bật 4 LED.'});
   return {unsubscribe(){unsubscribed++;}};
  }};
 }};
 const self={ctx:{$container:[{querySelector(){return root;}}],defaultSubscription:{rpcEnabled:options.rpc!==false},controlApi}};
 vm.runInNewContext(script,{self,window:{},document:{createElement(){return {};}}});self.onInit();
 return {self,elements,calls,getCompleted:()=>completed,getUnsubscribed:()=>unsubscribed};
}
let env=setup();assert.equal(env.calls[0].method,'assistantStatus');assert.equal(env.calls[0].timeout,60000);assert.equal(env.elements.send.disabled,false);assert.equal(env.elements.mic.disabled,true);
env.elements.input.value='Bật đèn giúp tôi';env.elements.send.onclick();assert.equal(env.calls[1].method,'assistantChat');assert.equal(env.calls[1].params.message,'Bật đèn giúp tôi');assert.equal(env.elements.messages.children[1].textContent,'Trợ lý: YoloUNO đã xác nhận bật 4 LED.');assert.equal(env.elements.send.disabled,false);
env.elements.input.value=' ';env.elements.send.onclick();assert.equal(env.calls.length,2);env.self.onDestroy();assert.equal(env.getUnsubscribed(),1);assert.equal(env.elements.send.onclick,null);
env=setup({ready:false});assert.equal(env.elements.send.disabled,true);env.elements.input.value='Bật đèn';env.elements.send.onclick();assert.equal(env.calls.length,1);
env=setup({rpc:false});assert.equal(env.calls.length,0);assert.match(env.elements.connection.textContent,/SmartRoom-room/);
env=setup({error:true});assert.equal(env.elements.send.disabled,true);assert.match(env.elements.connection.textContent,/Chưa nhận được/);
const bundle=JSON.parse(fs.readFileSync('coreiot/assistant-widget/SmartRoomAssistant-widget-bundle.json'));assert.equal(bundle.widgetsBundle.title,'Smart Room Assistant');assert.equal(bundle.widgetTypes[0].descriptor.type,'rpc');assert.equal(JSON.parse(bundle.widgetTypes[0].descriptor.defaultConfig).targetDevice.deviceId,'374bb810-f05d-11f1-8f3c-9d5fb269b645');
console.log('Widget checks passed: RPC status/chat, payload, empty input, unavailable model/device, error, cleanup and import JSON');
