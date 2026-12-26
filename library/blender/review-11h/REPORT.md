# Milestone 11h: the two films rebuilt from a clean copy

Claude (Opus 5.6) · December 26, 2026 · main at `c29b0ef` (after #125).

**Result.** *Abraham and Isaac* and *The Donkey and Balaam* rebuild from a
fresh clone. The recordings repeat byte for byte. Every test but one has been
run and nothing fails unexpectedly. The only limits missed in the reference
scenes are the small heel stretches Fable reported in 11g. No look was
changed here. Fable's independent rebuild and David's acceptance are still to
come.

## Rebuild it

[`rebuild.sh`](rebuild.sh) goes from a fresh clone to checked scenes, frames
and a clip. Python 3.11.18, Manim CE 0.22.1, manimpango 0.7.1, bpy 4.5.18,
ffmpeg 6.1.1; every package is pinned in the three `requirements-*.txt`
files. Courier New is not installed here: Liberation Mono 2.x stands in for
it, as it did in 11a. The two films use no audio and no outside assets.

The script was run from an empty folder as far as Abraham 3: the
environments, all 12 recordings, and that scene's builds, checks and probe.
The other scenes' steps were run by the same commands from another clean
clone. The clip step was run on 32 frames.

The clean install found two faults:

* `screenplain` was missing from `requirements.txt`. Without it, three test
  files do not load and the scripts cannot be compiled. Fixed.
* Manim asks for numpy 2.1 or newer and bpy is built for 1.26, so
  `pip install` cannot satisfy both. The script makes one environment for each
  and a third, with numpy held at 1.26.4, for the tests that need both.

## What was run

| Check | Result |
|---|---|
| Scene files against scripts and cues | abe-isaac 152 cues, balak-balaam 90, none orphaned |
| All 12 scenes recorded | same hashes on a second clean recording ([`traces.json`](results/traces.json)) |
| Tests ([`suite.txt`](results/suite.txt)) | 2,272 passed, 4 expected failures, 1 not run |
| 11g limits, every Blender frame, three reference scenes | heel stretch only (below) |
| 11g limits, film build only, the other nine scenes | heel stretch, two bubbles, and Isaac's documented opening turns |
| Rigid control and frames in shuffled order, reference scenes | within the limits |
| Shepard against people and props, every fourth frame | touches nothing; nearest 0.104, to Isaac |

The test not run starts the Blender program itself; only the `bpy` module is
available here.

## Against the 11a baseline

The scene files of 11a, played through today's PAM, give the 11a recording
exactly for Abraham 3 and Balak 1. Abraham 6 differs only in Isaac's head
while he lies on the altar (frames 9 to 137), which David asked for in #125.
So default playback is unchanged, and every other difference comes from the
scene files.

[Blender, before and today](blender_before_and_today.jpg) ·
[Manim, before and today](manim_before_and_today.jpg) · today's
[frames](frames), at the 11a sizes. Balak 1 is 13 frames longer than in 11a;
[`frame_map.json`](results/frame_map.json) pairs the frames.

| Difference seen | Why |
|---|---|
| Shepard and the donkey are finished animals (Blender only) | 11c, 11e; Reviews A and C |
| Names fade instead of staying over the heads | 11a |
| Shepard's altar mark, the raised bubble, the longer Balak 1 | staging approved in 11a |
| Legs and stance in walks | natural walk, #122, #123, #125 |
| Isaac's red shirt; the barbell in front of it; his head on the altar | #125 |
| Isaac and Abraham at their true size when a scene opens lying or bent | #125 |

Nothing unexplained was found. The pictures were compared by eye.

## Known limitations

| Finding | Size | Owner |
|---|---|---|
| Heel to sole stretches past the figures accepted in 11d (11g finding 1) | reference scenes: rear 8.2% (limit 8%) and 15.9% (14%), front 3.4% (3%) and 5.4% (5%). Worst elsewhere: Balak 2 and 3, a 12-frame step, rear 10.2%, front 4.2% | accepted by David, December 26 |
| Rider and meter drift 0.050 and 0.039 on an untimed default trot (11g finding 2) | not in either film | Opus |
| Shepard's bubble covers his ear tips, Abraham 2, Blender 1329 to 1400 | goes when audio replaces bubbles | none needed |
| The donkey's bubble covers her ear tips, Balak 5, from Blender 3573, 152 frames | the same | none needed |
| Shepard's seven bubbles have white words on cream, hard to read | as it was in 11a; David: leave it, the bubbles go when audio is added |
| Isaac turns on the first frame of three walks in Abraham 2 | documented in `abe-isaac/WALKS.md` | none needed |
| 11g visual warnings: feet barely leave the ground in the slow walk; meter base inside her head; one short in-between foreleg (Abraham 6, Blender 728); eyes out of shot at entrances | see [11g](../review-11g/REPORT.md) | accepted by David, December 26 |
| Shoulders and collars; Balaam rigid and not astride | #108, Milestone 12 | Milestone 12 |
| Isaac's barbell carry | #112, Milestone 12 | Milestone 12 |

Correction to my 11f report: the taxi meter's base does go into the donkey's
head, by about 0.11 of its 0.25 height. The look is the one approved in Review
D, so nothing was moved. [RIDE.md](../donkey/RIDE.md) is corrected.

## The artistic decisions

[11a, staging](../review-11a/REPORT.md) ·
[Review A, Shepard](../shepard/REPORT.md) ·
[Review B, walk and lanes](../review-11d/REPORT.md) ·
[Review C, the donkey](../donkey/REPORT.md) ·
[Review D, the ride](../donkey/RIDE.md). The later walks are in
[abe-isaac](../../../projects/abe-isaac/WALKS.md) and
[balak-balaam](../../../projects/balak-balaam/WALKS.md).

## Still to do

1. Fable rebuilds representative shots independently and says which tests were repeated.
2. David accepts the films, or says what to change.
