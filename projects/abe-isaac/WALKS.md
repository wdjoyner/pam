# Abraham and Isaac walk

Claude (Opus 5.6) · December 26, 2026. David asked for the walk that the
people of *The Donkey and Balaam* have since #123: PAM's planted walk,
`"gait": "natural"` (`pam/gait.py`). See `projects/balak-balaam/WALKS.md`.

All 37 human walks have it: 2 in Scene 1, 6 in Scene 2, 16 in Scene 3, 10 in
Scene 4, 3 in Scene 6. Scene 5 has none. The runs are as they were. Every
walk ends where it did. Scenes 3 to 6 keep their length; Scenes 1 and 2 are a
little longer (below).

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

## Isaac's shirt

Facing the camera, Isaac's chest block stops below his collarbones and the
background showed through (#108, second part). David chose a red sleeveless
shirt over filling in the chest or a white T-shirt. It is PAM's `shirt`, first
in his outfit in `pam_sidecar.json`, worn in all six scenes, in Manim and in
Blender. The script says so (writing-guides #51; `project.json` records its
commit).

The barbell on his shoulders now crosses in front of his chest in Blender,
because a held prop goes in front of clothing. How he carries it is #112,
Milestone 12. The chest mesh itself is unchanged, so a bare-chested figure
still shows the gap.

## Lying on the altar

David: "it appears his neck has snapped forward (looking like a broken neck)
... make his neck point vertical up and make his shirt thinner."

* **Neck.** `recline_elbows` and `recline_point` have the neck upright.
  `recline_stare` (he stares at the blade) tips the head forward about 24
  degrees, where it used to hang. No other film uses these poses.
* **Size.** The Blender build judged a person's size by the height of their
  first pose. Isaac opens Scenes 5 and 6 lying down and Abraham opens Scenes 4
  and 5 bent over, so their heads, necks and limbs came out about half as
  thick as elsewhere. A person who does not start upright is now as big as
  they are standing. In *The Donkey and Balaam* nobody's size changes.
* **Shirt.** A cast member's `shape` takes `"side"`: how thick the garments
  are seen from the side. Isaac's is 0.82. The front view keeps its width.
* **Rope.** Tied round his wrists, it is now in front of his shirt, so the knot
  shows while his hands rest on his chest.
* **Phone.** With his arms the right size, Abraham's cuff covered the phone in
  the close-up where he goes live. A phone in a hand is now in front of its
  holder's sleeve. While he sets it on the rock (nine frames) his cuff hides
  it.

## The quick ones, slowed

David found the walks of about six steps a second slightly too fast, and half
that slightly too slow. Three now take four a second:

| Scene | Who | Steps | Frames before | Now | A second |
|---|---|---:|---:|---:|---:|
| 1 | Abraham leaves | 12 | 28 | 45 | 4.0 |
| 2 | Abraham comes in | 8 | 24 | 30 | 4.0 |
| 2 | Isaac dashes off with the barbell | 10 | 24 | 38 | 3.9 |

Scene 1 is 17 frames longer (1.1 seconds) and Scene 2 is 20 (1.3). Shepard
keeps his pace and sets off later. The next quickest is Abraham's in Scene 3,
after the catch: 4.2 a second, unchanged. The rest take 3.4 or fewer.

## Checked

* Traces of the five scenes and every Blender frame of the 37 walks: a foot is
  planted throughout, except on the first frame of some walks, where the
  figure turns (most when Isaac turns from facing the camera, 0.65 units).
* Phone, barbell, rope, knife, satchel and scroll stay with whoever carries
  them, as close as before.
* `pam-validate`: no errors or warnings.
* Tests (the film's run again after the slowing): 787 of the film, its props, the timeline, replay and the 11a review,
  and 110 of the Blender build, parity, mouths and the new
  `tests/test_chest_profile.py`. All pass.

* With the shirt and the changes on the altar: the same film and Blender tests,
  the wardrobe's and `tests/test_figure_size.py` pass. Stills of Scenes 2 to 6
  in Blender, and Scene 3 in Manim (the shirt only), were looked at. Between
  recordings before and after the altar changes only Isaac's head moves.

## Not checked

* The full test suite.
* Whether two people touch in passing. In Scene 4 Isaac crosses in front of
  Abraham and overlaps him on screen; his path there was not changed.
* The chest fix in the other films, beyond stills of one scene.
* The traces stored in `review-11a-names` are older than this. 11h needs new
  ones.
