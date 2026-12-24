# Buffer and concurrency contract

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Ownership

Prefer one single-producer/single-consumer (SPSC) ring per transport receive path. If multiple producers feed one queue, specify and review an actual MPSC algorithm; do not assume an SPSC implementation is safe for MPSC use.

## Synchronization

- volatile does not provide atomicity or inter-thread synchronization.
- C11 stdatomic.h is acceptable only after target compiler/MCU support and lock-free behavior are verified.
- If atomics are not suitable on target, use a documented platform-appropriate critical-section strategy.

## Capacity

Document physical and usable capacity. For a ring reserving one slot to distinguish full from empty, 256 physical slots provide 255 usable bytes. State whether counters use monotonic indices or an empty-slot convention.

## Defensive API contract

- Validate null pointers and lengths at public boundaries.
- Check lengths in size_t before narrowing to smaller integer types.
- Reject oversized payloads before copying or calculating indexes.
- Never silently mask invalid 8-bit data to 7-bit.
- Use fixed receive rings and bounded reassembly pools.
- No heap allocation in ISR/audio callbacks.

## Diagnostics

Maintain distinct counters for ring overflow, dropped bytes, framing/7-bit errors, checksum errors, protocol/field errors, sequence errors, duplicate payload conflicts, and reassembly timeouts.

Define counter ownership, concurrency protection, saturation/wrap behavior, and reset semantics. Do not label XOR failures as CRC errors.
