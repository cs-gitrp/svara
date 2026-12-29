# Svara: Design

**Status:** direction set by Chandan on 26 Dec 2026; **wool is the identity, decided by Chandan on 29 Dec 2026** · Companions: [PRD](PRD.md) §6,
[TRD](TRD.md) §5 (the engine), [38 references](../design-research/README.md), [films, characters and moving logos](../design-research/film-and-logo.md)

## 1. The idea

> **Svara is a room where everything sounds, and the room answers you.**

A small girl hums along with an old gramophone and can't reach the high note. She listens, tries again, gets closer, and finds it. The
room wakes up, the music spills out of it, and the woollen notes fly at you. When they come to rest they are hanging on threads. They
are the doors of the app. The gramophone's horn has turned to you, and it is listening.

That is the whole product in one move: **you make a sound, something listens, and what was off comes true.**

**What it is not.** Not a typography product: Devanagari and sa re ga appear where they bring joy or meaning, the interface is plain
English, Hindi is a choice. Not an app dressed up as an instrument. Not a dashboard, a menu, or a grid of cards. Indian music is unmistakable
in what Svara knows, plays and teaches; it doesn't have to be the decoration.

**One true thing holds it together.** Two notes that are almost the same *beat* against each other: the sound swells and sinks as many
times a second as they are apart. So in Svara **what is off trembles, at the real rate, and what is in tune stands still.** The film's
picture is moved by it, and so is your own line when you practise. Nobody has to explain it.

## 2. What it feels like

1. **It answers.** Things hang, give, swing, ring and settle. They move because something moved them: a hand, a voice, a drum, a draught
   from something passing. Nothing drifts for ever; things need rests or they look cheap.
2. **It has weight.** How a string gives, how a skin answers, how a bellows breathes, how a needle finds its groove. That goes into how
   things *move*. A button is still a button.
3. **It goes quiet for you.** When you sing or play, everything that doesn't help you is pulled up out of sight on its thread.
   What stays: you, the thing you are following, and the one thing worth fixing.
4. **It is true.** Pictures of sound come from the sound. The girl's film is driven by the measured pitch of the voice you hear.
5. **It is one world.** You never change page. You pull a thread and something comes down.
6. **Doubt is worth watching.** "Can't tell yet" is a thing the horn does, not an error.
7. **Sound in one tap**, no microphone, no account, no word of theory.

**Never:** cream paper, dark wood, antique brass, a soft serif, one word in italics, paisley, near-black with one neon colour.

## 3. The opening film

25 to 30 seconds, its own small film. The app never waits for it.

| | What we see | What we hear |
|---|---|---|
| 0 | A finished still: the girl, the gramophone, rain at the window. **You put the needle down** (live) | Nothing, then the needle |
| 1 | Grey rain light. The horn is the only colour. She listens, very still; one blink; a small wish | The tune, thin and old |
| 2 | She hums along, stretches for the high note and misses. The room trembles with it. She lets go a breath | Two notes rubbing |
| 3 | The gramophone turns a little towards her and plays it again. A second try, closer. A lamp stirs, the curtain | The beats slow down |
| 4 | The third: her hand feels for the note in the air. The trembling slows, and stops. **Nothing moves** | One note |
| 5 | Her eyes open. Then everything: sun, colour to the walls and past them, she is up and dancing | The orchestra that was inside the horn |
| 6 | The notes come at us and past us. She touches the horn; it turns to us and fills the picture | |
| 7 | The horn is live. It closes into the mark, sings its name, and the threads come down around it | The app's own first note |

- **Her voice moves the picture.** `film/score.py` writes one clock from the sound: how far she is from the note, the phase of the beats,
  how loud. Every light, curtain and speck of wool reads it.
- **She is six or seven, 3.5 heads tall or less, and has a will of her own.** She strains, sulks, listens, tries. We fall for her at the miss.
- **Two rates.** She moves on fifteen drawings a second; light and camera move smoothly at thirty. (24 doesn't divide into a 60 Hz screen.)
- **The join hides behind the horn.** It fills the frame, big and flat and turning, and that is where video becomes live. The last beats
  are live, so they can take your colour.
- Skip is always there. Once only, easy to replay. With the sound off the trembling still tells it. With reduced motion: six still pictures
  that change as she gets closer.
- Three styles were tested on the same eleven seconds and the same performance: see `film/`. **Wool it is**, for the film and for all of
  Svara. Everything in it could be touched, a face of felt can sulk and laugh, and the app goes on in the same wool, so the join is a place and
  not a trick. Cut paper stayed flat where the app has depth, and thick oil paint could not carry on into things you touch.
- **A slow line gets the sound and nine stills** (measured from how fast the room's own pictures came, not from what the browser guesses).
  If a film stands still for over a second, the sound goes on and the stills take over. It never keeps anyone waiting.

## 4. The mark

Seven petals fan out of a curved neck, each longer than the last, from the place where the voice starts. A gramophone, a flower, and a
bird that sings; the seven are the notes of the scale. It faces right, towards the name.

- One colour, one filled shape. At 16 px it is drawn again with fewer, fatter parts.
- **It is one object everywhere:** the film's gramophone, the logo, and what listens to you in the app.
- Its states: resting · listening (petals lean to the sound) · singing (each petal is a note, and grows with it) · thinking · **can't tell yet**
  (two petals keep changing places) · asleep (offline).
- Before it is final: check it against registered gramophone marks (the dog's owners, the Recording Academy).

## 5. The main screen

A room with one wall and soft light, and a mobile hanging in it.

- **In the middle, the horn.** One thing to do at once: *hum something.* Or tap anything, or a key, and a tabla falls in with you. The horn
  turns to whoever makes a sound.
- **Around it, on threads, the ways in.** Each is a thing you know by its shape, with a few plain words under it, and each plays when touched:

| Hanging there | Says | Opens |
|---|---|---|
| Two small drums | "Tap. The tabla follows you." | Laya |
| A gourd with four strings | "A drone in your pitch" | Tanpura and riyaaz |
| A record | "Listen to a concert with me" | Lens |
| A cassette | "Your teacher's phrases" | Sabak |
| A pair of bells | "Today's practice" | The coach |
| A strip of film with sprocket holes for words | "Words for a tune" | Dhun-se-Bol |

- **The last thing you played** hangs lowest, nearest your hand: its own real line in wool, with a play button.
- On a phone the mobile is tall: the horn on top, the rest on one long thread you pull down with a thumb.
- Newcomers see three things and "more"; the rest comes down when it is wanted.

**The girl lives here.** When the film is over she comes up from behind the gramophone and stays, as your partner and not as a mascot: every
thing she does tells you something that is true at that moment. She never talks, never blocks a word or a button, and never judges you.

| When | She | What it tells you |
|---|---|---|
| Nobody does anything | looks at what moves, and at you; after a while she dozes off behind the box | The room is awake, and nothing is asked of you |
| It is your turn | puts a hand to her ear, or holds it out to you | The horn is open |
| You sing | shuts her eyes and hums; her hand is as high as your note | You are heard, and how high you are |
| You are a little off the string | trembles, at the real rate | How far off you are |
| You are in tune | stands still | The same thing the string says |
| The tabla plays | claps the taal and waves where it is empty | Where you are in it, the way students are taught to keep it |
| A phrase is played | sings it, and looks along the line | What is sounding now |
| Nothing can be heard, or something failed | shrugs, unsure | It isn't you |
| It worked | is glad for a second, and it is over | |

She keeps the film's two rates: fifteen drawings a second for her, sixty for everything around her, for trembling, and for the instant of a
clap. A fast stroke of the cursor blows through her hair; a tap, and she hops and sings the next note. On a phone she stands behind whatever
button is under your thumb. With reduced motion she is simply there, with the right face.

## 6. Inside

Every part has its own composition. They share the wool, the thread, the light, the horn and the rule about trembling.

| Part | Its own picture |
|---|---|
| **Riyaaz** (built) | The tanpura leans in close and its four strings run across the whole room into the horn. High is high. When you sing, the strings part around the note you are on, so a few cents become something you can see; that string trembles at the real beat and lies still when you are one with it, and the light opens. Notes you held slide onto their string like beads on an abacus: gold when they sat, pale when they leaned. When you stop, it says one thing ("Your Ga sits low"), plays it, and it's your turn |
| **Laya** (built) | Two woollen drums from very near, with the taal as a necklace of balls around them, one for each matra; the bols are said as they are played (from *Bol*), the skins dent under every stroke (from *Skin*), and when you land together the whole necklace flares out (from *Ghera*) |
| **Hum to notes** | Your line comes out of the horn as a thread; where you held a note a bead slides onto it and stays. Tap a bead and it sings |
| **Lens** | The concert's thread runs across; the ragas it could be hang at its end and get lighter or heavier as evidence comes. "Can't tell yet" is a balance that hasn't tipped |
| **Sabak** | Two threads, the teacher's and yours, on the same pins. Where yours sags, that is what to work on |
| **The coach** | The phrases you know hang still; the ones you are losing begin to swing. It hands you one |
| **Words** | Beads on a thread, short and long, waiting for syllables of the same length |

A phrase is always the same thread, whatever screen it is on, and you can carry it in your hand (CN1).

## 7. Colour

**One theme, seven notes.** The screen's tones all come from one accent, the way Material You does it: the wall, the wool, the words. The seven
presets are beads on a thread, sa to ni; an eighth is your own. Touch one and it sounds its note, and its colour runs through the whole room
from that spot. The choice is remembered.

- Tones are made in OKLCH from a hue and a strength, so that every accent has the same lightness steps and text keeps at least 4.5:1 in all of
  them. A test checks every preset and a sweep of own colours.
- Each accent has a companion colour for *you*: your line, your taps, your bead.
- *(The theme's lightness is chosen by trying it with all the accents; the choice goes here.)*

## 8. The cursor chheds

*Chhedna* is to tease someone, and to strike up a tune. Move across a thread and it is plucked; brush a bead and it swings and rings; pass a
drum and it hums. Everything is tuned to the room's Sa and to one raga's notes, so nothing can clash. It is quiet, it gets quieter the
more you do it, it is off while you practise, and one click (or M) mutes it.

- No ring, no trail, no second cursor. The pointer is the browser's own. What changes is the world under it.
- Words never move, and a thing you want to press holds still when you come close and slow down.
- **Touch:** drag a finger across the threads like a harp. **Keys:** arrows go from thing to thing and each sounds as you arrive.

## 9. Letters and words

Anek Latin, heavy and close for the few big words, with Anek Devanagari (one family, both scripts) where Hindi or sargam is wanted. Sargam can be
read as Sa Re Ga or सा रे ग. Words are short and warm and say what to do. No exclamation marks.

## 10. Every state

| State | What happens |
|---|---|
| First visit | The still, and the needle. "Skip" beside it |
| Coming back | The room, with your last phrase swinging a little, as if you had just left |
| Loading | The threads come down one by one as things are ready. Nothing pretends |
| Sound blocked | "No sound came. Is it blocked for this page?" |
| Asking for the microphone | The horn turns and leans in. "I only listen while the horn is open. Nothing is kept." Then the browser's question |
| Microphone refused | The horn folds its petals. What works without it, and how to allow it here |
| Silence | It waits, petals open. "Hum anything." |
| Only noise | The petals flutter. "I hear the room, no music yet." |
| **Can't tell yet** | Two petals changing places; two names on a balance. How long it has listened, and what would help |
| Not a raga I know | The balance hangs empty, and it says so |
| Offline | The horn sleeps beside one word. The tabla, practice and humming go on |
| It failed | One thread has come loose. What happened, and what to do |
| Nothing practised yet | One empty thread: "Your first phrase will hang here." |
| Hundreds of phrases | The threads gather in months |
| Bluetooth | "Your headphones are late by about a fifth of a second. Tap ten times and I'll allow for it." |
| Not built yet | "Planned", in place, with what works today |

## 11. How it is made

- **Film:** drawn off this PC (GitHub Actions, Kaggle) from the scripts in `film/`, which are kept. WebM with an MP4 beside it, colours tagged,
  30 frames a second.
- **The room:** one WebGL canvas. The woollen things are pictures from the same Blender scenes as the film, drawn once as light and shade with
  no colour, so the page can dye them in any accent while they swing. That is how it can look like the film and still cost almost nothing.
- **The girl** is no clip, because no clip can answer. Blender draws her in 298 pieces (21 directions of the head, six pairs of eyes and six
  mouths for each, 23 places for her arms) and the page puts her together, so she can do what nobody drew: look at *your* cursor, clap on
  *this* beat. Her skin and hair are her own; her frock takes the accent.
- **Words and buttons** are ordinary HTML above it, so they can be read, found, selected and pressed by anyone and anything.
- **Movement** is small physics (threads, weights, springs) stepped by the clock. The audio thread never waits for the picture.
- 60 frames a second on a GT 730 with the engine running. If a frame takes too long, resolution goes down before anything else.

## 12. Sizes and people

- **Desktop first:** designed at 1440 and 1920, checked at 1280 and on a small laptop. The phone has its own layout (390, 360), and so has a
  tablet (820) and a phone on its side. Installed from the browser and offline it is the same.
- Everything a mouse does, a finger and a key can do. Targets 44 px or more. Focus is always visible.
- A screen reader hears what matters, at most once in two seconds. Everything on the canvas has its equal in HTML.
- Reduced motion: nothing swings; things fade, and the trembling becomes a number.
- Nothing flashes more than three times a second.

## 13. Before a screen is finished

- [ ] Looked at in all seven accents and one ugly own colour, at every size in §12
- [ ] Looked at in the middle of its movement, frame by frame, and with the sound on
- [ ] Real data: one phrase, forty, none; long names; a bad microphone
- [ ] Keys only, reduced motion, an accessibility scan
- [ ] A browser with its normal settings, so that blocked sound is met before a visitor meets it
- [ ] 60 frames a second with the engine running, no errors, and no drop in the sound
- [ ] Would it still be calm after an hour?
- [ ] Hide the logo: is it still Svara?
- [ ] At each milestone, someone who didn't make it judges it in a browser against the brief

## 14. What came before

On the morning of 26 Dec three worlds were built on one moment (you tap, the tabla joins, you speed up, it lands): *Bol*, the drum's syllables
filling the screen; *Ghera*, a dancer's skirt seen from above; *Skin*, inside the drum. Two reviewers preferred Bol. Chandan then widened the
brief: music in any form, one theme, a film, joy. The three live on as places inside Laya, and what they taught stays: a stroke takes
its room at once, a landing is worth waiting for, yellow was never as clear as being *your* line, and a browser blocks sound until you lift your finger.
