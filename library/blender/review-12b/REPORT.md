# Milestone 12b: Isaac carries the barbell (#112)

Claude (Opus 5.6) · December 27, 2026. **Third version, for David's Review A.**
Fable's review is still to come. The bodies are today's; the finished people
come later.

[Clip: Manim above, Blender below](review-a.mp4) (the end of Scene 2, then
Scene 3) · [Pictures](before_and_after.jpg)

**What David asked for.** The height of the barbell and the way it turns are
approved. One hand should hold it, best his right one; and the end of Scene 2
should be put right too.

**What it is now.** Isaac's right hand (on the left when he faces us) is on the
front of the stone, in plain view, whenever he carries the barbell. It stays
there through the headline and the catch. His left hand is under the other stone
when it has nothing else to do.

## His hands

| When | Right hand | Left hand |
|---|---|---|
| Walking, talking, the bound over the rock | on the stone | under the other stone |
| "A challenge!" and the headline | on the stone | up, as before |
| Holding Abraham by the collar | on the stone | on the collar |
| End of Scene 2 | lifts it, then on the stone | lifts it, then under the other stone |

In profile the far hand is hidden by his body: walking left, we see his left hand
on the near stone.

## The end of Scene 2

Before, the barbell flew into one hand and stayed side-on when he turned. Now he
puts the phone away, squats as he does in his first lift, raises the barbell in
both hands to his shoulders, turns, and strides out. Scene 3 opens with the same
carry. Scene 2 is as long as it was, and Abraham and Shepard are unchanged.

**This departs from the script**, which says he "tucks the barbell under one arm."
Under his right arm it would be on his far side as he walks out to the left, with
that hand hidden. The script is not changed here.

## What changed

* **Films.** The last 56 frames of Scene 2 and the short beat after it (he has
  put the phone away sooner); Scene 3; the opening of Scene 4. In Manim and
  Blender. No scene has changed length.
* **Pose names:** `yoke`, `yoke_look_r` and `yoke_side` (approved).
* **Approved meaning:** `"mode": "on"` with both shoulders as `joints` is
  *resting on the front of the shoulders, turning with the body*.
* **Blender:** a load passing from the hands to the shoulders stays in front of
  the chest. It fell behind him for a frame.
* The trace format, `rig.json` and the armatures are unchanged.

## Measured on the recorded frames

| Check | Result |
|---|---|
| Right hand within the outline of its stone, Scene 3 from the fade-in, and Scene 2 from the lift | every frame, turns included |
| Right hand to its exact grip in Scene 3 | within 0.005, except for a few frames in each turn |
| Left hand off its stone for more than 7 frames | twice: the headline, and the catch |
| Abraham and Shepard in Scene 2, and Isaac before he goes to the barbell, against the old recording (every fifth frame) | 0 |

In mid-turn PAM's flat body gets narrower instead of rotating, so the far stone
passes through it for a frame or so. That belongs to stage 12c.

## Tests

698 cases pass on this version: 427 on the two films' performances, Blender
parity and replay, and 271 on poses, props, constraints and wardrobe. In the
first group one new test failed at first, from an error in the test itself; it
was fixed and run again. It fails, as it should, without the Blender fix. The
carry test now asks that his right hand be on the stone on every frame, and a new
one checks the end of Scene 2.

## Not checked

* The full test suite.
* Scene 4 was recorded and validated again, but not rendered again.
* The check of the barbell against Isaac's body was made on the second version;
  only his hands have moved in Scene 3 since then.
* As in his first lift, the barbell on the floor is a little behind his feet, and
  comes to the front as he takes hold of it.
* The clip leaves out the long standing stretches.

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
python trace2blender.py /tmp/abe/scene2.trace.json /tmp/abe2.blend --quadrupeds auto --quadruped-skins auto
python trace2blender.py /tmp/abe/scene3.trace.json /tmp/abe3.blend --quadrupeds auto --quadruped-skins auto
python -m pytest -q tests/test_performance.py tests/test_performance_6b.py
```
