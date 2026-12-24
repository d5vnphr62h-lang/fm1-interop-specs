// v0.3 test implementation of ../../SPEC.md. Test tooling only, not product code.
export const DATA = 1, ACK = 2, NACK = 3;
export const RETRYABLE = new Set([2, 3, 5]); // SEQUENCE, BUSY, TIMEOUT
export const CACHE_ENTRIES = 8, CACHE_MS = 30000;

const checksum = body => body.reduce((x, b) => x ^ b, 0x2A) & 0x7F;

export function frame(type, msgId, seq, total, payload = []) {
  const body = [3, type, msgId, seq, total, ...payload];
  return [0xF0, 0x7D, ...body, checksum(body), 0xF7];
}

export function split(msgId, data) {
  const total = Math.max(1, Math.ceil(data.length / 16));
  if (total > 127) throw new RangeError('message exceeds 2032 bytes');
  return Array.from({ length: total }, (_, i) => frame(DATA, msgId, i, total, data.slice(i * 16, i * 16 + 16)));
}

export function parse(b) {
  const bad = counter => ({ counter });
  if (b.length < 9 || b[0] !== 0xF0 || b.at(-1) !== 0xF7 || b[1] !== 0x7D) return bad('framing_or_7bit_errors');
  if (b[2] !== 3 || b.length > 25) return bad('protocol_errors');
  if (b.slice(1, -1).some(x => x > 0x7F)) return bad('framing_or_7bit_errors');
  if (checksum(b.slice(2, -2)) !== b.at(-2)) return bad('checksum_errors');
  const [type, msgId, seq, total] = b.slice(3, 7);
  if (type < DATA || type > NACK) return bad('protocol_errors');
  return { type, msgId, seq, total, payload: b.slice(7, -2) };
}

export class StreamDecoder {
  constructor() { this.current = null; this.errors = 0; this.realtime = 0; }
  push(bytes) {
    const out = [];
    for (const b of bytes) {
      if (b >= 0xF8) { this.realtime++; continue; }
      if (b >= 0x80 && b !== 0xF7) {
        if (this.current) this.errors++;
        this.current = b === 0xF0 ? [b] : null;
      } else if (this.current) {
        this.current.push(b);
        if (b === 0xF7) { out.push(this.current); this.current = null; }
      }
    }
    return out;
  }
}

const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

// Content identity is compared on the full payload, which is at least as strict as length + SHA-256.
export class Receiver {
  constructor({ maxSize = 2032, commit = () => true } = {}) {
    this.maxSize = maxSize; this.commit = commit; this.disconnect();
  }
  disconnect() { this.active = null; this.rejected = null; this.cache = []; }

  nack(msgId, reason, counter) {
    this.rejected = msgId;
    return { tx: [frame(NACK, msgId, 0, 1, [reason])], commit: false, counter, event: 'nack', msgId, reason };
  }
  timeout() {
    if (!this.active) return null;
    const { msgId } = this.active; this.active = null;
    return this.nack(msgId, 5, 'timeouts');
  }
  rx(bytes, now) {
    const drop = (counter, event = 'drop') => ({ tx: [], commit: false, counter, event });
    const f = parse(bytes);
    if (f.counter) return drop(f.counter);
    if (f.type !== DATA) return drop(undefined, 'ignored');
    const { msgId, seq, total, payload } = f;
    if (total < 1 || seq >= total) {
      if (this.active?.msgId === msgId) this.active = null;
      return this.nack(msgId, 1, 'protocol_errors');
    }
    if (seq === 0 && this.rejected === msgId) this.rejected = null;
    if (seq > 0 && this.rejected === msgId) return drop(undefined, 'ignored');
    if (this.active && this.active.msgId !== msgId) return seq === 0 ? this.nack(msgId, 3) : drop(undefined, 'ignored');
    if (!this.active) {
      if (seq) return this.nack(msgId, 2, 'sequence_errors');
      if (total * 16 > this.maxSize) return this.nack(msgId, 6);
      this.active = { msgId, total, parts: [] };
    }
    const { parts } = this.active;
    if (total !== this.active.total) return drop('sequence_errors');
    if (seq < parts.length) {
      return same(parts[seq], payload) ? drop(undefined, 'duplicate_frame') : drop('duplicate_conflicts');
    }
    if (seq > parts.length) { this.active = null; return this.nack(msgId, 2, 'sequence_errors'); }
    parts.push(payload);
    if (parts.length < total) return drop(undefined, 'stored');

    this.active = null;
    const data = parts.flat();
    this.cache = this.cache.filter(e => now - e.at < CACHE_MS);
    const ack = [frame(ACK, msgId, 0, 1)];
    const hit = this.cache.find(e => e.msgId === msgId);
    if (hit) {
      if (!same(hit.data, data)) return this.nack(msgId, 4, 'duplicate_conflicts');
      return { tx: ack, commit: false, event: 'reack', msgId, size: data.length };
    }
    if (!this.commit(data)) return this.nack(msgId, 7);
    this.cache = [...this.cache, { msgId, data, at: now }].slice(-CACHE_ENTRIES);
    return { tx: ack, commit: true, event: 'commit', msgId, size: data.length };
  }
}

// Stop-and-wait sender. send(frame) may be async; deliver incoming SysEx messages to onMessage().
export class Sender {
  constructor({ send, log = () => {}, now = () => performance.now(), responseTimeoutMs, retries, backoffMs }) {
    Object.assign(this, { send, log, now, responseTimeoutMs, retries, backoffMs });
    this.pending = null;
  }
  onMessage(bytes) {
    const f = parse(bytes);
    if (f.counter || f.type === DATA) return this.log({ event: 'unexpected_rx', counter: f.counter });
    if (!this.pending || this.pending.msgId !== f.msgId) return this.log({ event: 'stale_response', msgId: f.msgId });
    this.pending.resolve(f);
  }
  wait(msgId) {
    let timer;
    const promise = new Promise(resolve => {
      this.pending = { msgId, resolve };
    });
    return {
      promise,
      start: () => Promise.race([promise, new Promise(r => { timer = setTimeout(r, this.responseTimeoutMs, null); })])
        .finally(() => { clearTimeout(timer); this.pending = null; }),
    };
  }
  async transfer(msgId, data) {
    if (this.busy) throw new Error('stop-and-wait: transfer already running');
    this.busy = true;
    try {
      const frames = split(msgId, data);
      const begin = this.now();
      let firstSent = null;
      for (let attempt = 0; attempt <= this.retries; attempt++) {
        const waiter = this.wait(msgId); // registered first: a NACK can arrive mid-send
        let early = null;
        waiter.promise.then(f => { early = f; });
        const start = this.now();
        this.log({ event: 'attempt', msgId, attempt, size: data.length });
        for (const f of frames) {
          if (early) break;
          await this.send(f);
        }
        const sent = this.now();
        firstSent ??= sent;
        const reply = early ?? await waiter.start();
        if (early) this.pending = null;
        const done = this.now();
        // Conservative upper bound for "time since the receiver first committed".
        const retryWindowMs = attempt ? done - firstSent : 0;
        const result = {
          msgId, size: data.length, attempt, retryWindowMs, cacheWindowExceeded: retryWindowMs >= CACHE_MS,
          sendMs: sent - start, responseMs: done - sent, totalMs: done - begin,
        };
        if (reply?.type === ACK) return this.finish({ ...result, outcome: 'ack' });
        const reason = reply?.payload[0];
        this.log({ event: reply ? 'nack' : 'response_timeout', msgId, attempt, reason });
        if (reply && !RETRYABLE.has(reason)) return this.finish({ ...result, outcome: 'nack', reason });
        if (attempt === this.retries) return this.finish({ ...result, outcome: 'abandoned', reason });
        await new Promise(r => setTimeout(r, this.backoffMs));
      }
    } finally {
      this.busy = false; this.pending = null;
    }
  }
  finish(result) { this.log({ event: 'result', ...result }); return result; }
}

// BLE-MIDI packet framing for SysEx.
export function bleEncode(sysex, ms, packetSize = 20) {
  const header = 0x80 | ((ms >> 7) & 0x3F), ts = 0x80 | (ms & 0x7F);
  const stream = [ts, ...sysex.slice(0, -1), ts, 0xF7];
  const packets = [];
  for (let i = 0; i < stream.length;) {
    let end = Math.min(i + packetSize - 1, stream.length);
    // keep the final timestamp together with F7
    if (end === stream.length - 1) end--;
    packets.push([header, ...stream.slice(i, end)]);
    i = end;
  }
  return packets;
}

// Returns the MIDI bytes of one packet, without header and timestamps. SysEx and real-time only.
export function bleDecode(packet) {
  const out = [];
  for (let i = 1; i < packet.length; i++) {
    if (packet[i] < 0x80) out.push(packet[i]);
    else if (packet[i + 1] >= 0x80) out.push(packet[++i]);
  }
  return out;
}
