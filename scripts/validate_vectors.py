#!/usr/bin/env python3
"""Catalogue checks only; this does not test a production parser."""
"""Fixture semantics are intentionally separate from parser conformance."""
import json
from pathlib import Path

p = Path(__file__).resolve().parents[1] / 'test-vectors' / 'v0.2-core-vectors.json'
d = json.loads(p.read_text(encoding='utf-8'))
assert d['protocol_version'] == '0.2'
assert d['status'] == 'Reviewed — not executed'
vs = d['vectors']
assert len(vs) == 12
assert {v['id'] for v in vs} == {'TV-01','TV-02','TV-03','TV-04','TV-05','TV-06','TV-07','TV-08','TV-09','TV-10','TV-11','TV-12'}
stateful = {'TV-04','TV-07','TV-08','TV-09','TV-11'}
for v in vs:
    b = [int(x, 16) for x in v['hex'].split()]
    assert b[0] == 0xF0 and b[1] == 0x7D and b[-1] == 0xF7, v['id']
    payload = b[5:-2]
    checksum = 0
    for x in b[2:-2]: checksum ^= x
    checksum &= 0x7F
    if v['id'] == 'TV-02': assert b[-2] != checksum
    else: assert b[-2] == checksum, v['id']
    if v['id'] == 'TV-03': assert 0x80 in payload
    else: assert all(x < 0x80 for x in payload), v['id']
    if v['id'] == 'TV-05': assert len(payload) == 17 and len(b) == 24 and b[-2] == 0x03
    elif v['id'] != 'TV-03': assert len(payload) <= 16
    if v['id'] == 'TV-06': assert b[4] == 0
    elif v['id'] == 'TV-12': assert b[4] > 0 and b[3] >= b[4]
    else: assert b[4] > 0 and b[3] < b[4], v['id']
    if v['id'] in stateful: assert v.get('requires_stateful_fixture') is True and 'initial_state' in v
    else: assert 'requires_stateful_fixture' not in v
    e = v['expected']
    if not e['frame_accepted']: assert not e['reassembly_accepted'] and not e['reassembly_complete']
print('PASS: 12 catalogue fixtures checked; no production parser was tested')
