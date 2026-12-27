# Milestone 12b: Isaac carries the barbell (#112)

Claude (Opus 5.6) · December 26, 2026. **For David's Review A.** Fable's
review is still to come. The bodies are today's; the finished people come later.

[Clip: Manim above, Blender below](review-a.mp4) ·
[Before and after](before_and_after.jpg)

**What it is.** David's choice A: same barbell, same altar. The log lies across
Isaac's upper back, his elbows are bent, and a hand holds each stone. It is
behind him now, in Manim and in Blender. In profile it is still drawn across
him.

## What he does with it in Scene 3

| When | Hands |
|---|---|
| Walking, turning, talking, the bound over the rock | both on the stones |
| "A challenge!" and the headline | both in the air, as before; the barbell stays on his shoulders |
| Just before the catch | his right hand comes down, six frames ahead |
| Holding Abraham by the collar | left on its stone, right on the collar |
| After he sets Abraham down | both back on the stones |

Scene 4 opens with him in the same carry, before he drops it.

## What changed

* **Films.** Scene 3, and the opening of Scene 4, in Manim and Blender. The
  other four scenes record byte for byte as before. In Scene 3 nothing of
  Isaac but his arms has moved, Abraham has not moved at all, and no timing
  has changed.
* **New pose names:** `yoke`, `yoke_look_r` and `yoke_side`. That is one more
  than the plan said: he looks at his father while he carries.
* **One meaning to approve.** `"mode": "on"` with both shoulders as `joints` was
  already valid and did nothing special. It now means *lying across the upper
  back*, and is drawn behind the body. No scene, gallery or test trace used it.
* The trace format, `rig.json` and the armatures are unchanged.

## Measured

| Check | Result |
|---|---|
| Hand to its grip on the stone, all recorded frames after the fade-in | within 0.005, except the headline and the right hand's catch |
| Barbell against Isaac's head, neck, body, shirt and arms, every 24th Blender frame | touches nothing |
| Other joints of Isaac, and all of Abraham's, against the old recording | 0 |

His upper arms are drawn short in the front view, because they point partly at
the camera. The finished body gets its depth from that.

## Tests

898 cases ran: this film, the props, wardrobe, constraints, timeline, golden
traces, replay, catalog and rigid Blender parity. One failed: the profile pose
drew the forearm 0.1% too long on narrow builds. It is fixed, and the two files
that test these poses and this scene passed again (214). The other files were
not run again after that fix. Two new tests check the carry through Scene 3 and
the *on the back* rule.

## Not checked

* The full test suite, and `--parity` and in-between frames for the grip.
* At his last mark his left elbow comes to the edge of the picture.
* The clip was made just before that fix, which moves an elbow by less than 0.01.
* The clip leaves out the long standing stretches.

## Rebuild

```sh
export PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
python fountain2pam.py --project projects/abe-isaac
python library/blender/review-11a/record_baseline.py abe-isaac /tmp/abe
python trace2blender.py /tmp/abe/scene3.trace.json /tmp/abe3.blend --quadrupeds auto --quadruped-skins auto
python -m pytest -q tests/test_performance_6b.py
```

## Stage 12a

Milestone 11h already keeps today's frames of Abraham 3 and 6 and Balaam 1.
[`reference/`](reference) adds three of Balaam 2 (the steps, the terrace), from
the recording 11h used. The checks for shoulders, hats, heads and the ride will
be written with the stage each one judges.
