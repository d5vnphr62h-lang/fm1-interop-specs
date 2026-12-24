#!/usr/bin/env python3
"""Checks stream fixtures against the SPEC decoding rules. Not a production decoder."""
import json
from pathlib import Path

def expect(chunks):
    messages, errors, current = [], 0, None
    for chunk in chunks:
        for b in bytes.fromhex(chunk):
            if b >= 0xF8:
                continue
            if b >= 0x80 and b != 0xF7:
                if current is not None:
                    errors += 1
                current = [b] if b == 0xF0 else None
            elif current is not None:
                current.append(b)
                if b == 0xF7:
                    messages.append(bytes(current))
                    current = None
    return messages, errors

p = Path(__file__).resolve().parents[1] / 'test-vectors' / 'v0.2-stream-vectors.json'
vectors = json.loads(p.read_text(encoding='utf-8'))['vectors']
assert len({v['id'] for v in vectors}) == len(vectors)
for v in vectors:
    messages, errors = expect(v['chunks'])
    e = v['expected']
    assert messages == [bytes.fromhex(m) for m in e['messages']], v['id']
    assert errors == e['counter_delta'].get('framing_or_7bit_errors', 0), v['id']
print(f'PASS: {len(vectors)} stream fixtures checked; no production decoder was tested')
