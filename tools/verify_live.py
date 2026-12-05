"""Verify real room/gateway APIs and save responses. --control briefly toggles the demo LED."""
import argparse
import json
from pathlib import Path
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.app import Gateway, request

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--config', type=Path, default=Path('gateway/config.json'))
p.add_argument('--gateway-url', default='http://127.0.0.1:8080')
p.add_argument('--output', type=Path, default=Path('docs/evidence/live-api.json'))
p.add_argument('--control', action='store_true')
args = p.parse_args()
config = json.loads(args.config.read_text())
assert set(config['nodes']) == {'room'}, 'This demo requires exactly one room node'
gateway = Gateway(config, ':memory:')
records = []
failed = False

def record(name, action):
    global failed
    start = time.monotonic()
    row = {'case': name, 'time': datetime.now(timezone.utc).isoformat(timespec='milliseconds')}
    try:
        row['response'] = action()
        row['status'] = 'PASS'
    except (ValueError, AssertionError, KeyError) as exc:
        row.update(status='FAIL', error=str(exc))
        failed = True
    row['hostDurationMs'] = round((time.monotonic()-start)*1000, 1)
    records.append(row)
    print(name, row['status'], flush=True)
    return row

def read_room():
    gateway.read_node('room')
    state = gateway.snapshots()['room']
    assert state['live'] and state['dhtValid'], 'Valid physical DHT20 sample required'
    return state

record('YoloUNO state and DHT20', read_room)

def verify_gateway():
    state = request(args.gateway_url.rstrip('/') + '/api/state')['room']
    assert state['live'] and state['dhtValid'], 'Gateway is not receiving valid room data'
    assert state['bootId'] == gateway.snapshots()['room']['bootId'], 'Different board boot'
    return state
record('Gateway sees same board', verify_gateway)

if args.control and not failed:
    def command(method, params):
        ack = request(args.gateway_url.rstrip('/')+'/api/command',
                      {'node':'room','command':{'method':method,'params':params}},
                      {'X-Room-Command':'1'})
        assert ack.get('ok') is True, 'Device ACK required'
        if method == 'setLed':
            assert ack['led'] is params, 'Unexpected device LED state'
        if method == 'setMode':
            assert ack['mode'] == params, 'Unexpected device mode'
        return ack
    try:
        record('MANUAL', lambda: command('setMode','MANUAL'))
        record('LED on ACK (visual check still required)', lambda: command('setLed',True))
        time.sleep(1)
        record('LED off ACK (visual check still required)', lambda: command('setLed',False))
    finally:
        record('Restore AUTO', lambda: command('setMode','AUTO'))
gateway.db.close()
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps({'source':'real LAN requests, no simulator', 'physicalLedVerified':False,
                                 'records':records}, ensure_ascii=False, indent=2)+'\n')
sys.exit(1 if failed else 0)
