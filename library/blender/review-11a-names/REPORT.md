# Milestone 11a: names that float over heads (preview)

December 23, 2026. Claude. For review by Astra; David decides.

This folder is a preview. The approved 11a baseline and staging references
in `../review-11a` are not changed by it: no file there was edited, and the
reference frames there still show the names on the heads. They are replaced
only after David approves these previews.

## What was asked

David, on the frames of `../review-11a/sheets/since_107.jpg`:

1. The name on a head should float over the head and fade in 3 to 4 seconds,
   leaving the head blank.
2. Once per character, on first arrival.
3. In both films.
4. "NAPKIN" stays on the napkin and fades at the same rate as Kemuel's name.

Astra, accepting #110 and #111, approved the optional trace addition and
added two points:

5. Start a name when the character is seen in the shot, not when it comes
   on stage (in *Balak* Scene 1, Kemuel is on stage from frame 39 and in the
   frame from 197; Zophar from 45 and 342).
6. `angel_pov` and `angel` are one character for introductions.

## Revisions after Astra's assessment of #113 (December 23)

Astra accepted the architecture and, from her own Blender renders, asked
for six things. All six are in this folder's traces and previews.

| | Asked | Done |
| --- | --- | --- |
| 1 | David’s revised direction for the guards | Balak appears first on frames 24–76. Each guard then displays “Guard” over his own cap on frames 77–129. Both use the same text through `display` and wait for Balak through `after`. |
| 2 | Balak's name above his crown | A name now rests 0.10 above whatever its character wears on its head. Nothing is set for it. It lifts the guards' names above their caps too |
| 3 | Isaac's name over the barbell, *Abraham* 2, frames 31 to 46 | `"clear": {"isaac": ["barbell"]}`: the name rides 0.10 above the barbell while it is higher than his head (frames 31 to 46) and is back over his head at 47 |
| 4 | The Angel's sword over his name in Manim | `"offset": {"angel_pov": [-0.3, 0.0]}`: 0.30 between the name and the sword. (The name was drawn over the sword, not under it; the last letter touched the handle and was lost against it) |
| 5 | Keep both later NAPKIN appearances | Kept, and now held by a test |
| 6 | A configurable offset or an equivalent, with regression tests, checked in Manim and Blender | `offset`, `clear`, `groups`, `after` and the headgear rule, in the step and in `project.json`. `check_names.py` now reports every frame on which a name's box overlaps a prop worn on a head or carried ("prop_frames"); it finds Astra's three collisions in the first-round traces and none in these. Tests in `tests/test_introductions.py`; Blender is probed by `tests/blender_name_probe.py` |

The trace gained one more optional field for this: a floating name that
moves over its head has `offsets`, rows of [frame, dx, dy] to be joined by
straight lines. A name that does not move has none.

Where to look: `sheets/abe2_lift_manim.jpg`, `sheets/balak2_manim.jpg`,
`sheets/balak1_manim.jpg` (frame 258) for Manim, and
`sheets/revisions_blender.jpg` for the same moments in Blender.

The original group study placed “Guards” above the king. The earlier
sheets retain that comparison. See [the revised shot](sheets/guards.png)
and the updated Manim clip for the two independent labels. Only Scene 2
of Balak was recorded again for this change. Other stored traces retain
their earlier settings.

## What was built

* `pam/introductions.py`, the steps `introductions` and `introduce`
  (player manual), and one setting in a project's `project.json`,
  `"introductions"`, from which `fountain2pam.py --project` writes the step
  into every scene. Both projects have it on.
* A scene with the step draws no name on a head. A name is drawn over the
  head from the first frame the character is drawn with its whole head
  inside the camera frame and the name inside the frame from side to side.
  It holds 2.5 s and fades in a straight line over 1.0 s: 53 frames, 3.53 s.
* The time runs only on frames where the character is in the shot. Taken
  away during the hold, the name comes back with the character for what was
  left; taken away during the fade, the introduction is over.
* Characters with the same name on their heads share one introduction. This
  covers `angel` and `angel_pov` (both "Angel") and `balak` and
  `balak_front` (both "Balak") without naming them anywhere. (In *Balak* 2
  `balak_front` comes on after "Balak" has been introduced, and gets no
  name.)
* Each name belongs to the first scene whose steps use a character that
  carries it. The player waits within that scene for the character to be in
  the shot, and says so at the end of the scene if it never was.
* `"with": {"kemuel_napkin": "kemuel"}` ties the napkin's words to Kemuel:
  they stay on the napkin and fade on the frames his name fades.
* Trace: a name is an overlay of a new kind, `name_intro`, on the head
  joint, with the `opacity` list overlays already have. A prop whose words
  fade by themselves has a new optional `print`: the indexes of the words in
  its outline and their opacity. A figure's look has no `label`. A trace
  without these reads as before, and a scene without the step is traced as
  before.
* Blender (`trace2blender.py`): the name is a decal over the head, faded
  from its `opacity`; the words are objects of their own, faded from
  `print`. Blender frame 1 + 2 f, as everywhere.

## What the previews show

| Preview | What |
| --- | --- |
| `previews/balak1_manim.mp4` | *Balak* Scene 1, PAM frames 170 to 410 in Manim: Balaam, Kemuel and NAPKIN, the Angel from both sides, Zophar |
| `previews/balak1_blender.mp4` | the same scene in Blender: PAM frames 184 to 252, every fourth frame, 18 frames played at 3.75 a second (first round; see "Not checked") |
| `previews/balak2_manim.mp4` | *Balak* Scene 2, Balak above his crown followed by one “Guard” per cap |
| `sheets/abe2_lift_manim.jpg`, `sheets/balak2_manim.jpg` | Isaac's press and the palace steps, in Manim |
| `sheets/revisions_blender.jpg` | eight Blender frames of the revisions: Isaac's press, Balak and the guards, the Angel from Balaam's side |
| `previews/abe1_manim.mp4` | *Abraham and Isaac* Scene 1, the first 6 s: "Abe" |
| `previews/abe2_manim.mp4` | *Abraham and Isaac* Scene 2, the first 4.6 s: "Isaac" |
| `sheets/balak1_manim.jpg` | eight Manim frames of *Balak* Scene 1 |
| `sheets/balak1_blender.jpg` | eight Blender frames of the same scene |
| `sheets/abe_manim.jpg` | Manim frames of the two *Abraham* introductions |

## What was measured

From the stored traces, by `check_names.py` (`measurements/names.json`).
Frames are PAM frames. "On stage" is the first frame the trace has the
figure shown.

| Scene | Name | On stage | Head in frame | Name starts | Name ends | Frames |
| --- | --- | --- | --- | --- | --- | --- |
| *Balak* 1 | Balaam | 33 | 184 | 186 | 238 | 53 |
| *Balak* 1 | Kemuel | 39 | 200 | 204 | 254 | 51 |
| *Balak* 1 | Angel (`angel_pov`) | 226 | 255 | 255 | 279 | 25 |
| *Balak* 1 | Angel (`angel`) | 255 | 280 | 280 | 307 | 28 |
| *Balak* 1 | Zophar | 45 | 345 | 347 | 399 | 53 |
| *Balak* 2 | Balak | 18 | 18 | 24 | 76 | 53 |
| *Balak* 2 | Guard (each) | 24, 30 | 24, 30 | 77 | 129 | 53 |
| *Abraham* 1 | Abe | 3 | 19 | 19 | 71 | 53 |
| *Abraham* 2 | Isaac | 9 | 9 | 15 | 67 | 53 |

* Astra's frames 197 and 342 are the head's center entering the frame; the
  whole head is inside at 200 and 345, and the name is inside, side to side,
  at 204 and 347.
* Kemuel's name shows 51 frames, not 53: the cut to the Angel at frame 255
  takes him out of the shot while his name is fading (it is at 0.2).
* The Angel's name starts on the figure seen from Balaam's side and goes on
  over the Angel himself after the cut: 25 + 28 = 53 frames.
* Isaac is drawn in by his `fade_in` over frames 9 to 14 (the trace marks
  him shown from 9, the start of that play). His head is drawn on frame 14
  and his name is there from 15. Balak in *Balak* 2 is drawn in the same
  way. The guards are on stage from frames 24 and 30; their names wait for
  Balak's to finish.
* No name's box overlaps a prop worn on a head or carried, on any frame of
  any trace.
* No name is cut by the frame on any frame. One name overlaps a speech
  bubble: the Angel's, fading, under the edge of "The road is that way!" on
  9 frames, by 0.009 square units at most.
* NAPKIN is at full strength until frame 242 and gone at 255, the frames of
  Kemuel's name.
* The two later NAPKIN beats (see below). *Balak* 2: the word shows from
  frame 1380, as he takes the napkin from his sash; he ties it on at 1398;
  it fades from 1418 to 1433; he unties it at 1443. *Balak* 5: the word is
  at full strength through the whole insert (frames 537 to 560) and fades
  from 575 to 590. In both scenes it is blank the rest of the time.
* No figure has a name on its head in any of the seven traces.

## What did not change

`compare_names.py` sets a trace against the one approved before and puts
aside what introductions are meant to change. Nothing else differs
(`measurements/compare.json`):

| Scene | Against | Besides the names |
| --- | --- | --- |
| *Balak* 1 | `balak-balaam_scene1_staged` | nothing |
| *Abraham* 3 | `abe-isaac_scene3` | nothing |
| *Abraham* 6 | `abe-isaac_scene6_staged` | nothing |

Every joint track, the camera, every prop, bubble and block is equal. In
*Abraham* 3 and 6 no name floats (Abe and Isaac are introduced in Scenes 1
and 2); the heads are blank.

## Two things done that David did not ask for

1. **NAPKIN comes back at two beats.** With the rule as given, the word
   fades with Kemuel's name in Scene 1 of the film, where the napkin is
   tucked in his sash, and is never seen again. The script reads it twice
   later: he "takes a linen napkin from his sash, 'NAPKIN' printed across
   it" (cue `s01_napkin`), and in the insert "The word 'NAPKIN' is still
   visible" (cue `s04_napkin_seam`). I added an `introduce` step to each of
   those two cues, so the word shows again there and fades at the same rate.
   Taking the two steps out of `cues/animation_cues.json` gives the rule as
   given.
2. **The guards.** David chose one “Guard” over each cap.

## Not checked

* Seven of the twelve scenes were traced with introductions on: *Balak* 1,
  2 and 5 and *Abraham* 1, 2, 3 and 6. After the revisions *Balak* 1 and 2
  and *Abraham* 1 and 2 were traced again; *Balak* 5 and *Abraham* 3 and 6
  are the first round's traces (no name floats in them). The other five (*Balak* 3, 4, 6 and
  *Abraham* 4, 5) compile and validate; they introduce no one and were not
  traced for this report.
* The two later NAPKIN beats were traced, not rendered: no picture of them.
* `tests/test_c4b2.py` (the whole of *Balak* traced, with Blender parity)
  was not run to the end on this branch, and the full test suite was not
  run. What was run is in the pull request.
* Blender is checked on stills, not on a clip: 34 frames in all at 640 by
  360, EEVEE, 32 samples (`measurements/blender_frames.json` has the record
  of each; a frame took 15 to 135 s on this machine). The clip is from the
  first round and stops before the Angel. For the revisions there are eight
  stills: *Abraham* 2 at PAM 20, 31, 38, 46; *Balak* 2 at 40 and 100;
  *Balak* 1 at 258 and 270. Between those frames Blender was not looked at. The fade is keyed on every frame; it was checked on the frames
  rendered and, in `tests/test_introductions.py`, on the keys of a small
  scene.
* `clear` looks at a prop's bounding box. A long prop held at an angle
  would push the name higher than it needs to go.
* How the names read at full resolution, and against the backgrounds of
  the other scenes.
* The name's size, color and height above the head are first guesses
  (`font_size` 20 for a head of radius 0.28, dark gray, 0.10 above the
  head). They are settings of the step.
* The 11a reference frames were not re-recorded.

## To rebuild

```
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
python fountain2pam.py --project projects/balak-balaam
python library/blender/review-11a/record_baseline.py balak-balaam OUT 1
python library/blender/review-11a-names/check_names.py OUT/scene1.trace.json
python library/blender/review-11a-names/compare_names.py \
    library/blender/review-11a/traces/balak-balaam_scene1_staged.trace.json.gz \
    OUT/scene1.trace.json
python trace2blender.py OUT/scene1.trace.json balak1.blend
python library/blender/review-11a/render_frames.py balak1.blend frames 409,461 --res 640x360
```

## Files

* `check_names.py`: what a trace says about its introductions.
* `compare_names.py`: what differs between two traces besides them.
* `traces/`: the seven traces, gzipped. `measurements/record.json` has the
  digest of each scene file and trace and the versions they were made with.
* `measurements/names.json`, `measurements/compare.json`: the tables above.
* `previews/`, `sheets/`: see "What the previews show".
