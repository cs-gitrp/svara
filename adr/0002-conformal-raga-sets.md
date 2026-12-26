# ADR 0002: The raga panel shows conformal sets, updated at fixed listening lengths

**Status:** accepted (planning), 24 Dec 2026

## Context

Raga recognition from a few seconds of audio is often genuinely ambiguous (Yaman and Yaman Kalyan; Bhupali and Deshkar).
A single label with a percentage invites false trust, as CardioSense found with ECG labels. A live display that updates
every second also tempts the user to treat every flicker as information.

## Decision

- R4a is temperature-scaled per listening-length bucket (10, 20, 30, 60, 120 s).
- Split conformal prediction with APS scores builds a set at α = 0.1 per bucket; Mondrian by thaat where calibration data
  allows, marginal otherwise.
- The display changes only at bucket boundaries. "Can't tell yet" = set size > 1; "sure" = singleton.
- We also compute a Bonferroni "anytime" variant (α/5 per bucket) and report both.
- R4b (grammar model) runs alongside; strong disagreement shows "two ways of listening disagree" instead of "sure".
- R17 (out-of-set) can override with "not a raga I know".

## Consequences

- Coverage is a testable promise, measured per bucket on artist-disjoint data, plus on a re-recorded set for shift.
- The UI wording says the guarantee holds "on recordings like our test set", not universally.
- Calibration data per class is small; Mondrian guarantees may not be achievable for all thaats and will be reported as
  such.
- Users see wider sets early; the time to "sure" becomes a metric we improve honestly.

## Alternatives considered

- **Softmax threshold:** no guarantee; rejected.
- **Bayesian deep ensembles only:** better-calibrated probabilities but still no coverage guarantee; may be combined later
  as the score function.
- **Fully online (anytime-valid) conformal over a stream:** stronger guarantees, more complex; revisit after v1.
