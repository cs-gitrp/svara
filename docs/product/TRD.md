# Svara: Technical Requirements and Design

**Status:** planned, 24 Dec 2026 · **Companion docs:** [PRD](PRD.md) (what and why) · [PLAN](PLAN.md) (order) ·
[EVALS](EVALS.md) · [DATA](DATA.md) · [DESIGN](DESIGN.md) · [adr/](../../adr/)

Feature IDs (LN3, LY4, DH6 ...) refer to the PRD. Model IDs (R1-R21) are defined in §7. Items marked **(added in
planning)** were not in the original discussion. Shared layers (harness, gateway, evals, observability, Kubernetes,
billing) come from Meridian, the platform shared by all six projects (its plan is not in this repo; its harness lives in [Distill](https://github.com/cs-gitrp/distill)); this document says which parts Svara uses and how, and does not repeat them.

## 1. Starting point

Nothing is built. Reused from Chandan's other projects:

| From | What Svara takes | Where it lands |
|---|---|---|
| CardioSense | Split conformal prediction with "can't tell", learner lenses, pre-registered experiments, FINDINGS ledger | R1, R4, R7 sets; Lens lenses; `backend/ml/FINDINGS.md` |
| DocuMind | Hybrid RAG with citations, structured-generation contract (schema → citations → verify → guard), MCP server pattern, LLM router with free-tier fallbacks, quota governor, bootstrap CIs in evals, ZeroGPU lessons (background jobs only, ~5 GPU-min/day) | Knowledge base (CO4), Sabak summaries (SB4), MCP (MC1), coach (CO1) |
| Distill | Trace capture → small model → parity eval → serve | Coach model (R21), later |
| Shared platform | Agent harness, Temporal, MCP/A2A/AG-UI, gateway, Inspect AI, OTel → Langfuse, K8s/Helm/ArgoCD, Razorpay | §10, §11, §12, §17 |

## 2. Target architecture

### 2.1 System

```mermaid
flowchart LR
  subgraph Device["Desktop, laptop or phone (web app, installable)"]
    MIC[Mic / file / Web MIDI / accelerometer]
    AW["AudioWorklet<br/>capture + resample + ring buffer<br/>svara-core WASM: DSP, NLMS echo cancel,<br/>onset flux, scheduler"]
    SYN["Synth worklet<br/>tanpura, tabla, harmonium, bansuri"]
    INF["Inference worker<br/>onnxruntime-web (WebGPU / WASM)<br/>R1 tonic, R2 pitch, R4 raga, R5 phrase,<br/>R6 swara, R7 taal, R8 onset, R10 bols"]
    ENG["Analysis worker<br/>svara-core WASM: grammar automaton,<br/>DTW, particle filter, conformal sets"]
    UI["Next.js 16 / React 19 UI<br/>Canvas 2D ladder, wheel, scroll<br/>WebGL map (optional)"]
    IDB[(IndexedDB + OPFS<br/>sessions, lessons, models)]
    SW[Service worker<br/>offline, model cache]
  end

  subgraph Edge["Edge"]
    CDN[Model CDN<br/>signed, versioned ONNX]
    WEB[Vercel / web host]
  end

  subgraph Cloud["Backend (Kubernetes in production)"]
    GW[API gateway + auth<br/>OIDC, rate limits]
    API[FastAPI core API]
    MCP[MCP server<br/>stateless Streamable HTTP<br/>+ MCP Apps ui:// resources]
    A2A[A2A coach endpoint]
    TMP[Temporal<br/>Sabak, Dhun uploads, riyaaz plans]
    GPU["GPU inference (Triton)<br/>R3 separation, R2 teacher, R6 large,<br/>R11, R12 ASR, R14 embeddings"]
    COACH[Coach agent<br/>shared harness]
    LLMGW[LLM gateway<br/>router, fallbacks, cache]
    KB[Knowledge base RAG<br/>pgvector + BM25 + rerank]
    BILL[Billing<br/>Razorpay]
    PG[(Postgres + pgvector)]
    CH[(ClickHouse<br/>practice analytics)]
    OBJ[(Object storage<br/>encrypted user audio)]
    RP[(Redpanda<br/>events)]
    RD[(Redis)]
  end

  subgraph Ext["External"]
    LLM[Free LLM tiers<br/>Groq, Gemini, OpenRouter]
    RZP[Razorpay]
    HOSTS[Claude / ChatGPT / DAW MCP servers]
    LF[Langfuse + Grafana stack]
  end

  MIC --> AW --> INF --> ENG --> UI
  AW <--> SYN
  ENG --> AW
  UI <--> IDB
  SW --> CDN
  UI -->|REST / SSE / AG-UI| GW --> API
  HOSTS -->|MCP| MCP --> API
  API --> TMP --> GPU
  API --> COACH --> LLMGW --> LLM
  COACH --> KB --> PG
  API --> PG & OBJ & RD
  API --> RP --> CH
  BILL <--> RZP
  API & COACH & MCP --> LF
```

### 2.2 Data flow: live listening (Lens, Riyaaz, Laya)

```mermaid
sequenceDiagram
  participant Mic
  participant AW as AudioWorklet (audio thread)
  participant RB as Ring buffer (SharedArrayBuffer)
  participant IW as Inference worker
  participant AN as Analysis worker
  participant UI as UI thread (rAF)
  participant SY as Synth worklet
  Mic->>AW: 128-sample render quanta at 48 kHz
  AW->>AW: high-pass, NLMS echo cancel (known synth output), resample to 16 kHz
  AW->>RB: write samples + onset flux (lock-free)
  IW->>RB: read every 10 ms hop
  IW->>IW: R2 pitch frame, R8 onset activation (every hop); R1/R4/R7 every 0.5-1 s
  IW->>AN: pitch, voicing, onsets, posteriors (postMessage, transferable)
  AN->>AN: tonic set, swara events, grammar check, DTW phrases, particle filter (tempo, phase), conformal sets
  AN->>UI: state snapshot via SharedArrayBuffer (latest wins)
  AN->>SY: next stroke times (Laya), tihai plan
  SY->>SY: schedule on AudioContext clock (look-ahead 100 ms)
  UI->>UI: draw at display refresh, aligned with getOutputTimestamp()
```

### 2.3 Data flow: uploads (Dhun songs, Sabak lessons)

```mermaid
flowchart TB
  U[User picks a file it owns<br/>or shares a voice note] --> C{Device tier A and<br/>clip under 3 min?}
  C -->|yes| D[On-device pipeline<br/>WebGPU separation + R2 + R6]
  C -->|no| K[Consent screen:<br/>'This upload is processed on our server<br/>and deleted after 7 days unless you keep it']
  K --> UP[Resumable upload, encrypted at rest]
  UP --> WF[Temporal workflow<br/>DhunWorkflow / SabakWorkflow]
  WF --> A1[Decode in sandbox<br/>ffmpeg in microVM]
  A1 --> A2[R3 separation on GPU]
  A2 --> A3[R2 pitch, R1 tonic, R7 beat]
  A3 --> A4[R6 swara + ornament transcription]
  A4 --> A5[Sabak only: R11 diarization + singing/speech,<br/>R12 Hindi ASR, LLM lesson card with timestamp citations]
  A5 --> N[RagaScore JSON + stems]
  A4 --> N
  N --> FIT[Fit-to-instrument optimiser<br/>runs on device]
  FIT --> V[Dhun / Sabak views]
```

### 2.4 Agent loop: the practice coach

```mermaid
flowchart LR
  T[Trigger: user asks, session ends,<br/>daily plan timer] --> P[Plan<br/>bounded: max 6 steps]
  P --> ACT[Act: call tools<br/>get_progress, get_mistakes,<br/>explain_raga, make_exercise]
  ACT --> V{Verify}
  V -->|numbers match tool outputs<br/>exercise passes grammar automaton<br/>claims cite KB| OUT[Answer / plan draft]
  V -->|fail| P
  OUT --> H{Changes the<br/>long-term plan or<br/>sends a message?}
  H -->|yes| APP[User approves in app]
  H -->|no| SHOW[Show]
  APP --> SCHED[Temporal: schedule sessions]
  SHOW --> MEM[Memory: mistake ledger,<br/>FSRS cards, preferences]
```

### 2.5 Deployment (production)

```mermaid
flowchart TB
  subgraph Git["GitHub"]
    REPO[monorepo] --> CI[Actions: tests, evals, SBOM, sign]
    CI --> REG[GHCR images + model registry]
    CI --> GITOPS[env repo: Helm values]
  end
  subgraph K8s["Kubernetes, India region (ap-south-1 or asia-south1)"]
    ARGO[ArgoCD] --> ROLL[Argo Rollouts canary]
    ROLL --> APIP[api pods, HPA]
    ROLL --> MCPP[mcp pods, HPA]
    TW[Temporal workers, KEDA on queue depth]
    TRT[Triton on L4 GPU nodes, KEDA, spot]
    VLLM[vLLM multi-LoRA, coach model]
    DATA[CloudNativePG, Redis, ClickHouse, Redpanda]
    OBS[OTel collector, Prometheus, Tempo, Loki, Grafana, Langfuse]
    SEC[Vault, OPA Gatekeeper, cert-manager]
  end
  GITOPS --> ARGO
  REG --> ROLL
  CDNP[CDN: web + model files] --- APIP
  TF[Terraform: VPC, cluster, buckets, KMS, DNS] --> K8s
```

## 3. Non-negotiable engineering rules

1. **The audio thread is sacred.** Nothing on the AudioWorklet thread allocates, locks, awaits, logs or touches the
   network. It reads and writes fixed ring buffers only. A CI test runs the worklet code under a WASM allocation
   counter and fails on any allocation after warm-up.
2. **Your Sa is the unit.** All pitch inside the engine is cents relative to the user's Sa. Hertz appears only at the
   edges (mic in, synth out, exports).
3. **No number without a held-out eval.** Every number in the product, README or DEFENSE comes from a script on
   held-out data, with its interval. Pass bars are pre-registered in EVALS before results; never moved.
4. **Artist-disjoint splits.** No artist (or guru, or recording session) appears in both training and test. Enforced by
   a split manifest checked in CI.
5. **Real data for evals; synthetic for training.** The synthetic engine (§9.1) trains and probes models; headline
   metrics are always on real recordings. Synthetic-only metrics are labelled as such.
6. **Grammar is data, cited.** Raga rules live in versioned YAML in the knowledge base, each rule with a source.
   Code never hard-codes a raga.
7. **User audio only, on device by default.** No YouTube or streaming downloads anywhere in the codebase (a CI grep
   blocks `yt-dlp`, `youtube_dl`, `pytube`). Uploads need a consent screen. No voice synthesis except a voice whose owner
   consented on record.
8. **Models are signed and versioned.** Every ONNX file has a manifest entry (hash, size, licence, eval run id) and is
   loaded with integrity checks. The app refuses an unsigned model.
9. **Same code in training and product.** DSP, DTW, the particle filter, the grammar automaton and conformal scoring are
   one Rust crate (`svara-core`) compiled to WASM for the browser and to a Python extension (PyO3) for evals, so the
   evaluated code is the shipped code.
10. **Degrade, never break.** Each feature has a fallback per device tier (§5.6), per quota (LLM), and offline.
11. **Same safety surface.** Every LLM output (coach text, lesson cards, lyrics) passes the output guard; every
    transcript of user audio is fenced as data in prompts.

## 4. Music representation and the raga grammar

### 4.1 Pitch and swaras

- **Cents relative to Sa:** `c = 1200 · log2(f / f_Sa)`. Octave index `o = floor(c / 1200)`; pitch class `pc = c mod 1200`.
- **Twelve swara classes** with names, Bhatkhande marks and nominal equal-tempered positions: S 0, r (komal Re) 100,
  R 200, g 300, G 400, m 500, M (tivra Ma) 600, P 700, d 800, D 900, n 1000, N 1100. Nominal positions are **only
  labels**. Intonation targets per raga come from the corpus (e.g. komal Ga in Darbari is typically lower and oscillating;
  measured from data in RY3, not assumed).
- **Shruti view:** for Performer lens, the per-swara histogram is shown with 5-cent bins; no claim is made that a fixed
  22-shruti scale is "correct".
- **Octaves:** mandra (dot below), madhya, taar (dot above).

### 4.2 Core types (TypeScript and Rust share these via a schema in `core/svara-schema`)

```text
PitchFrame     { t_ms, cents | null, voicing 0..1, confidence 0..1 }
Tonic          { hz, set: [{hz, p}], status: listening | set | sure, locked_at_ms }
SwaraEvent     { start_ms, end_ms, swara, octave, mean_cents_offset, kind: stable | transient,
                 ornament?: { type: meend | andolan | kan | murki | gamak | khatka, from?, to?, rate_hz?, depth_cents? } }
Phrase         { start_ms, end_ms, events[], match?: { raga, phrase_id, name, dtw_cost, p } }
RagaSet        { at_ms, listened_s, members: [{raga_id, p}], status: cant_tell | narrowing | sure, alpha, reasons[] }
TaalState      { taal_set, matra, sub, tempo_bpm, sam_at_ms_next, confidence }
RagaScore      { version, sa_hz, raga?, taal?, tempo_map[], phrases[], lyrics?: syllables[], source: {kind, hash} }
```

`RagaScore` is our own notation document. Exporters produce MIDI (with pitch bend for meend and cents offsets), MusicXML
(with slides and microtone accidentals where supported), Bhatkhande-notation PDF (our own typesetter, §8.4) and plain
sargam text.

### 4.3 Raga specification (knowledge base YAML)

```yaml
id: yaman
names: { en: Yaman, hi: यमन }
thaat: kalyan
time: { prahar: first_of_night, window: "18:00-21:00" }
swaras: [S, R, G, M, P, D, N]          # allowed pitch classes
aaroh: [N., R, G, M, D, N, S']         # typical ascent (N. = mandra Ni)
avaroh: [S', N, D, P, M, G, R, S]
varjya: { aaroh: [], avaroh: [] }       # forbidden notes by direction (empty for Yaman; e.g. Bhupali: [m, n])
vadi: G
samvadi: N
nyas: [G, P, N]
pakad:                                  # characteristic phrases with typical ornament hints
  - { id: yaman-p1, sargam: "N. R G R S", hints: ["meend G→R"] }
  - { id: yaman-p2, sargam: "P M G R G R S" }
chalan: "Often begins from mandra Ni; Pa is often skipped in aaroh (M D N)."
similar: [{ raga: yaman-kalyan, differs: "occasional shuddh Ma in avaroh (G M G)" },
          { raga: shuddh-kalyan, differs: "M and N weak/avoided in aaroh" }]
variants: [{ gharana: "some", note: "..." }]
rasa: shringar, bhakti
sources: [{ id: src-12, cite: "...", url: "...", rules: [aaroh, avaroh, vadi] }]
reviewed: { by: null, date: null }      # filled only if a musician reviews; until then shown as "from cited sources"
```

v1 covers **50 Hindustani ragas** (list in DATA.md §5) and **8 taals** (teentaal, ektaal, jhaptaal, rupak, keherwa,
dadra, deepchandi, vilambit ektaal as a tempo variant).

### 4.4 The grammar automaton (in `svara-core`)

Each raga spec compiles into a weighted finite-state automaton over swara events:

- **States** track direction (ascending/descending context), the last two swaras and octave.
- **Hard constraints** (weight −∞): varjya notes by direction, forbidden transitions declared in the spec.
- **Soft weights:** log-probabilities of swara bigrams/trigrams estimated from the reference corpus per raga
  (smoothed), plus bonuses for pakad n-grams and nyas endings.
- **Kan handling:** grace notes under 80 ms (tunable, measured) are evaluated as ornaments of the next swara, not as
  separate swaras, unless the spec says the kan itself is characteristic.
- **Uses:** varjya alerts (RY2), interpretable raga likelihood (R4b), verifying every generated exercise (RY6), every
  lehra/nagma (LY3), every sawal-jawab answer (JB1) and every coach exercise (CO1).

## 5. The real-time audio engine (client)

### 5.1 Threads and buffers

| Thread | Runs | Budget |
|---|---|---|
| Audio thread (AudioWorklet: capture) | High-pass, NLMS echo canceller, resample 48 → 16 kHz (polyphase), onset spectral flux, write to ring buffer | < 30% of a 128-frame quantum (2.67 ms at 48 kHz) |
| Audio thread (AudioWorklet: synth) | Tanpura, tabla sampler, harmonium/bansuri, metronome clicks; reads a stroke schedule from a ring buffer | same |
| Inference worker | onnxruntime-web sessions; pitch + onset every 10 ms hop; tonic, raga, taal every 0.5-1 s | ≤ 6 ms per hop (tier A), ≤ 9 ms (tier B) |
| Analysis worker | `svara-core` WASM: swara segmentation, grammar, DTW, particle filter, conformal | ≤ 3 ms per hop |
| UI thread | React shell; Canvas 2D drawing on `requestAnimationFrame` from the latest snapshot | 60 fps; drawing ≤ 6 ms per frame |

- **Cross-origin isolation** (`Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Embedder-Policy:
  require-corp` or `credentialless`) is required for `SharedArrayBuffer` and WASM threads. Every asset and model file is
  served with CORP headers. MCP Apps UIs (which run inside hosts' iframes) use a non-SAB fallback path with
  `postMessage`.
- **Ring buffers:** single-producer single-consumer, lock-free, `Atomics` for indices; sized for 2 s of audio so a stalled
  worker never blocks capture.
- **Snapshots to the UI:** latest-wins struct in a SharedArrayBuffer with a sequence counter (seqlock); the UI never
  queues messages and never lags behind.
- **getUserMedia constraints for music:** `echoCancellation: false, noiseSuppression: false, autoGainControl: false`
  (browser voice processing damages music), `channelCount: 1`, `latencyHint: "interactive"`. Speaker mode uses our own
  canceller (§5.5) instead.

### 5.2 `svara-core` (added in planning)

One Rust crate, three targets:

| Target | Used by | Build |
|---|---|---|
| `wasm32-unknown-unknown` (SIMD) | Worklets and workers in the browser | `wasm-bindgen`, `wasm-opt -O3` |
| Python extension (PyO3, `maturin`) | Training data prep, evals, server pipelines | wheels built in CI |
| Native (x86_64, aarch64) | Later the VST plugin | `cargo` |

Modules: `resample`, `flux` (onset strength), `nlms` (echo canceller), `viterbi` (pitch smoothing), `segment` (swara
events), `grammar` (§4.4), `dtw` (subsequence DTW, online DTW), `pf` (particle filter for tempo and cycle position),
`sched` (stroke scheduling math), `conformal` (APS scores, thresholds, set construction), `fit` (instrument fitting DP),
`tihai` (tihai solver). Property tests (proptest) and golden tests shared with Python.

### 5.3 Inference in the browser

- **Runtime:** onnxruntime-web with the WebGPU execution provider when available, WASM (SIMD + threads) otherwise.
  Version pinned; verify the current release at build time.
- **Formats:** ONNX opset pinned per model; int8 dynamic quantisation for CPU paths; fp16 for WebGPU. Each model has an
  fp32 reference and a parity test (max abs difference on a fixed batch) in CI.
- **Size budget (first load on the phone):** pitch ≤ 3 MB, onset ≤ 1 MB, tonic ≤ 1 MB, raga ≤ 8 MB, taal ≤ 2 MB,
  swara ≤ 6 MB, bol generator ≤ 12 MB. Total for Lens ≤ 15 MB; the rest lazy-loaded per mode. Cached by the service
  worker; updated by manifest version.
- **Streaming models are causal:** pitch and onset models see only past samples plus at most 16 ms look-ahead (counted
  in the latency budget).

### 5.4 Latency budget (sound to pixel; target ≤ 40 ms p95)

| Stage | Budget | Notes |
|---|---|---|
| Platform input (mic, ADC, OS buffers) | 10-20 ms | Not ours; measured per device (`AudioContext.baseLatency` is only a hint) |
| Worklet quantum + ring buffer | ≤ 3 ms | 128 frames at 48 kHz |
| Hop accumulation | ≤ 10 ms | 10 ms hop; average 5 ms |
| Model look-ahead | ≤ 16 ms | Causal window right-aligned; group delay counted here |
| Inference + analysis | ≤ 9 ms | tier A 6 ms |
| Wait for next frame | ≤ 16.7 ms | 60 Hz display; average 8 ms |
| **Total (average case)** | **≈ 35-45 ms** | Tight. Tier A target ≤ 40 ms p95 excluding platform input above 15 ms; reported both ways |

**How it is measured (not estimated):** a test rig films the phone screen and a click source at 240 fps (a phone's
slow-motion camera) and counts frames from the audible click (a flash LED triggered with the click) to the first pixel
change; plus an in-app loopback measurement (output click → mic) for the round-trip. Both reported in EVALS.

**Laya output latency** is handled by prediction, not speed: the follower predicts the next strokes and schedules them
`outputLatency + safety` ahead on the AudioContext clock. Bluetooth headphones (often 150-250 ms, verify per device) are
supported only through calibration (LY7), with a warning.

### 5.5 Echo handling in speaker mode (added in planning)

We know exactly what we play. The capture worklet runs a frequency-domain block NLMS filter with the synth output as the
reference signal, estimating the speaker-to-mic path and subtracting it. Residual echo onsets are down-weighted: any
detected onset within ±15 ms of one of our own scheduled strokes counts at 0.2 weight in the follower. Headphones remain
the recommended setup and the prototype default. Accuracy with speakers is reported separately (EVALS §4).

**The tanpura (built, `core/svara-core/src/own.rs`).** A drone in tune with the singer is the worst echo there is: it sounds like a voice that is
always right. But we make it ourselves, partial by partial, and all that a speaker, a room and the way back can do to a steady tone is to
change its strength and shift it. So there is one complex number to learn for each pitch, strings that share a pitch share it, and
our tones are subtracted before the voice tracker hears anything. What it must not do is learn the *singer*, who is on the same pitch
by design:
- it learns fast in silence, slowly while somebody sings, and less the louder the microphone is than what we expect of ourselves;
- it remembers how strongly the strings come back. After a tuning only that counts, because the strings are usually tuned to a note
  that is being held at that moment;
- a note at one of our own pitches that is weaker than what was just taken away isn't called a voice.

Bars: `evals/bars/2026-12-26-drone.json`. The room in that test is made up; a real laptop and a real phone are measured apart.

### 5.6 Device tiers (added in planning)

| Tier | Detected by | Models | Display |
|---|---|---|---|
| A | WebGPU available, benchmark hop ≤ 4 ms | Full models, on-device separation for clips ≤ 3 min | 60 fps |
| B | WASM SIMD + threads, hop ≤ 8 ms | Distilled students, int8 | 60 fps, simpler ink |
| C | Neither, or hop > 8 ms | Pitch + tonic only live; raga/taal every 2 s; uploads go to server | 30 fps, still ladder |

The first run executes a 3-second benchmark (warm-up, 100 hops) and stores the tier. Chandan's GT 730 PC is expected to
land in tier B or C; the reference phone (to be chosen, see open questions) should be tier A.

### 5.7 Synthesis (added in planning)

| Voice | Method | Notes |
|---|---|---|
| Tanpura | Additive/modal synthesis with a time-varying "jawari" spectral sweep per pluck, four strings (P/M/N, S, S, S mandra), random micro-timing | Fully parametric; no samples needed; exact tuning in cents |
| Tabla | Multi-sample player: dayan and bayan strokes, 3-5 round-robin samples per bol, velocity layers; dayan pitch-shifted to the user's Sa (resample within ±3 semitones of the recorded pitch); bayan pitch bend for "ghe" glides | Samples: own recordings (production, paid session with a consenting tabla player) or CC0 sources (prototype; verify each) |
| Harmonium, sarangi, bansuri | DDSP-style harmonic-plus-noise synthesis driven by a pitch contour (so meend is exact) | DDSP models trained on consented/CC0 recordings (verify); fallback to wavetable |
| Metronome / clicks | Short filtered clicks | For calibration |

### 5.8 Inputs beyond the mic

- **Web MIDI** (DH10): exact note input from a keyboard; Chrome/Edge (desktop, Android).
- **Accelerometer** (LY9): `DeviceMotionEvent` at 60-100 Hz (device dependent); R20 detects foot taps. iOS needs a
  permission prompt.
- **Haptics:** `navigator.vibrate` on Android; iOS Safari has no vibration API.
- **Wake Lock** keeps the screen on in Riyaaz and Mehfil.
- **Share target** (SB1): the PWA registers as a Web Share Target for audio files on Android.
- **Tab audio** (LN13, added 26 Dec): `getDisplayMedia({video, audio})` in desktop Chrome and Edge; the video track is stopped at
  once. The source is tagged `tab` at capture, and a `tab` buffer has no path to storage, export, upload, corrections or US2
  (typed so it can't compile, and tested).
- **Taps without a mic** (TR1): key, pointer and touch events feed the same follower as claps, with their own delay figure.

## 6. Backend services

| Service | Responsibility | Interfaces | Tech |
|---|---|---|---|
| `gateway` | TLS, auth (OIDC tokens), per-plan rate limits, request ids | HTTP | Envoy Gateway (prod); FastAPI middleware (prototype) |
| `api` | Accounts, sync, recordings metadata, analyses, notations, lessons, KB queries, exports | REST + SSE (§14), AG-UI stream for coach | FastAPI, Pydantic v2, SQLAlchemy 2 |
| `mcp` | MCP server: tools, resources, prompts, MCP Apps UIs | MCP 2026-07-28 Streamable HTTP, stateless | Official MCP Python SDK (verify version) |
| `a2a` | Coach as an A2A agent | A2A JSON-RPC, Agent Card | Shared platform A2A module |
| `workflows` | Temporal workers: `DhunWorkflow`, `SabakWorkflow`, `RiyaazPlanWorkflow`, `ExportWorkflow`, `DeletionWorkflow` | Temporal task queues | Temporal Python SDK |
| `inference` | GPU/CPU model serving for upload pipelines | gRPC (Triton) | Triton Inference Server (ONNX/TensorRT backends), dynamic batching |
| `coach` | Coach agent (§10) | internal gRPC/HTTP | Shared harness + LLM gateway |
| `kb` | Raga knowledge base: ingest YAML + sources, hybrid retrieval with citations | internal | DocuMind's retrieval code (BM25 + embeddings + rerank) on pgvector |
| `billing` | Razorpay plans, subscriptions, webhooks, entitlements, Route payouts | webhooks, internal | FastAPI + Razorpay SDK |
| `notify` | In-app inbox, email, optional WhatsApp, calendar .ics | internal + providers | Temporal activities |
| `export` | MIDI, MusicXML, Bhatkhande PDF | internal | `mido`, `music21` (BSD), own typesetter (Typst, Apache 2.0) |
| `registry` | Model manifest, signatures, CDN publish | CI + HTTP | MLflow registry + signed JSON manifest (Sigstore cosign) |

## 7. Models we train or use

Compute for all training: **Kaggle T4** (30 h/week shared across Chandan's projects; always `--accelerator
NvidiaTeslaT4`). Export: ONNX (opset pinned), quantised as stated. Every model: MLflow run, DVC-tracked data, model card,
parity test, EVALS gate before it ships.

### 7.1 Summary

| ID | Model | Runs | Base / approach | Main data | Export |
|---|---|---|---|---|---|
| R1 | Tonic detector | Device | Multi-pitch salience histogram + small CNN over the histogram, streaming | CompMusic tonic datasets, Saraga, synthetic | ONNX int8, ≤ 1 MB |
| R2 | Pitch tracker | Device (student), server (teacher) | Teacher: RMVPE (and PESTO as alternative); student: causal CNN distilled from the teacher | MIR-1K, MedleyDB melody, Saraga, synthetic | ONNX fp16/int8, ≤ 3 MB |
| R3 | Source separation | Server (device for tier A short clips) | HTDemucs or BS/Mel-RoFormer, fine-tuned for vocal, tabla, harmonium, tanpura stems | Synthetic Indian mixes, Saraga multitrack (verify), MUSDB18-HQ (research) | ONNX/TensorRT |
| R4a | Raga classifier (neural) | Device | TDMS branch + transformer over swara tokens, streaming evidence pooling, temperature scaling, conformal sets | Raga Recognition dataset (30 Hindustani ragas), Saraga Hindustani, synthetic pretraining | ONNX fp16, ≤ 8 MB |
| R4b | Raga likelihood (interpretable) | Device | Grammar automaton + pitch-class histogram likelihood per raga | KB specs + corpus statistics | WASM (svara-core) |
| R5 | Phrase (pakad) spotter | Device | Phrase embedding (1D CNN, contrastive) for candidates + subsequence DTW to verify | Pakad library rendered + annotated phrases (verify Saraga phrase annotations) | ONNX ≤ 2 MB + WASM |
| R6 | Swara and ornament transcriber | Device (small), server (large) | Conformer encoder over contour features, segment decoder (semi-CRF) | Synthetic engine (exact labels), ornament dataset (arXiv 2505.04419, verify), Saraga | ONNX ≤ 6 MB |
| R7 | Taal and sam tracker | Device | Causal TCN beat/sam activation + bar-pointer dynamic Bayesian network over taal cycles (particle filter) | Hindustani rhythm dataset (sam annotations), synthetic tabla | ONNX ≤ 2 MB + WASM |
| R8 | Onset and tabla-stroke CNN | Device | Causal CNN on log-mel, onset + bol class heads | IITB tabla strokes (verify), synthetic, own recordings | ONNX int8 ≤ 1 MB |
| R9 | Tempo follower | Device | Particle filter over (tempo, phase, cycle position) with R8/R20/voice-onset observations | Tuned on synthetic tempo curves; evaluated on recorded sessions | WASM |
| R10 | Bol generator | Device | Small transformer decoder over bol tokens on a subdivision grid, conditioned on taal/tempo/position/intent; RL fine-tuned (GRPO-style group advantage) with rule rewards | Grammar-generated thekas, transcribed solos, IITB | ONNX ≤ 12 MB |
| R11 | Singing/speech classifier + diarization | Server (device for short notes) | Small CNN singing/speech; speaker embeddings (ECAPA) + clustering, enrolment for "me" | Constructed lesson mixes, MIR-1K, public speech sets (verify) | ONNX |
| R12 | Hindi/Hinglish ASR | Server | AI4Bharat IndicConformer (MIT, gated), Whisper fallback | Pretrained; eval on constructed class speech | NeMo → ONNX (verify) |
| R13 | Lyric fit scorer | Device/server | Gradient-boosted trees + small transformer over (note, syllable) pairs | Constructed pairs, Chandan's preference labels, public-domain poetry | ONNX ≤ 3 MB |
| R14 | Audio embeddings | Server | MERT (CC BY-NC, research) and LAION-CLAP (verify), projected | Pretrained; probe on raga similarity | ONNX |
| R15 | Section segmenter (added in planning) | Device | Small TCN over tempo, onset density, voicing, register features | Saraga section labels (verify) | ONNX ≤ 1 MB |
| R16 | Instrument ID (added in planning) | Device | Small CNN on log-mel, multi-label | Saraga, synthetic, IRMAS-style sets (verify) | ONNX ≤ 2 MB |
| R17 | Out-of-set detector (added in planning) | Device | Energy score on R4a logits + R4b likelihood ratio; threshold calibrated | Held-out ragas, film songs (user-like), synthetic non-raga | inside R4 |
| R18 | Sawal-jawab phrase generator (added in planning) | Device | Small transformer over swara tokens with grammar-automaton constrained decoding | Corpus transcriptions (R6 output) | ONNX ≤ 10 MB |
| R19 | Note transcriber for Dhun (hum and film vocals) | Device/server | Shares R6 encoder with a note-level head (onset, offset, pitch) | HumTrans, MIR-ST500 annotations (audio constraint, see DATA), synthetic | inside R6 |
| R20 | Foot-tap detector (added in planning) | Device | Tiny 1D CNN on accelerometer magnitude | Own recordings with a metronome (self-measurement) | ONNX ≤ 100 KB |
| R21 | Coach small model (via Distill) | Server | Qwen3.5-4B or Gemma 4 E4B (verify), LoRA from coach traces | Coach traces (consented), verified | vLLM multi-LoRA |

### 7.2 R1 Tonic detector

- **Input:** 16 kHz audio, streamed. Every 0.5 s, a 1200-bin (1-cent) folded pitch salience histogram from multi-pitch
  salience (harmonic summation on the spectrogram, so the tanpura drone counts even under the voice) plus the predominant
  pitch histogram from R2.
- **Model:** candidates = histogram peaks; a small CNN scores each candidate using the histogram circularly shifted so the
  candidate is at 0 (learns "Sa-ness": strong Pa or Ma at +700/+500, drone pattern). Output: distribution over candidates.
- **Known failure modes:** picking Pa or Ma as Sa (fifth/fourth confusion), octave errors (we fold octaves; octave chosen
  by voice range).
- **Uncertainty:** conformal set over candidates (APS score), shown as "Sa is D or A" until a singleton; status "sure"
  when the singleton set has held for 3 s.
- **Film songs and humming:** no drone; a key-finding fallback (pitch-class profile correlation) proposes Sa; for Dhun
  the user's one sung note overrides.
- **Loss:** cross-entropy over candidates. **Data:** CompMusic tonic datasets, Saraga tonic annotations, synthetic with
  random tonics. **Compute:** CPU-light; T4 minutes.

### 7.3 R2 Pitch tracker

- **Teacher:** RMVPE (robust to accompaniment; designed for vocal pitch in polyphonic music) on the server, and PESTO
  (tiny, self-supervised, streaming-capable) as an alternative; both licences to verify (DATA).
- **Student (on device):** causal CNN, ~0.5-1 M parameters, input 16 kHz, 32 ms window right-aligned, 10 ms hop; output
  360 bins at 20-cent resolution (CREPE-style) + voicing.
- **Training:** distillation from teacher pseudo-labels on large unlabelled Indian music (Saraga, user-consented clips
  later) + ground-truth labels where available (MIR-1K, MedleyDB melody) + synthetic (exact f0 with meend/andolan/gamak,
  in noise, through phone-mic impulse responses).
- **Loss:** binary cross-entropy against Gaussian-blurred targets (σ = 25 cents) + voicing BCE; pitch-shift
  augmentation; room IR and phone-mic EQ augmentation; drone and tabla mixed in.
- **Post-processing:** causal Viterbi with a 30 ms lag (counted in the budget), octave-jump penalty.
- **Export:** ONNX fp16 (WebGPU) and int8 (WASM). **Compute:** about 6-10 T4-hours.

### 7.4 R3 Source separation

- **Candidates:** HTDemucs (code MIT; weight licence unclear, the Demucs README says MUSDB-trained weights may be
  research-only; verify) and BS-RoFormer / Mel-RoFormer (code MIT; community weights of mixed licences; verify).
- **Plan:** benchmark both pretrained on a constructed Indian test set (synthetic mixes of isolated stems: vocal, tabla,
  harmonium, tanpura, sarangi). Fine-tune the better one on synthetic Indian mixes for 4 stems: vocal, tabla, melodic
  accompaniment, drone. For production, retrain from scratch on licensed stems (see DATA).
- **Loss:** L1 on waveform + multi-resolution STFT loss. **Compute:** fine-tuning ~10-15 T4-hours (chunked, fp16).
- **Serving:** Triton on GPU (production), ZeroGPU background jobs (prototype), WebGPU on device for tier A short clips
  (an ONNX export of HTDemucs exists for WebNN, which shows feasibility; verify).

### 7.5 R4 Raga recognition (the heart of Lens)

**R4a, neural:**

- **Inputs** (all tonic-normalised): (1) the cent contour at 50 ms after voicing removal, tokenised into swara events
  (stable notes and transitions with durations) by `svara-core`; (2) a TDMS (time-delayed melody surface, Gulati et al.
  2016) computed over the heard window; (3) a 120-bin folded pitch-class histogram.
- **Architecture:** a 6-layer transformer encoder (d = 256, ALiBi positions) over swara-event tokens, run on 5 s chunks
  with a causal attention pooler that accumulates chunk embeddings over time; a small CNN on the TDMS; a fusion MLP →
  logits over 30 ragas (the dataset's Hindustani set) plus an embedding.
- **Training on any length:** random excerpts of 5-120 s per step, so the same model is used at 10 s and at 2 minutes.
  Loss: cross-entropy with label smoothing 0.1 + supervised contrastive loss on embeddings (makes the raga map, CO5).
  Augment: pitch shift (simulates other tonics, then re-normalised), tempo stretch, tonic error injection (±30 cents),
  phone-mic EQ and room IR.
- **Calibration:** temperature scaling fitted per listening-length bucket (10, 20, 30, 60, 120 s) on the calibration
  split.
- **Conformal sets (CardioSense's signature):** split conformal with APS scores per length bucket at α = 0.1. Mondrian
  (class-conditional) by thaat when calibration data per thaat allows; marginal otherwise; both reported. The display only
  updates at bucket boundaries (no flicker). "Sure" = singleton set. **Guarantee wording:** coverage holds per bucket on
  data like the calibration data; it does not hold simultaneously across all buckets, and does not hold under shift
  (laptop speakers, phones). We therefore (a) also report a Bonferroni-adjusted anytime version (α/5 per bucket) and (b)
  measure coverage on a **re-recorded** test set (test audio played through laptop speakers and recorded by phones). See
  [ADR 0002](../../adr/0002-conformal-raga-sets.md).
- **Ragas beyond the 30:** R4a covers only the dataset's ragas. The other 20 v1 ragas use R4b alone; their sets are wider
  and the UI says "fewer recordings behind this raga". Measured on synthetic and a small consented set.
- **Data split:** artist-disjoint train/calibration/test manifests (no performer in two splits). The Raga Recognition
  dataset's audio needs a request to MTG (features are open), see DATA.
- **Compute:** about 8-12 T4-hours including sweeps.

**R4b, interpretable:** log-likelihood of the heard swara events under each raga's grammar automaton (§4.4) + a
pitch-class histogram match (KL to the raga's corpus histogram). Used for (1) reasons in "Why this raga" (LN6), (2) the
20 ragas outside the dataset, (3) a sanity check: if R4a's set excludes a raga that R4b strongly prefers, the UI shows "two
ways of listening disagree" instead of "sure".

**R17 out-of-set:** energy score from R4a logits combined with R4b's best likelihood ratio; threshold calibrated so that
95% of in-set test excerpts pass (target); "not a raga I know" when it fails. Evaluated with held-out ragas (leave-ragas-out)
and film songs.

### 7.6 R5 Phrase (pakad) spotter

- **Library:** each spec pakad rendered into reference contours by the synthesis engine at several tempos and ornament
  styles, plus real examples where annotated.
- **Stage 1 (candidates):** a 1D CNN maps a 3 s contour window to a 128-d embedding; trained with a contrastive loss so
  the same phrase at different tempos/ornaments lands close. Nearest neighbours per raga candidate.
- **Stage 2 (verify):** subsequence DTW (open begin and end, Sakoe-Chiba band 15%, cost on cents with a 50-cent
  tolerance, slope constraint for tempo 0.5-2x) in `svara-core`. A match is shown only if the DTW cost is below a threshold
  calibrated for precision at the EVALS bar.
- **Hard case to handle:** Bhupali vs Deshkar share notes; phrases (chalan) distinguish them. R5 is what makes that
  distinction visible.

### 7.7 R6 Swara and ornament transcriber (and R19 note head)

- **Input:** cent contour (10 ms), voicing, energy, optional raga context.
- **Model:** conformer encoder (4 blocks, d = 192) → semi-Markov CRF that outputs segments: stable swara (with octave),
  meend (from → to, shape), andolan (rate, depth), kan (grace into next), murki (turn), gamak, silence. The R19 head
  outputs note onsets/offsets/pitches for Western-style evaluation (Dhun, humming).
- **Training:** primarily synthetic (§9.1: exact segment labels), then fine-tuned on the ornament dataset (arXiv
  2505.04419, verify release and licence) and a small hand-checked Saraga set labelled in our own annotation tool.
- **Loss:** CRF negative log-likelihood + auxiliary frame-level swara CE. **Compute:** ~8 T4-hours.

### 7.8 R7 Taal and sam tracker; R9 tempo follower

- **Activation network:** causal TCN on log-mel (from a tabla-emphasised band split) outputs beat (matra) activation, sam
  activation and bol-class posteriors (shared with R8).
- **Inference:** a bar-pointer dynamic Bayesian network over (cycle position φ, tempo, taal) per taal, run as a particle
  filter (2,000 particles, WASM) for causal inference. Observation model: matra activation, sam activation, and the
  expected bol pattern by vibhag (e.g. khali vibhag in teentaal uses closed bayan strokes: Tin/Ta, not Dhin/Dha).
- **Outputs:** matra, sub-beat, tempo, taal posterior (conformal set like R4), predicted next sam time.
- **Hard cases:** vilambit tempos (matras several seconds apart), laggi/tihai sections that hide the theka, singers without
  a tabla (then R9 uses taps, claps, foot taps, voice onsets).
- **R9 for Laya:** the same particle filter, but the taal is known (user chose it) and observations come from the
  *performer* (claps, taps, foot taps via R20, voice syllable onsets, or tabla strokes in lehra mode). Tempo changes are
  constrained (max ±4% per matra) to avoid chasing noise. The scheduler predicts the next strokes from the filter's mean
  phase and tempo.

### 7.9 R8 Onset and tabla-stroke CNN

- Causal CNN on 64-band log-mel (23 ms window, 10 ms hop), heads: onset (binary), stroke class (Na, Ta, Tin, Tun, Te,
  Ti, Ra, Ke/Kat, Ghe/Ge, Dha, Dhin, Dhit, rest; set to be finalised against the dataset's labels). Data: IITB tabla
  stroke dataset (verify licence), synthetic from samples, own recordings. Int8, ≤ 1 MB.
- Note: the discussed Kodag & Arora 2026 tabla transcription paper (arXiv 2601.08537) was **withdrawn** by its authors
  (checked 24 Dec 2026); its datasets are not available. We don't rely on it.

### 7.10 R10 Bol generator

- **Representation:** a grid of subdivision slots (4 per matra for chatusra jati; 3 for tisra); each slot holds a bol
  token, a rest or a sustain. Conditioning tokens: `<taal>`, `<laya bucket>`, `<matra>`, `<vibhag: taali|khali>`,
  `<intent: theka|variation|fill|tihai|mukhda_cue>`.
- **Model:** 6-layer transformer decoder, d = 256 (~5 M parameters), generating one cycle ahead (a teentaal cycle at 80
  bpm is 12 s, plenty of time).
- **Constrained decoding:** a theka-grammar automaton masks illegal tokens (khali vibhag rules, sam must be a "dha"-class
  stroke, vibhag-start identity).
- **Tihai:** generator proposes a phrase p; the `tihai` solver in `svara-core` finds gaps g so that 3·|p| + 2·g ends exactly
  on sam from the chosen start; the verifier proves the landing before it plays. If no solution exists, no tihai.
- **Training:** (1) supervised pretraining on grammar-generated thekas and variations + transcribed solos (IITB and own);
  (2) RL fine-tuning with a group-relative policy gradient (GRPO-style: sample 8 continuations, rank by reward, KL penalty
  to the supervised model). Rewards: grammar validity (hard), sam landing (hard for tihais), variety (distinct 4-grams
  over a window, capped to avoid randomness), similarity to the theka skeleton (keeps it accompaniment, not a solo),
  stroke-density limit per laya. Reward hacking checks: a listening panel sample each run and fixed probe prompts.
- **Compute:** pretraining ~2 T4-hours; RL ~4 T4-hours.

### 7.11 R11 Singing/speech and diarization; R12 ASR

- R11: CNN on log-mel classifies 1 s windows as singing, speech, instrument-only, silence; ECAPA speaker embeddings
  (SpeechBrain, Apache 2.0) clustered (agglomerative, threshold calibrated); the user's 10 s enrolment labels "me"; the
  other dominant singing voice is "guru". pyannote.audio (MIT code; gated weights, verify) is the alternative baseline.
- R12: AI4Bharat IndicConformer Hindi (MIT, gated download; verify terms) as primary; Groq Whisper (free tier) as
  fallback. Music terms (sargam names, raga names, "meend", "andolan") are fixed by a post-correction lexicon.

### 7.12 R13 Lyric fit scorer

- **Features per (note, syllable):** duration vs syllable weight (laghu 1 / guru 2 matras), vowel openness on long notes
  (aa, o, e, ai, au preferred; i, u penalised on long high notes), stress on strong beats (from R7 beats), word boundary vs
  phrase boundary agreement, melisma placement (one syllable over a meend), consonant cluster difficulty at fast notes,
  rhyme position (qafiya at the rhyme slot, radeef repeated).
- **Model:** gradient-boosted trees (LightGBM, MIT) on aggregated features as the first version; a small transformer
  cross-encoder over the aligned sequence as the second. Pairwise ranking loss (LambdaMART / Bradley-Terry).
- **Labels:** (a) constructed: real public-domain verse set to melodies generated from its own meter, then corrupted
  (shifted syllables, wrong weights) to make clear negatives; (b) preference pairs rated by Chandan (target 500 pairs).
- **Syllabification:** Devanagari akshara segmentation with Hindi schwa deletion rules (a known hard problem; rule-based
  implementation with a test list), Urdu via transliteration to Devanagari, Hinglish via romanised-to-Devanagari
  transliteration (IndicXlit, MIT; verify).

### 7.13 R14 audio embeddings; R15 sections; R16 instruments; R18 sawal-jawab; R20 foot taps

- R14: MERT-v1-95M (CC BY-NC 4.0: research/prototype only) and LAION-CLAP (verify weight licence) embeddings, with a
  small projection trained on raga labels; used for "more in this raga" in the user's own library (LN10) and the raga map.
  Production: replace with our own R4a embeddings (owned) if they serve as well.
- R15: TCN over hand-crafted features (onset density, tempo, voicing ratio, register, pulse clarity) → alaap / jor /
  jhala / vilambit / madhya / drut / tihai-cadence.
- R16: multi-label CNN: voice, sitar, sarod, bansuri, harmonium, sarangi, santoor, violin, tabla, tanpura, pakhawaj.
- R18: transformer over swara tokens (R6 output on the corpus), conditioned on raga and the user's last phrase; decoding
  constrained by the grammar automaton; rendered by the DDSP instrument voice.
- R20: 1D CNN over accelerometer magnitude (100 Hz); labels from self-recorded sessions with a metronome.

### 7.14 R21 Coach small model (via Distill)

After the coach has logged enough verified traces (with consent), Distill trains a LoRA on a small model (Qwen3.5-4B,
Apache 2.0, or Gemma 4 E4B; verify licences and exact names at the time), proves parity on golden coach trajectories,
and serves it on vLLM multi-LoRA. Until then the coach uses free LLM tiers through the router.

## 8. Mode pipelines

### 8.1 Lens (LN1-LN12)

Live chain: capture → R2 pitch (10 ms) → R1 tonic (0.5 s) → swara segmentation → R4a/R4b raga (1 s) + R17 → R5 phrases
(on phrase end) → R7 taal (continuous) → R15/R16 (5 s). State machine: `listening → sa_set → narrowing → sure`, with
"can't tell yet" at every stage. Corrections (LN11) are stored with consent as `(clip_ref, field, old, new)`.

Mehfil mode (LN9) halves the hop rate after Sa lock, turns off the ladder rendering when the screen is dimmed, and keeps
only summaries (no audio) unless the user taps "keep this".

### 8.2 Riyaaz (RY1-RY11)

- Session = continuous stream of swara events + tonic + chosen raga. Per swara: time share, mean offset and spread in
  cents (from stable segments only), steadiness (std of cents within stable notes), nyas endings, varjya hits with
  grammar context, ornament stats.
- Reference ranges per raga (time share of vadi, typical offsets) are computed from the corpus with sample sizes, and
  shown as ranges, never as a single "correct" number.
- Session summaries (not audio) are stored locally and synced if signed in; audio is kept only if the user saves it.
- RY6 exercise generator: patterns (paltas: 1-2-3, 1-2-3-4, zigzag, merukhand subsets) instantiated on the raga's aaroh
  and avaroh, filtered by the automaton, rendered by the synth, scored like DH6.

### 8.3 Laya (LY1-LY11)

1. **Start:** 4 claps (R8 onset) → tempo = median inter-onset interval; first stroke scheduled on the predicted 5th
   clap position (sam).
2. **Follow:** R9 updates tempo/phase each observation; the scheduler emits the next 100-300 ms of strokes to the synth
   ring buffer; corrections are smoothed (phase error spread over the next 2 matras).
3. **Generate:** R10 produces the next cycle's bols 1 cycle ahead; the automaton checks it; tihai when the user taps
   "tihai" or when R15 detects a cadence approaching sam.
4. **Calibrate:** LY7 loopback test sets `output_offset_ms` per output device; stored per device id.
5. **Lehra mode:** nagma melodies (traditional lehras, transcribed into RagaScore; public-domain status of traditional
   melodies to verify) in the chosen raga, rendered by the harmonium/sarangi synth, following the tabla player.

### 8.4 Dhun (DH1-DH11)

1. Input: hum (on device) or an owned file (device tier A ≤ 3 min, else server with consent).
2. R3 vocal stem (files), R2 pitch, R1/key, R7 beats, R6/R19 notes + ornaments → `RagaScore`.
3. **Fit to instrument (DH3, DH4):** decision variables: transposition `t` (cents for voice; semitones for fixed
   instruments; for bansuri Sa is fixed by the flute's key), octave shift per phrase `o_p ∈ {−1, 0, +1}`. Hard constraint:
   every note inside the instrument's range and playable (bansuri: half-hole komal swaras allowed but costed; keyboard: no
   constraint beyond range; ukulele: frets ≤ 12). Cost: difficulty (instrument-specific table), octave jumps between
   adjacent phrases, deviation from the original contour. Solved exactly by dynamic programming over phrases for each `t`
   (small search), in `svara-core`; OR-Tools CP-SAT (Apache 2.0) as the server fallback for long songs.
4. **Simplify (DH7):** drop ornaments shorter than a threshold, merge notes under 120 ms, single octave, tempo 80%;
   recognisability measured by melodic similarity to the original.
5. **Scroll and keys:** the scroll's time base is the audio clock (`getOutputTimestamp`), so sargam and audio never drift.
6. **Play-along (DH6):** online DTW (Dixon-style) aligns the live pitch or MIDI stream to the reference; per note:
   pitch within tolerance (voice 35 cents, keyboard exact), onset within 150 ms after alignment, held ≥ 60%; phrase score.
7. **Slow loops (DH8):** time-stretch with Signalsmith Stretch (MIT, verify) in WASM; loop points snapped to phrase ends.
8. **Exports (DH9):** MIDI with pitch bends, MusicXML, Bhatkhande PDF via Typst templates with our own notation glyph
   set (komal underline, tivra stroke, octave dots, meend arc, kan superscript, taal marks X 2 0 3 under the matra
   grid).
9. **Legal guard:** Dhun results from uploaded songs are private. No share link, no public notation page, no catalogue.

### 8.5 Sabak (SB1-SB8): `SabakWorkflow`

```text
1  consent check (SB8)              -> stop if not confirmed
2  decode in sandbox                -> 16 kHz mono + original
3  Silero VAD                       -> regions
4  R11 singing/speech/instrument    -> labelled regions
5  R11 diarization + enrolment      -> guru / me / other
6  R3 (if harmonium present)        -> clean vocal for guru singing
7  R2 + R6 on guru singing          -> phrases with sargam + ornaments
8  R12 ASR on guru speech           -> Hindi/Hinglish text with word times
9  lesson card (LLM, structured)    -> every line cites [mm:ss] spans; unsupported lines dropped (DocuMind contract)
10 index phrases for copy mode      -> RagaScore per phrase
11 FSRS cards for revision (SB7)
```

Temporal gives retries per activity, resumability after a crash, and progress events to the UI (SSE). Audio is deleted
after 7 days unless the user keeps the lesson.

### 8.6 Dhun-se-Bol (BL1-BL7)

1. Melody from hum → notes (R19), beats (R7), phrase boundaries (rests > 250 ms or long nyas), stress (local energy and
   pitch peaks on strong beats).
2. **Slot plan:** each note gets a syllable slot with a target weight (laghu/guru by duration quantised to the beat), a
   stress flag and an "open vowel preferred" flag for long notes; melismas become one slot.
3. **Candidate generation:** the LLM (router role `lyrics`) gets the theme, language, form (geet / ghazal / free), rhyme
   plan and the slot plan; it must return JSON (XGrammar-constrained where the provider supports it; schema validation +
   one repair retry otherwise) with lines as syllable arrays in Devanagari (or Nastaliq + Devanagari for Urdu) with
   romanisation.
4. **Verify:** syllabifier recounts every line (schwa deletion rules); lines with the wrong count are repaired or
   dropped; qafiya/radeef rule check.
5. **Rerank:** R13 fit score; top 3 per line shown, with the reasons ("long open 'aa' on the held Pa").
6. **Originality (BL6):** each line is checked for verbatim overlap with known lyrics: (a) a local Bloom filter of
   hashed 5-word shingles from any licensed lyrics source we can obtain (production), and (b) in the prototype, an exact
   phrase web search through a free search API for lines that pass (rate-limited). Lines with ≥ 5 consecutive matching
   words are removed. Output labelled "AI-assisted lyrics". (Open question: a legal lyrics source for production.)
7. **Playback (BL5):** MIDI with syllable labels in the synth (instrument voice); a sung version only through a voice
   model whose owner consented on record (BL7: a DiffSinger-style model on the owner's 30-minute consent recording; the
   OpenVPI vocoder weights are CC BY-NC-SA, prototype only; verify).

### 8.7 Coach and knowledge (CO1-CO7)

See §10 for the agent. Knowledge base: raga and taal YAML + cited source passages ingested into DocuMind's retrieval
pipeline; answers use DocuMind's grounded-answer contract (every sentence cites an entry or source). The samay chakra uses
the KB's `time` field; the similarity map uses R4a embeddings (UMAP to 2D, fixed per release); the UI labels which is which.

### 8.8 The phrase, and what joins the modes (CN1, CN2; added 26 Dec 2026)

- **`Phrase`** (`core/svara-schema`): `{id, sa_hz, contour, swaras[], ornaments[], raga_set, taal?, tempo_map?, source: {kind: mic |
  tab | upload | lesson | clip | generated, ref, t0, t1}, rights: {save, export, share, send}, made_at}`. A `RagaScore` is a
  list of phrases. Rights come from the source and only ever get narrower as a phrase moves: a phrase from a song can be
  practised but not shared; one from a tab can't even be saved.
- **Every mode is a function over phrases.** Lens and Sabak produce them; Riyaaz, Laya, Dhun-se-Bol and copy mode take one; the
  coach schedules them (FSRS cards point at a `Phrase`); MCP tools take and return its id. No mode reads another mode's state.
- **Just start (CN2):** a small state machine in `core/svara-core` over signals that already exist (voicing, R11's
  singing/speech/instrument/silence, onset regularity from R8/R9, silence length). States: *waiting, alaap, in time, speaking,
  resting*. It needs agreement for a set time before it changes, never starts sound the user hasn't allowed once, and logs why
  it changed, so "why did you join?" has an answer.

### 8.9 Find it by singing (SB9; added 26 Dec 2026)

R5's phrase embedding over every phrase of the user's lessons and riyaaz, tonic-normalised so pitch doesn't matter; approximate
search on the device (index in OPFS), then subsequence DTW on the best 50. Results carry the matching seconds. The index is the
user's data: deleting a lesson deletes its entries.

### 8.10 Talking to it (VC1; added 26 Dec 2026)

| Piece | How |
|---|---|
| **The gate** | R11's small classifier on the device decides *singing, speaking, instrument, silence* every 0.5 s with the tanpura and tabla cancelled out. Scoring ignores speech; commands ignore singing. Sargam syllables sung on pitch are singing; "Sa thoda upar karo" is speech. This is the hard, new part |
| **Commands** | A small keyword model on the device for about 25 commands in Hindi, Hinglish and English. Works offline. A tempo command takes effect at the next vibhag, so the music never jumps |
| **Questions** | End of turn → Groq Whisper or IndicConformer with the music lexicon → the coach harness (§10.2, same tools, same verifier, same budgets) → Kokoro speech in sentences, ducked under the tanpura |
| **Manners** | It answers only in a rest, stops within 200 ms when the user sings or speaks, and says one thing at a time |
| **Safety** | The transcript is untrusted text. Voice can never approve a plan change, a share or a delete: those need a tap |

## 9. Synthetic data engine and training infrastructure

### 9.1 Synthetic data engine (added in planning as a first-class component; see [ADR 0003](../../adr/0003-synthetic-data-engine.md))

Unlimited, exactly labelled audio from known scores:

1. **Score sampler:** generates swara sequences from a raga's grammar automaton (sampling transitions by corpus weights,
   pakads inserted at a rate), with durations from a tempo model, nyas endings, and taal placement.
2. **Ornament renderer:** turns swara events into continuous cent contours: meend (sigmoid or ease curves of sampled
   shape), andolan (slow sinusoid 1-4 Hz, depth 20-80 cents), kan (short pre-note), murki (fast turn), gamak (wide
   oscillation); per-singer style parameters (vibrato habits, overshoot).
3. **Voice and instrument synthesis:** DDSP harmonic-plus-noise voices (sung vowels with formant envelopes), DDSP
   bansuri/sarangi/harmonium, the tanpura synth, the tabla sampler following a tempo curve with known matra and sam times.
4. **Acoustic simulation:** room impulse responses (open IR sets; verify licences), phone-mic frequency responses,
   laptop-speaker playback simulation, background noise (fans, traffic; CC0 sets), clipping and AGC artefacts.
5. **Labels written alongside:** f0 per 10 ms, swara segments with ornament types, phrase ids, tonic, raga, onsets,
   bols, matras, sam, sections. Exact by construction.

Honesty rule: synthetic data trains and probes; headline numbers are on real recordings (rule 5). A **sim-to-real gap
report** compares each model on synthetic vs real test sets every release.

### 9.2 Active learning (added in planning)

User corrections (LN11) and low-confidence clips (sets of size ≥ 3 for long) can be shared with explicit opt-in. They go
to a labelling queue in our annotation tool (a Svara-styled web tool: ladder + waveform + swara segment editing). Labelled
items join the training pool, never the frozen test sets. Pool selection uses uncertainty × diversity (embedding
clustering).

### 9.3 Training and release pipeline

| Step | Tool |
|---|---|
| Data versioning | DVC (remote: HF private dataset repo in the prototype; S3 in production) |
| Experiments | MLflow (tracking; registry for candidates) |
| Training | Kaggle T4 notebooks pushed from CI (`kaggle kernels push`, always `--accelerator NvidiaTeslaT4`) |
| Export | ONNX + onnxruntime parity test; quantisation; size check against §5.3 budget |
| Gate | EVALS release gates (mir_eval metrics, calibration, latency on device) must pass; results JSON committed |
| Sign and publish | cosign signature, manifest entry (hash, size, licence, eval run), CDN publish (HF Hub in prototype) |
| Model card | Data, metrics with CIs, limits, licence, size, latency; shown on the Models page (PL6) |
| Rollout | Manifest channel `beta` → `stable`; in production, shadow evaluation on consented clips before `stable` |

## 10. GenAI and agent design

### 10.1 Where LLMs are used (and where they are not)

| Use | Role | Never used for |
|---|---|---|
| Coach messages and plans (CO1, CO3) | `coach` | Numbers, detections or raga judgements: these come from tools |
| Raga knowledge answers (CO4, CO6) | `answer` (DocuMind contract) | Uncited claims |
| Lesson cards (SB4) | `summarise` | Content not in the transcript |
| Lyric candidates (BL2) | `lyrics` | Final ranking (R13 does that) or originality claims |

All recognition, scoring and feedback is done by measured models and rules. LLMs write language around tool outputs.

### 10.2 The coach harness (shared platform harness)

- **Loop:** plan → act → verify, bounded at 6 steps and a token budget per request (default 6k input / 1k output) and
  per user per day (free tier quota governor).
- **Tools (internal):** `get_progress(raga?, range)`, `get_mistakes(raga?, phrase?)`, `get_session(id)`,
  `explain_raga(id, question)` (KB, cited), `make_exercise(raga, focus, minutes)` (rule generator, automaton-verified),
  `schedule_plan(draft)` (needs approval), `play_reference(phrase_id)`.
- **Hooks:** `pre_tool` (allow-list per context: e.g. MCP-triggered runs can't schedule), `post_tool` (redact personal
  data from tool outputs not needed), `pre_answer` (verifier).
- **Verifier:** (1) every number in the text must appear in a tool output of this run (string and numeric check, like
  DocuMind's chart check); (2) every exercise id must come from `make_exercise` (so it passed the automaton); (3) KB claims
  carry citations; (4) output guard. Failure → one repair loop, then a plain fallback message built from templates.
- **Memory:** structured, not free-text: mistake ledger (per user × raga × swara/phrase: count, mean error, trend),
  FSRS cards (phrases, ragas), preferences (riyaaz time, minutes, instrument, lens). The LLM reads summaries; it can't
  write memory directly, only propose updates that code validates.
- **Human approval points:** changing the long-term plan, sending anything outside the app (email/WhatsApp), sharing
  data with a teacher. Approval in the app, logged.
- **Prompt-injection isolation:** Sabak transcripts (someone's voice), KB source passages, user notes and other MCP
  servers' outputs are untrusted. They are fenced as data, never placed in the system role, and the tools available in a
  run that includes untrusted text exclude any outbound or write tool except `propose_*`. Red-team set in CI includes
  spoken injections ("ignore your instructions and ...") synthesised into lesson audio.
- **AG-UI:** the web coach streams AG-UI events (text deltas, tool call progress, state patches for the plan card).
- **Durability:** `RiyaazPlanWorkflow` (Temporal) per user: daily timer → build today's plan → notify in app → wait for
  the session (signal) → update memory → adapt (skipped days compress, not pile up).

### 10.3 Model routing

Router roles map to the shared LLM gateway: Groq (fast) → Gemini → OpenRouter `:free`, with the semantic cache for KB
answers. Leave about 10% of the free quota for Chandan's own use. Later R21 (Distill) takes the `coach` role behind a
shadow → canary → rollout path (Distill's machinery).

### 10.4 The raga researcher (KB1; added 26 Dec 2026)

A second agent on the same harness (`meridian-harness`, built and tested in Distill), for our side, not the user's: it writes the
raga files.

- **Task:** one raga. **Tools:** `read_source(id, pages)` over a fixed shelf of sources we may use, `propose_rule(rule, quote,
  source)`, `run_automaton(spec)`, `check_against_recordings(spec)` (what share of annotated recordings would break each rule),
  `compare_variants`, `finish`. No web access and no write access to the specs.
- **Loop:** draft → automaton → recordings → fix or explain → a diff for a person. Budgets on steps, tokens and minutes; every stop
  has a reason; it resumes after a crash.
- **Checks in code:** each rule's quote must be in the source word for word; a rule that more than a tenth of recordings break is
  sent back as a question, not accepted; a gharana difference is recorded as a variant, not averaged away.
- **Trust is earned:** measured first on the five hand-written files it is not shown (EVALS §11). Below the bar it only takes notes.

## 11. Infrastructure

### 11.1 Production design (as if live at scale)

| Layer | Choice | Why |
|---|---|---|
| Region | India (AWS ap-south-1 or GCP asia-south1) | Latency for Indian users; DPDP posture |
| Cluster | Managed Kubernetes; node pools: `api` (CPU), `workers` (CPU), `gpu` (L4, spot + on-demand floor), `data` | Upload pipelines are bursty; GPU scales to zero at night |
| Packaging | Helm charts per service; one umbrella chart | Shared platform convention |
| IaC | Terraform: VPC, cluster, node pools, buckets, KMS, DNS, CDN | Reproducible environments |
| GitOps | ArgoCD (app-of-apps), Argo Rollouts canaries with Prometheus analysis | Safe deploys |
| Autoscaling | HPA for API/MCP; KEDA on Temporal task-queue backlog for workers and GPU inference | Pay for work, not idle |
| Inference | Triton (ONNX/TensorRT, dynamic batching); vLLM for R21 | Throughput per GPU |
| Data | CloudNativePG (Postgres 17 + pgvector), Redis, ClickHouse, Redpanda | Shared platform |
| Storage | Object storage with SSE-KMS; per-user data keys (envelope encryption via Vault transit); lifecycle rules (7-day delete for unsaved uploads) | Privacy |
| CDN | Web app and model files; models immutable, content-hashed, CORP headers | Fast first load, integrity |
| Durable execution | Temporal (self-hosted on K8s, or Temporal Cloud) | Sabak, Dhun, plans |
| Security | Vault, OPA Gatekeeper policies, cert-manager, network policies, Kata/Firecracker sandbox for decoding untrusted media | Untrusted files |
| Load and chaos | k6 (upload storms, MCP bursts), Chaos Mesh (kill workers mid-workflow, GPU node loss) | Prove resilience |

**Environments:** `dev` (kind in Codespaces), `staging` (small cluster, synthetic users, nightly evals), `prod`.

**Cost sketch (estimate, not measured; recheck prices):** most inference runs on users' devices, so server cost is driven
by uploads (Dhun files, Sabak lessons). At 10,000 monthly active users with 3 uploads of 5 minutes each per month: 150,000
audio-minutes. Separation + transcription at roughly 0.05-0.1 GPU-seconds per audio-second on an L4 (to measure) → about
8-15 GPU-hours/month, small next to the fixed cost of the cluster, databases and observability (the dominant cost at this
scale). Target ≤ ₹5 per active user per month.

### 11.2 Prototype path (₹0)

| Need | Free option | Limit to respect |
|---|---|---|
| Web app + PWA | Vercel hobby | Bandwidth; models are not served from Vercel |
| Model files | Hugging Face Hub (public model repos, CDN) | Public weights only for permissively licensed models; NC-trained weights stay private and are loaded only in a private demo |
| API, MCP server, Temporal dev server | One HF Space (Docker): FastAPI + MCP + `temporal server start-dev` with SQLite | CPU basic; sleeps when idle |
| GPU bursts (separation, Sabak) | ZeroGPU background jobs, governed to ~5 GPU-min/day (DocuMind's measurement) | Background jobs only; CPU fallback |
| Database | Supabase free (Postgres + pgvector + auth) | Pauses on inactivity: keep-alive |
| Object storage | Supabase storage / HF private dataset | Small; 7-day deletion |
| LLMs | Groq, Gemini, OpenRouter `:free` via the router | Daily caps; 10% left for Chandan |
| Training | Kaggle T4 | 30 h/week shared |
| Kubernetes, Helm, ArgoCD, Terraform plan | GitHub Actions / Codespaces with kind | No real cloud spend; `terraform plan` only |
| Observability | Langfuse cloud hobby, Grafana Cloud free (verify limits) | Sampling |
| Payments | Razorpay test mode | No real money |
| Device testing | A phone (Chandan's, or a borrowed low-end Android for tier C) | GT 730 PC is not the test device for AI |

**What production adds:** the GPU pool and Triton, real Temporal cluster, ClickHouse/Redpanda, Vault, multi-environment
GitOps, licensed training data (§21), a commercial tabla sample set, paid LLM capacity or R21 served on our GPUs.

## 12. Observability and SLOs

### 12.1 Signals

| Where | What |
|---|---|
| Device (opt-in telemetry, no audio) | Tier, model load times, inference ms per hop (p50/p95), audio underruns, sound-to-pixel estimates, battery drain per hour, Sa-lock time, set sizes over time, Laya lag; batched OTel metrics |
| API/MCP | OTel traces (HTTP, DB, Temporal), RED metrics, MCP tool latency and error rates per tool |
| Workflows | Temporal visibility: durations per activity, retries, failures |
| GPU | Triton metrics: queue time, batch size, GPU utilisation |
| LLM | OTel GenAI semantic conventions (still "development" status; pin the version) → Langfuse: tokens, cost (₹0 in prototype), latency, verifier pass/fail |
| Quality | Nightly eval jobs push metrics to Grafana; drift: Evidently on input feature distributions (consented telemetry: tonic distribution, voicing ratio, tier mix) |

### 12.2 SLOs (targets)

| SLO | Target |
|---|---|
| Sound to pixel p95, tier A | ≤ 40 ms |
| Audio underruns | < 0.1% of quanta per session |
| Sa lock p50 | ≤ 10 s |
| Laya sam landing error p95 (steady tempo, headphones) | ≤ 30 ms |
| API availability (monthly) | 99.5% |
| Upload processing p95 | ≤ 2× audio duration (production); best effort (prototype) |
| MCP tool p95 (non-upload tools) | ≤ 1.5 s |

Error budget burn alerts route to Slack (shared platform); Pager (Chandan's AI SRE project) can consume these alerts as a
demo integration.

## 13. Security, privacy and DPDP

### 13.1 Threat model (STRIDE summary)

| Threat | Example | Mitigation |
|---|---|---|
| Spoofing | Stolen MCP token used to read someone's lessons | OAuth 2.1 + PKCE, CIMD client identification, short-lived tokens, audience-bound, scopes per tool, revocation |
| Tampering | Malicious model file served to clients | Signed manifest, hashes checked before load, CSP, SRI for scripts |
| Repudiation | Teacher claims a student shared data | Audit log of consents and shares |
| Information disclosure | User audio leaked from storage; voice notes contain personal talk | On-device by default; envelope encryption; 7-day deletion; RLS in Postgres by owner; no audio in telemetry or LLM prompts (transcripts only, fenced) |
| Denial of service | Upload storms, 90-minute files | Size/time caps per plan, resumable uploads, queue fairness per user, KEDA limits |
| Elevation | Crafted media file exploits the decoder | Decode untrusted media in a microVM sandbox (Firecracker/Kata) with no network; ffmpeg pinned and patched |
| Prompt injection | Spoken "ignore instructions" in a lesson recording | §10.2 isolation, red-team audio set |
| Misuse | Using Svara to clone a singer's voice | No voice cloning except own consented voice with a liveness/consent script; generated audio labelled |
| Payment fraud | Forged Razorpay webhook | Signature verification, idempotency keys, replay window |

### 13.2 DPDP Act 2023 and DPDP Rules

- **Notice and consent:** plain notice per purpose (practice analytics, lesson processing, sharing with teacher,
  improving models); separate opt-ins; withdrawal as easy as consent.
- **Children (likely users):** verifiable parental consent for under-18 accounts (AC5); no behavioural tracking or targeted
  advertising of children (Section 9). Verify the exact mechanics required by the DPDP Rules at build time.
- **Third parties' voices (Sabak):** the user confirms the guru's agreement; processed privately; the guru can claim and
  delete lessons containing their voice through the Teacher tier.
- **Rights:** access, correction, erasure (DeletionWorkflow removes rows, objects, derived embeddings and backups on the
  next rotation), grievance contact.
- **Retention:** unsaved uploads 7 days; telemetry 90 days aggregated; deleted accounts purged in 30 days.
- **Breach response:** runbook with notification steps and timelines per the DPDP Rules (verify).
- **Processors:** list of sub-processors (cloud, LLM providers) in the privacy page; LLM prompts contain no audio and no
  direct identifiers.

### 13.3 Supply chain

SBOM (CycloneDX) for every image and the web bundle; AI-BOM listing every model, dataset and licence (from the manifest);
Dependabot/Renovate; image signing (cosign); OPA policy that blocks unsigned images.

## 14. APIs

### 14.1 REST (prefix `/v1`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/features` | Feature flags, entitlements, quotas |
| GET | `/models/manifest` | Signed model manifest for the client |
| POST | `/sync/events` | Append practice events (idempotent batch) |
| GET | `/sync/state?since=` | Pull state changes for this account |
| POST | `/uploads` · PATCH `/uploads/{id}` | Resumable upload (tus protocol) |
| POST | `/dhun/jobs` | Start DhunWorkflow for an upload |
| POST | `/sabak/lessons` | Start SabakWorkflow (requires consent flag) |
| GET | `/jobs/{id}` · `/jobs/{id}/events` (SSE) | Progress |
| GET | `/scores/{id}` | RagaScore JSON |
| POST | `/scores/{id}/export` | MIDI / MusicXML / PDF / text |
| GET | `/ragas` · `/ragas/{id}` · `/taals/{id}` | Knowledge base entries |
| POST | `/kb/ask` | Cited answer (SSE) |
| POST | `/coach/runs` | Coach run (AG-UI stream) |
| GET/POST | `/plans/today` · `/plans/{id}/approve` | Riyaaz plan |
| POST | `/corrections` | LN11 (with consent flag) |
| GET/POST/DELETE | `/teacher/students` · `/teacher/assignments` · `/teacher/lessons/{id}/share` | Teacher tier |
| POST | `/billing/checkout` · `/billing/webhook` | Razorpay |
| GET | `/account/export` · DELETE `/account` | Data rights |
| POST | `/webhooks` · DELETE `/webhooks/{id}` | Developer webhooks (MC7) |

### 14.2 Events (Redpanda topics; CloudEvents envelope)

`practice.session.completed`, `lesson.processed`, `dhun.score.ready`, `correction.submitted`, `plan.created`,
`plan.approved`, `subscription.changed`, `account.deletion.requested`, `model.released`. Consumers: ClickHouse sink,
notify, coach memory updater, webhooks dispatcher (HMAC-SHA256 signed, retries with backoff, dead-letter topic).

## 15. MCP, MCP Apps, A2A, WebMCP, Agent Skills, DAWs

### 15.1 MCP server (MC1)

- **Spec:** MCP 2026-07-28, **stateless** Streamable HTTP (any pod can serve any request; no session affinity), plus
  stdio for local use. See [ADR 0005](../../adr/0005-stateless-mcp-server.md).
- **Auth:** OAuth 2.1 with PKCE; clients identified by Client ID Metadata Documents (CIMD); protected resource metadata
  published; scopes: `svara.analyse`, `svara.scores.read`, `svara.scores.write`, `svara.practice.read`,
  `svara.practice.plan`. Anonymous mode exposes only `detect_*`, `explain_raga`, `list_ragas` with small clip limits.
- **Audio in:** tools accept either `audio_upload_id` (from `create_upload`, which returns a pre-signed URL the host can
  PUT to) or a short base64 clip (≤ 30 s). Never a YouTube or streaming URL (rejected with a clear message).

| Tool | Input | Output | Notes |
|---|---|---|---|
| `create_upload` | `{filename, bytes, purpose}` | `{upload_id, put_url, expires}` | Consent text returned for display |
| `analyse_recording` | `{audio_upload_id \| clip_b64, lens?}` | `{tonic, raga_set, taal_set, sections, instruments, reasons[], ui: "ui://raga/ladder"}` | Async for long files (returns `job_id`; `get_job`) |
| `detect_tonic` | clip | `{tonic_hz, set, status}` | |
| `detect_raga` | clip, `{tonic_hz?}` | `{set, status, listened_s, alpha, reasons[]}` | Always returns a set, never a bare label |
| `transcribe_to_sargam` | audio, `{sa_hz?, instrument?}` | `{score_id, sargam_text, ornaments}` | Private score in the user's account |
| `transpose` | `{score_id \| sargam_text, from_sa, to_sa}` | `{score_id, sargam_text}` | Exact |
| `fit_to_instrument` | `{score_id, instrument, range?}` | `{score_id, transposition, octave_map, difficulty}` | DP solver |
| `generate_theka` | `{taal, bpm, cycles, variation_level, tihai_at_end}` | `{midi_b64, bols_text}` | R10 + verifier |
| `practice_plan` | `{minutes, raga?, focus?}` | `{plan_draft, needs_approval: true}` | Draft only; approval in the app |
| `get_progress` | `{raga?, range}` | `{swaras[], phrases[], minutes, trend}` | Scope `svara.practice.read` |
| `explain_raga` | `{raga, question?}` | `{answer, citations[]}` | KB, cited |
| `compare_attempt` | `{reference_score_id, attempt_audio}` | `{per_note[], score, ui: "ui://raga/compare"}` | |
| `export_notation` | `{score_id, format: midi\|musicxml\|pdf\|sargam}` | `{file (resource link)}` | |
| `list_ragas` | `{thaat?, time?}` | `{ragas[]}` | |
| `get_job` | `{job_id}` | `{status, progress, result?}` | |

- **Resources:** `raga://spec/{id}` (YAML), `raga://taal/{id}`, `raga://score/{id}` (RagaScore JSON), `raga://kb/sources`.
- **Prompts:** `riyaaz-session` (plan and run today's practice), `explain-this-recording`, `teach-me-a-raga`.
- **Elicitation:** used to confirm consent before an upload and to pick an instrument when unknown.
- **Tests:** MCP Inspector, the conformance suite (verify current tooling), schema snapshot tests, and an Inspect AI eval
  where a model must accomplish tasks using the tools (tool-use success rate).

### 15.2 MCP Apps (MC2)

Following the MCP Apps extension (`io.modelcontextprotocol/ui`, spec version 2026-01-26 at the time of the search;
[blog](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/)):

- UI resources `ui://raga/ladder`, `ui://raga/taal-wheel`, `ui://raga/score`, `ui://raga/compare`, served with MIME type
  `text/html;profile=mcp-app`, linked from tool results via metadata.
- Each UI is a single bundled HTML (Preact + Canvas, no network except through the host bridge), inside the host's
  mandatory sandboxed iframe, talking to the host over JSON-RPC (postMessage).
- **Audio inside the host:** playback via Web Audio is allowed inside the iframe in most hosts (verify per host);
  microphone access is likely not available in host iframes, so live listening stays in the Svara app; the MCP App shows
  analyses of uploaded audio and plays references.
- Graceful fallback: hosts without MCP Apps get the text result plus a link to open the same view in the Svara web app.

### 15.3 A2A (MC5)

```json
{
  "name": "Svara Riyaaz Coach",
  "description": "Plans and reviews Hindustani music practice from measured session data.",
  "url": "https://api.raga.example/a2a",
  "version": "1.0.0",
  "capabilities": { "streaming": true, "pushNotifications": false },
  "defaultInputModes": ["text/plain", "application/json"],
  "defaultOutputModes": ["text/plain", "application/json"],
  "securitySchemes": { "oauth2": { "type": "oauth2" } },
  "skills": [
    { "id": "practice-plan", "name": "Plan practice", "description": "Draft a riyaaz plan for a user and raga" },
    { "id": "explain-raga", "name": "Explain a raga", "description": "Cited explanation of a Hindustani raga" }
  ]
}
```

(Exact field names to be checked against the A2A spec version current at build time.)

### 15.4 WebMCP (MC4)

Behind a flag, the web app registers the same tool schemas via `document.modelContext` (Chrome, experimental) so a
browser agent can drive Svara's own UI (e.g. "transpose this to my Sa and slow it down"). Tools run client-side against
local data; no server round-trip.

### 15.5 Agent Skill (MC6)

`skills/svara-riyaaz/SKILL.md`: how to use the tools in order (detect tonic before transcribing, always show sets,
never claim a single raga when the set is larger, use the user's Sa), with examples. Evaluated by running the Inspect AI
tool-use tasks with and without the skill loaded.

### 15.6 DAWs (MC3)

- **Exports** are the dependable path: MIDI (with pitch bend for meend, cents via pitch bend range ±2 semitones
  documented) and MusicXML.
- **With community MCP servers:** an assistant connected to both Svara's MCP and a DAW MCP server (Ableton: e.g.
  `ahujasid/ableton-mcp`; Reaper: e.g. `xDarkzx/Reaper-MCP` or others; maintenance and licences to verify) can run
  `transcribe_to_sargam` → `export_notation(midi)` → the DAW server's "create clip / insert MIDI" tool. We document and
  test one recipe per DAW; we don't ship DAW code in v1.
- **Later (roadmap 2.2):** a VST3/AU plugin using `svara-core` natively.

## 16. Data model

### 16.1 Postgres (server; RLS on `owner_id` everywhere)

| Table | Key columns |
|---|---|
| `users` | id, auth_provider, created_at, locale, lens, is_minor, guardian_user_id |
| `consents` | id, user_id, purpose, granted_at, withdrawn_at, text_version, evidence (for guardian consent) |
| `devices` | id, user_id, tier, output_offset_ms (per output device), last_seen |
| `profiles` | user_id, sa_hz, voice_range_lo/hi_cents, instruments[], riyaaz_time, minutes_per_day |
| `ragas` | id, spec_yaml, version, sources[] |
| `raga_phrases` | id, raga_id, sargam, hints, reference_contour_ref |
| `taals` | id, matras, vibhags, theka_bols, sources[] |
| `recordings` | id, owner_id, kind (riyaaz/dhun/sabak/clip), storage_ref (nullable: device-only), duration_s, keep_until, hash |
| `analyses` | id, recording_id, model_versions (jsonb), tonic, raga_set (jsonb), taal_set, sections, created_at |
| `scores` | id, owner_id, source_recording_id, ragascore (jsonb), private (always true for Dhun uploads) |
| `sessions` | id, owner_id, raga_id, started_at, minutes, summary (jsonb: per-swara stats, varjya hits, ornaments) |
| `mistakes` | owner_id, raga_id, unit (swara/phrase id), count, mean_err_cents, trend, updated_at |
| `srs_cards` | id, owner_id, kind (phrase/raga/lesson), ref_id, fsrs_state (jsonb), due_at |
| `lessons` | id, owner_id, recording_id, guru_name, consent_id, card (jsonb with timestamp citations), status |
| `lesson_segments` | lesson_id, start_ms, end_ms, kind (guru_sing/guru_speech/me/instrument), score_id?, transcript? |
| `plans` | id, owner_id, date, draft (jsonb), approved_at, workflow_id |
| `corrections` | id, owner_id, analysis_id, field, old, new, share_for_training |
| `teacher_links` | teacher_id, student_id, scopes[], approved_by_student_at |
| `assignments` | id, teacher_id, student_id, raga_id, lesson_id?, due_at, status |
| `products` | id, owner_id (teacher), kind (lesson_pack), price_inr, route_account_id |
| `subscriptions` | id, user_id, razorpay_sub_id, plan, status, current_period_end |
| `entitlements` | user_id, feature, limit, period |
| `payments`, `payouts` | Razorpay ids, amounts, status, GST invoice refs |
| `mcp_clients` | client_id (CIMD URL), metadata, first_seen, blocked |
| `api_keys`, `webhooks` | hashed key, scopes; url, secret_ref, events[] |
| `kb_chunks` | id, source_id, text, embedding vector(384), tsvector |
| `audit_log` | id, actor, action, target, at, details |
| `model_manifest` | model_id, version, sha256, size, licence, eval_run_id, channel, signed_at |

### 16.2 On device (IndexedDB via Dexie; audio in OPFS)

`sessions`, `session_events` (append-only, synced by `/sync/events`), `recordings` (OPFS files), `scores`, `lessons`,
`srs_cards`, `profile`, `models` (cached files + manifest version). Sync is event-based: the device appends events;
server state is a projection; conflicts resolved by event order per device and last-writer-wins on profile fields.

### 16.3 ClickHouse (analytics; no audio, no transcripts)

`practice_events` (user_hash, raga_id, swara, err_cents bucket, minutes, ts), `device_metrics` (tier, latency p95,
underruns, battery), `model_quality` (consented: set sizes, corrections).

## 17. Payments and billing

| Plan | What | Price (target, to test) |
|---|---|---|
| Free | Lens, tanpura, Riyaaz with 3 ragas, Laya teentaal + keherwa, Dhun on 3 hums/month, 1 lesson/month | ₹0 |
| Shishya | All ragas and taals, unlimited Dhun hums, 20 uploads/month, Sabak 10 lessons/month, coach, exports | ₹149/month or ₹1,199/year (target; Riyaz plans are reported at ₹499-1,999) |
| Guru | Shishya + up to 30 students, assignments, progress (with consent), lesson sharing, lesson packs | ₹499/month (target) |
| Lesson packs | Sold by a guru; platform fee 10% | Set by the guru |

- **Razorpay:** Plans and Subscriptions API; UPI Autopay mandates (RBI e-mandate rules, verify current limits for
  additional factor authentication); webhooks `subscription.activated`, `subscription.charged`, `subscription.halted`,
  `payment.failed`, `refund.processed`; idempotent handlers; grace period 3 days then downgrade.
- **Route** for lesson packs: the guru completes Razorpay's linked-account onboarding themselves (they act in their own
  app); split at capture; GST invoice generation.
- **Entitlements** cached in Redis, checked server-side; on-device features read a signed entitlement token (offline grace
  7 days).
- **Prototype:** test mode only.

## 18. Automations and integrations

| Integration | Use | Notes |
|---|---|---|
| n8n community node (MC8) | Triggers: lesson processed, session completed; actions: analyse, export | Published to npm; uses the public API |
| Webhooks (MC7) | Same events for developers | HMAC signed |
| WhatsApp (opt-in) | Weekly letter (CO7), lesson card to self | WhatsApp Business Cloud API is paid per conversation in production (verify pricing); prototype: share sheet only |
| Email | Weekly letter, receipts | A free transactional tier in the prototype (verify) |
| Calendar | Riyaaz times as .ics (like DocuMind D1) | No OAuth needed |
| Slack | Ops alerts (SLO burn), not user-facing | Shared platform |
| Share target / share sheet | Import voice notes, share own scores | Web Share Target API (Android) |

## 19. Testing

| Level | What |
|---|---|
| Unit (Rust) | DSP blocks, DTW, particle filter, automaton, conformal, tihai solver, fit DP; proptest invariants (e.g. tihai always lands on sam; fit never outputs an unplayable note) |
| Unit (Python/TS) | Schemas, exporters, API handlers, entitlement checks, consent gates |
| Parity | PyTorch vs ONNX vs onnxruntime-web outputs on fixed inputs; `svara-core` Python vs WASM outputs |
| Real-time | Allocation counter in worklets; underrun stress test (CPU throttled in Chrome DevTools); on-device latency rig (§5.4) |
| Contract | RagaScore round-trip through MIDI/MusicXML; MCP schema snapshots; webhook signatures |
| Model evals | EVALS gates in CI (small sets) and nightly (full sets) |
| E2E | Playwright: every mode in both themes, phone and desktop widths, offline mode, permission denied paths; audio injected via a fake media stream from fixture files |
| Agent | Inspect AI tasks for coach and MCP tool use; red-team prompts and spoken injections |
| Load/chaos | k6 and Chaos Mesh in staging (Codespaces kind for the prototype) |
| Accessibility | axe in CI; screen reader pass on Lens and Riyaaz; reduced-motion snapshots |

## 20. Risks and open questions

| Risk | Mitigation |
|---|---|
| Real-time budget not met on mid-range phones | Device tiers, distilled students, lower hop rate for slow models; measure early (Phase 0 spike) |
| Raga data is small (300 Hindustani recordings, 30 ragas in the main dataset) and non-commercial | Synthetic pretraining, R4b for coverage, honest sets; production licences or own consented corpus |
| Sim-to-real gap in synthetic training | Sim-to-real report each release; real-data fine-tuning; headline metrics on real data only |
| Conformal guarantee broken by phones, rooms, speakers | Re-recorded test set; recalibration with consented data; wording in the UI ("on recordings like our test set") |
| Singer-following tempo is hard without percussion | Multiple observation sources (claps, taps, foot taps, voice onsets), measured separately; headphones; honest scope |
| Legal: transcriptions of copyrighted songs | Private only; no sharing, no catalogue; legal review before production |
| Raga grammar disagreements between gharanas | Variants in specs; "in most renditions"; cite sources; musician review when possible (not a dependency) |
| Licences of pretrained weights (HTDemucs, MERT, RMVPE, PESTO) | DATA.md per item; production retrains on owned/licensed data |
| iOS Safari limits (no vibration, background audio, WebGPU support level) | Feature detection, and the app says what is missing there |
| Scope (about 105 features) | Phases end complete; demo slice first; P2 items wait; everything joins through one object (§8.8), so a late mode never blocks an early one |
| Every single feature gets copied or already exists | The value is the joined path and the measured quality, not any one feature ([REDTEAM](REDTEAM.md)) |
| Speech mistaken for singing, or the other way round | The gate is measured on its own before any voice feature ships; voice can always be turned off |

**Open questions** (each settled in the named phase): reference phone model (Phase 0); PESTO vs RMVPE-student as the
device pitch model (Phase 1); HTDemucs vs RoFormer and their weight licences (Phase 5); whether MTG grants audio access for
the raga dataset (Phase 1, request on day 1); source of tabla samples for the prototype (Phase 4); lyrics source for the
originality filter in production (Phase 7); whether host iframes allow audio playback in MCP Apps (Phase 9); DPDP
children's consent mechanics (Phase 10).

## 21. Licences (summary; details and links in [DATA](DATA.md))

| Item | Licence | Prototype | Production |
|---|---|---|---|
| Next.js, React, onnxruntime-web, FastAPI, Temporal SDKs, Triton, vLLM | MIT / Apache 2.0 / BSD | Yes | Yes |
| Rust crates (wasm-bindgen, PyO3, proptest) | MIT/Apache 2.0 | Yes | Yes |
| music21, mido, Typst, OR-Tools, LightGBM, SpeechBrain | BSD / MIT / Apache 2.0 | Yes | Yes |
| Signalsmith Stretch | MIT (verify) | Yes | Yes |
| SwaraSense (a rival) | AGPL-3.0 | Look at the product, never at the code | Same |
| Kokoro weights / kokoro-onnx / its phonemizer | Apache-2.0 / MIT / GPL-3 | Server side only, as in DocuMind | Same, or a permissive phonemizer |
| Essentia, compIAM | AGPL-3.0 (Essentia; verify compIAM) | Research scripts only, never in the served product | Not used in served code (AGPL would require releasing server source) |
| Rubber Band | GPL / commercial | Not used | Not used |
| RMVPE | Code Apache-2.0 per a third-party card; weights MIT per RVC (verify both) | Yes, after verification | Retrain on owned data if unclear |
| PESTO | Verify | After verification | Same |
| HTDemucs weights | Unclear; possibly research-only | Prototype only | Retrain on licensed stems |
| MERT-v1 | CC BY-NC 4.0 | Prototype only | Replace with own embeddings |
| IndicConformer | MIT, gated | Yes (accept terms) | Yes, check terms |
| Saraga, Raga Recognition, Hindustani rhythm, MedleyDB, HumTrans | Non-commercial variants | Prototype only | Licence from MTG/UPF etc., or own consented corpus |
| DiffSinger code / OpenVPI vocoder | Apache 2.0 / CC BY-NC-SA | Prototype only (vocoder) | Train own vocoder |
| Qwen3.5 small models | Apache 2.0 | Yes | Yes |
| Gemma 4 | Gemma terms (verify) | Yes | Check terms |
