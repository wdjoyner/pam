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
| `previews/balak1_blender.mp4` | the same scene in Blender: PAM frames 184 to 260, every fourth frame, 20 frames played at 3.75 a second (see "Not checked") |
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
| *Balak* 2 | G2 | 24 | 24 | 30 | 82 | 53 |
| *Balak* 2 | G1 | 30 | 30 | 36 | 88 | 53 |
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
  and his name is there from 15. Balak and the two guards in *Balak* 2 are
  drawn in the same way, so each name starts 6 frames after the trace's
  "on stage".
* In the shot from Balaam's side (frames 255 to 279) Manim draws the
  Angel's sword over the last letter of his name. Blender does not.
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
2. **The guards.** Their heads read "G1" and "G2", so those float as names
   in Scene 2 of *Balak*. An empty `head_label` for them in the sidecar
   would leave them unnamed.

## Not checked

* Seven of the twelve scenes were traced with introductions on: *Balak* 1,
  2 and 5 and *Abraham* 1, 2, 3 and 6. The other five (*Balak* 3, 4, 6 and
  *Abraham* 4, 5) compile and validate; they introduce no one and were not
  traced for this report.
* The two later NAPKIN beats were traced, not rendered: no picture of them.
* `tests/test_c4b2.py` (the whole of *Balak* traced, with Blender parity)
  was not run to the end on this branch, and the full test suite was not
  run. What was run is in the pull request.
* The Blender preview is thin: 28 frames at 640 by 360, EEVEE, 32 samples
  (`measurements/blender_frames.json` has the record of each). A frame took
  21 to 135 s on this machine, so the clip is every fourth PAM frame from
  184 to 260, and stills cover the Angel and Zophar (PAM 282, 296, 304, 350,
  390). The fade is keyed on every frame; it was checked on the frames
  rendered and, in `tests/test_introductions.py`, on the keys of a small
  scene.
* No Blender frame of *Abraham and Isaac* was rendered.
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
