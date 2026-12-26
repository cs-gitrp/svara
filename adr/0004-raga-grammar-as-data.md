# ADR 0004: Raga grammar is cited data compiled into an automaton

**Status:** accepted (planning), 24 Dec 2026

## Context

Varjya alerts, exercise generation, lehra nagmas, the interpretable raga model, the coach's exercises and sawal-jawab all
need the same knowledge: allowed notes by direction, characteristic phrases, resting notes, similar ragas. Ragas also
differ between gharanas and textbooks. Hard-coding rules in several places would drift and hide sources.

## Decision

- Each raga and taal is a versioned YAML spec in the knowledge base (TRD §4.3), every rule with a source, variants listed.
- `svara-core` compiles a spec into a weighted finite-state automaton: hard constraints (varjya, forbidden turns) and
  soft weights (transition statistics from the licensed corpus, pakad bonuses, nyas endings).
- Every generated musical object (exercise, nagma, bol cycle, sawal-jawab phrase, coach exercise) must be accepted by the
  automaton before it is played or shown.
- Feedback wording reflects variants: "in most renditions", never "wrong" when sources disagree.

## Consequences

- One source of truth; a spec linter in CI checks that every rule cites a source.
- The KB doubles as the RAG corpus for cited explanations.
- Adding a raga is a data change, plus corpus statistics when recordings exist.
- A musician's review is welcome and recorded, but not a dependency.
