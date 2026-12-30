# The opening film

A small girl hums along with an old gramophone and can't reach the high note. She listens, tries again, nearly has it, slips, and
finds it. The gramophone has heard her. It takes her note in, and gives her a flower made of it. She sings its answer back, throws
the flower up, and the grey room grows into a world. She dances, and we go into the horn: that is where the app begins.

**Its one idea is real.** Two notes that are almost the same beat against each other, as many times a second as they are apart. In
this film those beats are what you see. The record's note is a pink thread that floats out of the horn. Hers is a gold one that
reaches for it, ends as far below it as she is flat, and shakes at the rate of the beats, taken from the sound itself. As she comes
closer it slows down. When she is there the shaking stops, the two threads touch, and wind themselves into one yarn.

**She is what you hear.** While she tries, the record steps back, 7 to 9 decibels under her: her breath, the note giving way, the
small "oh". Between her tries it plays the note again, alone: that one. When she has it, the record falls silent, and only she is left.

| File | What it is |
|---|---|
| `sounds.py` | Fetches the orchestra: VSCO 2 Community Edition (public domain), at a fixed version |
| `score.py` | The tune, the record, her voice (made here, nobody was copied), Svara's own tabla, and the clock the pictures move by |
| `story.py`, `acting.py` | What she and the gramophone do and when, from the needle to the horn, in one take |
| `puppet/scene.py` | Every picture, built from nothing: the girl, the horn, the light, the eye. The last one is exactly the page's first |
| `puppet/live.py`, `puppet/pack_live.py` | The girl in 298 pieces, so that the page can move her itself, and the sheets they are packed on |
| `kit.py`, `blend.py` | Shapes, and what every Blender scene shares |
| `draw.sh`, `join.sh` | Draw on a machine that has nothing yet, and put the pictures together |

```
python film/sounds.py && python film/score.py film
bash film/draw.sh puppet 0:867:1 1600x900 40 && bash film/join.sh film/out/puppet film/out/film-1600x900
```

Pictures and music land in `film/out/`, which is not kept in git: everything here can be made again. She moves fifteen times a
second, as a puppet does; the light, the horn and the eye move thirty. It is staged twice: lying, and standing for phones
(`900x1600`), where the room is tall and the instruments hang above her.

The same eleven seconds were first drawn in three styles, to choose from: this one, cut paper (`paper/`) and painted
(`painted/`). `python film/score.py test` is their sound. The puppet as it was for that test is at commit `06ca47c`.
