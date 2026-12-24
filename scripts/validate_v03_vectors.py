#!/usr/bin/env python3
"""Replays v0.3 scenarios against a model of SPEC.md. Not a production receiver."""
import json
from pathlib import Path

def frame(typ, mid, payload=()):
    body = [3, typ, mid, 0, 1, *payload]
    x = 0x2A
    for b in body:
        x ^= b
    return [0xF0, 0x7D, *body, x & 0x7F, 0xF7]

class Receiver:
    def __init__(self, max_size):
        self.max_size = max_size
        self.disconnect()

    def disconnect(self):
        self.active, self.rejected, self.cache = None, None, []

    def nack(self, mid, reason, counter=None):
        self.rejected = mid
        return [frame(3, mid, [reason])], False, counter

    def timeout(self):
        mid, self.active = self.active[0], None
        return self.nack(mid, 5, 'timeouts')

    def rx(self, b, at, accept):
        drop = lambda c=None: ([], False, c)
        if len(b) < 9 or b[0] != 0xF0 or b[-1] != 0xF7 or b[1] != 0x7D:
            return drop('framing_or_7bit_errors')
        if b[2] != 3:
            return drop('protocol_errors')
        if len(b) > 25:
            return drop('protocol_errors')
        if any(x > 0x7F for x in b[1:-1]):
            return drop('framing_or_7bit_errors')
        x = 0x2A
        for v in b[2:-2]:
            x ^= v
        if x & 0x7F != b[-2]:
            return drop('checksum_errors')
        typ, mid, seq, total, payload = b[3], b[4], b[5], b[6], b[7:-2]
        if typ not in (1, 2, 3):
            return drop('protocol_errors')
        if typ != 1:
            return drop()
        if total < 1 or seq >= total:
            if self.active and self.active[0] == mid:
                self.active = None
            return self.nack(mid, 1, 'protocol_errors')
        if seq == 0 and self.rejected == mid:
            self.rejected = None
        if seq > 0 and self.rejected == mid:
            return drop()
        if self.active and self.active[0] != mid:
            return self.nack(mid, 3) if seq == 0 else drop()
        if not self.active:
            if seq:
                return self.nack(mid, 2, 'sequence_errors')
            if total * 16 > self.max_size:
                return self.nack(mid, 6)
            self.active = (mid, total, [])
        _, expected_total, parts = self.active
        if total != expected_total:
            return drop('sequence_errors')
        if seq < len(parts):
            return drop(None if parts[seq] == payload else 'duplicate_conflicts')
        if seq > len(parts):
            self.active = None
            return self.nack(mid, 2, 'sequence_errors')
        parts.append(payload)
        if len(parts) < total:
            return drop()
        self.active = None
        data = sum(parts, [])
        self.cache = [e for e in self.cache if at - e[2] < 30000]
        for cached_id, cached_data, _ in self.cache:
            if cached_id == mid:
                if cached_data == data:
                    return [frame(2, mid)], False, None
                return self.nack(mid, 4, 'duplicate_conflicts')
        if not accept:
            return self.nack(mid, 7)
        self.cache = (self.cache + [(mid, data, at)])[-8:]
        return [frame(2, mid)], True, None

p = Path(__file__).resolve().parents[1] / 'test-vectors' / 'v0.3-vectors.json'
scenarios = json.loads(p.read_text(encoding='utf-8'))['scenarios']
assert len({s['id'] for s in scenarios}) == len(scenarios)
for s in scenarios:
    r = Receiver(s.get('max_size', 2032))
    for n, step in enumerate(s['steps']):
        if 'disconnect' in step:
            r.disconnect()
            got = [], False, None
        elif 'timeout' in step:
            got = r.timeout()
        else:
            got = r.rx(list(bytes.fromhex(step['rx'])), step['at_ms'], step.get('app') != 'reject')
        want = [list(bytes.fromhex(t)) for t in step['tx']], step['commit'], step.get('counter')
        assert got == want, (s['id'], n, got, want)
print(f'PASS: {len(scenarios)} v0.3 scenarios checked; no production receiver was tested')
