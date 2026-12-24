# Project status and integration boundaries

**Overall status: Proposal — Not Implemented / Not Hardware-Validated**

This is a standalone interoperability proposal. It is not a shared library and does not create dependencies or authorize writes in product repositories.

## FM Tune / FM1UNE

https://github.com/d5vnphr62h-lang/fm1une

Potential scope: transport boundaries and compatibility notes only. No SysEx RX buffer, parser, or protocol implementation is asserted.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Roland S-760 × FM-1

https://github.com/d5vnphr62h-lang/rs760-for-fm1

Potential scope: controlled sample, patch, and configuration transfer, subject to its storage, memory, and sampler architecture constraints.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Moog Modeler 55

https://github.com/d5vnphr62h-lang/moog55

Potential scope: controlled parameter, patch, and matrix transfer, subject to its own engine and patch contracts.

**Status: Proposal — Not Implemented / Not Hardware-Validated**

## Adoption governance

Any product adoption must be a separate, explicit proposal in the target repository. It requires project-specific architecture review, independent code/security review, CI on the exact candidate commit, hardware acceptance where applicable, and explicit owner approval before merge, release, or firmware action.

No automatic cross-repository PR, push, merge, or dependency is authorized by a link in this repository. Do not modify product repositories as part of this proposal work.
