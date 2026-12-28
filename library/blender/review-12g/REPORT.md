# Milestone 12g: astride

Claude (Opus 5.6) · December 27, 2026. **For David's Review E.** Fable's review
is still to come.

[Clip: riding, kneeling, getting off and on, the Angel](review-e.mp4) ·
[From three sides, before and after](astride.jpg)

## What is new

* **Balaam and the Angel sit astride,** a leg on each side of the donkey. Nothing of
  them goes through her or the saddle while they ride. The near leg is in front of
  her; in Manim, which is unchanged, her body covers his legs.
* **The tunic rides up** over the saddle and hangs over each thigh. The Angel's robe
  hangs to the shins.
* **The sword** goes outside the Angel's leg.
* **He changes sides of her only during the hop,** not before it as in 12f.

It comes with `--people auto` together with `--quadrupeds auto`. Without `--people` a
build is as before.

## How

PAM draws a rider flat. `human/astride.py` says how far to either side knees and
ankles go and when; `turning.solid` puts them there, and nothing moves in the picture.
When the donkey is built, the rider's thighs and tunic are shaped against her real
surface on 14 frames of his rides and kept in one shape key, "astride".

## Measured

Read back from the saved files: every 20th or 30th Blender frame of every ride, and
every frame of getting on and off.

| Check | Balaam, Scenes 1 to 5 | Angel, Scene 6 |
|---|---|---|
| Frames of riding with a point of his more than 0.002 inside her | 5 of 132, one point, 0.003 deep (Scene 3) | 0 of 42 |
| Leg joints against the trace, seen level | 0.00001 or less | 0.00001 or less |
| Thighs and shins against their length | 1.00 to 1.07 | 1.00 to 1.04 |

The test can fail: before the last corrections it found up to 54 of the points it
looks at inside her, 0.18 deep, on every frame.

**Getting on and off he still passes through her,** because PAM's hop goes straight
from behind her into the saddle and his legs are lower than her back:

* Scene 1, Balaam: frames 131 to 134, 1382 to 1390, 1468 to 1478
* Scene 2, Balaam: frames 160 to 164, 396 to 408, 3541 to 3550
* Scene 3, Balaam: frames 164 to 168, 442 to 454, 2353 to 2362
* Scene 4, Balaam: frames 168 to 172, 542 to 554, 3245 to 3254
* Scene 5, Balaam: frames 198 to 202, 548 to 560
* Scene 6, the Angel: frames 693 to 704

That is a third to two thirds of a second each time. A leg swung over her would need
a new movement in the scenes, in Manim too.

## Not checked

* The rides were not watched from beginning to end in every scene.
* The clip is at 7.5 frames a second, from a camera closer than the film's.
* The full test suite.
