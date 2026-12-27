# Milestone 12e: Isaac and Abraham, complete

Claude (Opus 5.6) · December 27, 2026. **For David's Review C.** Fable's review
is still to come.

[Clip: walk, turn, sit, crawl, hug, altar, carry](review-c.mp4) ·
[The two of them](people.jpg) · [Hard poses](poses.jpg)

## How to see them

A new build option, off unless asked for:

```sh
python trace2blender.py SCENE.trace.json SCENE.blend --quadrupeds auto --quadruped-skins auto --people auto
```

Without `--people` a build is what it was: Scene 3 built from `main` and from
this branch has the same digest. `--people` cannot be used with `--parity`.
Manim, the traces, `rig.json`, and Adam and Eve are unchanged.

## What is new

* **Bodies** (`human/bodies.py`): one mesh each, with cloth over the shoulders,
  bare feet in sandals, and hands with a thumb. Abraham has a long robe with
  sleeves, his cream collar, a belt and the satchel's strap. Isaac has the red
  sleeveless shirt and the championship belt.
* **The robe goes with both legs,** so it opens as he strides and lies over his
  knees as he sits.
* **Props go to the real hands** (`human/people.py`): phone, knife, scroll, quill
  and magazine; satchel and rope at his side; the barbell on Isaac's shoulders
  points at the camera when he turns to the side.
* **They no longer walk through each other.** Where the two are at the same place
  in the picture, Isaac steps back and Abraham passes in front of him.

## Choices of mine to look at

* Isaac's shirt goes on below the belt to the top of his thighs, over short red
  trunks. Today it stops at the belt and shows a band of skin.
* The belt has one large gold plate and two small ones.
* His head keeps its tilt, as David asked.

## Measured

Read back from the saved files, all six scenes, every tenth Blender frame.

| Check | Isaac | Abraham |
|---|---|---|
| Joints against the trace, seen level | 0.00000 | 0.00000; up to 0.29 inside his about-faces |
| Soles of a planted foot against the floor | within 0.002 | within 0.0001 |
| Covered skin that can be seen, from the camera and from 35° either side | at most 7 of 552 points in a frame, 1 or 2 in most | none |
| Arms and legs within 15% of their length, recorded frames | 4,813 of 5,631 (85%) | 5,238 of 5,976 (88%) |
| More than 25% out | 9 frames | 250 frames |
| Frames reached out of order | identical | identical |

Where bones are out of the 15%:

* **Isaac:** his arms while they are tied (Scenes 4 to 6), because both hands
  have to meet in front of so broad a chest, and in the headline.
* **Abraham:** his shins while he sits and writes (Scene 1, drawn 39% longer by
  PAM), and lying down or being carried (Scenes 2 and 6). His trunk is drawn up
  to 40% short on 679 frames of the same poses.

The two bodies touch where they should: the wrist pull, the hugs, the collar, the
carry. They also touch a little at the feet while Abraham ties the rope (Scene
4, about frames 375 to 585).

File size: 25 to 115 MB more a scene for the two of them. Building Scene 3 takes
about a minute.

## Tests

`tests/test_human_people.py` has 15 new tests, all passing. The 21 of stage 12c
and the 37 of 12d pass again; one of 12d's had to be told that a person's file
may now describe a body.

## Not checked

* The full test suite.
* The whole of the six scenes by eye: only stills and the parts in the clip.
* Hands closing round what they hold. They are open mittens, so a prop sits at
  the hand, not in a grip.
* The barbell's stones are still flat outlines facing the camera.
* The *Balaam* cast (12f). `--people auto` leaves everybody without a body
  description as today, Nahor and Milcah included.
