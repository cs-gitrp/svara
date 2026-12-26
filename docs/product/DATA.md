# Svara: Data, models and services

**Status:** planned, 24 Dec 2026. Licences were checked by web search on 24 Dec 2026 where a source is linked; everything
marked **verify** must be confirmed from the primary source (LICENSE file, dataset record) before use, and the result
written here with the date.

## 1. Rules

1. **Non-commercial data is for the prototype only.** Models trained on it are research artefacts: their weights are not
   published as commercially usable and are not used in a paid product. Production retrains on licensed or owned data.
2. **No YouTube, no streaming services.** Several music datasets distribute YouTube links instead of audio (MIR-ST500,
   DALI). We do **not** download from YouTube (TRD rule 7). Those datasets are used only if their audio can be obtained
   another legal way; otherwise only their annotations' statistics are used, or they are dropped.
3. **Request access properly.** CompMusic/MTG audio often needs a request stating research use (mtg-info@upf.edu). Send
   requests on day 1 of Phase 1; plan around a "no".
4. **Credit every source** on the Models page and in model cards.
5. **User audio is never training data by default.** Only clips the user explicitly shares (LN11, active learning), with
   a revocable consent.

## 2. Datasets

| Dataset | Link | Licence | Size | Used for | Production implication |
|---|---|---|---|---|---|
| Indian Art Music Raga Recognition Dataset | [zenodo 7278506](https://zenodo.org/records/7278506), [CompMusic page](https://compmusic.upf.edu/ar/node/328) | Features/metadata open (a CORA mirror lists CC BY 4.0; verify for the Zenodo record); audio restricted, by request | Hindustani 300 recordings / 30 ragas; Carnatic 480 / 40 (as described; verify) | R4 train, calibration, test; TDMS baseline | Audio licence from MTG/UPF, or own corpus |
| Saraga (Hindustani, Carnatic) | [mtg.github.io/saraga](https://mtg.github.io/saraga), [Zenodo 4301737](https://zenodo.org/records/4301737) | CC BY-NC-SA 4.0 for Hindustani files per [mirdata](https://mirdata.readthedocs.io/en/latest/_modules/mirdata/datasets/saraga_hindustani.html); Carnatic verify | ~108 Hindustani, ~249 Carnatic recordings (verify); tonic, raga, sections, sam, some multitrack (verify) | R1, R4, R7, R15, R16; R3 stems if multitrack | NC: licence from MTG/UPF |
| CompMusic tonic datasets | via [compmusic.upf.edu](https://compmusic.upf.edu) (verify record) | Verify | Verify | R1 | Verify |
| Hindustani Music Rhythm Dataset | [CompMusic](https://compmusic.upf.edu/hindustani-rhythm-dataset), [Zenodo 1264742](https://zenodo.org/records/1264742) | Annotations CC BY-NC-ND 4.0 (Zenodo) or CC BY-NC-SA 4.0 (mirdata): conflict, verify; audio copyrighted, research only, on request | 151 two-minute excerpts, 4 taals (verify) | R7 sam/matra eval and training | NC; own tabla corpus for production |
| Carnatic rhythm dataset (roadmap 2.0) | CompMusic (verify) | Verify | Verify | Carnatic talam | Same |
| MIR-1K | verify host | Verify | 1,000 clips, f0 labels | R2 | Verify |
| MedleyDB | [medleydb.weebly.com](https://medleydb.weebly.com) | CC BY-NC-SA 4.0 (verify); access by request | 122 multitracks (v1), 74 more (v2) | R2 melody, R3 stems | NC |
| HumTrans | [HF dataset](https://huggingface.co/datasets/dadinghh2/HumTrans), [paper](https://arxiv.org/abs/2309.09623) | CC BY-NC 4.0 (README) | ~56 h humming with notes (verify) | R19 humming | NC; own humming set for production |
| MIR-ST500 | verify | Verify; audio as YouTube links | 500 pop songs, note annotations | R19 vocal notes only if audio can be legally obtained otherwise | Likely dropped |
| DALI (lyrics alignment) | verify | Verify; YouTube links | ~5,000 songs, mostly English | Statistics of note-syllable alignment only (no audio) | Dropped for audio |
| IITB tabla strokes | [zenodo 7110248](https://zenodo.org/record/7110248) | Verify | Verify | R8 strokes | Verify |
| Kodag & Arora 2026 tabla solo data | [arXiv 2601.08537](https://arxiv.org/abs/2601.08537) | **Paper withdrawn** (v2, 31 Aug 2026); no dataset release found | n/a | Not used | n/a |
| Ornaments in vocal Indian art music | [arXiv 2505.04419](https://arxiv.org/abs/2505.04419) | Verify release and licence | Verify | R6 ornaments | Verify |
| MUSDB18-HQ | verify | Research/non-commercial | 150 songs | R3 baseline benchmarking only | Not used |
| Room impulse responses | e.g. OpenAIR (verify per IR) | Mixed CC (verify each) | n/a | Synthetic engine acoustics | Use CC0/CC BY IRs only |
| Background noise | Freesound CC0 subsets (verify each), DEMAND (verify) | CC0 / verify | n/a | Augmentation | CC0 only |
| Public Hindi speech test set for WER | e.g. AI4Bharat Kathbath (verify licence) | Verify | Verify | R12 eval | Eval only |
| Public-domain verse | Kabir, Mirabai, Tulsidas, Ghalib, Mir (texts are old; use editions on Wikisource, CC BY-SA, verify) | CC BY-SA (Wikisource) | Thousands of lines | R13 constructed pairs, syllabifier tests | Attribution and share-alike apply to the derived dataset |

### 2.1 Our own data (constructed; licences ours)

| Set | How | Size target | Use |
|---|---|---|---|
| Re-recorded test set | Play held-out test excerpts through two laptops; record with two phones in two rooms | 200 excerpts | Shift robustness (never published; inherits source licence) |
| Lesson mixes | Chandan records spoken instructions and sung phrases (his own voice); plus licensed/NC vocals for the "guru"; mixed with harmonium and room noise | 60 mixes | R11, Sabak eval |
| Foot-tap and clap sessions | Chandan with a metronome, phone on knee/floor/table | 3 hours | R20, R8 claps |
| Chandan's own riyaaz | Chandan sings scales and phrases (he loves music); labelled by the synthetic-aligned tool | 5-10 hours | R2/R6 fine-tune, demos (his consent) |
| Synthetic corpus | TRD §9.1 | Unlimited | Training, probes |
| Preference pairs | Chandan rates lyric fits (and bol variations) | 500 + 200 pairs | R13, R10 |

## 3. Model weights

| Model | Link | Licence | Size | Use | Production |
|---|---|---|---|---|---|
| RMVPE | [github Dream-High/RMVPE](https://github.com/Dream-High/RMVPE), [paper](https://arxiv.org/abs/2306.15412) | Code Apache-2.0 and RVC weights MIT per a [third-party card](https://huggingface.co/Scicom-intl/rmvpe-onnx) (verify both from the repo) | ~180 MB fp32 (verify) | R2 teacher | OK if verified; else retrain on owned data |
| PESTO | [github SonyCSLParis/pesto](https://github.com/SonyCSLParis/pesto), [paper](https://arxiv.org/abs/2309.02265) | Verify (paper is CC BY 4.0; code licence not confirmed) | Very small (verify parameter count) | R2 alternative / on-device | Verify |
| CREPE | github marl/crepe (verify) | MIT (verify) | tiny-full variants | R2 baseline | Baseline only |
| Basic Pitch | github spotify/basic-pitch (verify) | Apache-2.0 (verify) | ~small | R19 baseline | Baseline only |
| HTDemucs | [facebookresearch/demucs](https://github.com/facebookresearch/demucs), [HF adefossez/HTDemucs](https://huggingface.co/adefossez/HTDemucs) | Code MIT; **weights unclear** (README notes MUSDB research-only data; open [HF discussion](https://huggingface.co/adefossez/HTDemucs/discussions/1)) | ~80 MB per model (verify) | R3 candidate | Retrain on licensed stems |
| BS-RoFormer / Mel-RoFormer | lucidrains implementation (MIT, verify); community weights (verify each) | Mixed | Verify | R3 candidate | Retrain |
| MERT-v1-95M | [HF m-a-p/MERT-v1-95M](https://huggingface.co/m-a-p/MERT-v1-95M) | CC BY-NC 4.0 (changed from MIT in Jun 2023) | ~95 M params | R14 prototype | Replace with own embeddings |
| LAION-CLAP | github LAION-AI/CLAP (verify) | Verify (code and weights separately) | Verify | R14 alternative | Verify |
| IndicConformer (Hindi, multilingual 600M) | [GitHub AI4Bharat/IndicConformerASR](https://github.com/AI4Bharat/IndicConformerASR), [HF Hindi](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large) | MIT; gated download (accept terms) | 120 M (Hindi large) | R12 | OK; check gate terms |
| Whisper (via Groq) | Groq API | API terms; model MIT | n/a | R12 fallback | Paid tier or self-hosted |
| Silero VAD | github snakers4/silero-vad (verify) | MIT (verify) | ~2 MB | Sabak VAD | OK |
| SpeechBrain ECAPA | HF speechbrain/spkrec-ecapa-voxceleb (verify) | Apache-2.0 (verify) | ~80 MB | R11 speaker embeddings | OK (VoxCeleb data terms: verify) |
| pyannote.audio | github pyannote (verify) | Code MIT; models gated (verify) | Verify | R11 baseline | Verify |
| IndicXlit | AI4Bharat (verify) | MIT (verify) | Verify | Hinglish transliteration | OK |
| DiffSinger (OpenVPI) | github openvpi/DiffSinger | Apache-2.0 code; **OpenVPI NSF-HiFiGAN vocoder CC BY-NC-SA 4.0** | Verify | BL7 own-voice playback (prototype) | Train own vocoder |
| DDSP | github magenta/ddsp (verify) | Apache-2.0 (verify) | small | Instrument voices, synthetic engine | OK |
| Magenta RealTime 2 | [HF google/magenta-realtime-2](https://huggingface.co/google/magenta-realtime-2) | Code Apache-2.0; weights CC BY 4.0 for v1 (v2 verify) | 2.4 B | Not in the product; a comparison point only | n/a |
| Qwen3.5 small (0.8B-9B) | HF Qwen (verify exact repo) | Apache-2.0 | 4B for R21 | R21 coach | OK |
| Gemma 4 (E2B, E4B, 12B, 26B A4B, 31B) | [model card](https://ai.google.dev/gemma/docs/core/model_card_4), [HF E4B](https://huggingface.co/google/gemma-4-E4B-it) | Gemma terms (verify) | E4B | R21 alternative; on-device coach (P2) | Check terms |
| Our models R1-R20 | HF Hub `cs-hug/raga-*` (planned) | Ours; NC-trained versions marked "research only" | See TRD §5.3 budget | Product | Production versions retrained on licensed data |

## 4. Software with licence consequences

| Library | Licence | Decision |
|---|---|---|
| Essentia (+ its TensorFlow models) | AGPL-3.0 (models often CC BY-NC-SA; verify) | Research scripts and baselines only; never linked into served code |
| compIAM (MTG tools for Indian art music) | Verify (likely AGPL via Essentia) | Research baselines (TDMS, tonic, FTANet) only; cite; consider upstream contributions |
| mirdata | BSD-3 (verify) | Dataset loaders; we may contribute loaders upstream |
| mir_eval | MIT | Metrics |
| madmom | BSD code; models CC BY-NC-SA (verify) | Baseline only |
| Rubber Band | GPL / commercial | Not used |
| SoundTouch | LGPL | Not used (Signalsmith Stretch instead, MIT, verify) |
| ffmpeg | LGPL/GPL depending on build | Server decode in a sandbox with an LGPL build; browser uses WebCodecs |
| JUCE (roadmap plugin) | AGPL/commercial (verify current terms) | Decide at roadmap 2.2 |
| Typst | Apache-2.0 | PDF typesetting |
| OR-Tools | Apache-2.0 | Fit optimiser fallback |
| LightGBM | MIT | R13 v1 |

## 5. The v1 raga and taal list, and knowledge sources

**30 ragas with neural support** = the Hindustani ragas in the Raga Recognition dataset (exact list taken from its metadata
on day 1; verify). **20 more with grammar-only support (R4b)**, chosen to cover all 10 thaats and every prahar, and the
classic confusable pairs. Planned list of 50 (final list fixed in Phase 2 against the dataset):

Yaman, Yaman Kalyan, Shuddh Kalyan, Bhupali, Deshkar, Bihag, Maru Bihag, Kedar, Hamir, Kamod, Bageshri, Rageshri,
Malkauns, Chandrakauns, Darbari Kanada, Adana, Bhairav, Ahir Bhairav, Lalit, Todi (Miyan ki Todi), Gurjari Todi,
Bhairavi, Bilawal (Alhaiya), Asavari, Jaunpuri, Desi, Brindavani Sarang, Shuddh Sarang, Madhuvanti, Multani, Bhimpalasi,
Patdeep, Puriya, Marwa, Sohini, Puriya Dhanashree, Shree, Basant, Kafi, Bageshri Kanada (verify), Khamaj, Desh,
Tilak Kamod, Jhinjhoti, Durga, Hamsadhwani, Jog, Kalavati, Miyan ki Malhar, Megh.

**Taals:** teentaal (16), ektaal (12), jhaptaal (10), rupak (7), keherwa (8), dadra (6), deepchandi (14), and vilambit
ektaal as a tempo variant.

**Knowledge sources** (every rule in a spec cites one; paraphrased, not copied):

| Source | Licence | Use |
|---|---|---|
| Bhatkhande's Kramik Pustak Malika and Hindustani Sangeet Paddhati (original editions; public-domain status of specific editions to verify) | Verify | Aaroh/avaroh, thaat, notation conventions |
| Wikipedia raga articles | CC BY-SA 4.0 | Cross-checks; attribution |
| Research papers (CompMusic, Gulati, Serra, Rao, Srinivasamurthy, and others) | Paper licences | Phrase and intonation facts with citations |
| Corpus statistics (from the licensed datasets) | Derived | Transition weights, intonation ranges, vadi time shares |
| A musician's review (optional; not a dependency) | n/a | If available, marked "reviewed by ..." in the spec |

Traditional lehras and thekas: thekas are standard and widely documented; specific published lehra notations may be
copyrighted as editions. We transcribe or compose our own nagmas from the raga grammar.

## 6. APIs and services

| Service | Use | Free tier (prototype; verify limits) | Production |
|---|---|---|---|
| Groq | Coach, lyrics, KB answers; Whisper fallback | Free per-model daily caps (DocuMind measured) | Paid or R21 |
| Gemini API | Fallback LLM | Free tier | Paid |
| OpenRouter `:free` | Fallback LLM | Free models with rate limits | Paid |
| Hugging Face Hub | Model CDN, private datasets | Free | Own CDN + S3 |
| HF Space (CPU) + ZeroGPU | API, MCP, Temporal dev server; GPU bursts | ~5 GPU-min/day (DocuMind's measurement) | Kubernetes + L4 GPUs |
| Kaggle | Training (T4) | ~30 h/week | Cloud GPUs |
| Vercel | Web/PWA | Hobby | Same or own CDN |
| Supabase | Postgres + pgvector + auth (prototype) | Free (pauses when idle) | CloudNativePG |
| Langfuse | LLM traces | Hobby | Self-host (MIT) |
| Razorpay | Subscriptions, Route | Test mode | Live (KYC, fees per transaction) |
| WhatsApp Business Cloud API | Optional weekly letter | Paid per conversation (verify) | Paid |
| Free search API | Lyrics overlap check (prototype) | Verify which has a no-card free tier | Licensed lyrics index |

## 7. Synthesis assets

| Asset | Prototype | Production |
|---|---|---|
| Tabla samples | CC0 tabla recordings from Freesound (verify each file's licence) or Chandan's own recordings if he has access to a tabla | A paid recording session with a consenting tabla player, all bols, round robins, velocity layers; owned outright |
| Harmonium, sarangi, bansuri timbres | DDSP models trained on CC0 or own recordings (verify) | Paid sessions, owned |
| Tanpura | Parametric synthesis (no samples) | Same |
| Singing voice | Only Chandan's own consented voice (BL7), or none | Consented, paid voice talent with a written agreement |

## 8. User data (what we keep)

| Data | Where | Kept |
|---|---|---|
| Live audio | Device memory only | Never stored unless the user saves a recording |
| Saved recordings | Device (OPFS); server only if the user syncs or uploads | Until deleted; unsaved uploads 7 days |
| Session summaries (per-swara stats) | Device; server if signed in | Until deleted |
| Lessons (Sabak) | Device; server if processed there | Audio 7 days unless kept; cards until deleted |
| Corrections shared for training | Server, labelling queue | Until consent withdrawn (then removed from the pool and from the next training run) |
| Telemetry (opt-in, no audio) | ClickHouse | 90 days aggregated |

## 9. Production data strategy

1. **Ask MTG/UPF** about commercial licensing for Saraga and the Raga Recognition audio (they maintain the datasets;
   contact listed on the records).
2. **Build an owned corpus:** paid, consented recordings from musicians (alaap and bandish per raga, tabla thekas and
   solos, harmonium lehras), with written agreements covering ML training and commercial use; annotated with our tool
   (synthetic-aligned pre-labels + human correction).
3. **Consented user contributions** (opt-in, revocable) for intonation statistics and active learning.
4. **Synthetic data** remains the bulk of training data for exact-label tasks.

## 10. Verification checklist (Phase 1, day 1)

- [ ] RMVPE repo LICENSE and weight source licence
- [ ] PESTO code licence
- [ ] HTDemucs weight licence status (README text, HF discussion outcome)
- [ ] Saraga Carnatic licence; Saraga multitrack availability
- [ ] Raga Recognition dataset: Zenodo licence field; request audio access
- [ ] Hindustani rhythm dataset: resolve NC-ND vs NC-SA; request audio access
- [ ] CompMusic tonic dataset record and licence
- [ ] IITB tabla strokes licence
- [ ] Ornament dataset (arXiv 2505.04419) release and licence
- [ ] MIR-1K and MedleyDB access and licence
- [ ] MIR-ST500: any non-YouTube audio route? If not, drop
- [ ] LAION-CLAP weights licence; MERT alternatives with permissive licences
- [ ] Signalsmith Stretch licence
- [ ] compIAM licence
- [ ] Gemma 4 terms; Qwen3.5 exact repo names
- [ ] Freesound tabla samples: CC0 files list

## 11. Added 26 Dec 2026

| Item | Link | Licence | Used for | Note |
|---|---|---|---|---|
| PIM Hindustani dataset (191 h; Parampreet Singh, Vipul Arora) | [arXiv 2406.02443](https://arxiv.org/abs/2406.02443) | Verify release and terms | A larger raga training and test source; the paper reports F1 0.89 on 12 ragas, chunk by chunk | Check whether audio or only labels are released; add to the request emails |
| Hindustani and Bengali theory questions (504, 33 LLMs) | [arXiv 2606.05522](https://arxiv.org/html/2606.05522v1) | Verify | A public test for the raga knowledge answers (CO4) and the researcher (KB1) | Text and notation, not listening |
| Our own clips | Recorded by Chandan and by people who agree in writing | Ours | TR1, GM1, EV1, Svara-Bench, the home page | Clip list with who, what raga, what taal, consent and date |
| Kokoro-82M | As in DocuMind (`services/speech.py`) | Weights Apache-2.0, kokoro-onnx MIT, phonemizer GPL-3 | Spoken answers (VC1) | Server side only |
| Speech commands | Recorded by us, plus synthetic voices | Ours | VC1 commands and gate | Real and synthetic voices reported apart |

No published test of general audio models listening to raga music was found on 26 Dec 2026 (one search), so EV2 may be the first;
check again before saying so.
