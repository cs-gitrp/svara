# ADR 0006: One WASM file runs in the browser and in the evals

**Status:** accepted, 26 Dec 2026 · Changes TRD §5.2 (which planned `wasm-bindgen` and a PyO3 build)

## Context

TRD rule 9 says the code we measure must be the code we ship. The plan met it with one Rust crate built twice: to WASM through
`wasm-bindgen` for the browser, and to a Python extension through PyO3 for the evals. Two builds can still differ (floating
point, SIMD, compiler flags), the development PC has no Visual Studio build tools, and `wasm-bindgen`'s generated JavaScript
doesn't fit an AudioWorklet well: the worklet has no `fetch`, no `TextDecoder` in some browsers, and must not allocate.

## Decision

- `core/svara-core` is plain Rust with no dependencies that ship. `core/svara-wasm` wraps it in a small C-style interface
  (numbers and pointers only, no imports), so a worklet can start it from the compiled bytes with nothing else around it.
- The Python evals load **that same file** with `wasmtime`. There is no second build.
- The built file is committed next to the web app, together with a hash of the sources it was made from. CI fails if the
  sources changed and the file didn't, and runs the golden tests against the committed file.

## Consequences

- What is measured is byte for byte what a phone runs. The claim is checkable: the results files carry the file's hash.
- The interface is written by hand. It is small, and tested from both sides.
- Reading results out of WASM memory costs Python a copy. Long evals run many clips in parallel processes instead.
- A native build for the phone shell (PL5) stays possible: the crate itself knows nothing about WASM.

## Alternatives considered

- **PyO3 wheels built in CI:** a second build of the same code, slower to change, and it wouldn't link on this PC.
- **Rewriting the engine in TypeScript:** garbage collection on the audio thread, and a third language for the evals to copy.
