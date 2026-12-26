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
  if (!Array.isArray(b) && !(b instanceof Uint8Array)) return bad('framing_or_7bit_errors');
  if (b.length < 9 || b[0] !== 0xF0 || b.at(-1) !== 0xF7 || b[1] !== 0x7D) return bad('framing_or_7bit_errors');
  if (b[2] !== 3 || b.length > 25) return bad('protocol_errors');
  if (b.slice(1, -1).some(x => !Number.isInteger(x) || x < 0 || x > 0x7F)) return bad('framing_or_7bit_errors');
  if (checksum(b.slice(2, -2)) !== b.at(-2)) return bad('checksum_errors');
  const [type, msgId, seq, total] = b.slice(3, 7);
  const payload = Array.from(b.slice(7, -2));
  if (type < DATA || type > NACK) return bad('protocol_errors');
  // DATA with invalid total/seq is left to the receiver, which answers NACK INVALID_FIELD.
  if (type !== DATA && seq >= total) return bad('protocol_errors');
  if (type === ACK && (seq !== 0 || total !== 1 || payload.length !== 0)) return bad('protocol_errors');
  if (type === NACK && (seq !== 0 || total !== 1 || payload.length !== 1)) return bad('protocol_errors');
  if (type === DATA && payload.length > 16) return bad('protocol_errors');
  return { type, msgId, seq, total, payload };
}

// A v0.3 frame is at most 25 bytes; the margin lets parse() still classify slightly oversized ones.
const MAX_SYSEX = 64;

export class StreamDecoder {
  constructor() { this.current = null; this.errors = 0; this.realtime = 0; this.overflows = 0; }
  abort() { this.current = null; this.errors++; }
  push(bytes) {
    const out = [];
    for (const b of bytes) {
      if (b >= 0xF8) { this.realtime++; continue; }
      if (b >= 0x80 && b !== 0xF7) {
        if (this.current) this.errors++;
        this.current = b === 0xF0 ? [b] : null;
      } else if (this.current) {
        this.current.push(b);
        if (this.current.length > MAX_SYSEX) { this.current = null; this.overflows++; continue; }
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
    const accepted = this.commit(data);
    if (typeof accepted?.then === 'function') {
      accepted.then(() => {}, () => {});
      throw new TypeError('commit must be synchronous');
    }
    if (!accepted) return this.nack(msgId, 7);
    this.cache = [...this.cache, { msgId, data, at: now }].slice(-CACHE_ENTRIES);
    return { tx: ack, commit: true, event: 'commit', msgId, size: data.length };
  }
}

// Stop-and-wait sender. send(frame) may be async; deliver incoming SysEx messages to onMessage().
export class Sender {
  constructor({ send, log = () => {}, now = () => performance.now(), responseTimeoutMs, retries, backoffMs }) {
    Object.assign(this, { send, log, now, responseTimeoutMs, retries, backoffMs });
    this.pending = null;
    this.abortError = null;
  }
  cancel(error = new Error('transport disconnected')) {
    this.abortError = error;
    if (this.pending) {
      const pending = this.pending;
      this.pending = null;
      clearTimeout(pending.timer);
      pending.reject(error);
    }
  }
  onMessage(bytes) {
    const f = parse(bytes);
    if (f.counter || f.type === DATA) return this.log({ event: 'unexpected_rx', counter: f.counter });
    if (!this.pending || this.pending.msgId !== f.msgId) return this.log({ event: 'stale_response', msgId: f.msgId });
    const pending = this.pending;
    this.pending = null;
    clearTimeout(pending.timer);
    pending.resolve(f);
  }
  wait(msgId) {
    let entry;
    const promise = new Promise((resolve, reject) => {
      this.pending = entry = { msgId, resolve, reject, timer: undefined };
    });
    // The transport can fail while frames are still being written, before this
    // promise is awaited. Mark the rejection handled while preserving it for await.
    promise.catch(() => {});
    return {
      promise,
      // Start the response timeout only once every frame has been written; the
      // waiter itself is registered earlier so a mid-send NACK is not lost.
      arm: () => {
        if (this.pending !== entry) return;
        entry.timer = setTimeout(() => {
          if (this.pending === entry) this.pending = null;
          entry.resolve(null);
        }, this.responseTimeoutMs);
      },
      cancel: () => {
        if (this.pending?.msgId === msgId) {
          const pending = this.pending;
          this.pending = null;
          clearTimeout(pending.timer);
          pending.reject(new Error('send aborted'));
        }
      },
    };
  }
  async transfer(msgId, data) {
    if (this.busy) throw new Error('stop-and-wait: transfer already running');
    this.busy = true;
    this.abortError = null;
    try {
      const frames = split(msgId, data);
      const begin = this.now();
      for (let attempt = 0; attempt <= this.retries; attempt++) {
        if (this.abortError) throw this.abortError;
        const waiter = this.wait(msgId); // register before sending; NACK may arrive mid-send
        const start = this.now();
        this.log({ event: 'attempt', msgId, attempt, size: data.length });
        let sent;
        try {
          for (const f of frames) {
            if (this.abortError) throw this.abortError;
            await this.send(f);
            if (this.abortError) throw this.abortError;
            if (!this.pending) break; // an early ACK/NACK arrived while sending
          }
          sent = this.now();
          waiter.arm();
        } catch (error) {
          waiter.cancel();
          await waiter.promise.catch(() => {});
          throw error;
        }
        const reply = await waiter.promise;
        if (this.abortError) throw this.abortError;
        const done = this.now();
        // Conservative bound: include the entire transfer from before the first
        // send, not merely the interval after the first frame sequence completed.
        const retryWindowMs = attempt ? done - begin : 0;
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
      this.busy = false;
      if (this.pending) {
        clearTimeout(this.pending.timer);
        this.pending = null;
      }
    }
  }
  finish(result) { this.log({ event: 'result', ...result }); return result; }
}

// BLE-MIDI packet framing for SysEx.
export function bleEncode(sysex, ms, packetSize = 20) {
  if (!Array.isArray(sysex) && !(sysex instanceof Uint8Array)) throw new TypeError('SysEx must be an array of bytes');
  if (sysex.length < 2 || sysex[0] !== 0xF0 || sysex.at(-1) !== 0xF7) throw new RangeError('expected one complete SysEx message');
  if (sysex.some(b => !Number.isInteger(b) || b < 0 || b > 0x7F && b !== 0xF0 && b !== 0xF7)) throw new RangeError('invalid SysEx data byte');
  if (!Number.isSafeInteger(ms) || ms < 0) throw new RangeError('BLE-MIDI timestamp must be a non-negative safe integer');
  ms &= 0x1FFF; // 13-bit BLE-MIDI timestamp wraps modulo 8192 ms.
  if (sysex.slice(1, -1).some(b => b >= 0x80)) throw new RangeError('SysEx payload must contain only 7-bit data bytes');
  if (!Number.isInteger(packetSize) || packetSize < 5 || packetSize > 20) throw new RangeError('BLE-MIDI packet size must be an integer from 5 through 20');
  const header = 0x80 | ((ms >> 7) & 0x3F), ts = 0x80 | (ms & 0x7F);
  const stream = [ts, ...sysex.slice(0, -1), ts, 0xF7];
  const packets = [];
  for (let i = 0; i < stream.length;) {
    let end = Math.min(i + packetSize - 1, stream.length);
    // Keep the final timestamp and EOX together.
    if (end === stream.length - 1) end--;
    if (end <= i) throw new RangeError('packet size cannot make progress');
    packets.push([header, ...stream.slice(i, end)]);
    i = end;
  }
  return packets;
}

// Returns one packet's SysEx/real-time bytes without BLE-MIDI header or timestamps.
export function bleDecode(packet) {
  if ((!Array.isArray(packet) && !(packet instanceof Uint8Array)) || packet.length < 2) {
    throw new RangeError('BLE-MIDI packet is empty or malformed');
  }
  if ((packet[0] & 0xC0) !== 0x80) throw new RangeError('invalid BLE-MIDI header/reserved bits');
  const out = [];
  for (let i = 1; i < packet.length; i++) {
    const b = packet[i];
    if (!Number.isInteger(b) || b < 0 || b > 0xFF) throw new RangeError('invalid BLE-MIDI byte');
    const next = packet[i + 1];
    // BLE-MIDI timestamps are 7-bit values with bit 7 set (0x80..0xFF).
    // Their following status byte disambiguates them from MIDI status bytes.
    if (b >= 0x80 && next !== undefined &&
        (next === 0xF0 || next === 0xF7 || next >= 0xF8)) {
      out.push(next);
      i++;
      continue;
    }
    if (b >= 0xC0 && b <= 0xEF || b >= 0xF1 && b <= 0xF6) {
      throw new RangeError('unsupported non-SysEx MIDI status in BLE-MIDI packet');
    }
    out.push(b);
  }
  return out;
}
