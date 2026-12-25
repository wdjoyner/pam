# The donkey walks

Claude (Opus 5.6) · December 25, 2026. After seeing her first ride both ways,
David chose the planted walk for the donkey in *The Donkey and Balaam*
(`projects/balak-balaam`). This replaces his Review B decision for her. The
change is in the cues, so Manim and Blender both show it.

`"gait": "straight"` is on 20 of her 21 moves. The other is a step backward
out of the Angel's way (Scene 1), which the walk does not do.

A donkey's planted walk needs about 10 frames for each unit of distance.
Where a move was faster than that it now takes longer, and whoever walks with
her takes longer too. On the rides off she stops just past the edge of the
wide shot (x -8.4) and no longer far beyond it.

| Scene | Move | Frames before | Now |
|---|---|---:|---:|
| 1 | in along the road | 54 | 54 |
| 1 | back onto the road after the smack | 10 | 15 |
| 1 | on into the narrowing road | 40 | 48 |
| 1 | on to where she lies down | 36 | 36 |
| 1 | off | 50 | 65 |
| 2, 3, 4 | in with Balaam | 30 | 48 |
| 2, 3 | past the pen, then to the steps | 16, 12 | 16, 12 |
| 4 | to the steps | 18 | 23 |
| 2, 3, 4 | off with Balaam | 40 | 58 |
| 5 | in with Balaam | 42 | 64 |
| 5 | off, alone | about 147 | 147 |
| 6 | in, alone | about 159 | 159 |
| 6 | off with the Angel | 60 | 100 |

The film is 190 frames (12.7 seconds) longer: 30, 36, 29, 41, 18 and 36 in
Scenes 1 to 6. Every speech bubble has the same words and length. The time
between two lines changed in three places: 0.9 seconds more in Scene 1
("The road is that way!" to "Watch your feet."), 0.3 more in Scene 4, and
0.3 less in Scene 5.

## A fault found on the way

`pam-validate` and the player refused her last walk: the advance check of a
gait did not notice that an animal can fade in at another place, facing the
other way. Fixed in `pam/quadruped_gait.py`, with a test.

## Checked

On builds of all six scenes with `--quadrupeds auto --quadruped-skins auto`:

* `tests/quadruped_walk_probe.py`: all 20 walks pass. At least two hooves are
  down on every frame, and no planted hoof moves more than 0.0001.
* `donkey/ride.py`: every rider passes, the Angel in Scene 6 included.
* `donkey/check.py --step 4`: passes, but for the speech bubbles over the
  meter or her ears in Scene 5 (167 frames) and Scene 6 (25 of the frames
  measured). David: the voiced film will have no bubbles.
* `pam-validate` on all six scenes: no errors or warnings.
* The film's own tests, 112, and the gait tests, 54: all pass. They replay
  the six scenes and check spacing, gags, bubbles and Blender parity.

## Not checked

* The full test suite.
* Contacts between her, Balaam and the others, with the new timing.
* The traces stored in `review-11a-names` are of the film before this change.
  11h needs new ones.
