# The opening film

A small girl hums along with an old gramophone, can't reach the high note, listens, tries again and finds it. The room answers.

**Its one idea is real.** Two notes that are almost the same beat against each other, as many times a second as they are apart. In
this film the picture shakes with those beats, taken from the sound itself. As she comes closer they slow down. When she is there,
everything stands still. Then it bursts.

| File | What it is |
|---|---|
| `sounds.py` | Fetches the orchestra: VSCO 2 Community Edition (public domain), at a fixed version |
| `score.py` | The tune, the record, her voice (made here, nobody was copied) and the clock the pictures move by |
| `acting.py` | What she does and when: one performance for every style |
| `kit.py`, `blend.py` | Shapes, and what every Blender scene shares |
| `puppet/`, `paper/`, `painted/` | The same eleven seconds in three styles, to choose from |
| `draw.sh` | Draws a style on a machine that has nothing yet |

`python film/sounds.py && python film/score.py test`, then `bash film/draw.sh puppet 0:137:1 1280x720 64`. Pictures and music land in
`film/out/`, which is not kept in git: everything here can be made again.
