import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as P from './protocol.js';
import { summarize, toCsv } from './log.js';

const load = n => JSON.parse(readFileSync(new URL(`../../test-vectors/${n}`, import.meta.url)));
const hex = s => s.split(' ').map(x => parseInt(x, 16));

for (const s of load('v0.3-vectors.json').scenarios) {
  let accept = true;
  const r = new P.Receiver({ maxSize: s.max_size, commit: () => accept });
  s.steps.forEach((step, n) => {
    accept = step.app !== 'reject';
    let got = { tx: [], commit: false };
    if (step.disconnect) r.disconnect();
    else if (step.timeout) got = r.timeout();
    else got = r.rx(hex(step.rx), step.at_ms);
    assert.deepEqual([got.tx, got.commit, got.counter ?? null], [step.tx.map(hex), step.commit, step.counter ?? null], `${s.id} step ${n}`);
  });
}

for (const v of load('v0.2-stream-vectors.json').vectors) {
  const d = new P.StreamDecoder();
  assert.deepEqual(v.chunks.flatMap(c => d.push(hex(c))), v.expected.messages.map(hex), v.id);
  assert.equal(d.errors, v.expected.counter_delta.framing_or_7bit_errors ?? 0, v.id);
}

for (const size of [20, 21, 23, 64]) {
  for (let len = 0; len <= 16; len++) {
    const f = P.frame(P.DATA, 5, 0, 1, Array.from({ length: len }, (_, i) => i));
    const packets = P.bleEncode(f, 8000, size);
    assert.ok(packets.every(p => p.length <= size && p.length > 1));
    assert.deepEqual(new P.StreamDecoder().push(packets.flatMap(P.bleDecode)), [f], `ble ${size}/${len}`);
  }
}

// Lost ACKs: the retransmission is acknowledged again and committed once.
async function run(lose, retries = 3) {
  let commits = 0, acks = 0;
  const r = new P.Receiver({ commit: () => (commits++, true) });
  const events = [];
  const s = new P.Sender({
    responseTimeoutMs: 20, retries, backoffMs: 1, log: e => events.push(e),
    send: f => { const o = r.rx(f, Date.now()); for (const t of o.tx) if (++acks > lose) queueMicrotask(() => s.onMessage(t)); },
  });
  const result = await s.transfer(9, Array.from({ length: 100 }, (_, i) => i & 0x7F));
  return { result, commits };
}
let t = await run(2);
assert.deepEqual([t.result.outcome, t.result.attempt, t.commits], ['ack', 2, 1]);
t = await run(99, 1);
assert.deepEqual([t.result.outcome, t.commits], ['abandoned', 1]);
assert.throws(() => P.split(1, new Array(2033).fill(0)), RangeError);
const summary = summarize([
  { event: 'result', outcome: 'ack', responseMs: 10, cacheWindowExceeded: false },
  { event: 'result', outcome: 'ack', responseMs: 30, cacheWindowExceeded: true },
  { event: 'result', outcome: 'abandoned', responseMs: 20 },
  { event: 'stored', gapMs: 4.5 },
  { event: 'stored', gapMs: 7.25 },
  { event: 'duplicate_frame' },
]);
assert.deepEqual(summary, {
  transfers: 3, acknowledged: 2, failed: 1,
  responseMedianMs: 20, responseP99Ms: 30, responseMaxMs: 30,
  maxInterFrameGapMs: 7.25, duplicateFrames: 1, cacheWindowExceeded: 1,
});
assert.equal(summarize([
  { event: 'result', outcome: 'ack', responseMs: 10 },
  { event: 'result', outcome: 'ack', responseMs: 30 },
]).responseMedianMs, 20);
assert.equal(summarize([]).responseMedianMs, null);
assert.equal(toCsv([{ a: 'x,y', b: 'quote"ok', meta: { nested: true } }, { a: 2, b: null }]),
  ['"a","b","meta"', '"x,y","quote""ok","{""nested"":true}"', '"2","",""'].join(String.fromCharCode(10)));
console.log('PASS: measurement tool tests (no hardware, no transport)');
