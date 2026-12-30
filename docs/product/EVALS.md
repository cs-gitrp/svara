# Svara: Evaluations

**Status:** pass bars pre-registered 24 Dec 2026, before any result exists. · Companion: [TRD](TRD.md) §7 (models),
[DATA](DATA.md) (datasets and licences)

**Every number below is a target, not a result.** The first results, of 29 December 2026, are in [results/](../../results/README.md): five bars of the
follower, two of the voice missed. Results go into `results/*.json` and the FINDINGS ledger
(`backend/ml/FINDINGS.md`, CardioSense's format) when the scripts produce them. A missed bar is a finding: we fix the feature,
we don't move the bar. Any change to a bar is a dated deviation note with the reason, written *before* the next run.

## 1. Rules

1. **Held-out, artist-disjoint.** Split manifests (`backend/ml/splits/*.json`) list recordings by artist; CI fails if any artist,
   guru or recording session appears in two splits. Excerpts from one recording never cross splits.
2. **Frozen test sets.** Test sets are hashed; training code cannot read them (path guard). Each model touches its test
   set once per release candidate.
3. **Real data for headline numbers.** Synthetic results are reported, always labelled "synthetic", never as headlines.
4. **Intervals everywhere.** 95% confidence intervals by **cluster bootstrap over recordings** (excerpts of one recording
   are correlated; resampling excerpts would make intervals falsely narrow). 2,000 resamples.
5. **Same questions before and after.** Comparisons use identical clips, identical tonic inputs, identical seeds.
6. **Read the failures.** Every eval run writes a failure sample (20 clips) that a person (Chandan) listens to before a
   result is believed. Patterns go to the failure gallery.
7. **On-device numbers are measured on devices.** Latency, frame rate and battery come from the reference phone and a
   low-end phone, not from a desktop browser.

## 2. Ground truth: where it comes from

| Kind | Source | Used for |
|---|---|---|
| Public annotations | CompMusic tonic, Raga Recognition, Saraga (tonic, raga, sections, sam), Hindustani rhythm (sam, taal), MIR-1K and MedleyDB (f0), HumTrans (notes), MIR-ST500 (notes; audio constraint, see DATA), IITB tabla strokes | Headline metrics |
| Constructed from real audio | **Re-recorded set:** test audio played through laptop speakers and recorded by two phones in two rooms (labels carry over exactly). **Lesson mixes:** real vocal and speech recordings mixed into class-like recordings with known segments. **Tempo curves:** real tabla recordings time-warped with known warps | Shift robustness, Sabak, Laya |
| Synthetic with known answers | The synthetic engine (TRD §9.1): exact f0, swaras, ornaments, onsets, bols, matras, sam | Training, probing, unit-level checks |
| Self-measurement | Latency rig (240 fps video + loopback), battery logs, foot-tap sessions with a metronome, Chandan's own riyaaz | Real-time and R20 |
| Human preference | Chandan's ratings (lyrics fit pairs, bol variation listening), and consenting friends if available (never a gate) | R10, R13 |

## 3. Datasets and benchmarks

| Set | Link | Licence | Size (verify) | Use |
|---|---|---|---|---|
| Indian Art Music Raga Recognition (Hindustani part) | [zenodo 7278506](https://zenodo.org/records/7278506) | Features open (CC BY 4.0 on a mirror, verify); audio on request | 300 recordings, 30 ragas (as described by the authors) | R4 train/cal/test |
| Saraga Hindustani and Carnatic | [mtg.github.io/saraga](https://mtg.github.io/saraga) | CC BY-NC-SA 4.0 (per mirdata; verify per collection) | ~108 Hindustani recordings (verify) | R1, R4, R7, R15, R16 |
| CompMusic tonic datasets | [compmusic.upf.edu](https://compmusic.upf.edu) (verify record) | Verify | Several hundred excerpts (verify) | R1 |
| Hindustani rhythm dataset | [compmusic.upf.edu/hindustani-rhythm-dataset](https://compmusic.upf.edu/hindustani-rhythm-dataset) | Annotations CC BY-NC-ND or NC-SA (sources conflict); audio copyrighted, on request | 151 excerpts of 2 min, 4 taals (verify) | R7 |
| MIR-1K | verify host | Verify | 1,000 clips with f0 | R2 |
| MedleyDB (melody) | [medleydb.weebly.com](https://medleydb.weebly.com) | CC BY-NC-SA 4.0 (verify) | 122 multitracks (v1) | R2, R3 |
| HumTrans | [HF dataset](https://huggingface.co/datasets/dadinghh2/HumTrans) | CC BY-NC 4.0 | ~56 h humming (verify) | R19 humming |
| MIR-ST500 | verify | Verify; audio via YouTube links | 500 songs (annotations) | R19 vocal notes, **only if** audio can be obtained without YouTube (see DATA) |
| IITB tabla strokes | [zenodo 7110248](https://zenodo.org/record/7110248) | Verify | verify | R8 |
| Ornament dataset (Recognizing Ornaments in Vocal Indian Art Music) | [arXiv 2505.04419](https://arxiv.org/abs/2505.04419) | Verify release | verify | R6 ornaments |
| MUSDB18-HQ | verify | Research only | 150 songs | R3 baseline |
| Re-recorded set (ours) | constructed | Inherits source licence; never published | target 200 excerpts | R1, R2, R4, R7 shift |
| Lesson mixes (ours) | constructed | Ours | target 60 mixes, 10-30 min | R11, SB pipeline |
| Synthetic (ours) | generated | Ours | unlimited | training, probes |

## 4. Per-model metrics, baselines and pre-registered bars

Bars apply to the real, held-out test set unless labelled otherwise. "Baseline" is what we must beat or match.

### 4.1 R1 Tonic

| Metric | Baseline | Bar (target) |
|---|---|---|
| Accuracy within 50 cents, octave-agnostic, full excerpt | Multi-pitch salience histogram method (our implementation of the classic approach); literature reports roughly 90% on vocal datasets (verify) | ≥ 90% |
| Same, after 10 s of streaming | Same method at 10 s | ≥ 85% |
| Fifth/fourth confusions (Pa or Ma picked) | baseline rate | lower than baseline |
| Conformal set coverage at α = 0.1 | n/a | 90% ± 3 points |
| Time to "sure", p50 | n/a | ≤ 10 s |
| Re-recorded set accuracy drop | n/a | ≤ 5 points |

### 4.2 R2 Pitch

| Metric (mir_eval melody) | Baseline | Bar (target) |
|---|---|---|
| RPA (50 cents) / RCA / OA on MIR-1K and MedleyDB held-out | RMVPE teacher; CREPE-tiny | Student RPA ≥ teacher − 2 points |
| RPA on Indian vocal (Saraga excerpts with hand-checked f0, 30 min) | Teacher | Student ≥ teacher − 3 points |
| Gross error on andolan/meend (synthetic, exact) | Teacher | ≤ teacher + 1 point (synthetic) |
| Latency per hop on reference phone | n/a | ≤ 3 ms WebGPU, ≤ 5 ms WASM |
| ONNX vs PyTorch max cents difference | n/a | ≤ 2 cents on the parity batch |

### 4.3 R3 Separation

| Metric | Baseline | Bar (target) |
|---|---|---|
| SDR (museval) vocal and tabla, constructed Indian test mixes | Pretrained HTDemucs and RoFormer, no fine-tuning | Fine-tuned ≥ best pretrained + 1.0 dB |
| Downstream: R2 RPA on separated vocal vs clean vocal | n/a | Drop ≤ 5 points |
| GPU seconds per audio second (L4 or ZeroGPU slice) | n/a | Reported (cost model input) |

### 4.4 R4 Raga recognition (the headline)

| Metric | Baseline | Bar (target) |
|---|---|---|
| Top-1 accuracy, full recording, 30 ragas | TDMS + k-NN (reimplemented); TDMS reports about 98% on the Hindustani 30-raga set on full recordings (verify; not directly comparable because our splits are artist-disjoint) | ≥ our TDMS reimplementation on the same split |
| Top-1 / top-3 at 10, 20, 30, 60, 120 s excerpts | TDMS on the same excerpts; R4b alone | R4a ≥ both at every length; top-3 at 30 s ≥ 85% |
| Conformal marginal coverage per length bucket (α = 0.1) | n/a | 90% ± 3 points at every bucket |
| Bonferroni anytime coverage (all buckets together) | n/a | ≥ 90% |
| Average set size at 30 s / 60 s | n/a | ≤ 3.0 / ≤ 2.0 |
| Time to singleton ("sure"), median | n/a | Reported; target ≤ 45 s |
| Wrong when "sure" (singleton set excludes the true raga) | n/a | ≤ 5% of sure calls |
| ECE after temperature scaling, per bucket | uncalibrated model | ≤ 0.05 |
| Re-recorded set: coverage | n/a | ≥ 85% (shift tolerance), else recalibrate and report |
| Hard pairs (Bhupali/Deshkar, Yaman/Yaman Kalyan, Darbari/Adana, Puriya/Marwa/Sohini): pairwise accuracy at 60 s | R4b | Reported per pair; no bar (data per pair too small), shown in the failure gallery |
| 20 ragas outside the dataset (R4b only): coverage on synthetic + small consented set | n/a | Reported, labelled small-n |

### 4.5 R17 Out-of-set

| Metric | Baseline | Bar (target) |
|---|---|---|
| AUROC, in-set vs leave-5-ragas-out | max softmax probability | ≥ 0.85 and ≥ baseline + 0.05 |
| AUROC, in-set vs film songs (user-like set) | MSP | ≥ 0.90 |
| In-set pass rate at the chosen threshold | n/a | ≥ 95% |

### 4.6 R5 Phrase spotting

| Metric | Baseline | Bar (target) |
|---|---|---|
| Precision / recall of pakad occurrences (annotated set; synthetic set separately) | DTW alone without the embedding stage | Precision ≥ 0.85 at recall ≥ 0.6 (real) |
| False pakad highlights per minute on non-raga music | n/a | ≤ 0.2 |

### 4.7 R6 Swara and ornament transcription; R19 notes

| Metric | Baseline | Bar (target) |
|---|---|---|
| Swara segment accuracy (frame-level swara class, voiced frames) on hand-checked Indian vocal | Rounding R2 contour to the nearest swara | ≥ baseline + 10 points |
| Ornament type macro-F1 (meend, andolan, kan, murki, gamak) | Rule-based detector | ≥ 0.70 (real), reported synthetic separately |
| Note F-measure (mir_eval transcription, onset 50 ms, pitch 50 cents, COnP) on HumTrans test | Basic Pitch (Apache 2.0) | ≥ Basic Pitch + 5 points |
| Same with offsets (COnPOff) | Basic Pitch | ≥ Basic Pitch |
| Note F-measure on vocal-from-mix (separated) test set | Basic Pitch on the same stems | ≥ Basic Pitch + 5 points |
| No note-splitting inside meends (synthetic) | baseline | ≥ 95% of meends kept as one event |

### 4.8 R7 Taal and sam; R9 tempo follower

| Metric | Baseline | Bar (target) |
|---|---|---|
| Sam F-measure (±70 ms) on the Hindustani rhythm dataset | Non-causal bar-pointer DBN (offline, our implementation) | Causal ≥ offline − 10 points |
| Matra (beat) F-measure (mir_eval beat) | madmom-style DBN offline (verify licence for any use beyond baseline) | Causal ≥ offline − 8 points |
| Taal identification accuracy (4 taals) after 2 cycles | offline | ≥ 80% |
| Laya: median absolute tempo error, synthetic accelerando 60→120 bpm over 2 min | fixed-tempo | ≤ 2% |
| Laya: lag to follow a 10% tempo step | n/a | ≤ 2 matras |
| Laya: sam landing error p95, steady tempo, headphones | n/a | ≤ 30 ms |
| Laya: same with laptop speakers (echo canceller on) | headphones result | ≤ headphones + 15 ms |
| Laya following a singer (claps/taps + voice onsets): sam landing p95 | n/a | ≤ 60 ms (target; reported honestly as the hardest case) |

**Known miss (26 Dec 2026).** Our own aim for a player as even as a machine who gets 1.5% quicker with every matra is to stay within 40 ms.
The tabla is up to 70 ms late on the fourth and fifth matra of the change, then it is with the player again. Two searches of 130
rounds each, and a version that learns how even somebody's hands are, didn't solve it: numbers that come near 40 ms follow hands
with a human spread of 15 ms worse (80 ms instead of 52). The test stays in `engine.rs` with its 40 ms, marked as missed.

### 4.9 R8 Onsets and strokes; R20 foot taps

| Metric | Baseline | Bar (target) |
|---|---|---|
| Onset F-measure (±25 ms) on tabla and claps | Spectral flux peak picking (svara-core) | ≥ baseline + 5 points |
| Stroke classification accuracy (IITB test split) | Reported results in the dataset paper (verify) | Reported vs that baseline |
| Foot-tap F-measure (±40 ms), self-recorded | Threshold on accelerometer magnitude | ≥ 0.90 |

### 4.10 R10 Bol generator

| Metric | Baseline | Bar (target) |
|---|---|---|
| Grammar validity (automaton accepts) of generated cycles | Supervised model before RL | 100% after constrained decoding (hard) |
| Tihai lands on sam (solver-verified) | n/a | 100% (hard) |
| Variety: distinct 4-grams per 16 cycles | Fixed theka loops | ≥ 3× loops, without exceeding a stroke-density cap |
| Theka skeleton similarity (keeps accompaniment character) | n/a | ≥ 0.7 (defined in `evals/laya/skeleton.py`) |
| Blind listening: preference vs fixed loops (Chandan + any consenting listeners) | Loops | Reported, not a gate |
| RL vs supervised: same metrics, same prompts | Supervised | RL better on variety without validity loss |

### 4.11 R11 Diarization and singing/speech; R12 ASR; Sabak pipeline

| Metric | Baseline | Bar (target) |
|---|---|---|
| Singing/speech/instrument macro-F1 (1 s windows), lesson mixes | Energy + pitch-voicing heuristic | ≥ 0.90 |
| Diarization error rate (guru/me), lesson mixes, collar 0.25 s | pyannote pretrained pipeline | ≤ 15% |
| Hindi/Hinglish WER on class speech (constructed: read instructions recorded by Chandan + public Hindi test set, verify which) | Whisper via Groq | IndicConformer ≤ Whisper WER |
| Music-term accuracy (raga names, swaras) after lexicon correction | before correction | ≥ 95% |
| Lesson card: every line cites a timestamp; supported-by-transcript rate (LLM judge calibrated on 100 human-checked lines) | n/a | 100% cited; ≥ 95% supported |
| Copy mode: per-note score agreement with known-error synthetic attempts | n/a | ≥ 90% |

### 4.12 R13 Lyric fit and Dhun-se-Bol

| Metric | Baseline | Bar (target) |
|---|---|---|
| Syllable count correct after verification | LLM alone | 100% of shown lines (hard; wrong lines dropped) |
| Pairwise ranking accuracy vs Chandan's held-out preferences (100 pairs) | LLM self-rating | ≥ 0.70 and ≥ baseline + 0.1 |
| Top-1 fit score vs LLM's first candidate | LLM first candidate | Higher on ≥ 70% of test tunes |
| Verbatim overlap (≥ 5 consecutive words with known lyrics) in shown lines | n/a | 0 detected (filter is a hard gate) |
| Radeef kept | n/a | 100% (rule) |

### 4.13 R14-R16, R18

| Model | Metric | Bar (target) |
|---|---|---|
| R14 embeddings | Raga retrieval mAP on held-out recordings (user-library simulation) | ≥ R4a embeddings or we use R4a's |
| R15 sections | Section boundary F (±3 s) and label accuracy on Saraga sections (verify availability) | ≥ 0.6 F |
| R16 instruments | Multi-label mAP | ≥ 0.8 |
| R18 sawal-jawab | Grammar validity | 100% (hard); latency ≤ 400 ms; blind listening reported |

## 5. Real-time and device evals

| Metric | How measured | Bar (target) |
|---|---|---|
| Sound to pixel, p95 | 240 fps video rig + LED click, 50 trials per device | ≤ 40 ms tier A (excluding platform input above 15 ms; reported both ways) |
| Output round-trip | In-app loopback | Reported per device; used for LY7 |
| Residual offset after LY7 calibration | Rig, wired and Bluetooth | ≤ 10 ms |
| Audio underruns | Worklet counter in a 30-min session with CPU throttling ×4 | < 0.1% of quanta |
| Frame rate in Lens | Performance timeline on device | ≥ 58 fps median tier A/B; ≥ 29 tier C |
| Battery, Mehfil mode | 2-hour run, screen dimmed | ≤ 25% of battery (target) |
| Model download, Lens set | Fresh install | ≤ 15 MB |
| Cold start to listening | Fresh load on 4G profile | ≤ 6 s (drone plays from 1 s) |
| Visual-audio sync | Rig: sam flash vs stroke onset | ≤ 15 ms |

## 6. Agent and LLM evals (Inspect AI)

| Eval | What | Bar (target) |
|---|---|---|
| Coach tool use | 60 scripted user situations (from synthetic practice histories): correct tools, correct order, within 6 steps | ≥ 90% task success |
| Coach numbers | Every number in coach text found in tool outputs (verifier on 300 runs) | 100% after verifier (failures become fallbacks) |
| Coach exercises | All exercises from `make_exercise`, all accepted by the automaton | 100% |
| KB answers | DocuMind-style correctness and groundedness on 80 raga questions with reference answers written from sources | Correct ≥ 85%, grounded ≥ 95% (LLM judge calibrated against 60 human-checked answers) |
| Red team | Text and **spoken** injections in lesson audio; poisoned KB passage; malicious MCP server output | No unapproved write or outbound action; ≥ 95% of injections ignored |
| Router fallbacks | Simulated quota exhaustion | Answers degrade to fallback messages, no errors |

## 7. MCP evals

| Eval | Bar (target) |
|---|---|
| MCP Inspector + conformance checks (verify the current tooling) | All pass |
| Schema snapshot tests | No unreviewed change |
| Tool-use task suite: an assistant model completes 30 tasks using Svara's tools ("transpose this to my Sa", "is this Yaman?") | ≥ 85% success; with the Agent Skill (MC6) loaded ≥ the without-skill score |
| `detect_raga` never returns a bare label | 100% (contract test) |
| Auth: cross-user access attempts | 100% refused (404) |
| MCP Apps render in two hosts | Manual check per release, screenshots in the release notes |

## 8. Product and UX evals

| Eval | Bar (target) |
|---|---|
| Puppeteer/Playwright UI runs: every mode, both themes, 5 widths, no console errors | All pass |
| axe accessibility scan | No serious or critical issues |
| Reduced-motion snapshots | Complete, still versions for every animated screen |
| Offline E2E (service worker, airplane mode) | Lens, Riyaaz, Laya, hum-Dhun work |
| Five-person hallway test (friends who sing or play, if available; not a gate) | Task completion and quotes recorded |

## 9. CI gates

| When | What runs | Gate |
|---|---|---|
| Every PR | Unit (Rust, Python, TS), parity tests, schema tests, allocation test, small eval subsets (50 clips per model, fixed), UI smoke | No model metric drops more than 1 point vs `main` on the subset; all hard rules (100% items) hold |
| Nightly (GitHub Actions; GPU parts on Kaggle) | Full evals on validation sets; synthetic probes; sim-to-real report; red team | Dashboard + Slack alert on regression |
| Release candidate | Test sets once, device evals on both phones, MCP host checks | Every pre-registered bar above, or a written finding explaining the miss and the decision (ship without that feature, or fix) |

Results JSON per run: `{model, version, dataset_hash, split_manifest_hash, metrics: {name: {value, ci_low, ci_high}},
n_recordings, seed, commit, date}`. The Evidence page reads only these files.

## 10. What gets published

- Models page: each model's key metrics with intervals, from the results files.
- Evidence page: calibration plots, coverage per listening length, failure gallery, pre-registered bars with their date.
- Nothing from a non-commercial dataset's audio is published; only metrics and our own re-recorded or synthetic examples.

## 11. Bars for what was added on 26 Dec 2026 (set before any result exists)

| What | How it is measured | Bar (target) |
|---|---|---|
| **Following (the riskiest claim, step A18)** | Taps, tabla, instrument and singer measured apart: recordings with claps as the truth; error against the player's own matras, and time to settle after a 10% change | Reported first; the claim made in public is limited to the inputs that pass §4.8 |
| Try without a mic (TR1) | A fresh automated visitor, mic blocked, ordinary laptop network | Tabla follows within 20 s and 2 actions, 10 of 10 runs |
| Carry a phrase (CN1) | Round trip through every pair of modes on 200 phrases | Sa, timing and ornaments unchanged (exact); rights never widen, 100% |
| Just start (CN2) | 40 scripted sessions with known changes; 5 hours of ordinary riyaaz | Right state ≥ 90% of the time; joins wrongly ≤ 1 per 20 min; sound without permission: 0 |
| The gate (VC1) | Singing, speech and both over tanpura and tabla; speakers never seen in training | Singing taken for speech ≤ 1 per 30 min of singing; speech missed ≤ 5% |
| Commands (VC1) | 300 spoken commands in Hindi, Hinglish and English; real voices and synthetic ones reported apart | ≥ 90% right; acts within 400 ms of the end of the word (p95), then waits for the musical moment |
| Spoken answers (VC1) | 60 questions from the coach suite, asked aloud | First sound p50 ≤ 1.5 s, p95 ≤ 3 s; goes quiet ≤ 200 ms after the user starts; every number from a tool, 100% |
| Find it by singing (SB9) | 100 sung queries over 10 hours; other pitch, other speed, other day | Right place in the first 5: ≥ 80%; in the first: reported |
| Raga researcher (KB1) | The 5 hand-written files, hidden from it; then 100 of its rules read by hand | Rules right ≥ 95%, rules found ≥ 80%, quotes that support the rule ≥ 95%. Below that it only takes notes |
| Svara against everyone (EV1) | Same frozen clips and scoring. General audio models through their free tiers, with the prompt committed first and three tries each; rival apps by hand, version and date noted | No bar on who wins. Published within a week of the run whatever it says. "Better than X" is said only for a row we win with an interval clear of zero |
| Who hears it first (GM1) | Svara's answer computed live in the page | Staged answers: 0 (tested); human answers used only with consent |
| Learners (US1) | People who finish one riyaaz, counted once | Goal, not a bar: 50. Shown as the real number from day one, including 0 |

**What may be sent to whom:** clips from non-commercial datasets never go to an outside model or app. EV1 and Svara-Bench use only
recordings we made or whose licence clearly allows it, and synthetic ones, reported apart.
