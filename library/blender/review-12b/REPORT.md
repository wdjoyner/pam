# Milestone 12b: Isaac carries the barbell (#112)

Claude (Opus 5.6) · December 27, 2026. **Second version, for David's Review A.**
Fable's review is still to come. The bodies are today's; the finished people
come later.

[Clip: Manim above, Blender below](review-a.mp4) ·
[Before and after](before_and_after.jpg)

**Why a second version.** David rejected the first: the barbell was drawn behind
Isaac, and it stayed side-on when he turned. Neither is possible for a person.

**What it is now.** Same barbell, same altar. The log rests on the front of his
shoulders, with a hand under each stone and his elbows down. When he turns, it
turns with him, frame by frame: full length facing us, end-on in profile, where
the near stone hides the log and the far stone is beyond him.

## What he does with it in Scene 3

| When | Hands |
|---|---|
| Walking, talking, the bound over the rock | both under the stones |
| "A challenge!" and the headline | both in the air, as before; the barbell stays on his shoulders |
| Just before the catch | his right hand comes down, six frames ahead |
| Holding Abraham by the collar | left under its stone, right on the collar |
| After he sets Abraham down | both back under the stones |

Scene 4 opens with him in the same carry, before he drops it.

## What changed

* **Films.** Scene 3, and the opening of Scene 4, in Manim and Blender. In Scene
  3 nothing of Isaac but his arms has moved, Abraham has not moved at all, and
  no timing has changed.
* **New pose names:** `yoke`, `yoke_look_r` and `yoke_side`.
* **One meaning to approve.** `"mode": "on"` with both shoulders as `joints` was
  already valid and did nothing special. It now means *resting on the front of
  the shoulders, turning with the body*. No scene, gallery or test trace used
  it.
* The trace format, `rig.json` and the armatures are unchanged. The turn is in
  the prop positions and widths the trace already records.

## Measured

| Check | Result |
|---|---|
| Hand to its grip, recorded frames after the fade-in | within 0.005, except during turns (3 to 5 frames), the headline, and the right hand's catch and release |
| Log facing us, and in profile | 1.83 long, and 0.21 (its own thickness) |
| Barbell against Isaac's head, neck, body, shirt and upper arms, every 24th Blender frame | clear, except on the one sampled frame in the middle of a turn |
| Other joints of Isaac, and all of Abraham's, against the old recording | 0 |

In mid-turn PAM's flat body gets narrower instead of rotating, so the far stone
passes through it for a frame or so. That belongs to stage 12c.

## Tests

898 related cases ran on this version. Five failed, for three causes: a forearm
0.3% too long in profile; the barbell turned about 35 degrees while Isaac faced
us, on 40 frames of Scene 3 and at the opening of Scene 4; and the Blender
parity test, which measured the log against its end-on width. The first two are
fixed. The parity test now uses the log's full width for this kind of load.
The files these touch then passed again, 691 cases, Blender parity included. The
remaining files were not run again. Two tests check the carry through Scene 3.

## Not checked

* The full test suite, and in-between frames for the grip.
* At his last mark his left elbow comes near the edge of the picture.
* The clip leaves out the long standing stretches.
* **Scene 2 has a similar fault, not changed here:** he tucks the barbell under
  his arm facing us, then turns and walks off, and it does not turn with him.

## Stage 12a

Milestone 11h already keeps today's frames of Abraham 3 and 6 and Balaam 1.
[`reference/`](reference) adds three of Balaam 2 (the steps, the terrace), from
the recording 11h used. The checks for shoulders, hats, heads and the ride will
be written with the stage each one judges.

## Rebuild

```sh
export PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
python fountain2pam.py --project projects/abe-isaac
python library/blender/review-11a/record_baseline.py abe-isaac /tmp/abe
python trace2blender.py /tmp/abe/scene3.trace.json /tmp/abe3.blend --quadrupeds auto --quadruped-skins auto
python -m pytest -q tests/test_performance_6b.py
```
