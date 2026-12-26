# The people walk

Claude (Opus 5.6) · December 25, 2026. David found the people's walk "more of
a hop" beside the donkey's, and not the walk Eve has in the Pebble Trouble
video. It was not: Eve has PAM's planted walk, `"gait": "natural"` (#100,
`pam/gait.py`), and nobody in this film asked for it. He saw both side by side
in Scene 1 and chose Eve's.

Every human walk now has it, 72 in six scenes. The six runs in Scene 5 are as
they were. No walk changed its length, start or end point, so no line, bubble
or cut moved.

| Scene | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| Walks | 10 | 17 | 13 | 16 | 15 | 1 |

## What changed in PAM

`mount`, `pick_up`, `place`, `give` and `sit_on` walk up to something first,
and had no way to ask for the planted walk. They take an optional
`"gait": "natural"` for it. Without it they do what they always did.

## What looks different besides the steps

After walking left, people now come to rest facing left. The old walk left
them in the right-facing stance whichever way they had gone. The body rests
up to 0.1 units from where it did.

## The quick ones

At the film's timing these take three to just over four steps a second,
because the film gives them so little time. They were as fast before:

| Scene | Who | Steps | Frames |
|---|---|---:|---:|
| 2 | Zophar and Kemuel to the foot of the steps | 2 | 10 |
| 2, 3, 4 | the two companions going past the donkey | 6, 4 | 26, 20 |
| 4 | Balak pacing | 2, 2 | 10, 10 |
| 5 | guard 2 crossing the terrace | 8 | 34 |
| 5 | guard 1 crossing below, then above | 6, 4 | 22, 14 |

## Checked

* Traces of all six scenes: every walk keeps a foot planted. The only
  movement of both feet is on the first frame of some walks, where the
  figure turns (at most 0.07 units).
* The same on every Blender frame of all 72 walks, in builds with
  `--quadrupeds auto --quadruped-skins auto`. The feet stay on the floor.
* `library/blender/donkey/ride.py`: every rider passes in all six scenes.
* `pam-validate`: no errors or warnings.
* Tests: 147 of the film, the gait and riding, and 452 more in the files that
  use macros. All pass.

## Not checked

* The full test suite.
* Whether two people touch in passing. Stills from Scenes 2, 4, 5 and 6 were
  looked at, not every frame.
* The traces stored in `review-11a-names` are older than this. 11h needs new
  ones.
