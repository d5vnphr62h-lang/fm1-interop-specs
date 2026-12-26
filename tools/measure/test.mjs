import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as P from './protocol.js';
import { summarize, toCsv } from './log.js';
import { bleLink } from './transport.js';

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

// BLE-MIDI 1.0 SysEx packetization: first packet has timestamp + F0;
// continuation packets have a header but no timestamp; final F7 has a timestamp.
{
  const timestamp = 8000, size = 5;
  const sysex = P.frame(P.DATA, 5, 0, 1, [1, 2, 3, 4, 5, 6, 7, 8]);
  const packets = P.bleEncode(sysex, timestamp, size);
  const header = 0x80 | ((timestamp >> 7) & 0x3F);
  const low = 0x80 | (timestamp & 0x7F);
  assert.ok(packets.length > 2, 'fixture must span multiple BLE packets');
  assert.ok(packets.every(p => p[0] === header && p.length <= size));
  assert.deepEqual(packets[0].slice(0, 3), [header, low, 0xF0]);
  for (const packet of packets.slice(1, -1)) {
    assert.ok(packet[1] < 0x80, 'SysEx continuation must not start with a timestamp');
  }
  assert.deepEqual(packets.at(-1).slice(-2), [low, 0xF7]);
  assert.deepEqual(packets.flatMap(P.bleDecode), sysex);
}

for (const size of [5, 17, 20]) {
  for (let len = 0; len <= 16; len++) {
    const f = P.frame(P.DATA, 5, 0, 1, Array.from({ length: len }, (_, i) => i));
    const packets = P.bleEncode(f, 8000, size);
    assert.ok(packets.every(p => p.length <= size && p.length > 1));
    assert.deepEqual(new P.StreamDecoder().push(packets.flatMap(P.bleDecode)), [f], `ble ${size}/${len}`);
  }
}

// Reject invalid BLE-MIDI packet sizes, malformed headers, and malformed ACK/NACK shapes.
{
  const valid = P.frame(P.DATA, 4, 0, 1, [1, 2, 3]);
  for (const size of [0, 1, 4, 21, 64, 1.5, NaN]) {
    assert.throws(() => P.bleEncode(valid, 1, size), RangeError, `invalid packet size ${size}`);
  }
  assert.deepEqual(P.bleEncode(valid, 8192, 20), P.bleEncode(valid, 0, 20), '13-bit BLE-MIDI timestamp wraps at 8192 ms');
  assert.doesNotThrow(() => P.bleEncode([0xF0, 0xF7], 0, 20), 'minimal complete SysEx remains valid');
  assert.throws(() => P.bleDecode([0x40, 0x80, 0xF0]), RangeError, 'invalid reserved header bits');
  assert.throws(() => P.bleDecode([0x80]), RangeError, 'header-only packet is invalid');
  assert.throws(() => P.bleDecode([0x80, 0xC0]), RangeError, 'unsupported channel status is invalid');
  assert.ok(P.parse(P.frame(P.ACK, 4, 1, 1)).counter, 'ACK seq must be zero');
  assert.ok(P.parse(P.frame(P.ACK, 4, 0, 1, [1])).counter, 'ACK payload must be empty');
  assert.ok(P.parse(P.frame(P.NACK, 4, 0, 1)).counter, 'NACK must include one reason');
  // SPEC 5: reserved reason codes still parse, so the sender can stop retransmitting.
  for (const reason of [0, 8, 0x7F]) {
    assert.deepEqual(P.parse(P.frame(P.NACK, 4, 0, 1, [reason])).payload, [reason], `reserved NACK reason ${reason}`);
  }
}

// SPEC 3 step 8: DATA with total = 0 is answered with NACK INVALID_FIELD, not dropped.
{
  const out = new P.Receiver().rx(P.frame(P.DATA, 6, 0, 0), 0);
  assert.deepEqual(out.tx, [P.frame(P.NACK, 6, 0, 1, [1])], 'total=0 must be NACKed');
  assert.equal(out.counter, 'protocol_errors');
}

// SPEC 5: an unknown NACK reason means "do not retransmit".
{
  let sends = 0;
  const sender = new P.Sender({
    responseTimeoutMs: 20, retries: 3, backoffMs: 1,
    send: () => { sends++; queueMicrotask(() => sender.onMessage(P.frame(P.NACK, 7, 0, 1, [8]))); },
  });
  const result = await sender.transfer(7, [1]);
  assert.deepEqual([result.outcome, result.reason, sends], ['nack', 8, 1]);
}

// BLE-MIDI boundary sweep: packet sizes, timestamp rollover points, and
// message lengths from empty through the 2032-byte protocol maximum.
{
  const sizes = Array.from({ length: 16 }, (_, i) => i + 5);
  const timestamps = [0, 1, 127, 128, 8191, 8192, 16383, 16384, 0x1FFFF];
  const lengths = [0, 1, 15, 16, 17, 31, 32, 255, 2032];
  for (const packetSize of sizes) {
    for (const ms of timestamps) {
      for (const length of lengths) {
        const data = Array.from({ length }, (_, i) => (i * 37 + 11) & 0x7F);
        const frames = P.split(37, data);
        const packets = frames.flatMap(frame => P.bleEncode(frame, ms, packetSize));
        assert.ok(packets.every(packet => packet.length <= packetSize && packet.length > 1),
          `BLE packet bound ${packetSize}/${ms}/${length}`);
        const decoded = new P.StreamDecoder().push(packets.flatMap(P.bleDecode));
        assert.deepEqual(decoded, frames, `BLE roundtrip ${packetSize}/${ms}/${length}`);
      }
    }
  }
}

// Exercise the browser GATT adapter with a mocked characteristic. The notification
// DataView deliberately points into the middle of a larger backing buffer.
{
  const writes = [];
  let notification;
  const characteristic = {
    addEventListener(name, fn) { if (name === 'characteristicvaluechanged') notification = fn; },
    async startNotifications() {},
    async writeValueWithoutResponse(bytes) { writes.push([...bytes]); },
  };
  const device = {
    name: 'mock BLE-MIDI peer',
    addEventListener() {},
    gatt: { async connect() { return {
      async getPrimaryService() { return { async getCharacteristic() { return characteristic; } }; },
    }; } },
  };
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true, value: { bluetooth: { async requestDevice() { return device; } } },
  });
  try {
    const received = [];
    const link = await bleLink(20, bytes => received.push(bytes), () => {});
    const message = P.frame(P.DATA, 12, 0, 1, [9, 8, 7]);
    const encoded = P.bleEncode(message, 1234, 20)[0];
    const backing = new Uint8Array(encoded.length + 4).fill(0x55);
    backing.set(encoded, 2);
    const view = new DataView(backing.buffer, 2, encoded.length);
    notification({ target: { value: view } });
    assert.deepEqual(received, [message], 'BLE notification must honor DataView offset/length');
    await link.send(message);
    assert.ok(writes.length > 0 && writes.every(p => p.length <= 20));
    assert.deepEqual(writes.flatMap(P.bleDecode), message);
  } finally {
    if (previous) Object.defineProperty(globalThis, 'navigator', previous);
    else delete globalThis.navigator;
  }
}

// Exercise the Web MIDI adapter with mock ports: complete SysEx input,
// exact output bytes, and disconnect notification.
{
  const sent = [];
  const input = { name: 'mock MIDI in', async open() {} };
  const output = { name: 'mock MIDI out', async open() {}, send(bytes) { sent.push([...bytes]); } };
  const access = {
    inputs: new Map([['in-1', input]]),
    outputs: new Map([['out-1', output]]),
    onstatechange: null,
  };
  const received = [];
  let disconnected = 0;
  const link = await (await import('./transport.js')).midiLink(
    access, 'in-1', 'out-1', bytes => received.push(bytes), () => disconnected++,
  );
  const message = P.frame(P.DATA, 22, 0, 1, [4, 3, 2, 1]);
  input.onmidimessage({ data: new Uint8Array(message) });
  assert.deepEqual(received, [message], 'Web MIDI input must deliver complete SysEx');
  link.send(message);
  assert.deepEqual(sent, [message], 'Web MIDI output must preserve exact SysEx bytes');
  access.onstatechange({ port: { state: 'disconnected', id: 'out-1' } });
  assert.equal(disconnected, 1, 'disconnecting either selected MIDI port must notify the link');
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
// A transport disconnect aborts the pending ACK wait and does not retry.
{
  let sends = 0;
  const sender = new P.Sender({
    responseTimeoutMs: 1000, retries: 3, backoffMs: 1,
    send: async () => { sends++; },
  });
  const pending = sender.transfer(31, [1, 2, 3]);
  await new Promise(resolve => setTimeout(resolve, 0));
  sender.cancel(new Error('transport disconnected'));
  await assert.rejects(pending, /transport disconnected/);
  assert.equal(sends, 1, 'disconnect must not trigger retransmission');
}

// The response timeout starts after the last frame: a slow send must not be cut short.
{
  const r = new P.Receiver();
  let sent = 0;
  const sender = new P.Sender({
    responseTimeoutMs: 50, retries: 0, backoffMs: 1,
    send: async f => {
      await new Promise(resolve => setTimeout(resolve, 10));
      sent++;
      for (const t of r.rx(f, Date.now()).tx) queueMicrotask(() => sender.onMessage(t));
    },
  });
  const result = await sender.transfer(40, new Array(16 * 10).fill(1));
  assert.deepEqual([result.outcome, sent], ['ack', 10], 'slow multi-frame send must complete');
}

// ...and the timeout still expires when no reply follows the last frame.
{
  const sender = new P.Sender({ responseTimeoutMs: 20, retries: 0, backoffMs: 1, send: async () => {} });
  assert.equal((await sender.transfer(41, [1])).outcome, 'abandoned');
}

// A malformed BLE packet is counted and aborts the open SysEx instead of throwing.
{
  let notification;
  const characteristic = { addEventListener(_, fn) { notification = fn; }, async startNotifications() {} };
  const device = { name: 'bad peer', addEventListener() {}, gatt: { async connect() { return {
    async getPrimaryService() { return { async getCharacteristic() { return characteristic; } }; } }; } } };
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { bluetooth: { async requestDevice() { return device; } } } });
  try {
    const received = [];
    const link = await bleLink(20, m => received.push(m), () => {});
    const send = bytes => notification({ target: { value: new DataView(Uint8Array.from(bytes).buffer) } });
    send([0x80, 0x80, 0xF0, 1]);
    assert.doesNotThrow(() => send([0x40, 0x80]));
    send([0x80, 2, 0x80, 0xF7]);
    assert.deepEqual([received, link.decoder.errors], [[], 1]);
  } finally {
    if (previous) Object.defineProperty(globalThis, 'navigator', previous); else delete globalThis.navigator;
  }
}

// SPEC 8: the SysEx buffer is bounded; the decoder recovers at the next F0.
{
  const d = new P.StreamDecoder();
  d.push([0xF0, ...new Array(1000).fill(1)]);
  assert.equal(d.current, null, 'oversized SysEx must be discarded');
  assert.equal(d.overflows, 1);
  const good = P.frame(P.DATA, 1, 0, 1, new Array(16).fill(1));
  assert.deepEqual(d.push([0xF7, ...good]), [good]);
}

// Typed-array input assembles the same bytes; an async commit must never be ACKed.
{
  let got;
  new P.Receiver({ commit: x => (got = x, true) }).rx(Uint8Array.from(P.frame(P.DATA, 1, 0, 1, [7, 8])), 0);
  assert.deepEqual(got, [7, 8]);
  assert.throws(() => new P.Receiver({ commit: async () => false }).rx(P.frame(P.DATA, 2, 0, 1, [1]), 0), /synchronous/);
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
