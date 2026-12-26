# ADR 0003: A synthetic data engine is a first-class component

**Status:** accepted (planning), 24 Dec 2026

## Context

Labelled Indian music data is small (hundreds of recordings), mostly non-commercial, and lacks frame-exact labels for
ornaments, f0 under accompaniment, tabla bols and sam in many settings. Hand-labelling meend shapes or andolan rates is
slow and inconsistent between annotators.

## Decision

Build a synthetic engine (TRD §9.1): scores sampled from each raga's grammar automaton, an ornament renderer producing
continuous cent contours, DDSP voices and instruments, the tanpura synth and tabla sampler following known tempo curves,
and acoustic simulation (rooms, phone mics, laptop playback, noise). Every clip carries exact labels for f0, swaras,
ornaments, phrases, tonic, raga, onsets, bols, matras and sam.

## Rules

1. Synthetic data trains and probes; headline metrics are on real recordings only.
2. A sim-to-real report (same model, synthetic vs real test) ships with every release.
3. Synthetic raga data is used for pretraining; the raga classifier is never evaluated on synthetic data as a headline,
   because it would measure our own grammar, not real music.

## Consequences

- Exact-label tasks (R2 f0, R6 ornaments, R7 sam, R8 bols) get unlimited training data.
- The engine is also the product's playback voice (exercises, nagmas, sawal-jawab), so effort is shared.
- Risk: models learn synthesiser artefacts. Mitigated by acoustic simulation, real fine-tuning and the sim-to-real report.
- The engine can be released as an open dataset generator (roadmap 2.5).
