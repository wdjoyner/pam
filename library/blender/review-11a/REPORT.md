# Milestone 11a · Baseline and staging

Claude, December 23, 2026. For David's decisions and Astra's review.

**The baseline is recorded and measured.** David has since decided the staging (below), and three of his decisions are applied on the branch `milestone-11a-staging`. The trace format is unchanged.

**Revised after Astra's review of #110.** A trot is now measured from the frame it starts from, Shepard's leap in Scene 3 is measured as a jump and not as a trot, the altar finding is restated, and every Blender reference frame has its record. The measurements were regenerated; the numbers below are the new ones.

Main is at 4238bed (the Milestone 11 plan, Draft 2). All frame numbers are PAM's (15 fps, zero-based) unless they say Blender; PAM frame *f* is Blender frame 1 + 2*f*.

## David's decisions, December 23, 2026

| | Decision | What was done |
|---|---|---|
| 1 | The frames are okay as the originals. Two things to change: the names should float over the heads and then fade, in 3 to 4 seconds, and the napkin's label should fade out too. | The originals stand. The names and the napkin label are **not done**: they are a new feature, to be proposed first. |
| 2 | Yes: animals a lane nearer the camera in Blender. | For the importer, stage 11b.2. Nothing changed yet. |
| 3 | Left of the altar. | **Applied.** Shepard's mark in Scene 6 is x = -0.1. |
| 4 | Yes: a per-line offset on `say`. | **Applied.** New key `bubble_offset`; the donkey's four lines in *Balak* 1 are placed one by one. |
| 5 | Not sure; then, with Astra: record it, with Isaac's chest and the barbell carry, as known exceptions for Milestone 12. | **Recorded** under "Known exceptions, owned by Milestone 12". #108 and #112 stay open and nothing in the wardrobe or the poses is changed. |
| 6 | Widen the shot. | **Applied.** The Scene 6 shot names Shepard, with a margin of 0.11. |

### What the applied staging does

Before and after: [Abraham 6](sheets/staged_abe6.jpg), [Balak 1](sheets/staged_balak1.jpg). The staged frames are under [`frames/staged`](frames/staged) and the staged traces beside the originals in `traces`.

- **Altar (3).** The log is over Shepard's head on 6 frames, while he trots past, where it was 174. He now stands at Isaac's feet: Isaac's legs are behind him on 166 frames, where it was 62. Only Shepard moved, on frames 366 to 623, and the scene is the same length.
- **Shot (6).** From PAM 157 the frame is 9.51 wide and centered 0.68 further right, where it was 8.65. Shepard is whole in it. At the old margin of 0.08 the new shot cut Abraham's bubble at the left edge, so the margin is 0.11; no bubble in the scene is cut by the frame now.
- **The donkey's lines (4).** None of the four touches her head, an ear, her muzzle or the meter. Nothing else in the scene moved, and no bubble is cut by the frame.
- **To look at.** The last three lines are spoken with the Angel standing at her nose, so the only clear place is above everyone's heads. They now sit beside the Angel's head and could read as his. If they do, the Angel's mark is what to move, and that is a staging change of its own.
- **Syntax added.** `bubble_offset` on `say`, and `lines` in a scene's `say` block of a cue file, which gives keys to one named line. Both are documented in the manuals and the README; without them nothing changes.
- **Screenplay.** The camera note of the Scene 6 shot changed in `writing-guides` (a pull request there) and in PAM's copy. No dialogue or action line changed.

The rest of this report is the baseline as it was measured before these changes.

## The six questions as they were put

1. **The reference frames.** The frames under [`frames/original`](frames/original) are the films as they are today. Two of the three scenes look different since #107 and nobody had looked ([sheet](sheets/since_107.jpg)). Are these the originals to keep?
2. **Shepard and people's legs.** Manim already draws him in front. Blender puts every figure at the same depth, so he is inside Isaac's shins there. Moving him 0.85 nearer the camera in Blender removes every intersection in Scene 3 and changes nothing in Manim ([sheet](sheets/abe3_legs.jpg)). I propose doing this for every animal build in the importer (11b.2), as a build option, with nothing added to the trace.
3. **Shepard at the altar.** His mark is the center of the altar. Two marks clear it: left of it, next to Isaac and Abraham, or right of it, where he was lying ([sheet](sheets/abe6_altar.jpg)). I lean left. Which one, or neither?
4. **The donkey's lines.** All four of her lines in Balak Scene 1 sit on her head and the taxi meter. No existing option moves a line clear. Raising a line works for the first one and puts the other three on the Angel ([sheet](sheets/balak1_bubble.jpg)). I propose an optional offset on `say`, used line by line. It is new syntax, so it needs your approval.
5. **Issue #108, the shoulders.** Every robe and tunic seen from the side narrows to the neck, so the shoulder sits at the garment's edge or outside it ([sheet](sheets/shoulders_108.jpg)). It is a wardrobe matter, not an animal one. I propose recording it as a known exception for Milestone 12 and leaving the clothing alone. **Since recorded:** see "Known exceptions, owned by Milestone 12" below, which also lists Isaac's chest and the barbell carry.
6. **Shepard cut off by the frame.** In Scene 6, PAM 157 to 398, the shot is fitted to Abraham and Isaac, and Shepard, lying at the right, has his hindquarters outside the picture ([frame](frames/original/abe6_manim_0300.png)). Leave it, or widen the shot?

## What was recorded

| Scene | PAM frames | Seconds | Animal on screen | Trace SHA-256 (first 12) |
|---|---:|---:|---|---|
| *Abraham and Isaac* 3 | 913 | 60.87 | Shepard, 16 to 912 | `ae2f6497afef` |
| *Abraham and Isaac* 6 | 1,575 | 105.0 | Shepard, 22 to 1,574 | `e23ec9c05070` |
| *Balak and Balaam* 1 | 828 | 55.2 | the donkey, 28 to 827 | `451a770369da` |

- The three baseline traces are stored, compressed, under [`traces`](traces). [`baseline.json`](baseline.json) has the full digests, the scene-file digests, the camera, the tool versions and the digest of each Manim frame sequence.
- Each trace was recorded twice and gave the same digest. Scenes 3 and 6 were also recorded alone from the finished ledger and matched the in-order recording.
- This machine's text measure matches the golden baseline's (`[4.153, 0.31]`), so bubble sizes here are the ones the golden traces were recorded with.
- All six *Abraham and Isaac* scenes were recorded, and *Balak and Balaam* 1 to 3. Scenes 4 to 6 of *Balak and Balaam* were not: each takes about fifteen minutes to record here and none is a reference scene.

## What #107 changed

#107 was right, and it changed how both films look. Before it, an animal that trotted inside a block was drawn as the plain dog until its next pose.

| Scene | Frames that differ | Largest difference | Camera | Bubbles |
|---|---:|---|---|---|
| *Abraham* 3 | Shepard, 601 of 913 | 0.466 (tail, frame 33) | same | same |
| *Abraham* 6 | Shepard, 167 of 1,575 | 0.466 (tail, frame 366) | same | same |
| *Balak* 1 | the donkey and Balaam, 334 of 828 each | 0.369 (her head, frame 171) | two fitted cuts are wider: 8.04 to 9.39 at frame 216, 9.25 to 10.02 at frame 400 | her first line moved 0.21 right and 0.30 up |

Astra's note was correct: the donkey's proportions changed the fitted framing and where Balaam sits. Balaam stays on her back throughout (see the rider numbers below).

## The three reported problems

### 1. Shepard and Isaac's legs (*Abraham* 3, PAM 612)

- **In Manim** Shepard is drawn in front of Isaac's legs. That holds everywhere: an animal build's parts are stacked above a person at depth 0.
- **It is not one frame.** A person's leg passes behind Shepard's body on 656 of his 897 frames for Isaac and 124 for Abraham. He stands at their feet for most of the scene.
- **In Blender, as built,** his meshes intersect Isaac's on 1,377 of 1,794 Blender frames, Abraham's on 263 and Abraham's robe on 260.
- **Study.** With Shepard 0.85 nearer the camera, nothing intersects him on any of the 897 frames sampled. He is drawn 0.12 lower on screen in the tilted wide shot.
- **What is missing.** The trace does not say who is in front, so Blender cannot know. Milestone 10 set Eve's depth by hand for one scene (`library/blender/human/staging.py`).

### 2. Shepard at the altar (*Abraham* 6, PAM 449)

- His cue trots him to x = 1.6, which is the center of the log. He holds there from 374 to 530.
- **He is in front of the altar, not behind it,** in Manim and in Blender. Nothing of the altar covers him. The problem is what his head is in front of.
- **The log.** His head is a disc 0.35 tall. Its top reaches 0.083 above the underside of the log, which is 0.21 thick. So the top quarter of his head is drawn over the lower edge of the log, and he reads as attached to it. In Manim this holds from 367 to 540 (174 frames): the end of his trot in, the whole hold and the first steps away.
- **The left boulder.** While he holds, his head is exactly in front of the left boulder (372 to 543).
- **In Blender, as built,** no mesh of the altar intersects him; the altar stands behind the plane of the figures. From the camera, the outline of his head overlaps the log's on Blender frames 735 to 1,078, which are PAM 367 to 538, by at most 0.009 square units of a head of about 0.10. It overlaps the left boulder's on Blender 745 to 1,082 by up to 0.087, nearly all of it.
- **What depth does.** With Shepard 1.0 nearer, the camera looks down on him and he is drawn lower in the Blender frame. His head no longer reaches the log on any sampled frame. He still stands in front of both boulders. Manim has no depth, so the Manim film is unchanged: there, only a new mark moves his head off the log. My first report said depth does not help here; that was wrong for the log in Blender.
- **People in Scene 6.** As built, his meshes intersect Abraham's on 1,316 of 3,106 Blender frames, Abraham's robe on 1,315 and Isaac's on 136. With Shepard 1.0 nearer the camera, nothing intersects him on any of the 1,553 frames sampled.
- **Study L, mark at x = -0.1.** He is clear of the altar during the hold; his head passes in front of the log on 6 frames while he trots past. Isaac's legs are behind him on 166 frames instead of 62.
- **Study R, he stays at x = 3.7.** He is clear of the altar, Isaac and Abraham during the hold. He then crosses in front of the altar on 31 frames on his way left. He is also the one cut off by the frame in decision 6, and this mark puts more of him outside it.
- Standing, he is clear of the altar by 0.15 only at x ≤ -0.08 or x ≥ 3.65. The nearest clear mark on the left puts him at Isaac's feet.

### 3. The donkey's bubble (*Balak* 1, PAM 241)

- **All four of her lines are affected**, not only the first.

| Line | Frames | Into the meter | Into her head | Also covers |
|---|---|---:|---:|---|
| "Buckle your seatbelt, Mr. Balaam." | 230 to 254 | 0.13 | 0.10 | |
| "Watch your feet." | 416 to 440 | 0.12 | 0.10 | |
| "I brake for angels." | 551 to 575 | 0.27 | 0.06 | both ears, her muzzle |
| "Three smitings. That's a surcharge." | 636 to 660 | 0.15 | 0.13 | her muzzle |

- **Cause.** An animal's bubble is centered half a unit, times its scale, above the head joint. The meter sits on the same spot. The problem was there before #107; the line only moved.
- **No existing option clears it.** `side: left` would put the line over her ears, the meter and Balaam's tablet, and a larger `bubble_scale` still reaches the meter. Both are worked out from the numbers, not rendered.
- **Study.** Raised 0.55, the first line is clear of her head, ears and meter. The other three are spoken with the Angel standing in front of her, and the raised line lands on him.
- So each line needs its own placement. That takes an optional per-line offset on `say`.

## Known exceptions, owned by Milestone 12

Three defects of the human figures are in the baseline frames. They are recorded here so that the baseline does not read as approval of them. **None is corrected in Milestone 11.** Each belongs to Milestone 12 (human characters and garments), and each fix changes how a film looks, so it needs David's approval first.

| | Exception | Issue | Reference frames |
|---|---|---|---|
| A | Robes and tunics do not fit around the shoulder | [#108](https://github.com/wdjoyner/pam/issues/108), part 1 | [sheet](sheets/shoulders_108.jpg): *Balak* 1, PAM 700 (Blender 1401) and PAM 440 |
| B | Isaac's chest is open between the neck and the shoulders | [#108](https://github.com/wdjoyner/pam/issues/108), part 2 | [sheet](sheets/exceptions_isaac_612.jpg): *Abraham* 3, PAM 612 (Blender 1225) |
| C | Isaac carries the barbell on his shoulder joints with his arms hanging | [#112](https://github.com/wdjoyner/pam/issues/112) | the same sheet and frame |

### A. The shoulders of robes and tunics

- **What it is.** Seen from the side, a robe or tunic is drawn from the hips to a point at the neck. The shoulder joint sits on the garment's front edge. With short sleeves the shoulder is bare and in front of the cloth; with long sleeves the arm starts outside the body.
- **Who.** Zophar, Kemuel, Balaam and the Angel in *Balak* 1, and Abraham in *Abraham* 6. I expect every side view of a robe or tunic in both films.
- **Where.** In Manim and in Blender.
- **Not looked at:** the terrace scenes (Balak, the guards, the peasants) and front views. I did not look for the cause in the wardrobe code.

### B. Isaac's chest

- **What it is.** In Blender, Isaac's neck-to-shoulder limbs form an inverted V above his chest block, and the top of the chest stops below them. The triangle between his neck, his shoulders and his upper chest is open, and the background shows through it.
- **Where.** *Abraham* 3, clearly at PAM 612. In Blender only; in Manim the same triangle is the open frame of the stick figure.
- **Proposed by David and Astra:** extend the chest mesh upward to the neck, with rounded shoulder transitions.
- **Not looked at:** other figures and other frames.

### C. The barbell carry

- **What it is.** A boulder is drawn on each of Isaac's shoulder joints with the log between them, across the top of his chest. Both arms hang at his sides and neither hand holds anything.
- **Where.** *Abraham* 3, clearly at PAM 612, in Manim and in Blender.
- **Wanted:** the log across his upper back, the weights beyond his shoulders, bent elbows and both hands gripping the log.
- **Not looked at:** how the barbell is attached in the cue file, and the other frames of the carry.

The reference frames for B and C are `frames/original/abe3_manim_0612.png` and `frames/original/abe3_blender_1225.png`, with their records in `frames/manim_frames.json` and `frames/blender_frames.json`.

## Baseline numbers for 11b to 11g

### Bones change length

Ratios are the drawn length over the length in the build's standing pose.

| | In the trot | In the jump | In held poses | In pose changes |
|---|---|---|---|---|
| Shepard, Scenes 3 and 6 | 0.94 to 1.10 | 0.95 to 1.10 | 0.74 to 1.30 | 0.72 to 1.25 |
| The donkey, *Balak* 1 | 0.93 to 1.09 | none | 0.59 to 1.67 | 0.54 to 1.67 |

- PAM's animal poses are drawn, not rigged. The donkey's lower foreleg is 41% shorter in one held pose and her neck 67% longer in another.
- The plan's 0.5% limit is right for the new solved gait. It cannot apply to held poses or to today's trot, and the 11b armature has to stretch or re-solve to follow them.

### No paw is planted today

- A trot is measured from the frame the animal starts from, so its first step is counted.
- In every trot, all four paws stay at the floor's level on every step and slide along it. A paw moves up to 0.60 units in one step (Shepard, Scene 3, the fast trot he lands in) and 0.40 (the donkey).
- Over a trot, each of the donkey's hooves slides 1.5 to 1.8 times as far as she travels. Shepard's slide 1.0 to 1.3 times.
- The plan's limit for the new gait is 0.005 of drift.

### Shepard's leap is not a trot

- In Scene 3, PAM 505 to 511, Shepard leaps 3.0 across and 0.9 up. It is written as two pose changes with `dx` and `dy`; PAM has no jump action for an animal.
- It is measured apart from the trots: his paws are in the air, so it has no place in the sliding numbers.
- The other two reference scenes have no jump.
- The new gait (11d) has to leave a leap like this alone, or the plan has to say how a quadruped jumps.

### The rider

- Balaam's hip stays within 0.05 of the donkey's back anchor while the ride lock is on, apart from the frames he vaults on (63, 65, 66 and 716 to 725). At its closest it is 0.011 away, which is the lock's own offset.
- In Manim both his legs are hidden behind her body. In Blender his legs are inside it: he and she share one depth. Her meshes intersect his on 795 of the 800 Blender frames sampled, and his tunic on 789.

### *Balak* 1 as Blender builds it

On the 800 frames sampled (every second Blender frame), the donkey's meshes also intersect:

- the low walls along the road: the first far wall on 323 frames, the other four on 147 to 157 each;
- the Angel on 72 frames and his robe on 102, where he stands in front of her;
- Kemuel, his tunic and his napkin on 45 or 46 frames each;
- Balaam's stylus on 249 frames, his sash on 103 and his tablet on 45.

None of these is a mesh problem. They are the same one-depth problem as Shepard's, and 11f has to place the rider's near leg, sash and tablet in front of her and the far leg behind.

### Render cost on this machine

- Two cores, no graphics card: a 960 × 540 Blender frame took 20 to 42 seconds alone and 74 to 150 seconds with other jobs running.
- *Balak* 1 is 1,656 Blender frames, so one full render of that scene is 9 to 19 hours here. Full renders belong on the Mac; here I can do stills, short clips and every probe.
- Building a scene takes 5 seconds. The overlap probe took about 25 minutes on *Abraham* 6 with other jobs running.

### Seen in the Blender frames, for Astra

- The stage is white in the default look. Shepard, who is off-white, barely shows against it ([frame](frames/original/abe3_blender_1225.png)).
- In *Balak* 1 the bottom third of the Blender frame is white where Manim has the road ([frame](frames/original/balak1_blender_0483.png)).

## Not checked

- The two depth studies and the probe of *Balak* 1 sampled every second Blender frame (the frames PAM draws), not the in-betweens. The as-built probes of the two *Abraham* scenes covered every frame.
- No depth offset was tried on the donkey. With a rider it is not one number, and it belongs to 11f.
- The as-built probe of Scene 6 also lists `shape.s4`. That is a full-frame dimming card, not an object on the stage.
- Lines 3 and 7 with the raised bubble were judged by eye from the frames, not measured.
- No full Blender render of any scene, and no clip. The Blender evidence is thirteen stills and the probes. The seven stills rendered twice gave the same pixels both times.
- The full test suite was not run. Run and passing on the staging branch: the two new test files (27 cases), the golden-trace comparison (227 passed, 1 expected failure), the film tests of both projects with the validator, cue, catalog and animal tests (329 passed), and `test_performance_6c` with `test_replay` (138 passed).
- The staged scenes were not rebuilt or rendered in Blender.
- The head-only probe at the altar covered Blender frames 700 to 1,120, not the whole scene.
- I did not read either screenplay, so "his relationship with Abraham" in decision 3 is yours to judge.

## Rebuild

From the repository root, with Manim 0.22.1 and Blender 4.5.18 (the `bpy` module) installed:

```sh
R=library/blender/review-11a
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python $R/record_baseline.py abe-isaac "$out/abe"
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python $R/record_baseline.py balak-balaam "$out/balak" 1
python $R/measure.py "$out/abe/scene3.trace.json" shepard abe3.json
python $R/measure.py "$out/balak/scene1.trace.json" donkey balak1.json --rider balaam
python trace2blender.py "$out/abe/scene3.trace.json" abe3.blend
python $R/overlap_probe.py abe3.blend shepard probe.json
python $R/overlap_probe.py abe3.blend shepard study.json --shift shepard=-0.85
python $R/render_frames.py abe3.blend "$out/stills" 1224,1225,1226 --res 960x540 \
  --name abe3_blender --meta "$out/stills/blender_frames.json"
python $R/overlap_probe.py abe6.blend shepard head.json --frames 700-1120 \
  --parts head,ear_,muzzle,nose,eye,mouth
python -m pytest -k review_11a
```

The Manim frames were rendered as the Milestone 10 report does, at 640 × 360, with `PAM_SCRIPT` set to the scene file in the recorded project copy:

```sh
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 manim -ql -r 640,360 --fps 15 \
  --seed 1 --media_dir "$dest" --disable_caching --progress_bar none \
  --format=png-sequence -o shot pam_player.py PAMPlayer
python $R/sequence_digest.py "$dest/images/pam_player/shot"
```

## Files

| Path | What it holds |
|---|---|
| `baseline.json` | digests, versions, camera and frame counts of the reference scenes |
| `traces/` | the three baseline traces, compressed |
| `measurements/` | `measure.py` on each trace, the comparisons with the recording before #107, and the two altar studies |
| `probes/` | `overlap_probe.py` on each built scene, as built and with the depth offset, and on Shepard's head alone at the altar |
| `frames/original/` | the films as they are: each problem frame with its neighbors, in Manim and as Blender builds it |
| `frames/blender_frames.json`, `frames/manim_frames.json` | how each reference frame was made: trace, frame, size, engine, samples, color management, camera, depth shift, render time, file and pixel digests |
| `frames/study/` | the proposed staging as first studied, on private copies |
| `frames/staged/` | the films with David's decisions 3, 4 and 6 applied |
| `frames/pre107/` | the same frames before #107 |
| `sheets/` | the frames side by side, labeled |
| `measure.py`, `compare_traces.py`, `overlap_probe.py` | the measurements; tested by `tests/test_review_11a.py` |
| `record_baseline.py`, `render_frames.py`, `sequence_digest.py` | recording, stills and digests |
