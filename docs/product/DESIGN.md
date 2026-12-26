# Svara: Design

**Status:** planned, 24 Dec 2026 · Follows the `chandan-design` skill (top 1%, own identity, alive, every state designed)
· Companion: [PRD](PRD.md) §6 (wow moments), [TRD](TRD.md) §5 (real-time engine that makes it possible)

## 0. Read this first: the look is open again (26 Dec 2026)

**Chandan's brief for the front end:** *research extensively; be as dynamic, motionful, punchy and clean as possible; the full
experience; the best UI of any of his projects.* This is the wow project. It has to be the best one.

**What stays from below:** the ideas that come from the instrument and could belong to nobody else. Strings that hang slack and
tighten when Sa is found; the taal wheel as a tabla's face; notation marks drawn as our own; meend as a curve that never breaks
into notes; months woven into a cloth; the hour of the raga; every state in §7; the performance and accessibility rules.

**What is thrown out:** the skin. Cream tabla-hide paper, dark wood, brass, vermilion accents, a soft serif with one italic word
("Hear the *raga*."). On 25 Dec 2026 Chandan turned down exactly that family on Distill as looking like any other generated page. An
Indian music app in cream, maroon, gold and paisley is also what everyone expects. §3's colours and type and the headline style in
§4.11 are **not** decisions any more. The mechanics under them are.

### 0.1 Before any real screen (step A3)

1. **Research, properly.** At least 20 references, opened in a real browser, scrolled to the end, played with, and filmed in frames,
   on a phone width too. Not landing pages in general. Four shelves:
   *things you play* (music toys, instruments, rhythm games, synth interfaces) · *things that move beautifully* (this year's most
   awarded motion and sound sites) · *seeing sound* (concert visuals, spectrogram art, live-coding stages) · *Indian graphic life that
   isn't a cliché* (film-title lettering, cassette sleeves, concert posters, matchbox labels, tabla makers' stamps). Then the rivals:
   Sangat, NaadSadhana, SwaraSense, on screen, so we never look like them.
   For each: what it does to you, the principle, what we take. Never the look. Kept in `docs/design-research/`.
2. **Three worlds, not three palettes.** Each is a working piece with real sound and the real follower, on the same moment: *you tap, the
   tabla joins, you speed up, it lands on sam*. If two could swap logos, one of them isn't finished.
3. **Judged by someone who didn't make them** (a fresh reviewer with `chandan-design`'s taste notes), on a phone and on the PC. Pick
   one, say why in five lines, show Chandan all three, and carry on building without waiting. If he points at another, move.

### 0.2 What it must feel like

- **Sound in one tap, delight in five seconds.** The first thing a stranger does makes music.
- **It is an instrument, not an app about music.** No dashboard, no sidebar, no cards in a grid. The whole screen plays.
- **Every movement is caused by sound.** Pitch, loudness, onsets, the taal clock, the model's doubt. Nothing loops for decoration. When
  the room is silent, the screen is nearly still, and that stillness is beautiful too.
- **Punchy.** Big, few, sure. One act on a screen. Hits land on the beat and you feel them: weight, squash, recoil, haptics.
- **Clean.** Strong flat colour, great type, lots of nothing. When it's loud, it is loud with three things, not thirty.
- **One world, no pages.** Moving from Lens to practice to your guru is a camera move, and the phrase you picked up travels with you in
  your hand (CN1). Nothing reloads, nothing cuts.
- **Doubt is visible.** "Can't tell yet" is the most interesting state in the product. Draw it so people watch it.
- **Playable everywhere.** Strings can be plucked, the wheel can be spun, letters can be flicked, the failure page makes a sound.
- **Sound is designed too:** the taps, the lock, the miss, the landing. In the user's Sa, always.
- **3D or shaders where they earn it:** a tabla head that really dents, strings with real tension, a concert's melody as a landscape.
  Never where flat is clearer.

### 0.3 The moments added on 26 Dec that need a design

Tap to play with no mic (TR1) · picking a phrase up and carrying it (CN1) · it joins you by itself (CN2) · months of lessons fanning
out as you sing (SB9) · you against Svara (GM1) · talking to it with your hands full (VC1) · the 15-second video, which must look good
with the sound off (US2) · the comparison page, including the rows we lose (EV1).

### 0.4 Not negotiable

60 fps on the reference phone **while the models run**, and on the GT 730; the picture never steals time from the audio thread. Both
themes designed. Reduced motion gets a complete, still, beautiful version. Every state in §7. Phone first: that is where it is played.
Skills to use: `chandan-design` first and always; then `animate`, `motion-design`, `choreograph`, `gestures`, `apple-design`,
`emil-design-eng`, `threejs-shaders` and `threejs-performance` when that is what is being built.

## 1. The idea

> **Svara draws sound the way Indian music writes it.** The screen is the instrument itself: strings that tighten when
> Sa is found, a tabla head that turns as the taal, a harmonium whose keys breathe. Everything is written in
> Bhatkhande's own notation marks, and the light on the page follows the hour of the raga.

Each mode is a real object from Indian music, made alive:

| Mode | The object | What it is on screen |
|---|---|---|
| Lens | **The swar ladder**: seven strings | Horizontal strings, one per swara of the octave; your melody is a line of light moving along them. Before Sa is found the strings hang slack; when Sa locks, they tighten |
| Riyaaz | **The tuned string and the weave** | The same strings, now with a shruti strip per swara; months of practice woven into a cloth, one thread per day |
| Laya | **The tabla head** | The taal wheel is a tabla's face: matras as beads on the gajra ring, X 2 0 3 marks, the black syahi at the centre that pulses with the bayan |
| Dhun | **The scroll over the harmonium** | Sargam scrolls over a real-proportion harmonium (or keyboard, bansuri, ukulele) whose keys sink and breathe |
| Sabak | **The guru's notebook, two inks** | The guru's line in ink, yours in pencil, on the same strings |
| Dhun-se-Bol | **The poet's page** | Syllables as beads on the melody thread, laghu । and guru ऽ marked above, the way Hindi chhand is written |
| Coach and map | **The samay chakra** | A 24-hour wheel of ragas by prahar, with a constellation of similar ragas inside |
| MCP inside Claude | **A pocket ladder** | The same strings, compact, inside the host's chat |

**Identity test (hide the logo):** strings tightening to a Sa, Devanagari sargam with komal underlines and tivra strokes, a
tabla face with X and 0, laghu-guru marks over lyrics. Nothing else looks like this. It could not be a skin on any other
product.

**What we must not repeat:** DocuMind's ink-and-paper with one highlighter, and CardioSense's contour line-drawn world.
Svara's material is **instruments**: tun wood, tabla skin (khaal), the black syahi, brass, gut string, and lamp light.

## 2. References (the principle, never the look)

| Reference | What we take |
|---|---|
| rasa.com and rasa.com/mantle (Chandan named) | A page that builds itself as you scroll; the product demo keeps playing |
| Ableton's Learning Synths / Learning Music | Teaching by touching the sound: every concept has a playable toy next to it |
| Teenage Engineering product UIs | Controls that feel like physical objects, few and exact |
| Bhatkhande notation (Kramik Pustak Malika tradition) | The marks themselves: komal underline, tivra stroke, octave dots, X 2 0 3 under matras, meend arcs |
| Ragamala paintings | Each raga has a time, a mood and an image; we use the time (prahar light), not painted figures |
| Real tabla and tanpura | Proportions of the syahi and gajra; how a string moves when plucked (decay, not a loop) |

## 3. Visual language

### 3.1 Colour

Two themes, each designed (not inverted). Names come from the instrument materials.

| Token | Din (day) | Raat (night riyaaz) | Use |
|---|---|---|---|
| `--khaal` (base) | #F2EADB (tabla skin) | #16110D (tun wood, deep) | Page background |
| `--khaal-1` (surface) | #F8F2E7 | #211912 | Cards, sheets |
| `--khaal-2` (raised) | #FFFCF6 | #2B2119 | Popovers, active sheet; 1 px edge `--edge` |
| `--edge` | #DCCFB9 | #3B2F24 | Every surface edge in Raat (surfaces never blend) |
| `--syahi` (ink) | #1C1A1E | #EFE5D3 | Text, melody history, notation |
| `--syahi-2` | #5A5258 | #B9AC98 | Secondary text (≥ 4.5:1 on its base) |
| `--string` | syahi at 22% | syahi at 26% | Swar strings at rest |
| `--diya` (gold, the live sound) | #B87A12 | #E6A93C | The moving "now" bead and the live ink |
| `--sindoor` (vermilion) | #C8402A | #F0634A | Sam, varjya marks, the one strong accent |
| `--patti` (leaf) | #3C7A4C | #6FBF84 | Correct notes in play-along (always with a shape, never colour alone) |

Contrast is checked for every text pair (≥ 4.5:1) and for the live ink against both bases. Colour never carries meaning
alone: play-along marks are filled leaf seals (right) vs hollow vermilion rings with a cents number (off).

### 3.2 The prahar light

The page carries a very soft wash (≤ 6% opacity, a single radial light from the top edge, like a lamp or the sky) whose
hue follows the current raga's time. It is a light, not a gradient pill:

| Prahar | Example ragas | Light |
|---|---|---|
| Dawn (4-7) | Bhairav, Lalit, Ahir Bhairav | Pale rose-gold |
| Morning (7-10) | Todi, Bilawal, Asavari | Clear pale gold |
| Midday (10-13) | Sarang family | Near-white heat |
| Afternoon (13-16) | Bhimpalasi, Multani, Patdeep | Amber |
| Dusk (16-19) | Puriya, Marwa, Shree | Rose-indigo |
| Evening (19-22) | Yaman, Bhupali, Kedar, Bihag | Indigo |
| Night (22-1) | Malkauns, Darbari, Bageshri | Deep blue-black |
| Late night (1-4) | Sohini, Basant, Paraj | Cool violet-grey, the hour before dawn |

When no raga is known, the light follows the user's local clock. Reduced-transparency settings turn it off.

### 3.3 Type

| Role | Font (open licence; verify each) | Notes |
|---|---|---|
| Display, Latin | Instrument Serif (OFL) | Big, tight: "Hear the *raga*." One word in italic |
| Display and sargam, Devanagari | Tiro Devanagari Hindi (OFL) | सा रे ग म प ध नि on the strings; its italic for the voice word in Hindi headlines |
| UI, Latin + Devanagari | Hind (OFL) | Designed for both scripts together; one family for all UI text |
| Numbers (cents, Hz, ms) | IBM Plex Mono (OFL) | Tabular figures; "−12¢", "146.8 Hz" |

Sargam has a **script switch**: Devanagari (default for Hindi UI), Latin (S R G m P D N, default for English UI), or both.

### 3.4 The notation glyph set (our own SVG, drawn to match Tiro's stroke)

| Mark | Meaning | Drawing |
|---|---|---|
| Underline under a swara | Komal (re, ga, dha, ni) | Short straight bar, ink weight 1.2 |
| Vertical stroke above Ma | Tivra Ma | Thin tick, slightly leaning |
| Dot below / above | Mandra / taar octave | Round dot, diameter 0.18 em |
| Arc over notes | Meend | Arc whose height follows the real glide depth |
| Small raised swara | Kan (grace) | 60% size, raised |
| Wavy line | Andolan | Amplitude and wavelength follow the measured rate and depth |
| Parentheses | Khatka / murki | Thin |
| X, 2, 0, 3 under the matra grid | Sam, taali, khali | Sam X in vermilion; 0 drawn as a hollow circle |
| । and ऽ above syllables | Laghu and guru (Bol) | Standard chhand marks |

Ornament marks are **measured**, not stylised: an andolan mark drawn over your Darbari Ga shows your real rate and depth.

### 3.5 Depth and material

Surfaces are layers on the wood or skin: real soft shadows (two layers: contact + ambient), a 1 px edge in Raat, no glass
blur except the bottom sheet over the live ladder (so the music stays visible through it). One radius family: 14 px for
sheets and cards, 10 px for controls, fully round for beads and seals. Siblings always share a radius.

### 3.6 Iconography

Line icons drawn from the instruments themselves (harmonium bellows, bansuri holes, keyboard keys, ukulele, a singer's
open mouth, tabla pair, tanpura gourd), 1.5 px strokes, rounded ends, in one set. No stock icon pack.

## 4. Signature screens

### 4.1 Lens: the swar ladder

```text
 phone, portrait                                       raga light: indigo (Yaman, evening)
 ┌──────────────────────────────────────────────┐
 │  Sa = D · sure            ◦ 0:42 listened    │  status line (Plex Mono numbers)
 │                                              │
 │ सां ─────────────────────────────────────────  │  taar Sa (dot above)
 │ नि ─────────────────────────────╮───────────  │
 │ ध ─────────────────────────╭────╯─────────── │  ink trail flows left; width = loudness,
 │ म॑ ━━━━━━━━━━━━━━━━━━━━━━━━╯━━━━━━━━━━━━━━━  │  opacity = pitch confidence
 │ ग ─────────╭──────╮────────────────────────● │  ● gold "now" bead at the right edge
 │ रे ────────╯──────╰──────────────────────────  │
 │ सा ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │  Sa and Pa strings slightly heavier
 │ ┄ ग॒ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄ ┄   │  varjya strings muted: dashed, 15%
 │                                              │
 │ ╭────────── pakad heard: N R G · R S ──────╮ │  phrase lights in place on the strings
 ├──────────────────────────────────────────────┤
 │ ▁▁▁  Yaman                     sure, 0:31    │  bottom sheet (peek)
 │      ruled out: Bilawal (tivra Ma heard),    │
 │      Yaman Kalyan (no shuddh Ma)             │
 │  ◯ taal: teentaal · matra 9 · 0 khali        │  mini taal wheel
 └──────────────────────────────────────────────┘
```

- Time runs right to left like water; the "now" is a gold bead on the right edge, at the exact pitch.
- **The strings respond to the music:** when the voice holds a swara, that string vibrates (a damped standing wave whose
  amplitude follows how close you are: in tune = a clean, slow shimmer; off = a beating wobble). This is the riyaaz idea
  made visible: in tune strings ring cleanly.
- **Grammar made visible:** once the raga set is a single raga, the varjya strings dampen and go dashed; the vadi and
  samvadi strings get a faint second line (a sympathetic string, like a sitar's taraf).
- **Uncertainty made visible:** ink opacity = pitch confidence; the raga panel shows a set; the Sa line stays slightly
  slack until "sure".
- Bottom sheet snap points: peek (the set + one line), half (reasons with timestamps, tap to replay), full (raga card:
  aaroh, avaroh, pakad you can play, time, similar ragas, sources).
- Desktop: the ladder takes two thirds; the raga card and taal wheel live on the right, never a third empty column.

### 4.2 The raga narrowing (PRD wow 3)

Candidate cards stand in a row in front of the ladder (half-sheet). Each card's emblem **is the raga's own pakad drawn
as a line** (generated from the KB, so every raga has an honest, unique sigil). In "Can't tell yet", all cards are equal
and breathe slowly in time with the tanpura. As evidence arrives, a ruled-out card steps back in depth (scale 0.94, blur
1 px, opacity 0.45), its emblem un-draws, and a caption remains under it: "komal Ni heard at 0:42". When one remains, it
comes forward and its emblem traces itself once over the ladder. Never more than 5 cards; others fold into "+3 more".

### 4.3 Sa lock (PRD wow 1)

1. **Listening:** strings hang slack in gentle catenary curves, swaying very slightly with room sound (amplitude from the
   input level, so it means "I'm hearing the room").
2. **Candidates:** faint ghost Sa lines appear at the candidate tonics (e.g. D and A), labelled "Sa?"; the true Sa is not
   claimed.
3. **Lock:** the winning line rises into place and **all strings tighten** at once: they pull straight with a spring
   (stiffness 320, damping 16: one visible overshoot), then the Sa string gets a pluck: a standing wave that decays over
   1.2 s. Labels slide in from the left edge. Status: "Sa = D (146.8 Hz) · sure".
4. Tapping the Sa label opens the **khoonti** (tuning peg) control: twist to move Sa by semitones, drag for cents; "sing
   your Sa" button.

### 4.4 Hum to sargam (PRD wow 2)

As you hum, the gold ink draws. When a stable note is recognised (R6), the ink at that spot **pools and crystallises**:
the Devanagari letter is revealed by tracing its own stroke path (280 ms), sitting on its string with its komal/tivra
mark. Meends remain curves and receive a thin arc; andolans keep their wave. Kan appear as small raised letters. The
result is genuine notation, drawn out of your own line, never a pasted string of letters.

### 4.5 Laya: the tabla head

```text
                 X (sam, vermilion)
             ●  ●  ●  ●
          ●               ●  2
        ●     ╭───────╮     ●
   3   ●      │ syahi │      ●
        ●     ╰───────╯     ●
          ●       \       ●
             ●  ●  ○  ●        0 (khali, hollow)
                needle → current matra
   ───────────────────────────────────
   teentaal · 96 bpm   ◁ tempo ribbon ▷   [tihai]  [headphones ✓]
```

- The wheel is a tabla face seen from above: an outer **gajra** ring with one bead per matra (vibhag gaps wider), the
  **maidan** (skin) ring, the black **syahi** at the centre.
- **Strokes are visible:** dayan strokes ripple the maidan from the edge (Na, Tin at the rim; Tun at the centre); bayan
  strokes pulse the syahi; a "ghe" glide shows as the syahi swelling and relaxing.
- **The needle** sweeps the matras. Behind it, a faint **tempo ribbon** shows the last 30 s of tempo as a line: you can
  see yourself speeding up.
- **You vs the tabla:** a second, pencil-thin needle shows where *you* are (from R9). When you drift, the gap is visible;
  when you are together, they overlap.
- **Sam (PRD wow 4):** on X, the whole wheel thumps (scale 0.985 → 1 with a fast spring), the X bead flashes vermilion,
  and the phone vibrates (Android). On a tihai, the three repetitions are drawn as three arcs racing towards X; the third
  lands with the thump.
- **Tempo control:** drag the needle around to set tempo by feel; or clap. The tabla's pitch (tuned to your Sa) is a small
  gatta (wooden block) on the rim you can nudge.

### 4.6 Dhun: the scroll over the harmonium

- Top 55%: sargam scrolls right to left, synced to the audio clock, on the same strings as the ladder (one language).
  Ornaments as curves.
- Bottom: the instrument, drawn at real proportions: a harmonium with white/black keys and the bellows edge; a 32-key
  keyboard; a bansuri with six holes that fill (half-holes half-filled) for the coming note; ukulele fretboard with dots.
  Keys sink 2 px and the reed "breathes" (a soft shimmer) while held.
- **Play-along:** your own line is drawn in gold over the reference ink; each note gets a seal: filled leaf (right), hollow
  vermilion ring with "+28¢" (off). Phrase scores appear as small numbers at phrase ends, never a giant percentage.
- **Simplify** is a slider with three stops (Original, Easier, First steps); the notation morphs between them (ornaments
  fold into their notes, fast notes merge), so you see what was simplified.
- **Loop** is chosen by dragging two brass clips onto the scroll; they snap to phrase ends; speed is a dial (50-100%).

### 4.7 Sabak: two inks

The lesson page looks like a riyaaz notebook: date, raga and guru's name in Tiro italic at the top; the timeline below with
segments coloured by who is speaking or singing (guru singing = ink band, guru speaking = ink outline, you = pencil). The
lesson card sits beside: each line ends with a small brass tab "[04:12]" that plays that moment. In copy mode, the guru's
phrase is drawn in ink on the strings, and your attempt draws in pencil over it, live; differences are shaded between the
two lines.

### 4.8 Dhun-se-Bol: the poet's page

Melody on the strings, syllables as beads threaded on it: a laghu is a round bead, a guru a long bead twice the length,
with । and ऽ above. Long notes that carry an open vowel glow faintly gold. Each line has three options stacked like
pages; swipe through; tap a word to see alternatives that keep the fit. The radeef is shown at the line end in vermilion
for ghazal forms. "AI-assisted lyrics" label is always visible, small.

### 4.9 Riyaaz progress: the weave

Months of practice become **cloth**: seven vertical warp threads (the swaras of the raga you practise), one horizontal
weft thread per day. Where your swara was in tune, the weft passes cleanly; where it was off, the thread kinks by the
measured cents (sharp up, flat down); thicker where you spent more time. Over weeks, a learner literally sees their cloth
become even. Tap a day's thread to open that session. A plain table view is one tap away (and is what screen readers get).

### 4.10 Samay chakra and the raga map

A ring of 24 hours like a sundial; ragas sit at their time as small pakad sigils; the current hour is lit by the prahar
light. Inside the ring, a constellation from model embeddings (labelled "how our model hears similarity", distinct from
the tradition's time on the ring). Tap a raga: its pakad plays over the tanpura and the sigil draws itself. Canvas 2D; 50
ragas are cheap.

### 4.11 Home page: "a riyaaz from dawn to night"

A self-playing, scroll-built story (Chandan's favourite form). Sound only after a tap ("Tap to hear").

| Chapter | Prahar light | What builds |
|---|---|---|
| Opening | Pre-dawn | One slack string. "Hear the *raga*." Tap: it plucks, and seven strings tighten into the ladder |
| Lens | Dawn (Bhairav) | A real recording's analysis replays at true scale: Sa lock, ink, narrowing cards |
| Riyaaz | Morning | A Ga string beating, then settling as the singer corrects; a varjya string dampens |
| Laya | Midday | The tabla head; scroll speed drives the tempo; the needle lands on sam as the chapter ends |
| Dhun | Afternoon | A hummed line crystallises into sargam; harmonium keys light |
| Sabak | Dusk | Ink and pencil lines converge as a student copies the guru |
| Bol | Evening | Syllable beads thread onto a melody |
| Coach + map | Night | The samay chakra turns to the present hour |
| MCP | Midnight | A pocket ladder opens inside a chat window |
| Footer | Back to dawn | The letters सा रे ग म प ध नि sit on strings; poke one and it rings its note (in C#, or your Sa if known); they dip together on each sam of a slow teentaal |

All chapter demos use real outputs from our own test recordings, recorded once and replayed (labelled as replays). No
fake data.

### 4.12 Models and evidence pages

- **Models page (PL6), "the instrument cabinet":** each model is a labelled drawer: what it hears, size, latency on the
  reference phone, licence, and its key metric drawn as a tuning meter with the confidence interval as the needle's
  shadow. Opening a drawer shows the model card.
- **Evidence page, "the register":** calibration as a reliability diagram drawn in ink, coverage per listening length as
  a row of small conformal-set icons, failure gallery (clips the model got wrong, with why), pre-registered bars shown
  next to results with the date they were set.

### 4.13 MCP Apps (inside Claude/ChatGPT)

The pocket ladder (320 px tall), the taal wheel and the score view. They read the host's light/dark preference through
the bridge and use Din or Raat accordingly, keep the strings and notation marks, and drop the prahar light (hosts have
their own chrome). A play button plays the reference phrase.

## 5. Motion

One animation library for UI (Motion for React); live visuals run in our own Canvas loop with a small spring integrator,
driven by the audio clock.

| Motion | Spec | It explains |
|---|---|---|
| String tighten (Sa lock) | Spring k 320, c 16, one overshoot, 450 ms | Tuning: the instrument is now set |
| String pluck | Standing wave, mode 1-3 mix, decay τ 0.4 s | That swara rang |
| In-tune shimmer vs beat | Shimmer amplitude ∝ stability; beat frequency ∝ cents off (capped) | How close you are, felt before read |
| Card step back | Expo out, 320 ms, scale 0.94, opacity 0.45 | Ruled out, with its reason |
| Crystallise | Stroke reveal 280 ms along the glyph path | Your line became notation |
| Sam thump | Scale spring k 600, c 22, 180 ms + haptic 20 ms | The cycle came home |
| Tihai arcs | Three arcs, each ends at the matra it lands on, last at X | Structure of the tihai |
| Sheet drag | 1:1 with the finger, velocity-aware snap, rubber band at ends | Physical sheet |
| Weave growth | New weft slides in from the right on session end, 600 ms | A day was added |

Rules: transform and opacity only in the DOM; everything else in Canvas. Durations ≤ 450 ms for UI. Animations never wait
for each other to let the user act. Visual time is aligned to sound with `AudioContext.getOutputTimestamp()`: the pixel
and the stroke you hear coincide (tested by the latency rig).

**Reduced motion:** strings are straight from the start (no slack, no pluck), sam is a static vermilion mark that appears
and fades in 120 ms, cards reorder without depth, crystallise is an instant swap. The melody line still draws: it is
data, not decoration.

## 6. Sound design (added in planning)

- **UI sounds are music in your Sa.** Confirm = Sa-Pa (soft harmonium); open a sheet = a tanpura pluck; error = a muted
  tabla "ta"; toggle = a quiet "tin". All in the current raga when one is set (never a varjya note).
- **Never over your riyaaz:** UI sounds are muted automatically while the mic is listening, so they never pollute
  analysis or your ear.
- Off by default on the website; on in the installed app after the first gesture; one global switch.
- The tanpura starts while models load: **loading becomes the drone.** A bead travels along the Sa string showing "12 of
  15 MB".

## 7. Every state

| State | What the user sees and hears |
|---|---|
| First run, no mic permission | Slack strings, one line: "Svara listens only while this screen is open. Nothing is recorded." Button: Start listening |
| Permission denied | How to allow it in this browser (screenshot-free steps), and "Try Dhun with a file instead" |
| Silence | Strings still; "Play or sing anything." |
| Room noise only | Strings sway faintly; "I can hear the room, not music yet. Come closer or turn it up." |
| Very noisy | "Lots of noise here. Sa may take longer." The Sa candidates stay ghosted longer |
| Out of range | A gold arrow at the top or bottom edge with the octave; ladder offers to shift |
| Can't tell yet (raga) | All candidate cards equal and breathing; "Can't tell yet · 0:08 listened · usually takes 20-40 s" |
| Not a raga I know | Cards fold away; "This doesn't match the 50 ragas I know. It may be a film song, a mishra raga or a raga I haven't learned." |
| Two ways disagree | "My two ways of listening disagree: Bhupali or Deshkar. Listen to their difference →" |
| Model loading | Tanpura drone + bead progress on the Sa string |
| Offline | Quiet status: "Offline. Listening, riyaaz, Laya and humming all work here." Uploads queue |
| Tier C device | Settings only: "Your device runs a lighter Svara: raga updates every 2 s." |
| Upload processing | A riyaaz notebook page fills step by step (separating voices, finding Sa, writing sargam) with real progress |
| Upload failed | What failed and what to do: "The file was too long (2 h). Trim it under 90 minutes or split it." |
| Free plan limit | Says the limit, what still works, and the plan that removes it; never blocks Lens or tanpura |
| Planned feature tapped | "Planned" said quietly in place, with what works today (never on the home page) |
| Empty progress | One weft thread waiting: "Your first riyaaz will weave the first thread." |
| Hundreds of sessions | Weave zooms out to months; a scrubber by month |
| Long names | "Miyan ki Malhar", "Puriya Dhanashree": cards wrap to two lines with balanced breaks; never truncated mid-word |
| Bluetooth headphones | "Bluetooth adds delay. Run the 10-second calibration for Laya." |
| Speakers in Laya | "Headphones give the best follow. With speakers, I remove my own tabla from what I hear." |

## 8. Layout

- **Phones are laid out, not shrunk.** Portrait: ladder 70% height, bottom sheet; Laya wheel centred with thumb controls
  at the bottom; Dhun suggests landscape for keyboards (32 keys need width) and keeps portrait for voice and bansuri.
- **Tablets and desktop:** ladder or wheel on the left two thirds, the explanation sheet as a right column, never an empty
  column.
- **Breakpoints tested:** 360, 390, 820, 1440, 1920 (from the skill's checklist).
- Hover-only controls also appear on touch; minimum target 44 px.

## 9. Native components (our own, everywhere)

| Control | Design |
|---|---|
| Raga picker | A drawer of sigil cards grouped by thaat or by prahar; search in Devanagari or Latin with fuzzy matching ("yaman", "yemen", "यमन") |
| Taal picker | Small tabla faces with their matra counts |
| Instrument picker | Line-drawn instrument silhouettes |
| Sa control (khoonti) | A tuning peg: twist for semitones, drag for cents; "sing your Sa" |
| Tempo | Drag the Laya needle; or a numeric field in Plex Mono with ± steps |
| Sliders (speed, simplify, jawari) | A string with a brass bead; detents where meaningful |
| Toggles | Small brass switch; on = lamp-lit |
| Dialogs and sheets | Wood/skin surfaces with real shadows; never the browser default |
| Tooltips | Ink on skin, appear after 400 ms, never over the live line |

## 10. Accessibility

- Keyboard: Space start/stop listening; L lens switch; arrows move loop clips; T tihai in Laya; every control reachable.
- Screen readers: throttled live region ("Sa found: D", "Raga narrowing: Yaman or Bihag", "Sam") at most once per 2 s;
  the weave and the ladder have table equivalents.
- Haptic taal (LY9) for deaf and hard-of-hearing learners: sam strong, taali medium, khali none.
- Colour-blind safe: play-along uses shape and number as well as colour; varjya strings are dashed, not only dim.
- Captions for every home-page demo with sound.

## 11. Performance (the GT 730 lesson)

- Canvas 2D for the ladder, wheel and scroll. The ink trail is drawn incrementally: shift the previous frame (one
  `drawImage` from an offscreen canvas) and add the newest segment, so cost per frame is constant.
- DPR capped at 2; adaptive quality: if frame time exceeds 12 ms for 30 frames, drop DPR to 1 and switch to uniform-width
  ink; restore after 5 s of headroom.
- OffscreenCanvas in a worker where supported, so the UI thread stays free.
- WebGL only for the optional 3D samay chakra flourish on the home page, and it lowers its own resolution; never in the
  live modes.
- Measured, not assumed: frame times on Chandan's GT 730 (tier B/C path) and the reference phone in every UI check.

## 12. Design checklist (from the skill, per screen)

- [ ] Din and Raat at 360, 390, 820, 1440, 1920; nothing cut, overlapping or sideways
- [ ] Real data: long raga names, one candidate, five candidates, none; one session, hundreds
- [ ] Hover, focus, pressed, dragged, and frames in the middle of each animation (string tighten, card step back, sam thump)
- [ ] Keyboard only, reduced motion, axe scan
- [ ] Frame rate while live (60 fps tier A/B) and no console errors
- [ ] Audio and visuals in sync on the latency rig
- [ ] Every feature that worked before still works
- [ ] Identity test: hide the logo; still unmistakably Svara?
