"""Mocked LLM tests; no real device actions or inference."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gateway.app import Gateway
from simulate import SimulatedNode,config_for
class AssistantChecks(unittest.TestCase):
 def setUp(self):
  cfg=config_for({});cfg['nodes']={'room':{'lanPassword':'test-private-value'}};cfg['assistant']={'enabled':True,'model':'qwen3:0.6b'}
  self.app=Gateway(cfg,':memory:');self.addCleanup(self.app.db.close);self.node=SimulatedNode('room')
  self.lan=patch.object(self.app,'lan',side_effect=self.fake_lan).start();self.addCleanup(patch.stopall);self.app.read_node('room')
 def fake_lan(self,node,path,body=None,headers=None,**kwargs):
  if path=='/api/state':return self.node.state()
  code,result=self.node.command(body)
  if code!=200:raise ValueError(result['error'])
  return result
 def run_intent(self,intent,message='Bật đèn giúp tôi'):
  self.app.assistant.http=lambda *a,**k:{'message':{'content':json.dumps({'intent':intent})}}
  return self.app.assistant.ask(message)
 def test_read_uses_real_sensor_facts_without_actuation(self):
  result=self.run_intent('temperature','Nhiệt độ bao nhiêu?');self.assertIn(str(self.app.snapshots()['room']['temperature']),result['reply'])
  self.assertFalse(any(x.args[1]=='/api/command' for x in self.lan.call_args_list))
 def test_led_manual_ack_and_readback(self):
  result=self.run_intent('led_on');self.assertTrue(result['ok']);self.assertEqual(self.node.mode,'MANUAL');self.assertTrue(self.node.led)
  self.assertEqual([x['command']['method'] for x in result['actions']],['setMode','setLed'])
 def test_auto_ack(self):
  result=self.run_intent('auto','Chuyển AUTO');self.assertTrue(result['ok']);self.assertIn('AUTO',result['reply'])
 def test_failed_ack_never_reports_success(self):
  with patch.object(self.app,'send_command',return_value={'ok':False}):result=self.run_intent('led_on')
  self.assertFalse(result['ok']);self.assertIn('Chưa xác nhận',result['reply'])
 def test_readback_mismatch(self):
  with patch.object(self.app,'send_command',return_value={'ok':True}):result=self.run_intent('led_on')
  self.assertFalse(result['ok'])
 def test_invalid_llm_intent_rejected(self):
  for intent in ['set_relay','shell',True]:
   with self.subTest(intent=intent),self.assertRaisesRegex(ValueError,'invalid_llm_plan'):self.run_intent(intent)
 def test_llm_failure_has_no_keyword_fallback(self):
  before=self.node.led;self.app.assistant.http=lambda *a,**k:(_ for _ in ()).throw(ValueError('unavailable'))
  with self.assertRaisesRegex(ValueError,'ollama_request_failed'):self.app.assistant.ask('bật đèn')
  self.assertEqual(self.node.led,before)
 def test_offline_blocks_actuation(self):
  with patch.object(self.app,'read_node',side_effect=ValueError('offline')):result=self.run_intent('led_on')
  self.assertFalse(result['ok']);self.assertEqual(result['actions'],[])
 def test_negative_quoted_scheduled_and_relay_commands_blocked_even_if_llm_is_wrong(self):
  for text in ['Đừng bật đèn','Một phút nữa bật đèn','Bật relay OUT1','Giải thích câu "bật đèn"']:
   with self.subTest(text=text):
    result=self.run_intent('led_on',text);self.assertEqual(result['action'],'none');self.assertTrue(result['blocked'])
 def test_wrong_manual_interpretation_blocked(self):
  result=self.run_intent('manual','Chuyển sang tự động');self.assertTrue(result['blocked']);self.assertEqual(result['actions'],[])
 def test_no_private_config_in_model_input(self):
  captured=[]
  def http(url,body,**kwargs):captured.append(body);return {'message':{'content':'{"intent":"status"}'}}
  self.app.assistant.http=http;self.app.assistant.ask('trạng thái');self.assertNotIn('test-private-value',json.dumps(captured))
if __name__=='__main__':unittest.main(verbosity=2)
