# Milestone 12i: both films rebuilt from a clean copy

Claude (Opus 5.6) · December 28, 2026 · main at `72b33db` (after #139)

**Result.** Both films rebuild from a fresh clone with the finished people and
animals. The recordings repeat byte for byte, all twelve scenes build, and no
test fails. Nothing here changes how a film looks. **The full films have not
been rendered**: that is for David's Mac, and accepting them closes the
milestone.

## Render the films

In the PAM folder, in the environment that has Manim:

```sh
library/blender/review-12i/render_films.sh balak-balaam ~/Movies/balaam
library/blender/review-12i/render_films.sh abe-isaac ~/Movies/abraham
```

It records, builds, renders and joins the scenes, tells you how long is left,
and prints [what to look for](WATCH.md) at the end. Stop it whenever you like;
the same command goes on where it left off. It makes 15 pictures a second at
1280x720, about 6,100 for Abraham and 8,900 for Balaam. `FPS=30` and
`RES=1920x1080` change that. For a quick trial first, put
`FRAMES=1-150 SCENES=1` in front and use another folder.

I tested the script on a few small frames of two scenes, with the `bpy`
module standing in for the Blender program. It has not been run on a Mac.

## The reminder

David asked to be reminded when the full films are rendered: Kemuel's and
Zophar's ribs (Balaam Scene 5), the quill (Abraham Scene 6) and the knife's
handle (Abraham Scene 4) are hidden by the solid bodies. The times are in
[WATCH.md](WATCH.md).

## What was run

| Check | Result |
|---|---|
| Scene files against scripts and cues | 152 and 90 cues, none orphaned |
| All 12 scenes recorded | same hashes as an earlier recording in another folder ([`scenes.json`](results/scenes.json)) |
| All 12 scenes built | 31 minutes, 3.9 GB in all; the largest is Balaam 5, 403 seconds and 819 MB |
| Tests ([`suite.txt`](results/suite.txt)) | 2,394 passed, 4 expected failures, 1 not run |
| Joints (12e and 12f measures, sampled) | on the trace, except up to 0.29 during about-faces, as 12h found |
| Feet | within 0.005 of the floor while planted |
| Hats | no gap over 0.027 |
| Balaam riding, Scene 1 | no point of him inside her on 248 frames; the 41 frames of getting on and off cross, as in 12g |
| Frames read backward | the same |
| Skin through cloth, Abraham | none on Abraham; 1 or 2 of 552 points on Isaac in Scenes 3 to 5, at most 7 in Scene 6, as in 12e |

The test not run starts the Blender program itself; only `bpy` is here. The
builds and tests shared two cores, so the times are on the long side.

## Who is still inside whom

[`crossings.py`](crossings.py) looks at every fifth frame and counts only what
is inside the film frame. Over 1,000 crossing faces is a body in a body; the
full list is in [`crossings.txt`](results/crossings.txt). Leaving out riders,
getting on and off, and Abraham and Isaac holding each other, three are left,
each on one sampled frame:

| Scene | Who | Frame |
|---|---|---|
| Balaam 4 | Kemuel in Zophar | 3136 |
| Balaam 4 | Kemuel in the donkey | 3146 |
| Balaam 5 | Balaam in Kemuel, behind the donkey at the edge of the frame | 2471 |

## Since Milestone 11

Seven of the twelve recordings are the ones of 11h. Abraham 2, 3 and 4 (the
barbell carry), Balaam 5 (#139) and Balaam 6 differ.

## Known limits, not changed

* The knife close-up in Abraham 2: the handle goes through Isaac's wrist
  (12h, finding 3).
* Under the seat, the rider's cloth crosses the saddle. It could not be seen
  from five sides (12h, finding 4).
* Four faults put in on purpose in 12h were not caught by the tests, such as
  a hat lifted where it is put on (12h, finding 8).
* The heel stretch accepted in Milestone 11.

[`rebuild.sh`](rebuild.sh) repeats everything but the tests. It took three hours here.

## Still to do

David renders the two films, watches them, and accepts them or says what to
change.
