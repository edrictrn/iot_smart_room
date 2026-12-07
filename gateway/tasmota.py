"""Tasmota HTTP adapter. Only the configured relay channel can be changed."""
from urllib.parse import urlencode


class TasmotaRelay:
    def __init__(self, node, config, request):
        self.node, self.config, self.request = node, config, request
        self.channel = config.get('channel', 1)
        if type(self.channel) is not int or not 1 <= self.channel <= 4:
            raise ValueError('invalid_relay_channel')
        self.mode = 'MANUAL'  # A gateway restart never silently enables following.
        self.version = None
        self.outputs = None

    def call(self, command):
        params = {'cmnd': command}
        if self.config.get('webPassword'):
            params.update(user=self.config.get('webUser', 'admin'), password=self.config['webPassword'])
        result = self.request(self.config['url'].rstrip('/')+'/cm?'+urlencode(params))
        if not isinstance(result, dict):
            raise ValueError('invalid_tasmota_response')
        return result

    def read(self):
        if self.version is None:
            result = self.call('Status 0')
            self.version = result.get('StatusFWR', {}).get('Version', 'Tasmota')
            status = result.get('StatusSTS', {})
        else:
            status = self.call('State')
        values = [status.get('POWER'+str(i)) for i in range(1, 5)]
        if any(v not in ('ON', 'OFF') for v in values):
            raise ValueError('expected_four_tasmota_relays')
        self.outputs = [v == 'ON' for v in values]
        return self.state()

    def state(self):
        if self.outputs is None:
            raise ValueError('relay_state_not_read')
        return {'nodeId': self.node, 'kind': 'tasmotaRelay', 'fwVersion': self.version,
                'mode': self.mode, 'relayStates': list(self.outputs),
                'relayChannel': self.channel, 'relaySource': self.config.get('sourceNode', 'room'),
                'led': self.outputs[self.channel-1], 'actuator': False,
                'sampled': False, 'dhtValid': False}

    def write(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('invalid_relay_value')
        key = 'POWER'+str(self.channel)
        expected = 'ON' if enabled else 'OFF'
        ack = self.call(f'Power{self.channel} {expected}')
        if ack.get(key) != expected:
            raise ValueError('missing_relay_ack')
        state = self.read()
        if state['relayStates'][self.channel-1] is not enabled:
            raise ValueError('relay_readback_mismatch')
        return state
