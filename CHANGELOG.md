# Changelog

All entries describe this specification repository, not product firmware releases.

## Unreleased

- Added cross-project FM-1 firmware engineering research covering audio deadlines, block-size differences, SRAM hot paths, concurrency, stereo FX memory strategies, and project-specific applicability for Moog Modeler 55, FM Tune/FM1UNE, and Roland S-760 × FM-1. Research only; no product code, protocol contract, schema, or test vector changed.
- Established the standalone interoperability proposal baseline.
- Documented provisional v0.2 framing, transport separation, buffer ownership, and reassembly rules.
- Added reviewed core fixture catalogue and catalogue-level validation plan.
- Added completion and `seq >= total` fixtures (TV-10 to TV-12); TV-05 now counts a protocol error instead of an overflow error.
- Specified handling of real-time and other status bytes during SysEx decoding.
- Added stream-decoding fixtures (SD-01 to SD-08) with schema and consistency check.
- Added the v0.3 contract (version/type header, ACK/NACK, completion cache, one active transfer); v0.2 moved to `docs/SPEC-v0.2.md`.
- No parser, firmware, or hardware implementation is included.
