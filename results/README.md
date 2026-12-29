# results

One file per measurement, named `<date>-<what>.json`, written by a script and never by hand. Each says which bar file judges it, which
data and which engine file it ran on, how many recordings, and its intervals. A missed bar is published like any other result.

`gpu-ledger.csv` has one row per Kaggle run, failed runs included. Svara's limit is 8 GPU-hours a week.

## 29 December 2026: the first measurements

All of them ran once, on GitHub's machines, at commit `e5fd38c` ([run 52505713713](https://github.com/cs-gitrp/svara/actions/runs/52505713713)),
with the engine file that ships (sha256 `9b49aae5…1395`). The bars were set on 26 December, before any of this had been measured.

| What | Bar | Measured | |
|---|---|---|---|
| **The ear.** Tabla strokes found within 25 ms, 2,313 strokes, against spectral flux | 5 points better | 94.2% against 89.0% | passed, by 0.15 of a point |
| **The voice.** Right pitch while somebody sings, 30 singers, live, against pYIN, which hears the whole recording first | at most 2.0 points behind | 95.8% against 98.0% | **missed** (2.2 behind) |
| The same over all moments, silence included | at most 2.0 points behind | 92.1% against 86.9% | passed |
| Wrong octaves | at most 1.0% | 1.5% | **missed** |
| **Singing over our own drone.** Right pitch with the drone coming back 14 dB and 8 dB under the voice (made-up speaker and room), against no drone | at most 2 and 4 points lost | 0.8 and 1.9 lost | passed |
| Notes nobody sang, 14 dB under, in thirty clips | at most 3 | 3 | passed, just |
| **Following made-up players.** Tempo error from 60 to 120 a minute | at most 2% | 1.6% | passed |
| Matras until a sudden change of 10% is followed | at most 2 | 2 | passed |
| Tabla on another count than a messy player | at most 1% | 0.4% | passed |
| Players without a tempo of their own who keep it for 2 minutes | 95% | 92.5% | **missed** |
| **Following people who tap.** Error in guessing the next tap, 31 people, 4,690 trials | better than three simple guesses | 26.2 ms; last gap 22.8, mean of four 19.3, fixed tempo 41.5 | **missed** |
| Matras until a change of 20 to 25% is followed, after the person's own | at most 2 | 3 | **missed** |
| **Following a tabla player.** Matras found, one player, against a method that hears everything first | at most 8 points behind | 60.6% against 87.3% | **missed** |
| **Following a singer.** Distance from sam, 6 singers, 1,164 sams, 95th percentile | at most 60 ms | 359 ms | **missed** |

**What follows from it.** The ear can be trusted with a tabla, and the drone doesn't get in the way of the voice. The following does what it
was built to do on players made by rule, and not yet on people: for somebody who taps, the average of their last four taps is a better
guess than ours. So nothing here says that the tabla follows *you* until rows F6 to F9 pass. Why it misses people isn't known yet: their
clocks (2.7% of a gap) and hands (11 ms) are inside the range of the made-up players, near its upper end. In the tabla player's recordings the plain
thekas are followed (teentaal 98%, dadra 94%, rupak 97%), and the ones whose matras are divided are not (15 to 41%): slow teentaal is counted at twice its
tempo, the others on a pulse that isn't the matra. New numbers get a new file of bars first.

Not measured yet: the time the engine takes in a browser on a slow PC (V4), and sam with a real person in headphones (F10).
