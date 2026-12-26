# ADR 0001: Live analysis runs on the device

**Status:** accepted (planning), 24 Dec 2026

## Context

Lens, Riyaaz and Laya must respond within about 40 ms and keep the drone and tabla glitch-free. Riyaaz audio is private
(people practise at home, sometimes with family talking in the background). Server inference for live audio would add a
network round trip (50-150 ms on Indian mobile networks), cost GPU time per minute of practice, and fail offline.

## Decision

All live models (R1 tonic, R2 pitch, R4 raga, R5 phrases, R7 taal, R8 onsets, R9 follower, R10 bols, R20 taps) run in the
browser: onnxruntime-web on WebGPU, WASM fallback, with `svara-core` (Rust → WASM) for DSP and inference logic. The server
is used only for uploads the user chooses to process there (separation, long transcriptions, Sabak), behind a consent
screen. Device tiers (TRD §5.6) choose model sizes.

## Consequences

- Strict size budgets (Lens ≤ 15 MB), distilled students, quantisation, parity tests per model.
- Testing needs real phones; Chandan's GT 730 PC is not a valid test device for in-browser AI.
- Server cost scales with uploads, not with practice minutes (TRD §11.1).
- Privacy is a property of the architecture, not only of a policy.
- iOS Safari limits (no vibration, background audio) leave some features out on iPhones. (On 26 Dec 2026 the native shells were dropped: Svara is a web app, desktop first.)

## Alternatives considered

- **Server streaming (WebRTC to GPU):** lower model size limits, but latency, cost and offline failure rule it out for
  live modes.
- **Native-only app:** best latency, but loses the instant web demo, MCP Apps reuse and quick iteration. Kept for later
  (PL5).
