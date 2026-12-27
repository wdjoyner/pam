# Milestone 12c: a front view, and turning

Claude (Opus 5.6) · December 27, 2026. A study on a plain Isaac: no finished
mesh, and no film has changed. Fable's review is still to come.

[Clip: today, switching, turning](turning.mp4) · [Pictures](turning.jpg)

## Which method won

**Really turning the body.** The plan had two methods to compare: swap between
three versions of a person (front, right, left), or turn one body.

One body is enough because PAM's drawings already agree with it. PAM's profile
shoulders are 0.19 of the front width apart, which is what one sees of a body
turned about 80 degrees, and the arm PAM draws in front is the one that comes
nearest the camera. So the profile versions are not needed for these people.
Adam and Eve keep theirs.

| Isaac, Scenes 2, 3, 4 and 6 | Today | Switching | Turning |
|---|---|---|---|
| Most he turns in one Blender frame | none: he is flat | 90°; 180° in an about-face | 28°; 50° in an about-face |
| Most a point of the trunk moves in one frame of a turn | not measured | 1.10; 1.73 in an about-face | 0.63; 1.22 in an about-face |
| Narrowest his trunk gets in a turn | 0 | 0.46 | 0.46 |

0.46 is his chest seen from the side. Switching never collapses either; it jumps.

## How it works

* **One skeleton, as wide as PAM's front view**, with bones added for hands, feet
  and head (`human/turning.py`, `human/plain.py`).
* **How far he has turned** is read from how far apart PAM draws his shoulders.
* **Depth.** The far shoulder and hip go back and the near ones come forward. A
  limb PAM draws short points toward the camera or away from it. A hand drawn
  over the chest goes in front of it.
* **Easing.** PAM's quickest turns leave one Blender frame between two views. The
  body starts turning two frames sooner and settles two later. The timing of the
  joints does not change.
* **About-faces.** PAM slides the shoulders through each other, so for a moment
  he has no width. A body has to go round by the front, so for one Blender frame,
  between two recorded ones, he faces us.

## Measured

Read back from the saved Blender files: every frame of all 24 turns, and every
tenth frame of the rest (1,180 frames).

| Check | Result |
|---|---|
| Joints against the trace, seen level | 0.00000 |
| The same, on the one frame inside each of the two about-faces | up to 0.87 to the side, on purpose |
| Bone lengths within 85% to 115%, neck aside, all 10,142 frames he is shown | outside on 653 (6%) |
| The same, neck included | outside on 2,062 (20%): PAM changes the length of the neck when he bows or looks up. Before, 55% |
| Frames reached out of order | identical |
| Lowest foot against the floor | 0.003 into it to 0.030 above it |
| File size | 23 to 46 MB more a body |
| Adding both bodies to Scene 3 | 8 seconds |

The 653 frames are mostly poses with an arm raised or folded: Scene 2, frames
654 to 770 and 1290 to 1300; Scene 3, the headline (312 to 372); Scene 6, 491 to
526 and 1104 to 1119. On 107 of them a bone is more than 20% out.

"Before" is the plan's count for the Milestone 10 profile skeleton: 3,122 of
5,631 recorded frames, neck included and over Scenes 2 to 6.

**Not joints any more:** PAM's "torso" point slides along the spine from view to
view and stretched the trunk by up to 35%. It is a corner of the drawing, not a
joint, so it now keeps its place along the spine.

## What the finished people must deal with

* **The tilted camera.** The film's camera looks down 8 degrees, so what is nearer
  is drawn a little lower: up to 0.12 for a shoulder in profile, and 0.3 for the
  feet when he sits facing us. This is the depth exception the plan states, but
  it is larger than the 0.06 I gave there for Balaam's knee.
* **Props in his hands.** The phone and the barbell are still where today's flat
  figure holds them. They must follow the new hands (12e). In profile the
  barbell should then point at the camera instead of closing up.
* **Feet** must be fitted to the floor within 0.005 (12e).
* **The neck** needs a mesh that hides its changes of length (12d).

## Tests

`tests/test_human_turning.py`, 21 tests, all pass. They run on made-up poses and
on Isaac's Scene 4. Nothing else in the repository was edited, so the other tests
were not run again.

## Not checked

* Anyone but Isaac. Scene 5, where he does not turn, was not built.
* Whether an arm goes through the trunk: looked at in stills, not measured.
* The people's clothes, and the barbell against the new body.
* Feet slipping in a turn. As he turns, his feet swing round with his hips.

## Rebuild

```sh
export PYTHONPATH=. PYTHONHASHSEED=0
python library/blender/review-11a/record_baseline.py abe-isaac /tmp/abe 2 3 4 6
python trace2blender.py /tmp/abe/scene4.trace.json /tmp/abe4.blend --quadrupeds auto --quadruped-skins auto
python library/blender/review-12c/turn_study.py /tmp/abe/scene4.trace.json /tmp/abe4.blend /tmp/turn4.blend
python library/blender/review-12c/measure.py /tmp/abe/scene4.trace.json /tmp/turn4.blend /tmp/abe4.blend
python -m pytest -q tests/test_human_turning.py
```
