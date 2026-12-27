# Shared DSP Workspace and Memory-Lifetime Design Note

Date: 2026-12-27
Status: Research/design guidance only — not an implementation approval.
Reference: Mutable Instruments Plaits, upstream repository `pichenettes/eurorack`.

## Evidence classification

Use these labels throughout this note and downstream project reviews:

- **PROVEN — source-inspected:** directly present in a named source file at a pinned revision.
- **PROVEN — test-observed:** demonstrated by a named test and exact run/commit. State the test scope; do not extend it to hardware.
- **DERIVED:** a necessary or straightforward consequence of proven source facts, but not separately measured.
- **HYPOTHESIS / PROPOSED:** a candidate design for our projects; requires project-specific source inspection, budget calculations and tests.
- **UNKNOWN / HARDWARE-PENDING:** cannot be settled by current source/host evidence.

Do not label a proposed memory saving as measured, or a host test as target/hardware validation.

## 1. Plaits reference — proven source facts

**PROVEN — source-inspected:**
- In `plaits/plaits.cc`, the firmware entry point constructs `BufferAllocator allocator(shared_buffer, 16384)`.
- The same code initializes `user_data_receiver` with a pointer to `shared_buffer[16384 - UserData::SIZE]`; `UserData::SIZE` is 0x800 (2 KiB).
- In `plaits/dsp/voice.cc`, `Voice::Init` iterates through the registered engine instances, calls `allocator->Free()`, then calls `engines_.get(i)->Init(allocator)`.
- `Voice` keeps `out_buffer_` and `aux_buffer_` as separate member arrays; the output frame has separate `out` and `aux` values.

Source links:
- https://github.com/pichenettes/eurorack/blob/f4cfa7697095a28d292bff758beb51deb49b5a86/plaits/plaits.cc
- https://github.com/pichenettes/eurorack/blob/f4cfa7697095a28d292bff758beb51deb49b5a86/plaits/dsp/voice.cc

**DERIVED:**
- Engine initialization reuses the allocator's address space across successive engine Init calls.
- The separate output/aux arrays are not the same thing as the engine scratch arena; the source therefore demonstrates distinct live signal storage alongside reusable engine workspace.

**NOT PROVEN by these facts:**
- That every engine's maximum scratch allocation stays below the final 2 KiB user-data region.
- That the user-data receiver cannot access the region while an engine allocation is using it.
- That the arena is safe under every transfer/runtime lifecycle.
- That the approach would save RAM in M55, FM Tune or Roland.
- That 16 KiB is an appropriate arena size for any FM-1 project.

**AUDIT QUESTION, NOT A BUG CLAIM:** the allocator is constructed over the full 16 KiB while the receiver points into the final 2 KiB. Inspect actual engine allocation high-water and receiver lifecycle before asserting a disjoint partition or declaring an overlap defect.

## 2. Memory classes

1. **Persistent state:** voice phases, envelopes, filter history, active sample state, pitch history, overlap-add history, MIDI ownership, preset/sample metadata.
2. **Real-time I/O:** input/output blocks, stereo L/R or interleaved frames, DMA buffers, USB/BLE queues.
3. **Per-voice/per-stream state:** resources concurrently required by each active voice or stream.
4. **Scratch/workspace:** temporary FFT, resampling, decode, filter-design, table-generation or initialization memory whose lifetime ends before another owner begins.
5. **Persistent assets:** presets, tables, samples and imported library data.

This classification is a proposed review framework, not evidence that any project currently implements these categories correctly.

## 3. Allocator design — proposed, not implemented

**HYPOTHESIS / PROPOSED:** a statically reserved, aligned arena and bounded allocator may reduce peak memory where scratch lifetimes are proven non-overlapping.

Required accounting:
- arena size/alignment;
- allocation size/alignment per subsystem;
- peak/high-water mark;
- owner and lifetime of every allocation;
- mutually exclusive lifetime groups;
- reserved subregions and guard/canary policy;
- deterministic failure behaviour when capacity is exceeded.

The real-time callback should not allocate/free/compact or perform unbounded allocator work. Never reset an arena while a DMA transfer, audio callback, worker, decoder or another core can still reference it. These are design constraints to validate, not claims about existing code.

## 4. Stereo implications

**DERIVED arithmetic:** two simultaneously live planar channels require 2 × block_size × sample_size bytes. An interleaved stereo buffer has the same sample payload size. Layout alone does not reduce payload RAM.

**HYPOTHESIS / PROPOSED savings:** reuse temporary mono scratch between sequential stages; use in-place processing only after proving read/write dependencies; eliminate intermediate copies only if the actual DAC/I2S/USB API supports the chosen layout.

**UNKNOWN per project:** whether stereo buffers, conversion buffers or DMA buffers are material RAM costs. Measure before changing representation. Do not overlay L/R or DMA-owned buffers merely because they are written in one function.

## 5. Concurrency and lifetime proof

A buffer may be overlaid only after proving:
- no concurrent access by ISR, DMA, worker, audio callback or another core;
- previous owner's final access completes before reassignment;
- no pointer/reference survives ownership transition;
- reset/engine switch cannot race with render;
- capacity and alignment are checked;
- overflow rejects the configuration or disables the feature, never silently truncates.

If any item is false or unknown, budget the memory separately.

## 6. Project-specific status — hypotheses only

### M55
**HYPOTHESIS:** mutually exclusive engine/module scratch may share an arena.
**NOT established:** exact eligible buffers, arena size, RAM saving, concurrency safety, or target timing.
Persistent per-voice state and simultaneous stereo/DMA output must remain separately budgeted unless source proves otherwise.

### FM Tune / FM1UNE
**HYPOTHESIS:** sequential transform, resampling or pitch-candidate scratch may share an arena.
**NOT established:** that those phases are sequential in the current runtime, actual buffers/sizes, memory saving, or C/AudioWorklet parity.
Input history, overlap-add state, output queues and simultaneously live I/O remain separate until source proves otherwise.

### Roland S-760 × FM-1
**HYPOTHESIS:** serial archive parsing, WAV metadata parsing, import validation and sample conversion scratch may share an arena.
**NOT established:** that import/decode jobs are serialized or what their peak workspace is.
Active sample heads, per-voice stream rings, cursors and in-flight transport buffers must be budgeted independently unless exact source proves non-overlap.

## 7. Evidence required before implementation

For each project, inspect exact source and produce a lifetime table:
- static/global and object state;
- per-voice/per-stream allocations at maximum concurrency;
- stereo input/output/DMA buffers;
- scratch allocations by phase;
- stack peak and safety margin;
- alignment and allocator metadata;
- worst-case feature combinations.

Then add host tests for exact-fit, over-capacity, maximum simultaneous voices/streams, engine switching, interrupted/restarted streams and alias/lifetime violations. Hardware measurements remain separate.

## 8. Guardrails

This note is an architectural review prompt, not permission to change product code, merge PRs, flash firmware, change licences or claim target/hardware validation. Do not copy Plaits' 16 KiB constant without a measured project-specific budget.