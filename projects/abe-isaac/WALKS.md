# Abraham and Isaac walk

Claude (Opus 5.6) · December 26, 2026. David asked for the walk that the
people of *The Donkey and Balaam* have since #123: PAM's planted walk,
`"gait": "natural"` (`pam/gait.py`). See `projects/balak-balaam/WALKS.md`.

All 37 human walks have it: 2 in Scene 1, 6 in Scene 2, 16 in Scene 3, 10 in
Scene 4, 3 in Scene 6. Scene 5 has none. The runs are as they were. Every
scene keeps its length and every walk its end, so no line or cut moved.

## Two things it needed

**Abraham straightens up first.** In Scene 3 he staggers, bent over, between
short walks, and this walk starts from standing. Eight of his walks there now
give their first three frames to straightening (`standing_side_left`).
Without that he snapped upright in one frame. Three of the eight are off
screen.

**Isaac's chest no longer twists.** Seen exactly from the side, both hips are
on one point, and `trace2blender.py` then took a direction for them that could
be opposite to the shoulders'. The chest closed to a spike at the waist. It did
so before, whenever he stood in profile, but the old walk held his hips apart.
The hips now follow the shoulders. This is a change to the Blender build, so it
reaches every full figure in profile. Clothing covers it on everyone else;
stills of Scene 2 of *The Donkey and Balaam* look the same with and without it.

## The quick ones

Steps a second, as the film times them. They were as fast before.

| Scene | Who | Steps | Frames | A second |
|---|---|---:|---:|---:|
| 1 | Abraham leaves | 12 | 28 | 6.4 |
| 2 | Isaac dashes off with the barbell | 10 | 24 | 6.3 |
| 2 | Abraham comes in | 8 | 24 | 5.0 |
| 3 | Abraham goes on after the catch | 7 | 25 | 4.2 |

The other walks take 3.4 a second or fewer.

## Checked

* Traces of the five scenes and every Blender frame of the 37 walks: a foot is
  planted throughout, except on the first frame of some walks, where the
  figure turns (most when Isaac turns from facing the camera, 0.65 units).
* Phone, barbell, rope, knife, satchel and scroll stay with whoever carries
  them, as close as before.
* `pam-validate`: no errors or warnings.
