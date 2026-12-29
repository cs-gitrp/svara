# Svara

**The practice partner that follows you.** Put the phone down and start singing or playing. Svara finds your Sa, a tabla
follows *your* tempo and lands on sam with you, and it tells you in the language of the raga what went wrong: which note is
varjya, when you touched it, by how many cents. The phrase your guru sang in class last week is there to practise against, and
the ones you keep missing come back tomorrow.

It also hears what you didn't sing. Play it a concert and it draws the melody live, turns the taal clock, and narrows down
the raga, saying "can't tell yet" until it is sure. Hum any tune and it becomes sargam in your own Sa, fitted to your
instrument and scored as you play along, or gets words that fit it. Everything works from one thing, **the phrase**: pick one up
anywhere and carry it anywhere. All of it is available to Claude, ChatGPT and your DAW through an MCP server.

Status, 29 Dec 2026: **planned in full, building.** Nothing here is usable yet. Owner: Chandan Singh. Built with Claude, one phase at a time.

**Measured so far** (bars set first, misses included: [results](results/README.md)): the ear finds 94% of a real tabla's strokes to within 25 ms, and
singing is heard over our own drone. The tabla follows players made by rule and **does not yet follow real people well enough**: that is
what is being worked on. What is written above is where this is going, not what it does today.

## The 60-second demo

| Time | What happens on screen | What it proves |
|---|---|---|
| 0-10 s | A phone sits by a laptop playing a Yaman alaap. The swar ladder is blank; a soft "listening for Sa" ring fills. At about 8 s the ladder's Sa line lights and snaps into place: "Sa = 146.8 Hz (D), sure". | Tonic detection, streaming, calibrated confidence |
| 10-25 s | The melody draws itself in ink on the ladder. Tivra Ma glows. The raga panel goes from "Can't tell yet" to "Yaman or Yaman Kalyan" to "Yaman". The phrase "N R G, R S" lights as a pakad. | Live pitch, raga recognition with conformal sets, phrase spotting |
| 25-40 s | Switch to Laya. Clap four times. A teentaal theka starts at your tempo. Clap faster; the tabla follows. On the last cycle it plays a tihai and lands on sam with you. The taal wheel thumps. | Onset detection, tempo following, look-ahead scheduling, bol generation |
| 40-55 s | Switch to Dhun. Hum a folk tune (the recorded demo avoids copyrighted film songs). Sing one note to set your Sa. Sargam scrolls, harmonium keys light up in your key, and a green-red trail scores your play-along. | Hum-to-notes, transposition, instrument fitting, live scoring |
| 55-60 s | In Claude Desktop: "What raga was in that recording, and plan my riyaaz for tomorrow?" An interactive swar ladder opens inside the chat. | MCP server with MCP Apps UI |

**The order for people who don't know ragas** (added 26 Dec 2026; the public page opens with this one): speed up your taps and the
tabla follows (0-20 s) → hum and your own notes appear, in your key (20-40 s) → a concert clip plays and the raga narrows from "can't
tell yet" (40-55 s) → the same thing inside Claude (55-60 s). Anyone can check the first two with their own hands and voice; almost
nobody can check whether it was really Yaman.

## Why it matters (evidence; full citations in [PRD](docs/product/PRD.md#2-the-problem))

- Indian music learners are a real, paying market: Riyaz (MusicMuni) reported 2.7 million downloads, about 150,000
  monthly active users and about 25,000 paid users ([YourStory](https://yourstory.com/weekender/music-learning-app-riyaz-hits-right-note-self-learners-technology)).
- **Most single features of Svara exist somewhere.** Free apps already draw your pitch live, write a hum as sargam, flag a note outside
  the raga and practise the notes you are weak on ([Naad AI](https://github.com/aninditamondal303/NaadAI) is the closest to us; also
  [Sangat](https://getsangat.com/) and [riyaz](https://github.com/anishk23733/riyaz)). [twelveswaras](https://github.com/twelveswaras/twelveswaras)
  names ragas with calibrated confidence and has an MCP server.
- **What was not found** in about forty products and papers read on 26 Dec 2026: an Indian music app that says its tabla follows *your*
  tempo, and one that finds a phrase in your own recordings when you sing it. NaadSadhana's band answers your singing, at a tempo
  you set. No product was found that follows, corrects in the language of the raga *and* remembers.
- **The idea of following is not new.** A robotic Indian drummer followed a sitarist's tempo in 2007, and Magenta RealTime 3 plays along with
  live music today. What Svara adds is the taal: a cycle, its sam, and a tihai that ends on it with you.
- What we read, with quotes and links: [rivals, December 2026](docs/research/rivals-2026-12.md). The case against this plan:
  [REDTEAM](docs/product/REDTEAM.md). "Better than" is said here only once it has been measured on the same clips.

## The files

| File | What it holds |
|---|---|
| [PRD](docs/product/PRD.md) | Vision, problem with evidence, personas, principles, every feature with ID, priority and acceptance, wow moments, metrics, non-goals, phases, roadmap, competitors |
| [TRD](docs/product/TRD.md) | Architecture (diagrams), every component, real-time audio engine, data model, APIs, MCP tools and Apps, A2A card, every model to train, agent design, infra, observability, security, DPDP, payments, risks, licences |
| [DESIGN](docs/product/DESIGN.md) | The visual identity: Bhatkhande notation as the UI language, the swar ladder, the taal wheel, the samay chakra map, motion, sound design, every state |
| [EVALS](docs/product/EVALS.md) | Every metric, dataset, baseline, ground truth source, pre-registered pass bar and CI gate |
| [DATA](docs/product/DATA.md) | Every dataset, model weight and API, with link, licence, size, use and what production needs |
| [PLAN](docs/product/PLAN.md) | Phases with day-level steps, the demo slice first, tick boxes for every deliverable |
| [REDTEAM](docs/product/REDTEAM.md) | The plan argued against itself: each attack, what is true in it, what changed, and the test that would prove us wrong |
| [adr/](adr/) | Decision records: on-device first, conformal raga sets, synthetic data engine, raga grammar as data, stateless MCP |

## How it fits the portfolio

Svara is one of the three "wow" projects next to PitchIQ and Sunwise, alongside the depth projects Distill, Pager and
Greenlight. It reuses:

- **CardioSense**: conformal "can't tell", learner lenses, pre-registered experiments, a FINDINGS ledger.
- **DocuMind**: RAG with citations for the raga knowledge base, the MCP server pattern, the LLM router, evals with
  bootstrap confidence intervals.
- **Distill**: the coach agent's small model is trained through Distill once enough traces exist.
- **The shared platform** (Meridian; its first pieces live in [Distill](https://github.com/cs-gitrp/distill)): agent harness, Temporal, MCP/A2A/AG-UI, LLM gateway, evals,
  observability, Kubernetes, Razorpay.
