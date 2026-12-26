# Svara: Product Requirements

**Status:** planned 24 Dec 2026, argued against and corrected 26 Dec 2026 · **Owner:** Chandan · **Companion docs:** [TRD](TRD.md) (how) · [PLAN](PLAN.md) (when) ·
[EVALS](EVALS.md) (how we know) · [DESIGN](DESIGN.md) (how it looks and feels) · [DATA](DATA.md) (what it's built from)

Items marked **(added in planning)** were not in the original discussion; everything else was discussed with Chandan. §5.12 and
the centre of the product (§1.1) were added on 26 Dec 2026, after reading the rivals' own pages.

## 1. Vision

Indian music is taught by ear, one guru at a time, and practised alone. The student sings for an hour and never knows
whether that Ga was 20 cents flat, whether the phrase they just sang belongs in this raga, or whether they came back to
sam on time. The tools they have are a tanpura app, a fixed-tempo tabla loop and a tuner that thinks in Western notes.

Svara is **one product that hears Indian music the way a teacher does**: in Sa, in swaras, in raga grammar, in taal
cycles. It shows what it hears as it happens, it practises with you, and it is honest about what it doesn't know.

> **Hear it. See it. Play it. Practise it. Measured, never guessed.**

Three things set it apart, and every feature has to protect them:

1. **It thinks in Indian music, not in Western notes.** Sa is wherever you put it. Swaras, komal and tivra, meend and
   andolan, varjya and vadi, taal, matra, sam and khali are first-class objects, not translations of C, D, E.
2. **Live, on your phone.** The core listening runs on the device, under 40 ms from sound to screen, offline. Your
   riyaaz never has to leave your phone.
3. **Measured, with "can't tell yet".** Every model has a public eval and a pre-registered bar. The raga panel shows a
   calibrated *set* of ragas and only commits when the evidence is there (CardioSense's signature, carried over).

### 1.1 The centre, and how everything connects (26 Dec 2026)

Naming a raga is what makes someone look up. It is not why they come back: a student already knows which raga they are
practising. They come back because something **follows them, corrects them in the right language and remembers**. So:

> **The centre is riyaaz with a partner that follows you. Lens is the door. Your guru's lesson is what you practise. The coach
> is what brings it back tomorrow.**

One object runs through all of it: **the phrase** (a few seconds of melody with its Sa, swaras, ornaments, raga, timing and where
it came from). Every mode makes phrases, and every mode takes them.

| You are in | A phrase can go to |
|---|---|
| Lens (a concert) | "Keep this" → in your Sa → practise it with the tabla → the coach brings it back |
| Sabak (class recording) | practise it, slow it, copy it, find every other time the guru sang it |
| Dhun (a hummed tune) | your instrument, a practice loop, words that fit it |
| Riyaaz (you, today) | "that one again" → a loop → tomorrow's plan → a 15-second video |
| Claude or a DAW | the same phrase by its id, over MCP or as MIDI |

And there are no modes to choose from when you practise: **you just start** (CN2). Alaap: only the tanpura and the strings. You
clap or play in time: the tabla joins. You speak: it listens. You stop: it says the one thing worth fixing.

## 2. The problem

### 2.1 What learners and listeners need, and don't get

| Need | Today | Evidence |
|---|---|---|
| Feedback in raga terms, not pitch terms | Mostly pitch against a fixed exercise. Since November 2026 two small open projects also flag held notes outside the raga (Naad AI, with times; riyaz by anishk23733, live, with cents). Rules that depend on direction, kan told apart from a mistake, and a published precision were not found for Hindustani | [rivals, §2](../research/rivals-2026-12.md); Riyaz's own description centres on singing exercises and pitch feedback ([YourStory](https://yourstory.com/weekender/music-learning-app-riyaz-hits-right-note-self-learners-technology)) |
| Real-time feedback, wide raga coverage | Research tools are offline and cover few ragas | A Plaksha University 2025 review of raga-identification tools lists "lacks real-time feedback" and "limited raga coverage" as the main gaps (verify the exact citation before quoting) |
| A tabla that follows you | Fixed, tapped or ramped tempo in every Indian app read. NaadSadhana's maker: "you set the tempo"; its band follows your loudness and your notes. Sangat's harmonium waits for you line by line | [rivals, §1](../research/rivals-2026-12.md), read 26 Dec 2026. Open: trying NaadSadhana on an iPhone, and Timml with iTablaPro over Ableton Link, which may already add up to a tabla that follows a voice |
| Any song as sargam | Hand-made notations of a few hundred songs; typed-note converters; Western notation from audio | notesandsargam.com (hand-made, ~400 songs, verify); SwarLipi converts typed or staff notes only ([App Store](https://apps.apple.com/app/id6779403674)); Matra Studio does song to chords and a sargam view, invite-only, staff notation in beta ([TechBloat](https://www.techbloat.com/software/matra-studio/)); Songscription does audio to sheet music ([TechCrunch](https://techcrunch.com/2025/06/30/songscription-launches-an-ai-powered-shazam-for-sheet-music)) |
| Learning from your own guru | Voice notes on WhatsApp, replayed by hand | Sadhana AI turns a recording into sargam to correct and play against; it doesn't say it tells teacher from student or speech from singing ([Sadhana AI](https://sadhana-ai.com/learn/notation), read 26 Dec 2026) |
| Honest confidence | "It's Yaman, 87%" with no idea what 87% means | twelveswaras has calibrated confidence and says "not sure", with 71% right on 80 real Carnatic clips and no real-room benchmark for Hindustani yet. Naad AI publishes 16 of 96 right on concert recordings. A *set* with a promised hit rate at each listening length was not found |

### 2.2 Why now

- Small, accurate pitch models (RMVPE, PESTO) and WebGPU in browsers make on-device real-time analysis practical
  ([RMVPE paper](https://arxiv.org/abs/2306.15412), [PESTO paper](https://arxiv.org/abs/2309.02265)).
- Open research data for Indian art music exists (CompMusic, Saraga) with tonic, raga, taal and sam annotations
  ([Saraga](https://mtg.github.io/saraga), [Raga recognition dataset](https://zenodo.org/records/7278506),
  [Hindustani rhythm dataset](https://compmusic.upf.edu/hindustani-rhythm-dataset)).
- Assistants now open interactive UIs from tools (MCP Apps, [MCP blog](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/)),
  so a swar ladder can live inside Claude or ChatGPT.
- Live generative music models are open and now listen: Magenta RealTime 3 (8 Dec 2026) plays along and follows a piano that speeds up
  ([Google](https://magenta.withgoogle.com/magenta-realtime-3)),
  but nothing about taal, sam or raga was found on their pages.

### 2.3 The market

- Riyaz: 2.7 million downloads, ~150,000 MAU, ~25,000 paid, plans ₹499-1,999 ([YourStory](https://yourstory.com/weekender/music-learning-app-riyaz-hits-right-note-self-learners-technology)).
  An earlier piece reported 1.6 million downloads and 5,000 paid in 2019 ([YourStory 2019](https://yourstory.com/2019/12/startup-bangalore-riyaz-music-teaching-app-1-million-downloads)).
- NaadSadhana Pro: about US$39.99/year or €43.99/year in foreign stores ([App Store](https://apps.apple.com/gb/app/naadsadhana/id1348181386));
  the Indian price discussed (₹4,999/yr) needs checking in the Indian store.
- Western equivalents with paid tiers: Moises (stems, chords), Klangio (transcription), Songscription (sheet music).

## 3. Users

| Persona | Who | What they need most | Lens |
|---|---|---|---|
| **Meera, the vocal student** | 24, learns Hindustani vocal from a guru once a week, practises alone daily, on an Android phone | Tanpura, raga-grammar feedback, her guru's lessons to loop, a tabla that follows her | Student |
| **Arjun, the tabla player** | 19, learns tabla, needs a lehra that keeps up with his speed changes | Laya lehra mode, sam check, layakari trainer | Student |
| **Riya, the hobbyist** | 30, plays a 32-key keyboard or ukulele, loves film songs, can't read notation | Any song as sargam in her key, keys lighting up, slowed loops, "simplify" | Beginner |
| **Kabir, the listener** | 45, goes to concerts, wants to know what he's hearing | Lens and Mehfil mode: raga, taal, section, "why it's this raga" | Listener |
| **Guruji, the teacher** | 55, teaches 20 students online and offline | Share lessons, assign riyaaz, see progress (with consent), sell lesson packs | Teacher |
| **Dev, the producer** | 28, uses Ableton or Reaper, wants Indian melodic lines right | MCP server, MIDI/MusicXML exports, raga-aware transpose | Performer |
| **Zoya, the songwriter** | 26, writes Hindi/Urdu lyrics, hums tunes | Dhun-se-Bol: lyric options that fit her tune | Performer |

**Learner lenses (from CardioSense):** Beginner, Student, Performer, Listener. The same analysis is shown at four depths.
Beginner sees "Sa Re Ga" and colours; Student sees komal/tivra marks, cents and grammar; Performer sees shruti histograms
and ornament detail; Listener sees the raga's story, time and mood.

## 4. Product principles

1. **Your Sa, always.** Nothing is in C. Every view, export and score is relative to the user's tonic.
2. **Live first, on the device.** If it can run on the phone, it does. A feature that needs the server says so before
   uploading anything.
3. **"Can't tell yet" is an answer.** Every recogniser (tonic, raga, taal) shows a set, not a guess, until the set is
   one item. The set has a measured coverage.
4. **Grammar is cited, and variants are respected.** Every raga rule shown comes from the raga knowledge base with its
   source. Where gharanas differ, we say so ("in most renditions...").
5. **Teach, don't judge.** Feedback is specific and kind: what, where, how much, how to fix. Never a bare red cross.
6. **Your audio is yours.** User audio only. No YouTube pulling, no hosting of copyrighted notations, no voice cloning
   without the voice owner's own consent.
7. **Measured, not claimed.** Each capability ships with its eval. No number appears in the product or the README until a
   script produced it on held-out data.
8. **Degrade, never break.** Weak phone: smaller model, lower frame rate, same features. No GPU in the browser: WASM.
   Offline: everything on-device keeps working. Free LLM quota out: the coach says it will answer later.

## 5. Features

Priority: **P0** must ship in v1 · **P1** should ship · **P2** if time allows. IDs are used in the TRD, EVALS and PLAN.

### 5.1 Raga Lens (Listen)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| LN1 | **Sa lock** | P0 | Play or sing anything; the tonic is found in about 10 s and the ladder snaps to it. Tap to correct it. | Tonic within 50 cents (octave-agnostic) at the EVALS bar on held-out recordings; time to lock p50 ≤ 10 s; set shown until sure |
| LN2 | **Live swar ladder** | P0 | Melody draws live as ink on seven lit swar lines (plus komal/tivra), mandra/madhya/taar octaves. | Sound to pixel ≤ 40 ms p95 on the reference phone; 60 fps; pitch accuracy at the EVALS bar |
| LN3 | **Raga candidates with "can't tell yet"** | P0 | A panel that narrows: "Can't tell yet" → "Yaman, Yaman Kalyan or Shuddh Kalyan" → "Yaman". Shows how long it listened. | Conformal set coverage ≥ the pre-registered target at each listening length (10, 20, 30, 60, 120 s) on artist-disjoint held-out data |
| LN4 | **Pakad highlight** | P0 | When a characteristic phrase is heard, it lights on the ladder with its name ("Yaman's pakad: N R G R S"). | Phrase spotting precision/recall at the EVALS bar on annotated and synthetic phrases |
| LN5 | **Taal clock** | P0 | A wheel of matras that turns with the music, X on sam, 0 on khali; flashes on sam. Shows the taal name with its own "can't tell yet". | Sam F-measure and taal accuracy at the EVALS bar on the Hindustani rhythm dataset |
| LN6 | **Why this raga** | P1 | Tap the raga: "Tivra Ma heard 14 times, no komal notes, N R G phrase at 0:12, ends phrases on Ga and Ni". Every point links to the moment. | Each reason points to a time in the recording; reasons come from the interpretable model (TRD R4b), never from an LLM guess |
| LN7 | **"Not a raga I know"** (added in planning) | P1 | When the music is outside the 50 supported ragas, or not raga music at all, it says so instead of forcing a match. | Out-of-set detection AUROC at the EVALS bar on held-out ragas and film songs |
| LN8 | **Section and instrument** (added in planning) | P1 | "Alaap → jor → jhala" or "vilambit → drut"; "sitar, tabla, tanpura". | Section F1 and instrument accuracy at the EVALS bar on Saraga section labels |
| LN9 | **Mehfil mode** (added in planning) | P1 | For concerts: phone face up, screen dimmed, a quiet timeline of raga, taal and sections; a summary afterwards. Battery-aware. | Runs 2 hours on the reference phone using under 25% battery (target); no audio is stored unless the user asks |
| LN10 | **More in this raga** | P2 | "Other songs in Yaman": a list of known songs and recordings by name (metadata, with links to legal sources), and matches in the user's own library. | Uses metadata only; no audio hosted; similarity from audio embeddings for the user's own files only |
| LN11 | **Correct me** (added in planning) | P1 | "It was actually Bihag." Corrections feed active learning, with consent. | Correction stored with the clip only if the user opts in; feeds the labelled pool, never the test set |
| LN12 | **Learner lenses** | P0 | Beginner / Student / Performer / Listener switch changes labels and depth everywhere. | Every Lens screen has all four lens variants |

### 5.2 Riyaaz mirror (Practise)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| RY1 | **Tanpura drone** | P0 | A rich tanpura in your Sa, with the first string chosen by the raga (Pa, Ma or Ni), adjustable jawari and speed. | Pitch accurate to ±1 cent; no clicks at loop points; plays offline |
| RY2 | **Varjya alerts** | P0 | "Komal Ni is varjya in Yaman. You touched it at 0:42 for 0.3 s, 12 cents sharp of komal Ni." | Varjya detection precision ≥ the EVALS bar on synthetic and annotated sets; brief grace notes (kan) are not flagged unless the grammar says so |
| RY3 | **Shruti accuracy per swar** | P0 | A per-swar strip: how far your Ga sits from the raga's typical Ga, in cents, with the spread. | Cents error of the measurement itself ≤ 5 cents on synthetic tones (measurement accuracy, not the user's) |
| RY4 | **Vadi, samvadi and nyas** | P1 | "You rested on Re three times; Yaman's nyas swaras are Ga, Pa, Ni. Ga (vadi) got 18% of your time; typical renditions give it 25-30%." | Time-share and nyas detection computed from the transcription; reference ranges computed from the reference corpus with their sample size shown |
| RY5 | **Ornament feedback** | P1 | Meend, andolan, kan, murki, gamak detected and compared: "Your andolan on komal Ga in Darbari is faster and wider than typical." | Ornament classifier F1 at the EVALS bar |
| RY6 | **Alankar and palta generator** (added in planning) | P1 | Exercises generated inside the raga's grammar (aaroh-avaroh, palta patterns), played and scored. | Every generated exercise passes the raga grammar automaton (no varjya, no forbidden turns) |
| RY7 | **Progress over months** | P0 | Per swar, per phrase, per raga: accuracy, steadiness, range, riyaaz minutes, streak. | Charts from stored session summaries; works offline; exportable |
| RY8 | **Session report** | P0 | After each riyaaz: three things that improved, three to work on, each linked to a moment you can replay. | Every item links to a time in the session; nothing generic |
| RY9 | **Your intonation vs the masters** (added in planning) | P2 | Your pitch histogram for Darbari's komal Ga next to the reference corpus distribution. | Reference distribution from the licensed corpus, sample size shown |
| RY10 | **Alaap canvas** (added in planning) | P2 | Draw a phrase on the ladder with your finger; hear it sung by a synthetic voice; Svara says whether it's in the raga. | Drawn contour rendered through the synthesis engine; grammar check from the automaton |
| RY11 | **Voice range and warm-up** (added in planning) | P1 | Find your comfortable range and suggest a Sa; guided 5-minute warm-up. | Range measured from a guided slide; suggested Sa explained |

### 5.3 Laya (the tabla that follows you)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| LY1 | **Clap to start** | P0 | Clap or tap 4 times; the theka starts at that tempo on the next sam. | Start tempo within 2% of the clapped tempo; first stroke lands within 30 ms of the predicted beat |
| LY2 | **Theka that follows a singer** | P0 | Teentaal, ektaal, jhaptaal, rupak, keherwa, dadra. Speed up or slow down gradually; the tabla follows. | Tempo tracking error and lag at the EVALS bar on recorded and synthetic tempo curves |
| LY3 | **Lehra that follows a tabla player** | P0 | A harmonium or sarangi nagma that follows the player's tempo, the way an accompanist does. | Same tracking bars on tabla input; nagma stays in raga (grammar automaton) |
| LY4 | **Lands on sam, with tihais** | P0 | At cadences (or when asked), the tabla plays a tihai that ends exactly on sam with you. | Tihai end within 20 ms of predicted sam at constant tempo (rule check, 100% of generated tihais are structurally correct) |
| LY5 | **Variations that sound human** | P1 | Theka variations, fills and mukhda cues from a bol-generator model, not loops. | Grammar validity ≥ the EVALS bar; variety measured (distinct n-grams); blind preference vs fixed loops (internal listening test) |
| LY6 | **Tabla tuned to your Sa** (added in planning) | P0 | The dayan is tuned to your Sa (or Pa), like a real tabla. | Dayan fundamental within ±5 cents of target |
| LY7 | **Latency calibration** (added in planning) | P0 | A 10-second "clap with the click" test measures your device's round-trip delay and compensates. | Residual offset ≤ 10 ms after calibration on the reference phone with wired and Bluetooth headphones |
| LY8 | **Echo handling** | P0 | With headphones: no echo issue. With speakers: Svara removes its own tabla from the mic using the known output signal. | Follower accuracy with speakers within the EVALS margin of headphone accuracy; headphones recommended in the UI |
| LY9 | **Foot tap and haptic taal** (added in planning) | P1 | Put the phone on your knee or the floor: it feels your foot tap. Or let the phone vibrate on sam and taali (useful for deaf and hard-of-hearing learners). | Tap detection from accelerometer F1 at the EVALS bar; vibration within 20 ms of sam |
| LY10 | **Layakari trainer** (added in planning) | P1 | Practise barabar, dugun, tigun, chaugun against the theka; Svara scores whether you land on sam. | Sam-landing error per cycle shown; scoring checked on synthetic performances with known errors |
| LY11 | **Taal library** | P0 | Each taal with vibhag, taali, khali, theka bols in Bhatkhande notation, with sound. | Cited from the knowledge base |

### 5.4 Dhun (Play any song)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| DH1 | **Song or hum to scrolling sargam** | P0 | Upload a song you own or hum one; sargam scrolls in sync with the audio. | Note transcription F-measure at the EVALS bar (humming and vocal-from-mix separately) |
| DH2 | **Keys light up** | P0 | Harmonium, 32-key keyboard, 61-key keyboard, bansuri fingering, ukulele tabs, voice. | Mapping tested for every instrument profile against known scales |
| DH3 | **Your Sa** | P0 | Sing one note; the song is transposed to your Sa. | Tonic from one sung note within 20 cents; transposition exact (rule) |
| DH4 | **Fitted to your instrument** | P0 | The transposition and octave choices are optimised for your instrument's range and difficulty (e.g. bansuri in G, avoid half-holes). | Every note playable on the chosen instrument (hard constraint); difficulty score lower than naive transposition on the test set |
| DH5 | **Komal, tivra and ornaments as curves** | P0 | Komal/tivra marked in Bhatkhande style; meend, kan, murki drawn as curves, not forced into extra notes. | Ornament segments shown as curves; no note splitting inside a meend on the synthetic test set |
| DH6 | **Play-along scoring** | P0 | Play along; each note turns green or red; phrase-level alignment forgives rubato. | Scoring agreement with synthetic known-error performances at the EVALS bar |
| DH7 | **Simplify for beginners** | P1 | One tap: fewer ornaments, merged fast notes, one octave, slower. | Simplified version stays recognisable (melodic similarity metric at the EVALS bar) and is easier (difficulty score) |
| DH8 | **Slow practice loops** | P0 | Pick a phrase, loop it at 50-100% speed without changing pitch. | Time-stretch with no audible artefacts at 75% (listening check); loop points snap to phrase boundaries |
| DH9 | **Exports** | P1 | MIDI, MusicXML, sargam PDF, sargam text, for the user's own use. | Files open in MuseScore, Reaper and Ableton; PDF in Bhatkhande notation |
| DH10 | **Real keyboard input** (added in planning) | P1 | Plug in a MIDI keyboard (Web MIDI) and get exact scoring. | Works in Chrome/Edge on desktop and Android |
| DH11 | **Harmonium chords** (added in planning) | P2 | Simple chord suggestions for accompanying a film song. | Chord accuracy vs annotated set at the EVALS bar |

### 5.5 Sabak (Lessons from your guru)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| SB1 | **Import voice notes** | P0 | Share a WhatsApp voice note or a class recording into Svara (share target on Android, file picker everywhere). | Opus, m4a, mp3, wav; up to 90 minutes |
| SB2 | **Who is singing, who is talking** | P0 | The recording is split into guru singing, guru talking, student singing, harmonium. You record 10 s once so Svara knows your voice. | Diarization error and singing/speech F1 at the EVALS bar on constructed lesson mixes |
| SB3 | **Guru's phrases as sargam** | P0 | Each guru phrase shown as sargam with meend and andolan marks. | Same transcription bars as DH1 on the vocal test set |
| SB4 | **Instructions transcribed and summarised** | P1 | Hindi or Hinglish instructions as text, summarised into a lesson card; every line cites its timestamp. | Indic ASR WER at the EVALS bar; every summary line has a timestamp; unsupported lines dropped (DocuMind's rule) |
| SB5 | **Slowed loops of guru phrases** | P0 | Loop any phrase slower, with the sargam following. | As DH8 |
| SB6 | **Copy mode** | P0 | Sing after the guru; get a score per note and a "listen to both" overlay. | Alignment and scoring as DH6; overlay shows both contours |
| SB7 | **Lesson library and revision** | P1 | Lessons organised by raga and date; revision reminders by spaced repetition. | FSRS schedule per phrase |
| SB8 | **Consent** | P0 | Before processing someone else's voice, Svara asks the user to confirm the guru agreed. Processing is private by default. | Consent stored per lesson; no sharing without the guru's account approving (Teacher tier) |

### 5.6 Dhun-se-Bol (Words for your tune)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| BL1 | **Hum a tune, give a theme** | P1 | Hum 2-4 lines, type a theme ("monsoon, waiting"), pick Hindi, Urdu or Hinglish. | Melody segmented into phrases and notes with durations and stress |
| BL2 | **Lyrics that fit syllable by syllable** | P1 | Several options per line. Long notes get guru (long) syllables and open vowels; stresses fall on strong beats; word breaks at phrase breaks. | Fit score (TRD R13) above the EVALS bar for the top option on the test set; human preference check |
| BL3 | **Rhyme: qafiya and radeef** | P1 | For ghazal-like forms, a consistent qafiya and radeef across lines. | Rule check: 100% of returned options keep the chosen radeef; qafiya match by phonetic rule |
| BL4 | **Shown on the melody** | P1 | Syllables sit on the notes like beads on the ladder; tap a word to swap it. | Alignment visible; edit re-fits in under 2 s |
| BL5 | **Playback** | P1 | Hear it: MIDI melody with syllable labels; or sung by your own voice model (if you made one) or a licensed voice. | No voice except a consented one; generated audio labelled "AI-sung" |
| BL6 | **Original, not copied** | P1 | Options are checked against known lyrics; any line with long verbatim overlap is removed. | Overlap check on every option before display (TRD §8.6) |
| BL7 | **Your own voice model** (added in planning) | P2 | Record 30 minutes reading and singing with a consent script; get a private voice for playback. | Liveness and consent script verified; voice usable only by its owner |

### 5.7 Coach and knowledge

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| CO1 | **Practice coach with memory** | P0 | "Your Re in Yaman has been 15 cents flat for two weeks. Today: 10 minutes of R G R S slowly with the tanpura." It remembers your mistakes per phrase. | Every suggestion cites the session data it came from; tool-use evals at the EVALS bar |
| CO2 | **Spaced repetition** | P1 | Phrases and ragas come back for revision when you are about to forget them. | FSRS scheduler; review intervals logged |
| CO3 | **Durable daily riyaaz plans** | P1 | A plan that survives app restarts and phone changes, adapts when you skip a day. | Temporal workflow per user; resumes after crash in tests |
| CO4 | **Raga knowledge base** | P0 | Ask "How is Bhupali different from Deshkar?"; a cited answer with phrases you can play. | Every sentence cites a KB entry or source; DocuMind's grounded-answer evals |
| CO5 | **Samay chakra and raga map** (added in planning) | P1 | A 24-hour wheel of ragas by prahar and a map of ragas by similarity; "what to practise at 7 pm". | Positions from the KB (time) and from model embeddings (similarity), labelled which is which |
| CO6 | **Ask about this recording** | P1 | "Why did it say Bihag?" The coach answers from the analysis, not from general knowledge. | Grounded in the analysis JSON; claims checked against it |
| CO7 | **Weekly riyaaz letter** (added in planning) | P2 | A short weekly letter in-app (and by email or WhatsApp if the user turns it on) with progress and next week's focus. | Generated from stored summaries; opt-in |

### 5.8 MCP, assistants and DAWs

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| MC1 | **MCP server** | P0 | Tools: `analyse_recording`, `detect_raga`, `detect_tonic`, `transcribe_to_sargam`, `transpose`, `fit_to_instrument`, `generate_theka`, `practice_plan`, `get_progress`, `explain_raga`, `compare_attempt`, `export_notation`. | MCP spec 2026-07-28, stateless Streamable HTTP, OAuth 2.1 + CIMD; passes MCP Inspector and conformance tests |
| MC2 | **MCP Apps UI** | P0 | The swar ladder, taal wheel and notation view open as interactive UIs inside Claude and ChatGPT. | `ui://` resources served as `text/html;profile=mcp-app`, sandboxed, tested in at least two hosts |
| MC3 | **DAW bridges and exports** | P1 | MIDI/MusicXML that drop into Ableton or Reaper; with community Ableton/Reaper MCP servers, an assistant can put a transcribed phrase on a track. | Documented recipe tested with one Ableton MCP and one Reaper MCP server (community projects; verify which are maintained) |
| MC4 | **WebMCP** (added in planning) | P2 | The web app exposes its tools to browser agents via `document.modelContext` (Chrome, experimental). | Behind a flag; same tool schemas as MC1 |
| MC5 | **A2A agent card** (added in planning) | P2 | The coach is discoverable by other agents (A2A Agent Card). | Card validates; one task flow tested |
| MC6 | **Agent Skill** (added in planning) | P2 | A `SKILL.md` "svara-riyaaz" package that teaches an assistant how to use the tools well. | Skill installs in Claude; eval of tool-use quality with and without it |
| MC7 | **Public API and webhooks** (added in planning) | P2 | Developers can call analysis; webhooks on "lesson processed". | API keys, rate limits, signed webhooks |
| MC8 | **n8n node** (added in planning) | P2 | Automations: "when a lesson is processed, post the card to my students' group". | Community node published |

### 5.9 Jugalbandi (added in planning)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| JB1 | **Sawal-jawab** | P2 | Sing a phrase; Svara answers with a phrase in the same raga, like a jugalbandi; you answer back. Instrument voice (sarangi, bansuri), not a human voice. | Every answer passes the grammar automaton; latency from end of your phrase to answer ≤ 400 ms; blind listening check |
| JB2 | **Two phones, one taal** | P2 | Two learners on two phones share one taal clock (sync over the network). | Clock offset between phones ≤ 20 ms on the same Wi-Fi |

### 5.10 Accounts and business

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| AC1 | **Optional sign-in and sync** | P0 | Everything on-device works without an account. Sign in (Google, phone OTP) to sync progress and lessons. | Anonymous use complete; delete account removes every row and file |
| AC2 | **Subscription** | P1 | Free tier plus "Shishya" monthly/yearly via Razorpay (UPI Autopay, cards). | Subscriptions, upgrades, cancellations and failed renewals handled; webhooks verified |
| AC3 | **Teacher tier** | P1 | A guru shares lessons with students, assigns riyaaz, sees progress for students who allow it. | Per-student consent; teacher sees only what the student shared |
| AC4 | **Lesson packs** | P2 | Gurus sell lesson packs; payouts via Razorpay Route. | Split payout tested in Razorpay test mode; GST invoice |
| AC5 | **Family and child accounts** (added in planning) | P1 | Parent-managed accounts for children, with verifiable parental consent (DPDP). | No tracking or targeted advertising of children; parental consent flow per DPDP Rules (verify the current requirements) |
| AC6 | **Export and delete my data** | P0 | Download everything; delete everything. | Export in open formats; deletion verified by test |

### 5.11 Platform (real-time and reach)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| PL1 | **Installable PWA, offline** | P0 | Install on phone and desktop; Lens, Riyaaz, Laya and Dhun (on hummed input) work offline. | Lighthouse PWA checks pass; offline test in CI |
| PL2 | **On-device inference** | P0 | Pitch, tonic, raga, taal, onset models run in the browser (WebGPU, WASM fallback). | Model sizes within the TRD budget; works on the reference phone and a low-end phone |
| PL3 | **Latency budget** | P0 | Sound to screen ≤ 40 ms; audio output never glitches. | Measured on device (TRD §5.4); audio underruns < 0.1% of render quanta |
| PL4 | **Device tiers** (added in planning) | P0 | Svara measures the device on first run and picks model sizes and frame rates. | Three tiers defined and tested |
| PL5 | **Native shell** | dropped | Chandan, 26 Dec 2026: Svara is a web app, desktop first. It can be installed from the browser and works offline. What the web can't do (TRD §5.4) is said plainly in the app. | None |
| PL6 | **Models page and model cards** | P0 | Every model: data, metrics, licence, limits, size. Like DocuMind's M5. | Every model has a card with real numbers |

### 5.12 Added after the gap check of 26 Dec 2026

Nothing above was cut. These are what the plan was missing.

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| TR1 | **Try it without a mic** | P0 | One tap, no sign-in, no microphone, no instrument: tap the space bar or the screen and the tabla follows you; play a built-in clip and watch it become sargam. This is how someone in an office meets Svara. | With the mic blocked, in a fresh browser, the tabla follows the visitor's taps within 20 s of opening the page and after at most 2 actions |
| TR2 | **The demo for people who don't know ragas** | P0 | A second order for the same 60 seconds: speed up and the tabla follows, hum and your own notes appear, and only then the raga. The musician's order stays too. | Both recorded; the public page opens with this one |
| VC1 | **Talk to it, hands on the instrument** | P1 | "Slower." "Again from the mukhda." "Yaman ka ek palta do." "What did I get wrong?" In Hindi, Hinglish or English, over the tanpura. It knows singing from speaking, stops talking when you start, and answers aloud in the right pause. | EVALS §11: singing taken for speech, command accuracy, reply time, time to go quiet |
| LN13 | **Listen to a browser tab** | P1 | On a computer, point Svara at the tab that is playing a concert; no mic and no room noise. | Chrome and Edge; analysed live on the device; nothing from a tab can be saved, exported or uploaded (enforced in code and tested) |
| KB1 | **The raga researcher** | P1 | An agent that reads the cited sources and drafts each raga's rule file with a citation per rule; code checks it against the grammar and real recordings; a person approves every change. | EVALS §11, measured first on the hand-written files it is not shown |
| EV1 | **Svara against everyone** | P0 | The same clips, the same questions, the same scoring for Svara, for general audio models (Gemini and others available free) and, by hand, for the rival apps that do that job (Sangat and Hum To Notes on hummed tunes, SwaraSense on ragas): Sa, raga, taal, sargam, and how often each says "can't tell". "We do it better" is either measured here or not said. | Prompts and clips committed before the run; published whoever wins |
| EV2 | **Svara-Bench** | P1 | An open test others can run: clips we own, exact answers, the scorer, and accuracy plotted against seconds heard. None was found for models listening to raga music (searched 26 Dec 2026). | Runs with one command; a page and a dataset card; one outside model scored |
| US1 | **Real learners from the first demo** | P0 | An invite link, a one-tap "this felt wrong" button that keeps the moment, and a page of what changed because of whom. | Goal: 50 learners who finish one riyaaz, counted honestly and shown as counted; 5 sessions watched before Phase 3 |
| US2 | **Keep a moment** | P1 | Your best 15 seconds as an upright video, your voice with the strings and the wheel moving to it, made on the phone. | Only from your own microphone; songs, lessons and tabs are refused by code |
| OS1 | **`svara-core` as a package** | P1 | The real-time engine (Sa, swaras, taal, following) on npm and PyPI with a small playable example. | Installs and runs in a fresh project; needs an open licence, which Chandan decides |
| PL7 | **Hindi interface** | P2 | English first, as on CardioSense. Sargam already switches script and the coach already speaks Hinglish. | Every screen, after v1 |

**Added the same day, from arguing against the plan** ([REDTEAM](REDTEAM.md)): these make it one product and give it things no rival had.

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| CN1 | **Carry a phrase** | P0 | Pick up any phrase, anywhere (a concert, your guru, a hum, your own singing), and drop it anywhere: practice, tabla, instrument, words, coach, Claude. It arrives in your Sa. | At most 2 taps from hearing to practising; Sa, timing, ornaments and source survive every hop (round-trip tests for each pair of modes) |
| CN2 | **Just start** | P1 | No mode to pick. It notices alaap, playing in time, speaking or stopping, and joins, listens or keeps quiet. Every move can be undone with one tap or one word. | EVALS §11: right about what you are doing; joins wrongly at most once in 20 minutes; plays nothing until you allowed it once |
| SB9 | **Find it by singing** | P1 | "Where did guruji sing this?" Sing it; every place in your lessons and your own riyaaz lights up, whatever the pitch or speed. | EVALS §11: the right place in the first 5 answers |
| GM1 | **Who hears it first?** | P1 | A clip plays. You and Svara both listen, and either can say "sure". See who knew first, who was right, and which phrase gave it away. No mic, no sign-in. | Clips we own; Svara's answer is computed live, never staged; opt-in answers become the human line in Svara-Bench |

## 6. The wow moments (signature UI; full specs in [DESIGN](DESIGN.md))

1. **Sa lock.** A blank ladder breathes while it listens; the Sa line rises and settles like a plucked string coming to
   rest. "Sa = D, sure."
2. **Hum to sargam.** You hum; an ink line draws; then the letters सा रे ग crystallise out of the line where it held
   steady, while meends stay as curves.
3. **The raga narrows.** Candidate cards stand in a row, and each one steps back as the evidence rules it out,
   leaving the reason under it ("komal Ni heard: not Yaman").
4. **The tabla follows you.** Speed up; the taal wheel's hand stretches to keep up; on the tihai's last "dha" the wheel
   lands on X with a thump you can feel (haptic).
5. **The page follows the hour.** The light on the page takes the colour of the raga's prahar: pale dawn for Bhairav,
   dusk for Yaman, deep night for Darbari.
6. **Your guru, in two inks.** In Sabak, the guru's line is ink and yours is pencil on the same ladder, so you see
   exactly where you differ.
7. **A swar ladder inside Claude.** Ask a question in an assistant; the ladder opens in the chat and plays.
8. **You ask while you play** (added 26 Dec). Hands on the harmonium: "thoda slow". The tabla eases down and lands on sam; nobody
   touched the phone.
9. **Your guru's phrase finds itself** (added 26 Dec). You sing a line; months of class recordings fan out and every place it was
   ever sung lights up.
10. **You against Svara** (added 26 Dec). Both listening, both unsure, and one of you says "sure" first.

## 7. Success metrics

Targets, not results. Model quality bars live in [EVALS](EVALS.md) and are pre-registered there.

| Area | Metric | Target |
|---|---|---|
| Real-time | Sound to pixel, p95 on the reference phone | ≤ 40 ms |
| Real-time | Audio underruns | < 0.1% of render quanta |
| Lens | Time to Sa lock, p50 | ≤ 10 s |
| Lens | Conformal coverage of the raga set at 30 s | within ±3 points of the nominal 90% |
| Laya | Sam landing error, p95, steady tempo | ≤ 30 ms |
| Dhun | Hum-to-sargam note F-measure (onset, 50 ms) | at the EVALS bar |
| Product | Day-7 retention of users who finish one riyaaz | ≥ 30% (target) |
| Product | Riyaaz sessions per active user per week | ≥ 3 (target) |
| Trust | Users who correct a raga label and opt in to share | tracked; no target |
| Business | Free to paid conversion | ≥ 3% (target; Riyaz's reported ratio is ~17% of MAU, a different base) |
| Cost | Server cost per active user per month in production | ≤ ₹5 (target; on-device inference keeps it low) |
| Prototype | Monthly spend | ₹0 |

## 8. Non-goals for v1

- **Carnatic music.** Ragam, talam and gamaka differ enough to need their own grammar and data. Roadmap 2.0.
- **Generating full songs or full-band arrangements.** Svara teaches and accompanies; it doesn't replace musicians.
- **Voice cloning of anyone but the voice owner.** Never.
- **Downloading audio from YouTube or streaming services.** Never. Users bring audio they have.
- **Hosting or sharing notations of copyrighted songs.** Dhun transcriptions stay private to the user.
- **Grading people for exams or certifying levels.** Feedback is for learning, not certification.
- **A social network.** Teacher-student sharing only.

## 9. Constraints

- **Prototype cost ₹0:** Kaggle T4 for training (30 h/week, always `--accelerator NvidiaTeslaT4`), free LLM tiers
  behind the router, Vercel, a free HF Space for the API, GitHub Actions/Codespaces for anything needing Docker or
  Kubernetes.
- **Chandan's PC:** GT 730, 4 threads, no Docker, keep 700 MB RAM free. In-browser AI is tested **on a phone**, not on
  this PC. The PC builds and runs the WASM fallback at low resolution only.
- **Data licences:** most Indian art music datasets are non-commercial (CC BY-NC-SA or similar). Fine for the
  prototype; production needs licences from MTG/UPF or our own consented recordings ([DATA](DATA.md)).
- **Real-time:** the audio thread never waits on the network or the GPU; analysis falls behind gracefully, never
  glitches the drone or the tabla.
- **Privacy:** DPDP Act 2023 and DPDP Rules; children are likely users (parental consent).

## 10. Release phases (summary; details in [PLAN](PLAN.md))

| Phase | Theme | Features |
|---|---|---|
| 0 | Foundations and the audio spike on a phone | PL2, PL3 groundwork |
| 1 | **The 60-second Lens demo** | LN1, LN2, LN3 (first model), RY1, PL1 |
| 2 | Lens depth | LN3 full, LN4, LN5, LN6, LN7, LN11, LN12 |
| 3 | Riyaaz mirror | RY2-RY8, RY11 |
| 4 | Laya | LY1-LY11 |
| 5 | Dhun | DH1-DH10 |
| 6 | Sabak | SB1-SB8 |
| 7 | Dhun-se-Bol | BL1-BL6 |
| 8 | Coach and knowledge | CO1-CO6 |
| 9 | MCP and integrations | MC1-MC6 |
| 10 | Accounts, payments, teacher tier, DPDP | AC1-AC6 |
| 11 | Production infrastructure and hardening | TRD §11-§13 |
| 12 | The film and the room finished, launch | PL4-PL6, LN8, LN9, launch |
| Across phases | Added 26 Dec (PLAN steps A1-A23) | TR1-2, US1, CN1 (1); LN13, KB1, EV1, GM1 (2); EV2 (2, 12); US2, CN2 (4); SB9 (6); VC1 (8); OS1 (12) |
| Later | P2 items | PL7, LN10, RY9, RY10, DH11, BL7, CO7, MC7, MC8, JB1, JB2 |

## 11. Roadmap after v1

- **2.0 Carnatic:** ragam recognition, gamaka-aware transcription, talam (adi, rupaka, misra chapu) with mridangam
  follower; Saraga Carnatic data.
- **2.1 Ensemble:** two-phone jugalbandi (JB2), a guru-led live class mode with a shared taal clock.
- **2.2 Plugin:** Raga Lens as a VST3/AU plugin (JUCE + ONNX Runtime) for DAWs; Laya as a MIDI-out follower.
- **2.3 More instruments:** sitar and sarod meend-aware transcription, santoor, violin; instrument-specific feedback.
- **2.4 Composition tools:** bandish notebook, a structured composition editor in Bhatkhande notation, print-ready.
- **2.5 Research:** publish the streaming conformal raga recognition results (a paper, like CardioSense's track), and the
  synthetic data engine as an open dataset.

## 12. Competitors and what each lacks

| Product | What it does | What it lacks for this job | Source |
|---|---|---|---|
| Riyaz (MusicMuni) | Singing lessons with pitch feedback; large user base | Raga grammar feedback on free singing, taal following, song-to-sargam, published accuracy | [YourStory](https://yourstory.com/weekender/music-learning-app-riyaz-hits-right-note-self-learners-technology) |
| NaadSadhana | 27 instruments, 413 ragas; the band responds to your singing in real time; practice streaks; Apple only; Pro $49.99/yr (US store) | You choose the raga, it doesn't hear it; following your tempo isn't stated (a 2019 review says the tabla "adapts"; step A1 checks); Android and the browser; grammar feedback; published accuracy; your guru's lessons | [App Store](https://apps.apple.com/in/app/naadsadhana/id1348181386) |
| **Naad AI** (closest to our centre) | Open source (MIT), web and Android, 125 raags, one developer, since 17 Nov 2026: live raag, held notes outside the raag with their times, paltas built from your own weak notes, a daily plan that cites your measurements, a guru's recorded phrase to practise against, published accuracy | Following your tempo; class recordings; finding a phrase by singing; how often its rule check is right; taal beyond a set tempo | [README](https://github.com/aninditamondal303/NaadAI), read 26 Dec 2026 |
| **twelveswaras** | 40 Carnatic and 30 Hindustani ragas (Hindustani as a preview), calibrated, says "not sure", an MCP server since 12 Nov 2026. Its recogniser is AGPL: **never read its code** | Practice, taal, following, transcription | [README](https://github.com/twelveswaras/twelveswaras), read 26 Dec 2026 |
| **Sangat** | Hindustani riyaaz in the browser, iOS and Android, free (Pro ₹99/mo): harmonium, tabla and tanpura play a line and wait while you sing it back, then show which notes were off; finds your Sa; hum to sargam; MIDI and MusicXML; says tomorrow what to work on; publishes 99.7% pitch accuracy on nine singers | Following your tempo; notes a raga forbids; meend and fast turns ("hardest", its words); class recordings with two voices; a live raga (it names the closest raga of a song you add); a coach you can ask; MCP | [Sangat](https://getsangat.com/), read 26 Dec 2026 |
| Sadhana AI | Recording to sargam that you correct, then play along with note-by-note pitch scoring; iOS, Android | Weak on dense accompaniment, several voices and ornaments (its words); teacher or student; raga grammar; taal | [Sadhana AI](https://sadhana-ai.com/learn/notation) |
| SwaraSense | Free, open-source (AGPL) raga-aware music workstation: rolling raga guess from the mic, finds Sa, confidence bars; web, Windows, Android; Carnatic first | Measured accuracy; practice; following; it is a studio, not a teacher. **Never copy its code: AGPL** | [GitHub](https://github.com/theflighttechofficial/SwaraSense) |
| Sahana Sabha, SwarDrishti | Carnatic tools that flag out-of-tune notes against a chosen raga; ear training with per-note scores | Hearing which raga; which notes are forbidden and why; following; memory | [Sahana](https://sahana.app/content/tools/swara-detector.html), [SwarDrishti](https://www.swardrishti.me/) |
| Hum To Notes | Hum to sargam with automatic Sa; Apple only, paid | One short phrase; no raga, ornaments, fitting or practice | [App Store](https://apps.apple.com/se/app/hum-to-notes/id6760743927) |
| ROLI AI Music Coach | A coach you talk to while you play, for its own piano hardware; not Indian music | Singing told apart from speech; any Indian music; no hardware needed | [ROLI](https://roli.com/blog/introducing-ai-music-coach) |
| Komal Gandhar | Indian music practice app (verify features) | Verify; no published accuracy found | verify (store listing) |
| Swarganga Raaga Finder | Raga lookup by notes (beta) | Listening from audio; confidence | verify (swarganga.org) |
| Soham Raag Identifier, Swara AI, Riti, ChordNatic | Raga or note identification apps | Calibrated confidence, real-time, grammar feedback, published accuracy | verify (store listings) |
| Matra Studio | Recording to chords, key, melody and a sargam view; invite-only; staff notation beta | Indian structure (raga, taal, ornaments as ornaments); your Sa and instrument fitting; live scoring | [TechBloat](https://www.techbloat.com/software/matra-studio/) |
| Klangio, Songscription | Audio to Western notation | Sargam, komal/tivra, meend, raga awareness | [TechCrunch](https://techcrunch.com/2025/06/30/songscription-launches-an-ai-powered-shazam-for-sheet-music) |
| SwarLipi | Staff or typed notes to sargam (iPad) | Audio input of any kind | [App Store](https://apps.apple.com/app/id6779403674) |
| notesandsargam.com | Hand-made notations of ~400 songs (verify) | Any song; your key; scoring | verify |
| iLehra, TaalMala, Lehra Studio, Bandish | Tabla and lehra loops | Following the player; sam landing with tihais; tuning to Sa | verify (store listings) |
| Moises Studio | Stem separation, chords, practice tools | Indian structure; sargam | moises.ai (verify features) |
| Suno Studio 2.0 | Song generation | Teaching; structure; your own performance | suno.com (verify version) |
| Magenta RealTime 3 | Open weights, listens to live playing and plays along, following its tempo; 8 Dec 2026 | Taal and sam; teaching; phones (it needs an Apple computer) | [Google](https://magenta.withgoogle.com/magenta-realtime-3) |

**Where Svara stands, honestly (about forty products and papers read on 26 Dec 2026, none installed; [the file](../research/rivals-2026-12.md)):**

| Not found | Somebody has it; ours must be measurably better, or say nothing | Everyone has it; ours must simply be excellent |
|---|---|---|
| An Indian music app that says its tabla or lehra follows your **tempo** (the idea itself is from 2007) | Notes the raga forbids (Naad AI, riyaz): ours knows direction and kan, gives a reason with a source, and publishes how often it is right | Tanpura, taal loops, tuner |
| **Finding a phrase in your own recordings by singing it** | A raga name that can say "not sure" (twelveswaras): ours is a set with a promised hit rate, tested on Hindustani in real rooms | Streaks and progress |
| A class recording split into guru, student, singing and talking | Practice from your own weak notes (Naad AI): ours is per phrase, and the phrase can be your guru's | Finding your Sa |
| Following **and** raga terms **and** memory in one product | Hum to sargam (Sangat, Hum To Notes): ours keeps meend and ornaments as curves | MIDI and MusicXML export |
| **All of it joined by one phrase you can carry** | An MCP server (twelveswaras, for raga names): ours practises, transcribes and compares | |
| | A test of who hears ragas best (UniVerse includes some): ours is only raga music, against seconds heard | |

The word "first" is not used at all. The left column is said as "I found no other", with the date.
