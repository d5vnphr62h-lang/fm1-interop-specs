# Shared DSP Workspace and Memory-Lifetime Design Note

Date: 2026-12-27
Status: Research/design guidance only — not an implementation approval.
Reference: Mutable Instruments Plaits, upstream repository `pichenettes/eurorack`.

## 1. Verified reference pattern

Plaits declares a 16,384-byte `shared_buffer` in its firmware entry point and constructs a `stmlib::BufferAllocator` over it. `Voice::Init` iterates through its registered engines, calls `allocator->Free()`, then calls the current engine's `Init(allocator)`. Each engine therefore receives the same arena address and can reserve its own temporary/workspace arrays. At runtime, the voice layer selects one engine and calls only that engine's render method for a block.

The important mechanism is not “all engine memory is shared” but **overlapping allocation of engine-specific scratch whose lifetimes are mutually exclusive**. Engine objects and their ordinary member state still exist independently. The 16 KiB figure is a Plaits implementation fact, not a recommended or proven FM-1 allocation size.

The firmware entry point also points the user-data receiver at the final `UserData::SIZE` bytes of the same array (`UserData::SIZE` is 0x800 = 2 KiB). The `BufferAllocator` is constructed over the full 16 KiB, rather than visibly being capped to the preceding 14 KiB in `plaits.cc`. Therefore the source establishes the shared-engine reset pattern, but it does **not** by itself prove a statically disjoint 14 KiB/2 KiB partition. The maximum allocator high-water mark and possible temporal/physical overlap with the receiver buffer must be checked in the actual engine allocation sizes and transfer lifecycle before treating the whole pattern as a safe template. This is a useful audit point, not a claim that Plaits has a confirmed overlap bug.


Plaits also keeps its two per-block signal work arrays (`out_buffer_` and `aux_buffer_`) as separate `Voice` members, and its output frame contains separate `out` and `aux` samples. Thus the engine scratch arena must not be confused with the simultaneously live main/aux signal buffers. This is directly relevant to stereo accounting: Plaits demonstrates shared engine scratch **alongside** distinct live channel buffers, not stereo-buffer aliasing.

## 2. Memory classes to distinguish

1. **Persistent state** — voice phases, envelopes, filter history, active sample state, pitch history, overlap-add history, MIDI ownership, preset/sample metadata. It remains live across render blocks and cannot be casually overlaid.
2. **Real-time I/O buffers** — input/output blocks, stereo L/R or interleaved frames, DMA buffers, USB/BLE transport queues. Their lifetimes are defined by producer/consumer and hardware ownership; simultaneous channels must not alias.
3. **Per-voice/per-stream working state** — state required concurrently by each active voice or sample stream. Budget it per concurrent instance.
4. **Scratch/workspace** — temporary FFT, resampling, decode, filter-design, table-generation, or engine-initialization memory whose lifetime can be proven to end before another user begins.
5. **Persistent assets** — presets, tables, samples and imported library data. These are not scratch memory and need independent capacity/ownership rules.

## 3. Safe allocator model

Use a statically reserved, aligned arena and a bounded allocator during initialization or other non-real-time phases. Record:
- arena size and alignment;
- allocation size/alignment per subsystem;
- peak/high-water mark;
- owner and lifetime of every allocation;
- mutually exclusive lifetime groups;
- reserved subregions and guard/canary policy;
- deterministic failure behaviour when capacity is exceeded.

The real-time render callback must not perform heap allocation, free, compaction, or unbounded allocator work. If an engine switch requires workspace reinitialization, perform it outside the audio deadline or use a prepared workspace with a safe handover. Never reset an arena while a DMA transfer, audio callback, worker, decoder, or another core can still reference it.

## 4. Stereo implications

Stereo output is normally **simultaneously live**, not mutually exclusive. Two planar channel buffers need 2 × block_size × sample_size bytes; an interleaved frame buffer needs block_size × 2 × sample_size bytes (same payload size, different access/layout trade-offs). Do not count L/R as reusable scratch merely because they are written in one function.

Potential savings:
- reuse one temporary mono scratch block between sequential DSP stages;
- use in-place processing only where the algorithm's read/write dependency is proven safe;
- reuse a conversion/resampling scratch region after its producer/consumer phase ends;
- compare planar versus interleaved output only against the actual DAC/I2S/USB API and DMA contract.

Keep persistent stereo state, channel histories, and DMA-owned buffers separate. Measure whether stereo is a material RAM cost before changing representation.

## 5. Concurrency and lifetime proof

A buffer may be overlaid only if all of the following hold:
- no two owners can access it concurrently, including interrupts, DMA, worker threads, or another core;
- the previous owner's last read/write has completed before reassignment;
- no pointer/reference survives the ownership transition;
- reset/engine-switch operations cannot race with render;
- capacity and alignment are statically or deterministically checked;
- overflow fails closed (reject configuration / disable feature), never silently truncates.

If any condition is false or unknown, the memory must be budgeted separately.

## 6. Project-specific application

- **M55:** Candidate use is mutually exclusive engine/module scratch, not per-voice persistent state. Its polyphonic voices and stereo output are concurrent; preserve per-voice state and simultaneous L/R output buffers. Audit the existing C and WebAudio allocations before proposing a pool.
- **FM Tune/FM1UNE:** Candidate use is sequential DSP-stage scratch (for example, transform or resampling work areas). Input history, analysis windows needed across hops, overlap-add/output queues, and transport buffers have longer lifetimes and must remain distinct. Keep C firmware workspace and JS AudioWorklet typed-array ownership equivalent in capacity/lifetime semantics.
- **Roland S-760:** Candidate use is import/archive parsing, sample decode/conversion, or one-at-a-time preparation scratch. Active sample heads, per-voice ring buffers, stream cursors, and concurrently playing voices cannot share one arena. Sample-host transport queues are separately owned and bounded.

## 7. Required next evidence before implementation

For each project, produce a memory-lifetime table and peak budget from actual source:
- static/global and object state;
- per voice/per stream allocations at maximum concurrency;
- stereo input/output/DMA buffers;
- scratch arena allocations by phase;
- stack peak and safety margin;
- alignment and allocator metadata;
- worst-case feature combinations.

Then add host tests for exact-fit, one-byte/one-alignment-unit over-capacity, maximum simultaneous voices/streams, engine switching, interrupted/restarted streams, and alias/lifetime violations. Hardware measurements remain separate.

## 8. Guardrails

This note is an architectural review prompt, not permission to change product code, merge PRs, flash firmware, change licences, or claim target/hardware validation. Do not copy Plaits' 16 KiB constant without a measured project-specific budget.