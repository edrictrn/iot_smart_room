"""Mocked Tasmota integration checks; no physical relay is actuated."""
from pathlib import Path
import sys,time,unittest
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gateway.app import Gateway

class RelayChecks(unittest.TestCase):
    def setUp(self):
        self.outputs=[False,False,False,False];self.commands=[];self.bad_ack=False
        config={'pollSeconds':2,'staleSeconds':12,'modelPath':'','nodes':{
            'room':{'url':'http://room','lanPassword':'test-only-password'},
            'relay':{'protocol':'tasmota','url':'http://relay','channel':1,'sourceNode':'room'}}}
        self.g=Gateway(config,':memory:');self.addCleanup(self.g.db.close)
        self.mock=patch('gateway.app.request',side_effect=self.tasmota);self.mock.start();self.addCleanup(self.mock.stop)
    def tasmota(self,url,**kwargs):
        cmd=parse_qs(urlsplit(url).query)['cmnd'][0];self.commands.append(cmd)
        state=lambda:{'POWER'+str(i+1):'ON' if v else 'OFF' for i,v in enumerate(self.outputs)}
        if cmd=='Status 0':return {'StatusFWR':{'Version':'mock-tasmota'},'StatusSTS':state()}
        if cmd=='State':return state()
        if cmd.startswith('Power1 '):
            self.outputs[0]=cmd.endswith(' ON')
            return {'POWER1':'OFF' if self.bad_ack else ('ON' if self.outputs[0] else 'OFF')}
        raise AssertionError('Unexpected command '+cmd)
    def source(self,on):
        self.g.update_state('room',dict(nodeId='room',led=on,pirReady=True,mode='AUTO',actuator=True,dhtValid=False,sampled=False))
    def command(self,method,params):return self.g.send_command('relay',{'method':method,'params':params},'mock_test')
    def test_read_is_not_fake_sensor_or_actuation(self):
        self.g.read_node('relay');s=self.g.snapshots()['relay']
        self.assertEqual(self.commands,['Status 0']);self.assertEqual(s['mode'],'MANUAL')
        self.assertFalse(s['dhtValid']);self.assertNotIn('temperature',s)
        self.assertEqual(self.g.db.execute('SELECT count(*) FROM samples').fetchone()[0],0)
    def test_manual_only_selected_channel_and_boolean(self):
        self.assertTrue(self.command('setRelay',{'channel':1,'on':True})['ok'])
        self.assertEqual(self.outputs,[True,False,False,False])
        self.assertFalse(self.command('setRelay',{'channel':2,'on':True})['ok'])
        self.assertFalse(self.command('setRelay',{'channel':1,'on':1})['ok'])
        self.assertEqual([c for c in self.commands if c.startswith('Power')],['Power1 ON'])
    def test_no_auto_without_source(self):
        result=self.command('setMode','AUTO')
        self.assertEqual(result['error'],'source_offline_or_pir_warming_up')
        self.assertFalse(any(c.startswith('Power') for c in self.commands))
        self.assertEqual(self.g.relays['relay'].mode,'MANUAL')
    def test_follow_and_stale_source_off(self):
        self.source(True);self.assertTrue(self.command('setMode','AUTO')['ok']);self.assertTrue(self.outputs[0])
        self.assertEqual(self.command('setRelay',{'channel':1,'on':False})['error'],'select_manual_first')
        self.g.last_seen['room']=time.monotonic()-20;self.g.read_node('relay')
        self.assertFalse(self.outputs[0]);self.assertFalse(self.g.snapshots()['relay']['sourceReady'])
    def test_bad_ack_not_reported_as_success(self):
        self.bad_ack=True;result=self.command('setRelay',{'channel':1,'on':True})
        self.assertFalse(result['ok']);self.assertEqual(result['error'],'missing_relay_ack')
    def test_follow_manual_source_led_without_changing_other_channels(self):
        self.outputs[2]=True;self.source(True);self.g.states['room']['mode']='MANUAL'
        self.assertTrue(self.command('setMode','AUTO')['ok']);self.assertEqual(self.outputs,[True,False,True,False])
        self.source(False);self.g.read_node('relay');self.assertEqual(self.outputs,[False,False,True,False])
if __name__=='__main__':unittest.main(verbosity=2)
