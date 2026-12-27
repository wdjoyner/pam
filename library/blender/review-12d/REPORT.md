# Milestone 12d: the heads

Claude (Opus 5.6) · December 27, 2026. **For David's Review B.** Fable's review
is still to come. The bodies are the plain ones of stage 12c; no film has changed.

[Abraham and Isaac](abraham_and_isaac.jpg) · [The rest of the cast](cast.jpg) ·
[Clip: they speak, turn and blink](speaking.mp4)

## What is new

* **One head builder for everybody** (`human/heads.py`). A small file for each
  person, `library/blender/people/<name>.json`, gives the colors, the shape of the
  head, the hair, the beard and the brows. There are 13; the two guards share one.
* **As decided:** modeled eyes, Adam and Eve's round nose, ears and matte skin;
  Abraham gray with a full beard; everybody else as picked in the plan.
* **One head seen from any side,** back included, so exactly one face is shown on
  every frame, and it turns with the body.
* **The face over a film** (`human/faces.py`). The mouth opens and shuts on the
  same beat as today's, and the beard moves with it. In profile the eyes come 20
  degrees toward us, or the pupil would hardly be seen.

## Choices of mine to look at

* **Blinking.** Everyone blinks every 2.4 to 5.2 seconds, at times of their own.
  PAM has no blinks for people, and today's figures have no eyes.
* **Size.** The heads are 0.54 high where today's round ones are 0.50, and 0.58
  for Isaac, because an egg shape looks smaller than a ball.
* **Skin** is today's color (#B07D48; the Angel's from his own colors).
* **Milcah, Nahor and the peasants** were only called "plain" in the plan, so
  their hair is my guess.

## Tests

`tests/test_human_heads.py`, 37 tests, all pass: every head is whole and even;
hair covers the back; lids never cut into the eye, open, half shut or shut; the
iris stays on the eye as it looks round; the beard follows the mouth; blinks are
the same in every build. `tests/test_human_turning.py` passes again.

## Not checked

* Hats: the crown and the caps are fitted in 12f.
* The neck is the plain one. Its finished shape, and Abraham's collar, come in
  12e.
* Only Abraham and Isaac were put on moving bodies. The others are stills.
* Abraham's beard against his chest when he bows, and hands near a face.
* **Seen in the clip, for 12e:** in Scene 1 Abraham's raised arm is folded flat
  on itself, as PAM draws it there. A solid arm shows it; a flat one did not.
* The full test suite was not run. The only older code edited is the plain body of
  12c, which can now be made without a head.

## Rebuild

```sh
python library/blender/review-12d/heads_study.py SCENE.trace.json SCENE.blend OUT.blend isaac,abraham
python -m pytest -q tests/test_human_heads.py
```
`SCENE.blend` is a build of `trace2blender.py`, as in
[review-12c](../review-12c/REPORT.md).
