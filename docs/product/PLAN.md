# Svara: Build Plan

**Status:** being built from 26 Dec 2026 · **Companion docs:** [PRD](PRD.md) · [TRD](TRD.md) · [EVALS](EVALS.md) ·
[DATA](DATA.md) · [DESIGN](DESIGN.md)

How to read this: each step is about one working day for one developer with Claude as a pair, and ends in commits
pushed in that day's batch. Day numbers are a guide, not a schedule. Feature IDs refer to the PRD, model IDs to the TRD. **The 60-second demo
slice comes first** (Phase 1: every demo segment, thin); then depth in layers, each layer closed by its eval. Total
≈ 142 working days; P2 items after that. Steps **A1-A23** were added on 26 Dec 2026 after a gap check (PRD §5.12); nothing was cut.

## Definition of done (every step)

- Tests pass: `cargo test`, `pytest`, `ruff`, `tsc`, `next build`, Playwright smoke; parity tests if a model changed.
- If a model changed: its EVALS gate ran and the results JSON is committed; the model card is updated.
- If audio code changed: the worklet allocation test passes; underrun stress test passes.
- If the UI changed: designed first (DESIGN.md), then checked in all seven accents at 1440/1920 first, then 1280/820/390/360, reduced motion,
  keyboard, axe; no console errors; frame rate checked on the phone.
- Every state for that screen exists (DESIGN §7).
- Fallback implemented (device tier, offline, quota).
- Conventional commits (`type(scope): summary`, the `conventional-push` skill); no Claude co-author lines.

## Branching and release flow

- `main` is always deployable. One short branch per feature (`feat/lens-sa-lock`, `feat/laya-follower`), daily commits.
- A PR per complete feature, titled with its ID ("LN1: Sa lock"); CI green; **merge commit** (keeps daily commit dates).
- Unfinished work merges dark behind feature flags (`/v1/features`).
- Web deploys from `main` to Vercel; previews per PR. API/MCP deploy to the HF Space after CI on `main`.
- Models release through the manifest channels `beta` → `stable` only after their gate.
- Tags: `v0.1.0` (demo slice, day 24), `v0.5.0` (Lens + Riyaaz + Laya measured, day 62), `v0.9.0` (all modes, day 112),
  `v1.0.0` (launch, day 142). Release notes list every eval result with intervals.

## Milestones

| Milestone | Day | What exists |
|---|---|---|
| M0 Spike verdict | 6 | Audio + inference measured on a real phone; reference phone chosen; go/no-go on the latency budget |
| **M1 The 60-second demo** | 24 | All five demo segments working thin, recorded on the phone; v0.1.0 |
| M2 Measured Lens | 40 | Real models for tonic, pitch, raga, phrases, taal; conformal coverage measured; Evidence page v1 |
| M3 Practice partner | 62 | Riyaaz mirror and full Laya with RL bols; v0.5.0 |
| M4 Any song, any lesson | 86 | Dhun and Sabak complete with uploads and workflows |
| M5 Words, coach, assistants | 112 | Dhun-se-Bol, coach with memory, full MCP + Apps; v0.9.0 |
| M6 Business and scale | 131 | Accounts, payments, teacher tier, DPDP, production infra proven in kind |
| M7 Launch | 142 | The film and the room finished, case study; v1.0.0 |

## Phase 0: Foundations (days 1-6)

| Day | Step | Done when |
|---|---|---|
| 1 | Monorepo in two halves, as Chandan wants it on Distill: `frontend/` (`web`, Next.js 16) and `backend/` (`api` FastAPI, `mcp`, `ml`, `tools`; one uv workspace), with the shared engine in `core/` (`svara-core` in Rust, `svara-schema`) and `evals/`, `results/`, `docs/`, `adr/` at the top; CI skeleton; CI grep that blocks YouTube downloaders | CI green on an empty build; YouTube guard test fails on a planted import |
| 2 | Phone audio spike: AudioWorklet capture, SharedArrayBuffer ring buffer, COOP/COEP headers on a Vercel preview, input meter | Runs on the phone; headers verified; underrun counter reads 0 in a 5-minute run |
| 3 | Inference spike: a pretrained pitch ONNX (PESTO or CREPE-tiny) in a worker with WebGPU and WASM; per-hop timing; device tier benchmark draft | Timings recorded for the phone and the PC; reference phone chosen |
| 4 | `svara-core` skeleton: resample, flux; wasm-bindgen and PyO3 builds; shared golden tests | Same output in WASM and Python on fixtures |
| 5 | Latency rig: 240 fps video method + loopback page; first sound-to-pixel number with an autocorrelation pitch | Number recorded in `evals/device/` with method notes |
| 6 | Raga spec YAML schema + 5 cited specs (Yaman, Bhupali, Deshkar, Bhairav, Malkauns); grammar automaton v0; send MTG data requests; run the DATA §10 checks that need only reading | Automaton rejects varjya in tests; requests sent; DATA.md updated with verified licences |

- [ ] Monorepo and CI with YouTube guard
- [ ] Phone audio spike measured
- [ ] Inference spike measured; reference phone chosen
- [ ] `svara-core` builds for WASM and Python
- [ ] Latency rig and first measurement
- [ ] Raga spec schema, 5 specs, automaton v0
- [ ] Data access requests sent; licence checks recorded

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A1 | Check the competitors by hand: NaadSadhana first (videos of it in use, its site and changelog, a borrowed iPhone if there is one): does it follow *tempo*, or only pitch? Then Tirkit and iTabla Sangat | PRD §12, README and DEFENSE 12b say only what was seen, with dates |
| A2 | Toolchain on E: (this PC has no Rust and no Visual Studio build tools): try the GNU host toolchain with `RUSTUP_HOME` and `CARGO_HOME` on E:, the WASM target, and the Python build; whatever won't link here is built by GitHub Actions | `svara-core` tests run from a clean shell, or the ADR says what only CI builds |

- [x] Competitors read and claims corrected (26 Dec; [rivals](../research/rivals-2026-12.md)). Still open: NaadSadhana, and Timml with iTablaPro, on an iPhone
- [ ] Rust, WASM and Python builds work here or in CI

## Phase 1: The 60-second demo slice (days 7-24)

| Day | Step | Done when |
|---|---|---|
| 7 | Tanpura synth worklet (parametric, jawari sweep) + khoonti Sa control | Tuned within ±1 cent (measured); no loop clicks |
| 8 | Pretrained pitch in the browser → PitchFrames; causal Viterbi in `svara-core` | Live contour on the phone; per-hop budget met |
| 9 | Tonic v0: salience histogram + candidate scoring rules; candidates shown; tap to correct | Locks on 5 test clips; correction works |
| 10 | Swar ladder canvas v1: strings, incremental ink trail (width = loudness, opacity = confidence), now bead; Din/Raat tokens | 60 fps on the phone; both themes |
| 11 | Sa-lock moment: slack strings, tighten spring, pluck; reduced-motion version | Mid-animation frames checked; reduced motion complete |
| 12 | Swara segmentation in `svara-core` + R4b v0 (grammar likelihood + pitch-class histogram) for 10 ragas | Unit tests on synthetic sequences |
| 13 | R4a v0 on the **open pitch-track features** of the Raga Recognition dataset (no audio needed) on Kaggle T4; artist-disjoint split manifest | Model exported; split check in CI |
| 14 | Conformal v0: temperature scaling + APS per length bucket; coverage script with cluster bootstrap | Validation coverage reported with CIs (labelled validation) |
| 15 | Raga panel: candidate cards with pakad sigils, step-back animation, "can't tell yet", reasons v0 | All states from DESIGN §7 for the panel |
| 16 | Tabla sampler (CC0 samples, verified) + look-ahead scheduler + steady teentaal and keherwa | Strokes on time vs the AudioContext clock (rig) |
| 17 | Clap-to-start (flux onsets) + simple follower (tempo from claps, smoothed) + rule-based tihai to sam | Starts within 2% of clapped tempo on 10 trials |
| 18 | Taal wheel v0: tabla face, needle, X 2 0 3, sam thump + vibration | Thump aligned with stroke on the rig (≤ 15 ms) |
| 19 | Dhun hum v0: note segmentation from the contour, sargam scroll, crystallise animation | A hummed tune scrolls as sargam |
| 20 | Sing-your-Sa transpose + harmonium/keyboard keys light + simple per-note play-along scoring | Keys correct for 3 test tunes in 3 Sas |
| 21 | MCP server v0 on the HF Space (stateless Streamable HTTP): `detect_tonic`, `detect_raga`, `transcribe_to_sargam`; MCP App `ui://raga/ladder` | Works from Claude Desktop with the ladder rendering |
| 22 | PWA: service worker, offline, signed model manifest + integrity checks | Airplane-mode test passes; tampered model refused |
| 23 | Record the 60-second demo on the phone (README script); first validation numbers labelled as validation | Video in the repo README; numbers in results JSON |
| 24 | States pass (permission denied, silence, noise, loading as drone); fixes; tag v0.1.0 | Demo plays end to end twice in a row without a retake |

- [ ] Tanpura and Sa control
- [ ] Live pitch and ladder
- [ ] Sa lock with the tightening strings
- [ ] R4b v0 and R4a v0 with conformal sets
- [ ] Raga narrowing panel
- [ ] Tabla sampler, scheduler, clap start, rule tihai, taal wheel v0
- [ ] Hum to sargam with crystallise; transpose; keys; scoring v0
- [ ] MCP v0 with the ladder MCP App
- [ ] PWA offline + signed models
- [ ] **60-second demo recorded; v0.1.0**

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A3 | Front-end research and three working directions, before any real screen (DESIGN §0) | The same moment (taps, tabla follows) works with real sound in three different worlds; reviewers have judged them; one is chosen and Chandan has seen all three |
| A24 | **The three hard pieces of the new direction** (DESIGN §1, set 26 Dec 2026): the girl in three styles on the same eleven seconds; the horn becoming the mark and then the room, with the join between video and live; one accent change with the cursor playing | Each runs in a browser with sound; reviewers who didn't make them judged them against the brief; Chandan has seen the three styles and the pick |
| A25 | The opening film in full (DESIGN §3), never holding up the app | 25 to 30 s, skippable, with a still, sound off and reduced motion; small enough to start within 2 s on 4G |
| A18 | **The riskiest claim first:** can it follow a *singer*? Recorded singing with claps as the truth, then live on the reference phone; round trip of sound measured wired, on speaker and on Bluetooth | A number for taps, for a tabla player and for a singer, before anything is built on it. If singers fail, the product says "claps, taps and instruments" and Phase 4 works on the rest |
| A19 | CN1 the phrase as one shared object (`Phrase` in `core/svara-schema`: Sa, contour, swaras, ornaments, raga set, timing, source, who may see it), before the modes are built on it | Hum → practise → keep → open in Claude, thin but real; round-trip tests |
| A4 | TR1 try without a mic; built-in clips that are ours | Acceptance in PRD §5.12, by an automated fresh visitor with the mic blocked |
| A5 | TR2 second demo order, recorded; the public page opens with it | Video in the README; page live |
| A6 | US1 invite link, "this felt wrong", opt-in counts without audio | First 5 learners in; every report opens at its moment |

- [x] Front-end research and three working directions (26 Dec: Bol, Skin, Ghera; they live on as places inside the app)
- [ ] The girl, the join, the accent and the cursor proved and judged
- [ ] The opening film
- [ ] Following a singer: measured, and the claim decided
- [ ] One phrase carried through hum, practice, keep and Claude
- [ ] Try it without a mic
- [ ] The demo for people who don't know ragas
- [ ] Invites, feedback and honest counts

## Phase 2: Lens depth (days 25-40)

| Day | Step | Done when |
|---|---|---|
| 25 | Synthetic engine v1: score sampler from the automaton, ornament renderer, harmonic voice synth, exact labels | 1,000 clips with labels; label checker passes |
| 26 | Synthetic engine v2: tanpura/tabla layers, room IRs, phone EQ, noise; dataset card | Sim clips sound plausible (Chandan listens to 20) |
| 27 | R2 student data: teacher pseudo-labels (RMVPE) on Saraga + synthetic, on Kaggle | Dataset in DVC |
| 28 | R2 student training + ONNX export + parity + device latency | EVALS 4.2 validation; latency bar met on phone |
| 29 | R1 CNN tonic training + conformal; streaming eval at 10 s | EVALS 4.1 validation |
| 30 | TDMS baseline reimplementation (from the paper; Essentia only in research scripts) | Baseline numbers on our split |
| 31 | R4a v1 (audio if MTG access arrived, else features + synthetic pretraining) | Beats TDMS on validation at ≥ 3 lengths |
| 32 | R4a calibration per bucket, Bonferroni anytime sets, ECE; R17 out-of-set | EVALS 4.4/4.5 validation |
| 33 | Re-recorded test set: play and record (2 laptops × 2 phones × 2 rooms) | 200 excerpts labelled, hashed, frozen |
| 34 | R5 phrase library rendering + embedding model training | Retrieval recall on synthetic |
| 35 | R5 subsequence DTW + threshold calibration; pakad highlight in the ladder | EVALS 4.6 validation |
| 36 | R7 activation TCN training on Hindustani rhythm data | Activation F on validation |
| 37 | R7 particle filter in `svara-core`; taal clock in Lens; conformal over taals | EVALS 4.8 validation (sam F) |
| 38 | LN6 "why this raga" with timestamps; "two ways disagree" state; LN12 lenses across Lens | Every reason replays its moment |
| 39 | LN11 corrections with consent + labelling tool v0 (ladder + waveform + segment edit); upstream PR candidate (e.g. a mirdata loader fix or a compIAM ONNX export, if a real gap is found) | Correction stored; tool loads a clip; upstream issue/PR opened if warranted |
| 40 | **Test-set run** for R1, R2, R4, R5, R7, R17 (once); FINDINGS; Evidence page v1; Models page v1 | Results with CIs; misses written as findings |

- [ ] Synthetic engine v1 + v2 with dataset card
- [ ] R2 student shipped to device
- [ ] R1 tonic CNN with conformal
- [ ] TDMS baseline
- [ ] R4a v1 + calibration + conformal + R17
- [ ] Re-recorded test set frozen
- [ ] R5 phrase spotting live
- [ ] R7 taal tracker live
- [ ] Why-this-raga, lenses, corrections, labelling tool
- [ ] Test-set results, FINDINGS, Evidence and Models pages

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A7 | KB1 raga researcher on Meridian's harness (already built in Distill): draft, cite, check, ask | Measured on the 5 hand-written files it wasn't shown; only then used for the rest, each approved by a person |
| A8 | LN13 listen to a tab | Chrome and Edge; tests prove tab audio can't be saved, exported or uploaded |
| A9 | EV1 Svara against general audio models and rival apps, on clips we own or may send (rivals by hand, as an ordinary user) | Prompts, clips and scoring committed first; results published either way |
| A20 | GM1 who hears it first, on our own clips | Works with no mic; Svara's answers are live; the reason is shown |
| A10 | EV2 Svara-Bench v0; 5 learners watched using it, findings fixed before Phase 3 | One command scores a model; notes from 5 sessions in `docs/learners/` |

- [ ] Raga researcher measured, then used
- [ ] Tab listening
- [ ] Comparison with general audio models and rival apps published
- [ ] Who hears it first
- [ ] Svara-Bench v0
- [ ] 5 sessions watched and acted on

## Phase 3: Riyaaz mirror (days 41-48)

| Day | Step | Done when |
|---|---|---|
| 41 | Session model: per-swara stats, steadiness, varjya with kan rule; Dexie storage; event log | Unit tests; session survives reload |
| 42 | RY2 varjya alerts + RY3 shruti strip | Varjya precision on synthetic at the bar |
| 43 | R6 transcriber training on synthetic (Kaggle) | Segment accuracy on synthetic |
| 44 | R6 fine-tune on the real ornament set (if released) + hand-checked Saraga set; RY5 ornament feedback | EVALS 4.7 validation |
| 45 | RY4 vadi/samvadi/nyas analytics with corpus ranges and sample sizes | Ranges shown with n |
| 46 | RY6 alankar/palta generator, automaton-verified, scored | 100% exercises pass the automaton |
| 47 | RY7 the weave + table view; RY8 session report with linked moments | Weave with 1, 30 and 300 sessions (seeded) |
| 48 | RY11 range and warm-up; Riyaaz states; eval run | All Riyaaz states; numbers committed |

- [ ] Session analytics and storage
- [ ] Varjya alerts and shruti strip
- [ ] R6 swara/ornament transcriber
- [ ] Vadi/samvadi/nyas analytics
- [ ] Exercise generator
- [ ] Weave progress + session report
- [ ] Range and warm-up

## Phase 4: Laya depth (days 49-62)

| Day | Step | Done when |
|---|---|---|
| 49 | Tabla sampler v2: round robins, velocity, dayan tuned to Sa; 6 taals + taal library (LY11) | Dayan within ±5 cents of target |
| 50 | R8 onset/stroke CNN training + export | EVALS 4.9 validation |
| 51 | R9 particle filter follower (claps, taps) integrated with the scheduler | Follows a 10% step within 2 matras (synthetic) |
| 52 | Tempo-curve eval harness (synthetic warps of real tabla) + tuning | EVALS 4.8 Laya rows (validation) |
| 53 | LY7 loopback calibration per output device | Residual ≤ 10 ms on the rig (wired) |
| 54 | Laya wheel v1: strokes ripple, tempo ribbon, your needle vs tabla | Design checklist passes |
| 55 | LY8 NLMS echo canceller + onset down-weighting; speaker-mode eval | Speaker vs headphone gap measured |
| 56 | LY3 lehra mode: nagma from grammar, harmonium DDSP voice, follows the tabla player | Nagma passes automaton; follows recorded tabla |
| 57 | R10 corpus (grammar thekas, variations, transcribed solos) + supervised pretraining | Validity before constraints measured |
| 58 | R10 constrained decoding + tihai solver in the browser | 100% validity and sam landing (property tests) |
| 59 | R10 RL fine-tuning (group-relative policy gradient, rule rewards, KL) on Kaggle | RL vs supervised table; reward-hacking probe listened to |
| 60 | LY9 foot taps (R20 trained on own sessions) + haptic taal; LY10 layakari trainer | Foot-tap F at the bar |
| 61 | Singer-following sessions recorded (Chandan sings bandish with taps) + eval | Honest numbers for the hardest case |
| 62 | Test-set run for R8, R9/R7 Laya rows, R10; tag v0.5.0 | Results committed; findings written |

- [ ] Tabla v2 tuned to Sa; taal library
- [ ] R8 onset/stroke model
- [ ] R9 follower + eval harness
- [ ] Latency calibration
- [ ] Laya wheel v1
- [ ] Speaker-mode echo canceller
- [ ] Lehra mode
- [ ] R10 bol generator with constraints, tihai solver and RL
- [ ] Foot taps, haptics, layakari trainer
- [ ] **v0.5.0**

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A11 | US2 keep a moment: 15 s upright video made on the phone | Own mic only (tests refuse the rest); plays in WhatsApp and Instagram |
| A21 | CN2 just start: notices alaap, playing in time, speaking, stopping | EVALS §11 rows; nothing sounds until it was allowed once |
| A12 | Second round with learners, tabla and lehra players included | Findings fixed; counts updated |

- [ ] Keep a moment
- [ ] Just start
- [ ] Second learner round

## Phase 5: Dhun depth (days 63-76)

| Day | Step | Done when |
|---|---|---|
| 63 | Constructed Indian separation test mixes; benchmark HTDemucs vs RoFormer pretrained (ZeroGPU/Kaggle) | SDR table; licence status recorded |
| 64 | R3 fine-tune on synthetic Indian mixes (Kaggle) | EVALS 4.3 validation |
| 65 | Uploads (tus), consent screen, `DhunWorkflow` on the Temporal dev server, sandboxed decode | A 5-minute owned song becomes a RagaScore |
| 66 | R19 note head training (HumTrans + vocal stems + synthetic) | Note F vs Basic Pitch (validation) |
| 67 | Fit-to-instrument DP in `svara-core` + instrument profiles (harmonium, 32/61-key, bansuri, ukulele, voice) | Property test: never an unplayable note |
| 68 | Instrument views: harmonium, keyboard, bansuri holes, ukulele frets | Design checklist |
| 69 | Online DTW play-along scoring with seals; phrase scores | Agreement with known-error synthetic attempts |
| 70 | DH7 simplify (three stops, morphing notation) + recognisability metric | Similarity and difficulty measured |
| 71 | DH8 loops with Signalsmith Stretch (licence verified) + brass clip controls | 75% speed listening check passes |
| 72 | Bhatkhande typesetter (Typst templates + glyph set) + MIDI/MusicXML exporters | Files open in MuseScore, Reaper, Ableton |
| 73 | DH10 Web MIDI input + exact scoring | Works on Android Chrome |
| 74 | Tier A on-device separation for short clips (WebGPU) | Same result as server within tolerance |
| 75 | Legal guard: Dhun scores private, no share paths; privacy page text | Tests: no share endpoint accepts a Dhun score |
| 76 | Test-set run for R3, R19, scoring; findings | Results committed |

- [ ] Separation benchmark + fine-tune
- [ ] Upload + DhunWorkflow + sandboxed decode
- [ ] R19 note transcription
- [ ] Fit-to-instrument optimiser + instrument views
- [ ] Play-along scoring, simplify, loops
- [ ] Bhatkhande PDF, MIDI, MusicXML exports
- [ ] Web MIDI; on-device separation (tier A)
- [ ] Privacy guard for Dhun

## Phase 6: Sabak (days 77-86)

| Day | Step | Done when |
|---|---|---|
| 77 | Lesson mixes constructed (Chandan's voice + licensed vocals + harmonium + rooms) | 60 mixes with segment labels, frozen test part |
| 78 | Share target + file import + consent (SB1, SB8) | WhatsApp voice note imports on Android |
| 79 | R11 singing/speech classifier training | F1 on validation mixes |
| 80 | R11 diarization with enrolment ("me") vs pyannote baseline | DER on validation |
| 81 | `SabakWorkflow` steps 1-7 on Temporal; resumability test (kill worker mid-run) | Resumes and completes |
| 82 | R12 IndicConformer (gated terms accepted) + Whisper fallback + music lexicon | WER on the constructed set |
| 83 | Lesson card via the structured contract (timestamp citations; unsupported lines dropped) | 100% lines cited |
| 84 | Sabak UI: two inks, timeline, brass tabs, slowed loops | Design checklist |
| 85 | Copy mode: live attempt vs guru phrase, shaded differences, per-note score; FSRS revision cards | Score agreement on synthetic attempts |
| 86 | Test-set run (R11, R12, pipeline); red-team spoken injections; M4 | Results; injection suite passes |

- [ ] Lesson mixes (frozen test part)
- [ ] Import + consent
- [ ] R11 classifier and diarization
- [ ] SabakWorkflow on Temporal
- [ ] Hindi ASR with lexicon
- [ ] Cited lesson cards
- [ ] Sabak UI, copy mode, revision cards
- [ ] Spoken-injection red team

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A22 | SB9 find it by singing, over lessons and own riyaaz (R5's phrase embedding, then DTW; index on the device) | EVALS §11 row on validation; 10 hours searched in under 1 s on the phone (target) |
| A23 | The whole path with one real class recording: guru's phrase → practise with the tabla → what went wrong → back tomorrow → ask Claude about it | Filmed in one take; this is the case study's main story |

- [ ] Find it by singing
- [ ] The whole path, in one take

## Phase 7: Dhun-se-Bol (days 87-94)

| Day | Step | Done when |
|---|---|---|
| 87 | Syllabifier: Devanagari aksharas + Hindi schwa deletion rules; Urdu and Hinglish transliteration paths | 500-word test list passes |
| 88 | Slot plan from hummed melody (durations, stress, phrase breaks) | Plans checked on 20 tunes |
| 89 | LLM candidate generation with schema + repair; qafiya/radeef rules | 100% returned lines verified or dropped |
| 90 | R13 v1 (LightGBM) on constructed pairs; Chandan rates 300 preference pairs | Pairwise accuracy (validation) |
| 91 | R13 v2 cross-encoder; 200 more preference pairs; held-out 100 frozen | EVALS 4.12 |
| 92 | Originality filter (shingle Bloom + rate-limited exact-phrase search) | Planted known lines are removed |
| 93 | Poet's page UI: beads, । ऽ marks, options, swap words, playback via MIDI syllables | Design checklist |
| 94 | BL7 consent script + own-voice model spike (DiffSinger, prototype only) or defer; eval run | Decision recorded; results committed |

- [ ] Syllabifier with schwa deletion
- [ ] Slot plan
- [ ] Constrained candidate generation
- [ ] R13 fit scorer v1 and v2 with preference data
- [ ] Originality filter
- [ ] Poet's page UI and playback
- [ ] Own-voice decision

## Phase 8: Coach and knowledge (days 95-104)

| Day | Step | Done when |
|---|---|---|
| 95 | All 50 raga specs + 8 taals with citations (variants noted) | Spec linter passes; every rule cited |
| 96 | KB ingestion into DocuMind-style retrieval (pgvector + BM25 + rerank) | Retrieval eval on 80 questions |
| 97 | KB answers with the grounded contract + Raga card full view | Correct/grounded at the bar (validation) |
| 98 | Coach harness wiring: tools, budgets, hooks, verifier | Verifier unit tests (numbers, exercises, citations) |
| 99 | Memory: mistake ledger + FSRS + preferences; propose-only writes | Memory updates validated by code |
| 100 | `RiyaazPlanWorkflow` on Temporal; approval flow in app | Plan survives restart; skip-day adaptation test |
| 101 | AG-UI streaming coach UI | Design checklist |
| 102 | CO5 samay chakra + raga map (R4a embeddings, UMAP) | Labels distinguish tradition vs model |
| 103 | CO6 ask-about-this-recording (grounded in analysis JSON) | Claims checked against the analysis |
| 104 | Inspect AI coach suite + red team; results | EVALS §6 bars |

- [ ] 50 raga specs and 8 taals, cited
- [ ] KB retrieval and cited answers
- [ ] Coach harness, verifier, memory
- [ ] Durable plans with approval
- [ ] AG-UI coach UI
- [ ] Samay chakra and raga map
- [ ] Coach and red-team evals

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A13 | VC1 the gate: singing, speaking or neither, on the phone, over tanpura and tabla (R11's small model) | EVALS §11 gate rows on validation |
| A14 | VC1 quick commands on the device (slower, faster, again, stop, change Sa, next) | Works offline; EVALS §11 command row |
| A15 | VC1 questions: speech to text, the coach's harness, a spoken answer that waits for a gap and stops when you start (Kokoro, already used in DocuMind) | EVALS §11 reply and go-quiet rows; the same verifier as typed answers |

- [ ] Singing or speaking, told apart on the phone
- [ ] Voice commands offline
- [ ] Spoken questions and answers

## Phase 9: MCP and integrations (days 105-112)

| Day | Step | Done when |
|---|---|---|
| 105 | Full MCP tool set (§15.1), resources, prompts, elicitation for consent | Schema snapshots; Inspector passes |
| 106 | OAuth 2.1 + PKCE + CIMD, scopes, anonymous mode limits | Cross-user tests return 404 |
| 107 | MCP Apps: taal wheel, score, compare; host theme bridge; fallbacks | Rendered in two hosts; screenshots |
| 108 | Tool-use task suite (30 tasks) in Inspect AI; Agent Skill `svara-riyaaz` | With-skill ≥ without-skill |
| 109 | DAW recipes: one Ableton MCP and one Reaper MCP server (maintained ones, verified) with our MIDI export | Recipe tested end to end, documented |
| 110 | A2A card + one task flow; WebMCP behind a flag | Card validates; browser agent completes one task |
| 111 | Public API keys, webhooks (HMAC), n8n community node | Node runs a "lesson processed" flow |
| 112 | Integration evals; tag v0.9.0 (M5) | Results committed |

- [ ] Full MCP tools, resources, prompts
- [ ] OAuth 2.1 + CIMD
- [ ] MCP Apps in two hosts
- [ ] Tool-use evals + Agent Skill
- [ ] DAW recipes
- [ ] A2A + WebMCP
- [ ] API keys, webhooks, n8n node
- [ ] **v0.9.0**

## Phase 10: Accounts, payments, teacher tier, DPDP (days 113-121)

| Day | Step | Done when |
|---|---|---|
| 113 | Optional sign-in (Google, phone OTP) + event-log sync + device claim | Anonymous use unchanged; sync across two devices |
| 114 | Consent manager (purposes, withdrawal), privacy page, sub-processor list | Every data use mapped to a consent |
| 115 | Child accounts with guardian consent (per DPDP Rules, verified) | Flow tested; no tracking for minors |
| 116 | Razorpay plans + subscriptions (test mode) + webhooks + entitlements | Activate, renew, fail, cancel all handled |
| 117 | Free-plan limits UX ("what still works") + signed offline entitlement token | Limits never block Lens/tanpura |
| 118 | Teacher tier: links with student approval, assignments, progress views (consented scopes) | Teacher sees only shared data (tests) |
| 119 | Lesson packs with Razorpay Route (test mode), GST invoice | Split payout in test mode |
| 120 | Export my data + DeletionWorkflow (rows, objects, embeddings) | Deletion verified by test |
| 121 | Security pass: threat model review, rate limits, upload caps, webhook replay tests | Checklist complete |

- [ ] Sign-in and sync
- [ ] Consent manager and privacy page
- [ ] Child accounts with guardian consent
- [ ] Subscriptions, entitlements, limits UX
- [ ] Teacher tier
- [ ] Lesson packs with Route
- [ ] Export and deletion
- [ ] Security pass

## Phase 11: Production infrastructure and hardening (days 122-131)

All in Codespaces/GitHub Actions with kind (no Docker on Chandan's PC, no cloud spend).

| Day | Step | Done when |
|---|---|---|
| 122 | Dockerfiles, SBOM (CycloneDX), cosign signing in CI | Signed images in GHCR |
| 123 | Helm charts: api, mcp, workflows, inference (Triton CPU in kind), coach | `helm install` on kind passes smoke tests |
| 124 | Terraform modules (VPC, cluster, GPU pool, buckets, KMS, CDN) with `plan` only | `terraform validate/plan` in CI |
| 125 | ArgoCD app-of-apps + Argo Rollouts canary with Prometheus analysis | Bad build auto-aborts in kind |
| 126 | KEDA on Temporal queue backlog; HPA for API/MCP | Scales under k6 load in kind |
| 127 | OTel everywhere (web, API, workflows, GenAI semconv) → Langfuse/Grafana stack | Dashboards with real traces |
| 128 | SLOs + burn-rate alerts to Slack (and to Pager as a demo integration) | Alert fires on injected errors |
| 129 | k6 load tests (uploads, MCP bursts) + Chaos Mesh (kill workers mid-workflow) | Workflows complete after chaos |
| 130 | Vault, OPA policies (unsigned image block), network policies, sandboxed decode in kind (gVisor/Kata where possible) | Policy tests pass |
| 131 | Runbooks (incident, breach, model rollback), cost model with measured GPU sec/audio sec; M6 | Docs in repo |

- [ ] Images, SBOM, signing
- [ ] Helm charts on kind
- [ ] Terraform plan
- [ ] GitOps with canaries
- [ ] Autoscaling
- [ ] Observability and SLO alerts
- [ ] Load and chaos tests
- [ ] Security policies
- [ ] Runbooks and cost model

## Phase 12: The film and the room finished, launch (days 132-142)

| Day | Step | Done when |
|---|---|---|
| 132 | Device tiers finalised (A/B/C) and tested on the PC, a laptop, the reference phone and a low-end phone | Each tier passes its EVALS §5 rows |
| 133 | LN8 sections + instruments (R15, R16) and LN9 Mehfil mode with battery test | 2-hour battery run measured |
| 134 | Installing and offline finished on desktop and phone; what the web can't do, said in the app (the native shells were dropped on 26 Dec 2026) | Installed app opens, plays and records with the network off |
| 135 | The opening film, final render, and its join with the room (DESIGN §3) | Design checklist; nobody of three viewers can say where video ends; GT 730 frame rate |
| 136 | The room: every way in, every state (DESIGN §5, §10) | Same |
| 137 | Models page (instrument cabinet) + Evidence page (register) final | Every number from results files |
| 138 | Full design pass across all modes (consistency; no page older than another) | Checklist on every screen |
| 139 | Reviewers who didn't write it (separate agents given the code) + fixes | All real findings fixed |
| 140 | Case study write-up (problem, approach, measured results, failures) + DEFENSE numbers filled | DEFENSE "numbers" table complete |
| 141 | Final release-candidate eval run on every frozen test set | All results committed |
| 142 | Tag v1.0.0, release notes with intervals; demo video final | **Launch** |

- [ ] Device tiers final
- [ ] Sections, instruments, Mehfil mode
- [ ] Installed and offline on desktop and phone
- [ ] The film and the room
- [ ] Models and Evidence pages
- [ ] Full design pass + independent review
- [ ] Case study and DEFENSE numbers
- [ ] **v1.0.0**

**Added 26 Dec 2026**

| Step | What | Done when |
|---|---|---|
| A16 | OS1 `svara-core` packaged with a playable example, if Chandan chose a licence | Fresh project installs and runs it |
| A17 | EV2 Svara-Bench v1 public with its page; EV1 rerun on the models of that week | Dataset card, page, one outside model scored |

- [ ] `svara-core` published (needs the licence)
- [ ] Svara-Bench v1 public

## After v1 (P2 backlog, in this order)

- [ ] JB1 sawal-jawab (R18)
- [ ] RY9 intonation vs the masters
- [ ] RY10 alaap canvas
- [ ] LN10 more in this raga (R14)
- [ ] DH11 harmonium chords
- [ ] BL7 own-voice model (if deferred)
- [ ] CO7 weekly riyaaz letter
- [ ] R21 coach small model via Distill (needs traces)
- [ ] JB2 two phones, one taal
- [ ] PL7 Hindi interface
- [ ] Roadmap 2.0 Carnatic

## Open-source contributions (alongside, when a real gap is found)

Candidates, each only if we hit the gap ourselves: a mirdata loader fix or new loader (BSD), an ONNX export or streaming
wrapper for a compIAM model, a PESTO/RMVPE browser example, a documented MCP Apps audio example for the ext-apps repo.
Each PR is credited in the README.

## What Chandan does

1. Choose the reference phone (and borrow a low-end Android for tier C if possible).
2. Send the MTG/UPF data requests (draft provided on day 6) from his own email.
3. Record his own voice sets: singing scales and phrases, spoken instructions (Phase 2, 6), foot-tap sessions (Phase 4).
4. Rate lyric fit pairs (500) and listen to bol samples (Phase 4, 7).
5. Listen to the 20-clip failure samples each eval run before results are believed.
6. Create free accounts when a phase needs them (Razorpay test mode, Supabase); keys stay on E:, never in chat.
7. Choose the licence if `svara-core` is to be published (OS1). The rest of the code follows Distill: public to read, all rights reserved.
8. Invite the first learners (US1); he knows people who sing and play.
