<div align="center">

<img src="docs/media/film.webp" alt="A woollen girl reaches for a high note beside a gramophone. She finds it, and the grey room bursts into colour." width="800">

# svara

**The practice partner for Indian music that follows you.**

Tap, and a tabla joins in at your tempo. Hum, and your tune hangs in the air as wool, with its notes on it.<br>
Sing with a tanpura, and it tells you which note leans, which way, and by how much.

</div>

---

Practice apps give you a metronome and ask you to keep up. A person sitting beside you does the opposite: they listen, they follow, and
then they say one useful thing. Svara is built to be that person.

It runs in the browser, on your own machine. What you sing never leaves the page, there is nothing to install, and it opens with a film.

## What it does

<table>
<tr>
<td width="50%"><img src="docs/media/tabla.webp" alt="The tabla has just landed on sam: the beads of the taal are lit and the girl throws up her arms."></td>
<td><h3>A tabla that follows you</h3>Tap a key, or the drum itself. After four beats it joins you on the count, speeds up and slows down with you, and
closes with a <b>tihai</b> that lands on <b>sam</b>, together. Teentaal, ektaal, jhaptaal, keherwa, rupak and dadra, stroke by stroke, on two
drums that are a physical model of the skin and tuned to your Sa.</td>
</tr>
<tr>
<td><h3>A tanpura that listens</h3>Hum once and the strings come to your pitch. Sing, and they part to make room for your voice. Every note you
hold leaves a bead where it really was, so you can see a note that leans before anyone tells you.</td>
<td width="50%"><img src="docs/media/drone.webp" alt="A sung line winds out of the horn as pink yarn across the strings of a tanpura, with beads on the held notes."></td>
</tr>
<tr>
<td width="50%"><img src="docs/media/drone-says.webp" alt="Svara says: Your Ga sits low. Four of four times, by about 24 cents."></td>
<td><h3>One thing worth another try</h3>Not a score out of a hundred. <b>"Your Ga sits low. 4 of 4 times, by about 24 cents."</b> Then it plays you that Ga,
and gives you the turn.</td>
</tr>
<tr>
<td><h3>A room, not a dashboard</h3>Everything hangs in one woollen room, and all of it can be plucked. The girl who lives there listens while you
sing, claps the taal, and throws her arms up when you both land on sam. Seven colours, dyed live into the wool.</td>
<td width="50%"><img src="docs/media/room.webp" alt="The room: a tanpura, tabla, cassette, record, bells and film strip hang on threads around a pink gramophone, with the girl behind it."></td>
</tr>
</table>

## Measured, not claimed

Every target is written down and committed **before** the measurement it judges, the measurements run on GitHub's machines with the exact
engine file that ships, and a committed target can't be edited afterwards: CI refuses.

| | Svara | |
|---|---|---|
| Finding tabla strokes, within 25 ms of the player's own | **94.2%** | 2,313 strokes of a real player; the usual method finds 89.0% |
| Telling a voice from silence and hearing its pitch, live | **92.1%** of all moments | 30 singers; pYIN, which hears the whole recording first, gets 86.9% |
| Hearing you over its own tanpura | **0.8 points** lost | 30 singers, the drone coming back 14 dB under the voice from a simulated room |
| Holding your tempo, 60 to 120 matras a minute | **within 1.6%** | 200 simulated players with human timing |
| Catching a sudden change of 10% | **2 matras** | the same |
| Staying on the right count with a messy player | **99.6%** of matras | taps missing, doubled and stray |

Every number, with its bar, its data and its interval, is in [results](results/README.md).

## How it works

```mermaid
flowchart LR
  you([you: a tap, a stroke, a voice]) --> ear
  subgraph engine [one engine: Rust, 1 WASM file, on the audio thread]
    ear[ear<br>strokes and onsets] --> follow[follower<br>40 explanations of your pulse]
    voice[voice<br>pitch, 100 times a second] --> held[held notes, your Sa]
    own[its own tanpura and tabla<br>taken out of the microphone] --> ear & voice
    follow --> play[tabla and tihai<br>planned ahead, to land on sam]
  end
  you --> voice
  play --> speakers([you hear it in time])
  held --> room[the room<br>WebGL2, one canvas]
  follow --> room
```

- **It plays ahead of time.** Sound takes time to reach you, so a partner who reacts is always late. The follower keeps several explanations
  of what you are doing (the next matra, half a matra, a slip, speeding up), and the tabla is played for where you are *about* to be.
- **It knows who is leading.** People land a little early against a beat they hear. A follower that mistakes that for speeding up runs away
  together with you. This one is told what you heard, and tells a habit from a wish.
- **It hears you, not itself.** The engine makes the tanpura, so it knows exactly what to subtract from the microphone.
- **One file everywhere.** The WASM file in your browser is, byte for byte, the file that is measured ([ADR-0006](adr/0006-one-wasm-file-everywhere.md)).
- **The phrase is the common thread.** What you hum, hold or practise is one kind of object, with rights that can only get narrower
  ([`core/svara-schema`](core/svara-schema)).
- **The film is code.** The girl, the horn, the light and the music are [built from nothing by scripts](film/README.md), and the last frame
  of the film is exactly the first frame of the app.

## Run it

```bash
cd frontend/web && npm ci && npm run dev     # then open http://localhost:3310/room
```

The engine is already built. To change it: Rust with the `wasm32-unknown-unknown` target, then `bash core/build.sh` and `bash core/check.sh`.
The checks for everything else: `cd backend && uv sync && bash tools/check.sh`.

## Read more

| | |
|---|---|
| [Design](docs/product/DESIGN.md) | The idea, the film, the room, the seven colours, the cursor that plays, every state |
| [Results](results/README.md) and [evals](docs/product/EVALS.md) | What is measured, on what, against what |
| [Architecture](docs/product/TRD.md) and [decisions](adr/) | The engine, the models, the data, and why |
| [Product](docs/product/PRD.md) and [the case against it](docs/product/REDTEAM.md) | Who it is for, and the plan argued against itself |
| [Rivals](docs/research/rivals-2026-12.md) | Forty apps and papers, read before writing any of this |

**Next:** lessons that play a line and listen to you sing it back · your own teacher's recording, cut into lines to practise · a concert
you can listen to together, raga and all.

---

Made by [Chandan Singh](https://github.com/cs-gitrp). The code is open to read; all rights reserved ([licence](LICENSE)).
How long each part of a drum rings was measured on strokes by mmiron (CC0) · letters by [Ek Type](https://github.com/EkType/Anek) (OFL) · orchestra from VSCO 2 Community Edition (public domain).
