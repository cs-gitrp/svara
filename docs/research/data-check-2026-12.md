# Data and licence check, December 2026

Every link below was read on **26 Dec 2026**. Licences are quoted as the source writes them. Where two sources disagree, both are shown
and we follow the stricter one. This is a reading of the licences, not legal advice.

Closes the checklist in `DATA.md` §10, except three items nobody checked here: MIR-ST500, the Gemma and Qwen terms, and the theory
questions in arXiv 2606.05522.

## What changes the plan

1. **PESTO is LGPL-3.0, code and weights.** The plan had it as "verify". It can stay as a separate, replaceable, credited file. Its code
   must not be merged into `core/`. CREPE (MIT) and Basic Pitch (Apache-2.0) have no such condition.
2. **The ornament set is released, CC BY 4.0**, by two expert Hindustani singers, clean voice. R6 no longer waits on "if released".
3. **M3 was not in the plan and should be:** real Hindustani learners and their teachers, mistakes labelled, tempo known, CC BY 4.0.
   It serves following (A18), the feedback and the coach.
4. **Saraga needs no request, but has no Hindustani stems.** Only the Carnatic half has separate tracks, with mridangam and not tabla.
5. **No open recording was found of a Hindustani singer practising at a free tempo with the beat marked**, nor of phone claps that change
   speed gradually. Recordings of our own stay essential for A18.
6. **Good CC0 tabla strokes exist**, enough for the prototype sampler (Part 3).
7. **HTDemucs weights are still unclear**, and now carry no licence tag at all on Hugging Face. Research baseline only.

## Part 1. Licences

### Models and software

| Item | Licence as written, and where | What you can get | For us |
|---|---|---|---|
| RMVPE | Code Apache-2.0 ([LICENSE](https://github.com/Dream-High/RMVPE/blob/main/LICENSE)). **The repo ships no weights.** Copies in use: [lj1995/VoiceConversionWebUI](https://huggingface.co/lj1995/VoiceConversionWebUI) "license: mit", [Scicom-intl/rmvpe-onnx](https://huggingface.co/Scicom-intl/rmvpe-onnx) MIT | `rmvpe.onnx`, 185.9 MB | Fine as the teacher. Record which copy we used: the weights come from third parties |
| PESTO | **LGPL-3.0** ([LICENSE.md](https://github.com/SonyCSLParis/pesto/blob/master/LICENSE.md)); weights sit in the same repo | `mir-1k.ckpt` 124 KB (under 30k parameters), `mir-1k_g7.ckpt` 535 KB (130k). Streams with cached state; an ONNX export script is included, no ready ONNX file | Usable as a separate file with its notice, or train our own. Its weights were trained on MIR-1K, so MIR-1K is not a fair test for it |
| CREPE | MIT ([repo](https://github.com/marl/crepe)) | `models` branch: tiny 1.3 MB to full 57.7 MB | The simplest free choice for the day 3 spike |
| Basic Pitch | Apache-2.0 ([repo](https://github.com/spotify/basic-pitch)) | `nmp.onnx` 230 KB | Free to use. Notes, not fine ornaments |
| HTDemucs | Code MIT. Weights, in the [README](https://github.com/adefossez/demucs): "The license of the weights is not clear: MusDB contains some data that were only usable for research purpose". [Hugging Face](https://huggingface.co/adefossez/HTDemucs): no licence tag, the question is open and unanswered | 84 MB | Research baseline only. Retrain before any commercial use |
| compIAM | **AGPL-3.0-or-later** ([repo](https://github.com/MTG/compIAM)). Its models on Zenodo are CC BY 4.0: [FTANet vocals](https://zenodo.org/records/13981708) 37.8 MB, [CAE](https://zenodo.org/records/13984138) 7.3 MB, [ColdDiffSep](https://zenodo.org/records/13984075) 1.47 GB | Open | Never copy its code. The weights are usable with credit |
| Signalsmith Stretch | MIT ([repo](https://github.com/Signalsmith-Audio/signalsmith-stretch)) | Includes a web/WASM build | Confirmed, as planned |
| LAION-CLAP | Code CC0-1.0 ([repo](https://github.com/LAION-AI/CLAP)). Weights: [lukewys/laion_clap](https://huggingface.co/lukewys/laion_clap) CC0-1.0; [clap-htsat-unfused](https://huggingface.co/laion/clap-htsat-unfused) and [larger_clap_music](https://huggingface.co/laion/larger_clap_music) Apache-2.0 | 615 and 776 MB | The permissive replacement for MERT. Its training audio includes copyrighted music; note it |
| MERT-v1-95M | Weights CC BY-NC 4.0 ([card](https://huggingface.co/m-a-p/MERT-v1-95M)); code Apache-2.0 | 378 MB | Prototype only |
| Silero VAD | MIT ([repo](https://github.com/snakers4/silero-vad)) | ONNX 2.2 MB, 16 kHz version 1.25 MB | Free to use |
| IndicConformer | MIT ([repo](https://github.com/AI4Bharat/IndicConformerASR)) | Hugging Face asks you to accept terms and share contact details; the GitHub README links the same Hindi model directly, 523 MB | Free to use. Too large for the phone |

Side note: madmom's code is BSD but its beat models are CC BY-NC-SA 4.0, so it is a comparison baseline only.

### Datasets

| Item | Licence as written, and where | Open or on request | For us |
|---|---|---|---|
| Saraga 1.5 | [Zenodo 4301737](https://zenodo.org/records/4301737): CC BY-NC-SA 4.0. [GitHub LICENSE.md](https://github.com/MTG/saraga): CC BY-NC 4.0. **Follow NC-SA** | **Open.** Hindustani 4.1 GB, Carnatic 14.4 GB; single tracks can be pulled out of the zips | Research only. Counts below |
| Raga Recognition, features | [7278506](https://zenodo.org/records/7278506): **CC BY 4.0** | Open, 3.6 GB: pitch, tonic, nyas | Raga work can start now from the pitch tracks |
| Raga Recognition, audio | [7278511](https://zenodo.org/records/7278511): "audio files are copyrighted" | **Request** on Zenodo: "specifying why and how will you use this dataset" | Email 1 |
| Hindustani Rhythm | [1264742](https://zenodo.org/records/1264742): audio "copyrighted material… only for non-commercial research purposes and do not distribute it further"; annotations **CC BY-NC-ND 4.0**. mirdata says NC-SA; the record itself wins | **Request**, audio and annotations. The form asks for affiliation "(if you have one)" and a description | Email 1. The best source for sam and tempo in performance |
| CompMusic tonic | [1257114](https://zenodo.org/records/1257114): CC BY-NC-ND 4.0. Audio: [7342372](https://zenodo.org/records/7342372) | Annotations and features open, 463 MB. Audio on **request** | Our features can be built on theirs. Audio only if R1 needs it |
| IITB tabla strokes | [7110248](https://zenodo.org/records/7110248) CC BY 4.0. **Newer: [24908253](https://zenodo.org/records/24908253)** (6 Dec 2026), CC BY 4.0 | Open. 170 MB of audio plus 0.2 MB of bol labels: 219 files, 24,207 bols, 67 min | Use the newer one |
| Ornaments (arXiv 2505.04419) | [17851882](https://zenodo.org/records/17851882): **CC BY 4.0** | Open, 2.4 GB: 212 recordings, 4.1 h, kan, meend, andolan, murki, gamak, with tempo and taal | Use for R6. Do not ship the backing loops inside it: their origin is not stated |
| PIM (arXiv 2406.02443) | Audio not released; it comes from the Akashvani archives. [GitHub](https://github.com/ParampreetSingh97/PIM_v1_ExAI) has a metadata file and code, **no licence** | "Full dataset will be available soon", as spectrograms. Last change June 2025 | Do not plan on it. Email 3 is optional |
| MIR-1K | [Direct download](http://mirlab.org/dataset/public/MIR-1K.zip), 1 GB. **No licence text found** | Open | Private measurement only. Never redistribute |
| MedleyDB | "free of charge for non-commercial research use only", CC BY-NC-SA 4.0 ([page](https://medleydb.weebly.com/downloads.html)) | Zenodo request; an open sample, [1438309](https://zenodo.org/records/1438309), CC BY-SA 4.0, 416 MB | Low priority. Western pop |
| HumTrans | CC BY-NC 4.0 ([Hugging Face](https://huggingface.co/datasets/dadinghh2/HumTrans)) | Open: 14.7 GB audio, 5.5 MB MIDI | Research only |

**Saraga counts, from its own files.** Hindustani: 108 tracks, 43.6 h, **mixes only**; sam and tempo marked on 75, sections on 75, phrases
on 53. Carnatic: 249 recordings, 52.7 h; 168 with separate tracks (voice, violin, mridangam); sam on 141, tempo on 133. 63 have both.

### Found on the way

| Dataset | Licence | Why it matters |
|---|---|---|
| **[M3, learners' mistakes](https://zenodo.org/records/8332078)**, 1.8 GB | CC BY 4.0 | 2 teachers and their real students, about 500 student clips; mistakes marked as pitch, loudness, pronunciation or timing |
| [HAR, alankar and raga](https://zenodo.org/records/8252222), 2.1 GB | CC BY 4.0 | 523 files, 6.8 h, 2 singers, with pitch tracks. Good for R2. No beats. The authors ask to be told of use |
| [Hindustani transcription](https://zenodo.org/records/7424861), 1.4 GB | CC BY 4.0 | For R6 |
| [Nyas](https://zenodo.org/records/6817326), [alankar](https://zenodo.org/records/6817380), [similar phrases](https://zenodo.org/records/16631794) | CC BY 4.0 | For the phrase work |

## Part 2. What can measure following (A18) today

**The main limit:** in every singer set below except Varnam, the singer follows a fixed click or a live accompanist. That tests hearing the
beat in a voice, not following a person who decides to speed up. Report the two apart.

### Taps and claps

| Rank | Source | Licence, size | Beats | How honest |
|---|---|---|---|---|
| 1 | [OSF evnht](https://osf.io/evnht/), tapping through tempo steps. **Already in `data/`** | GPL-3.0 as set on OSF (odd for data: keep out of the repo, publish only results). Under 1 MB | About 5,960 tapping trials of 16 taps, about 33 people; the beat jumps by 20 to 25% from 120 or 150 a minute | Real people through a real tempo change. Times only, no sound; the moment of the step must be inferred; no paper found |
| 2 | [GlobalTap](https://github.com/williambotticelli-wells/GlobalTap) | Data CC BY 4.0. 5.8 MB | 1.2 million taps, 746 people, 200 songs | Shows how messy ordinary people are. Mostly steady tempo. Its songs come from YouTube: use the taps, never fetch the songs |
| 3 | [MAST rhythm](https://zenodo.org/records/2619499) | CC BY 4.0, 35 MB | Students repeating rhythms, onsets marked | Real sound of performed rhythms, not steady practice. Contents not checked |

**Missing:** claps recorded on a phone, with a gradual change of speed. Record it.

### Tabla

| Rank | Source | Licence, size | Beats | How honest |
|---|---|---|---|---|
| 1 | [IITB tabla v2](https://zenodo.org/records/24908253) | CC BY 4.0, 170 MB | Every bol timed and named; 11 labelled thekas (teentaal, ektaal, roopak, dadra, jhoomra, several speeds), so sam and matra follow | A real player, played alone. **Tempo is steady**, so a change must be made by stretching time (allowed here) |
| 2 | [IEMP North Indian Raga](https://osf.io/ks325/), Durham University | **Its own licence, accepted by downloading.** Tabla 7 to 340 MB a file | Matras tapped by hand (every matra in the rupak pieces), onsets checked | The best real performances, with separate voice and tabla. **Nothing was downloaded: that decision is open**, see below |
| 3 | Saraga Hindustani, the mix | CC BY-NC-SA 4.0; single tracks | Sam marked by hand | Real speeding up: median 24% from first to last quarter over 70 tracks, some over 60%. Tabla, voice and harmonium are mixed together |
| 4 | Hindustani Rhythm | On request | Sam and every matra, corrected by hand | The right benchmark once granted |

**The Durham licence:** not-for-profit research, teaching and personal study only; no sharing; no editing or modifying the recordings without
written permission; the terms are "considered accepted by the Licensee on first use or download". Stretching time or even mixing the
channels could count as modifying, so ask first (Email 2).

### Singer

| Rank | Source | Licence, size | Beats | How honest |
|---|---|---|---|---|
| 1 | [Carnatic Varnam](https://zenodo.org/records/7726167) | **Sources disagree:** Zenodo says CC BY-NC-ND 4.0; the licence file inside the zip says the audio is CC BY. Follow NC-ND: measure privately, share nothing. 248 MB | 28 solo recordings, 5 professionals, drone only. Start of each cycle marked by hand | **The only free human tempo**: no click, and speed-ups of up to 21%. But Carnatic, trained singers, fixed compositions |
| 2 | [M3](https://zenodo.org/records/8332078) | CC BY 4.0, 1.8 GB, or single files | Tempo, first beat and the note on each beat are given | **Real Hindustani learners**, voice alone. Tempo fixed at 66 to 110 |
| 3 | [Ornaments](https://zenodo.org/records/17851882) | CC BY 4.0, 2.4 GB | Tempo, first beat, taal | Expert Hindustani voice, fixed tempo. Its audio was not checked |
| 4 | Saraga Carnatic voice tracks | CC BY-NC-SA 4.0, about 1 to 54 MB a track | Sam marked | Concert singing that speeds up by as much as 32%, but the drum leaks into the voice track, which flatters a follower |
| 5 | IEMP voice tracks | As above | Matras tapped by hand | The closest to real khayal |

### What I measured

- **Varnam (all 28 files):** the beat is about 64 to 98 a minute (one singer's files are marked in half-beats). One cycle differs from the
  next by 0.12 s at the median; in the least steady files, one change in ten is 0.4 s or more. Some of that is marking error. A follower
  that only repeats the last cycle would therefore miss a 60 ms sam target; it has to correct within the cycle.
- **Varnam beats inside the cycle:** the dataset page says they are divided evenly by software. In the files, that is true of 9 of 28; the
  other 19 are uneven. **Score sam on all 28 and matras only as a side number.** Many files pause between sections. Start with the five that
  barely do: `mohanam`, `saveri` and `sri` by badrinarayanan, `abhogi` and `sahana` by sreevidya.
- **M3 (6 clips only):** clean single voices. The 4 student clips land 47 to 143 ms after the given beat, the 2 teacher clips 18 to 37 ms
  before it. Some of that may be recording delay. **So the truth for "did we follow the singer" must be the singer's own clap, not the
  click.** The students show no audible trace of the backing; the two teacher clips may have a faint one.
- **Saraga (1 voice track):** when the voice is quiet, its level rises about 7 dB just after each mridangam stroke, so the drum is in the
  voice track.
- **IITB (11 thekas):** ten hold a steady pace. The eleventh, vilambit teentaal, cannot be judged this way, because its filler strokes vary.

### Download first: 2.2 GB in all

| For | Files |
|---|---|
| Taps | evnht is already in `data/taps-tempo-steps-osf-evnht/`. GlobalTap: [taps, 5.7 MB](https://raw.githubusercontent.com/williambotticelli-wells/GlobalTap/HEAD/data/taps/globalmood200_taps.csv.gz), [trials, 0.1 MB](https://raw.githubusercontent.com/williambotticelli-wells/GlobalTap/HEAD/data/taps/globalmood200_trials.csv.gz) |
| Tabla | [IITB audio, 170 MB](https://zenodo.org/api/records/24908253/files/4way-tabla-ismir21-dataset.zip/content), [IITB bols, 0.2 MB](https://zenodo.org/api/records/24908253/files/bol_annotations.zip/content) |
| Singer | [Varnam, 248 MB](https://zenodo.org/api/records/7726167/files/carnatic_varnam_1.1.zip/content), then [M3, 1.8 GB](https://zenodo.org/api/records/8332078/files/M3.zip/content) |
| Later, if the Durham licence is cleared | [Short tabla sample, 7 MB](https://osf.io/download/dme4j/); khayal in rupak: [voice, 94 MB](https://osf.io/download/6ad88f139db0c244079cfd47/), [tabla](https://osf.io/download/6ad88f04cad4fe258d7d5321/), [matras](https://osf.io/download/6ad88e3c9552bed358c60e46/) |

Zenodo serves parts of a zip, so single M3 or Saraga files can be fetched without the whole archive.

## Part 3. Tabla sounds

**Verdict: good enough for the prototype sampler.** A paid session with a player is still the plan for the product. All judgements below
come from measuring the files, **not from listening**: someone who knows tabla should hear them before the first demo.

| Rank | Source | Licence | What is there | Problems |
|---|---|---|---|---|
| 1 | **mmiron's tabla kit**, [Freesound pack 8162](https://freesound.org/people/mmiron/packs/8162/), as lossless copies in [Sonic Pi](https://github.com/sonic-pi-net/sonic-pi/tree/68a38d07b8bd7e261e05649228f365635641b55c/etc/samples) | **CC0** (Freesound page and the Sonic Pi samples README) | 26 strokes, 0.9 MB, 44.1 kHz mono. **Bayan with real ring:** `ghe1` to `ghe8`, up to 3.6 s; five of them fall in pitch, one rises, two stay level. **Dayan:** `na`, `na_o` 1.5 s, `na_s`, `tun1` to `tun3` 2 s and more, `tas1` to `tas3`, `te`, `re`. `ke1` to `ke3` | One tuning (Sa near C#4), no soft and loud versions, 1 to 3 takes of a stroke. `ke` is very short and stops abruptly: add a fade. A small constant offset in `ghe`: filter it. `tas3`, `te2`, `ghe5` and `na` clip slightly. `tin` and `ta` are not labelled apart |
| 2 | [Deolekar tabla strokes](https://zenodo.org/records/4327350) | CC BY 4.0 | 650 files, 43 MB: 13 bols, 50 takes each | Cut off at 0.1 to 0.5 s, so the ring is missing; loudness varies by about 20 dB; one of the 26 I checked clips badly. Good only for short strokes (`na`, `ti`, `ka`, `tr`) and for variety |
| 3 | [ajaysm, Freesound pack 10737](https://freesound.org/people/ajaysm/packs/10737/) | CC BY 4.0 | te, tit, tin, tak, tun, kat, dhin and more | Under 0.35 s; the originals need a Freesound login |
| 4 | IITB v2, cut by its labels | CC BY 4.0 | Real playing on 10 tabla sets | The three files I opened are 16 kHz, so dull. A timing reference, not product sound |

`dha` and `dhin` are made by playing `ghe` with `na` or `tin`.

**Direct links**, kit 1. Put each name into the pattern:

```
https://raw.githubusercontent.com/sonic-pi-net/sonic-pi/68a38d07b8bd7e261e05649228f365635641b55c/etc/samples/tabla_NAME.flac

dhec  ghe1 ghe2 ghe3 ghe4 ghe5 ghe6 ghe7 ghe8  ke1 ke2 ke3  na na_o na_s  re
tas1 tas2 tas3  te1 te2 te_m te_ne  tun1 tun2 tun3
```

All 26 are in `data/tabla-mmiron-cc0/`. Kit 2 files: `https://zenodo.org/api/records/4327350/files/Na_Test01.wav/content`, with the bol and
number changed.

**Do not use:** TrebuchetEffects (origin unclear), "TablaBols1.1" on archive.org (no licence), "TablaLoops" (no derivatives), the MIDI.js
tabla (no licence given), and the backing loops inside the ornament set.

## Not checked

- compmusic.upf.edu refuses automated reading, so the CompMusic facts come from the Zenodo records.
- The ornament set's audio (the download timed out), the MAST audio, and M3 beyond 6 clips.
- Whether the Varnam audio is CC BY or NC-ND: Email 1 asks.
