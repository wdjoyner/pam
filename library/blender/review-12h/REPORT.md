# Milestone 12h: independent check of the finished people

Claude (Fable) · December 28, 2026 · for David Joyner
Checked: `main` at `0a74d1a` (after #135 and #136). The check itself changed nothing in the repository; a fix for part of finding 1 followed in #137.

Picture: `findings.jpg`, numbered as the findings below, taken before the fix. My measuring scripts are not in the repository; David has them.

## Verdict: accept with fixes

The mechanics hold. Joints are on the trace, frames reached out of order are identical, a build without `--people` is unchanged, and feet are on the floor. *Abraham and Isaac* can be accepted as it stands.

*The Donkey and Balaam* is not there yet. In Scenes 2 to 5 people stand and walk inside each other, and on the steps this shows from the film camera. That is finding 1, and it is the fix I would want before 12i. #137 fixes the steps; the Scene 5 crowd is still open.

## Update: all twelve scenes rebuilt with the fix (December 28, afternoon)

The fix is #137. It changes only `library/blender/human/people.py`. The rest of this report describes `main` at `0a74d1a`, without it.

What it does: people may come forward to depth -2.3 instead of -1.25, which is room for three in profile; and two people whose heads overlap in the picture now step apart, not only two whose bodies do.

Heads are compared with heads only. A first version compared one man's head with the other man's hips as well, and in Scene 4 it held Kemuel forward, feet below the terrace edge, through eight seconds of a bow (frames 2136-2386) in which nobody touched.

| | Result with the fix |
|---|---|
| Balaam in Kemuel on the steps, Scenes 2, 3, 4 | gone from every in-frame sample |
| Kemuel in Zophar, Scene 2, 2866-2881 | gone |
| Balaam in Guard 2, Scene 4 | gone |
| Guard 1 in Kemuel, Scene 5, 2401 | from 2,388 crossing face pairs to 22 |
| *Abraham and Isaac*, and Balaam 1 and 6 | same crossings and same depths as before the fix |
| Joints, all scenes | same as before the fix |
| Held and worn props | no change beyond my thresholds on 8,112 samples |
| Order, scenery, feet | as before: 12 of 12 scenes, nobody behind scenery, the same few exceptions for feet |
| Milestone 12 tests | 115 pass |

**Still crossing, in frame** (more than 1,000 pairs of faces; the rest are brushes):

| Scene | Who | Frames |
|---|---|---|
| 4 | Kemuel in Zophar, beside the donkey | 3136 |
| 5 | Balaam in Peasants 1 and 2 | 586-646 |
| 5 | Kemuel and Zophar in Peasants 1 and 2 | 886-976 |
| 5 | Balaam in Peasants 1 and 3 | 2431-2446 (fewer than before) |
| 5 | Kemuel in Zophar, at the donkey | 2446-2461 |
| 5 | Guard 1 through Peasant 1 | 2791-2821 |

**The cost.** The camera looks down 8 degrees, so whoever comes forward is drawn lower: Balaam by up to 0.30 on the steps (0.18 before), and Guard 1 and Peasants 2 and 3 by up to 0.32 for one to two seconds of Scene 5 (frames 2381-2456).

**Two rows of finding 1 were overstated.** Scene 4, frame 3001 (0.38) is a sleeve or hem brushing: 42 pairs of faces, and the men are clearly apart in the picture. Scene 5, 2371-2386 (0.43) is also slight: 512 pairs. "Deep" misleads where a robe is open at the hem; the number of crossing faces is the better guide.

## How I checked

Fresh traces from the project files, with the frame probe on. All twelve scenes built with `--quadrupeds auto --quadruped-skins auto --people auto`. Everything below was read back from the saved `.blend` files with my own code. None of the `measure.py` scripts was run, and `sample_character` was not used: joints were compared with what Manim drew on each frame (the probe's `frames.json`).

## Findings

Frames are Blender frames. Crossings were sampled every 10th frame (Abraham) or 15th (Balaam), so ranges are good to about half a second.

### 1. People stand inside each other in Balaam Scenes 2 to 5 — serious

Corrected December 28 after David's question about frame 3301: the first version of this table included crossings that happen outside the film frame. Every row below now has both parties inside the frame.

"Deep" is how far a point of one body is inside the other. Bodies are open at the hem, so depth is approximate; that their faces cross is exact.

| Scene | Who | Frames | Deep |
|---|---|---|---|
| 2 | Balaam in Kemuel, on the steps | 1141–1201, 3406–3436 | 0.16, 0.15 |
| 2 | Kemuel in Zophar | 2866–2881 | 0.49 |
| 3 | Balaam in Kemuel, on the steps | 721–751, 2221–2251 | 0.15, 0.34 |
| 4 | Balaam in Kemuel, on the steps | 826–871, 3106–3136 | 0.18, 0.37 |
| 4 | Kemuel in Zophar | 3001, 3136 | 0.38, 0.22 |
| 4 | Balaam in Guard 2 | 2926–2956 | 0.09 |
| 5 | Balaam in the peasants | 586–646, 2431–2446 | 0.10–0.17 |
| 5 | Kemuel and Zophar in the peasants | 886–976, 2401–2446 | 0.15–0.31 |
| 5 | Kemuel in Zophar | 2371–2386, 2446–2461 | 0.43, 0.18 |
| 5 | Balaam in Guard 1, in Kemuel | 2416, 2431 | 0.32, 0.29 |
| 5 | Guard 1 in Kemuel | 2401 | 0.24 |
| 5 | Kemuel and Zophar in the donkey | 2461–2476 | 0.10, 0.18 |
| 5 | Guard 1 through Peasant 1 | 2791–2821 | 0.48 |

On the steps (Scene 2, frame 1156) the film camera shows one white robe with two heads. The brief says Scene 5 "brushes on the steps". It is more than that, and Scenes 2, 3 and 4 have it too.

**Off screen, so not seen.** After they leave, Balaam, Kemuel and Zophar are parked on one spot outside the frame, heads stacked: Scene 5 from frame 2641 to the end (this is frame 3301), and shorter spells in Scenes 2 to 4, where Kemuel is also in the donkey. It costs nothing in the film as framed; it would show if a shot were widened.

*Abraham and Isaac* is clean: the two cross only where they hold each other (wrist pull, hug, collar, rope, carry), and otherwise only off screen.

### 2. What is held in the far hand cannot be seen — moderate, yours to decide

A solid body now hides what PAM draws at the wrist.

* **Ribs, Balaam Scene 5.** Kemuel's and Zophar's ribs are more than half hidden on 279 of 289 samples (92% hidden on average). At frame 1501 neither hand shows any. The probe has them at the wrist at full opacity. I did not check how Manim layers them.
* **Quill, Abraham Scene 6.** Wholly hidden on 62 of 68 samples, about frames 1870–2470.
* **Knife handle, Abraham Scene 4.** Wholly hidden on 12 of 111 samples, and about a third inside his body on average.

### 3. The knife close-up, Abraham Scene 2, frame 2925 — minor

The handle goes through Isaac's wrist, and there is a small light triangle on Abraham's sleeve. Mitten hands are a known limit, but this is the one shot where it fills the frame.

### 4. Riding: the tunic's faces cross the saddle — minor, not visible

I confirm 12g's figure: none of his points is inside her (Balaam Scene 1, frames 601 and 1201, one point 0.003; the Angel, frames 751 and 871, none). But under the seat his cloth's faces cross her saddle, blanket and coat on every riding sample: 533 to 1,004 pairs of faces for Balaam, 1,762 for the Angel. 12g's measure counts only his points, so it cannot see this. Nothing showed in five views round the rider. The plan's limit says "no crossing".

### 5. About-faces leave the trace by more than the brief says — note

On 34 recorded frames of 65,860, all in about-faces: Abraham 0.29, Balaam and Guard 1 0.30, the Angel 0.36 (Scene 6, 693–697), Kemuel and Zophar 0.43. On the frame between two recorded ones Isaac is 0.77 off (Scene 4, frame 390; Scene 6, frame 876), because he turns through a full front view in three frames. The 12e report gives Isaac 0.00000; it read every tenth frame. In the picture it is a quick turn, not a flicker.

### 6. The torso joint is off the trace on purpose and is not measured — note

`turning.solid` slides PAM's torso point along the spine: up to 0.26 for Isaac on most front-view frames, 0.15 for Abraham sitting. Across the spine it is within 0.0005. This is not among the plan's stated exceptions, and `measure.py` leaves the torso out of its list.

### 7. Girth is read once — note

The code says the belly "grows before anybody sees him". Kemuel and Zophar are on screen 0.4 to 0.8 seconds before their girth changes (Scenes 3 to 5), and the guards 3.2 to 3.6 seconds (Scene 5). I did not measure an effect on the picture.

### 8. The tests — moderate

The five Milestone 12 test files pass as they stand (115 tests). I put each fault into a copy and ran them again.

| Fault | Result |
|---|---|
| Trunk 25% narrower, so shoulders are bare | caught (15 failures) |
| Trunk painted as skin | not caught by the shoulder test; one unrelated test failed |
| Hat lifted 0.25 where it is put on the head | not caught |
| Hat meshes lifted 0.25 | crown caught, cap not |
| Knee 0.10 inside her half breadth | caught |
| Her half breadth set to 0.17 instead of 0.29 | not caught |
| Clearance made negative | caught |
| Hand about 0.2 behind its grip in depth | not caught (the test allows 0.15 on one frame; the plan says 0.005) |
| Hand 0.55 behind its grip | caught |
| Hand moved 0.2 in the picture (the yoke pose) | passed, but I did not establish whether a contact puts the hand back |

None of these tests opens a built file. The limits on saved files are checked only by the `measure.py` scripts, which are not tests.

### 9. Smaller things

* Two builds of the same trace differ in the vertex order of the shared sphere mesh, so a byte digest of a `.blend` will not repeat. The content is the same.
* `rebuild.sh` needs Pango's headers (`libpango1.0-dev`) to build `manimpango`; it does not say so.

## What passed

| Check | Result |
|---|---|
| 1. On the trace | All twelve scenes, every Blender frame. Recorded frames: within 0.0008, apart from findings 5 and 6. Between frames: within 0.05 of the line between neighbors, apart from about-faces. Balaam's stand-in seen from behind matches with left and right exchanged. |
| 2. Nothing without the option | Traces: 8 of 12 are byte-identical to Milestone 11's; Abraham 2, 3, 4 and Balaam 6 differ. Builds without `--people`, `main` against `eba5c01` on the same trace: identical in nine scenes; in Abraham 2, 3 and 4 only the barbell's objects and Isaac's four elbow and wrist empties differ. On a Milestone 11 trace of Abraham 3 the two are identical. No file of Adam, Eve, the animals, the rigs or the older `human/` modules has changed. |
| 3. Order | 25 frames a scene, twelve scenes, read in order and then by jumps: every shown object identical (difference 0). |
| Depth and scenery | Nobody ends up behind a free-standing prop that today's flat figure is in front of, in any scene. |
| Feet | Soles within 0.0001 of the floor on about 9,900 standing samples; the only larger values are riders, Abraham held up by the collar, and the Guard on hands and knees. |
| Hats, napkin, cape | They sit on the body with no gap (0.02 to 0.07 into it) on every sample. |
| Other props | Phone, scroll, satchel, sword, tablet, stylus, card and whip sit at the hand or hip and are seen. |

Builds with people took 28 to 146 seconds and 77 to 346 MB for Abraham, 4 to 12 minutes (on a busy machine) and 169 to 812 MB for Balaam.

## What I did not check

* **Motion.** I looked at stills, not clips: one a second for Abraham 1 to 6 and Balaam 1, 3 and 6, one every two seconds for Balaam 2, 4 and 5, at 480×270 and low quality. Anything shorter than that, or small, I would miss. The credits half of Balaam 6 I did not look at.
* Skin showing at shoulders or through cloth.
* Bone lengths, beyond what the build log prints.
* The barbell: hands within 0.005 of the grips, and log and stones against head, neck and back.
* The seat within 0.005 of the saddle.
* One face shown on every frame; hair; feet slipping in turns.
* Getting on and off the donkey, which you have accepted.
* What the changed traces changed besides the barbell and the sword. I did not record traces at `eba5c01`.
* The Adam and Eve film itself, any Manim render, and the full test suite.
* The Guard's cap at Scene 5, frames 4171–4201, measured 0.22 into his head while he is on hands and knees; in the one picture I made it looks right.
