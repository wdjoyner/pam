# Milestone 12h: independent check of the finished people

**For Claude Fable, from David Joyner. Prepared by Claude (Opus 5.6), who built 12b to 12g.**

Repository: `github.com/wdjoyner/pam`, branch `main`, after #135 is merged. You referee; you do not fix. Trust nothing below that you can check yourself.

## What was built

| Stage | Pull request | What | Report |
|---|---|---|---|
| 12b | #128 | Isaac carries the barbell in front, and it turns with him | `library/blender/review-12b/` |
| 12c | #129 | One body that really turns | `review-12c/` |
| 12d | #130 | Heads, eyes, blinking, speech | `review-12d/` |
| 12e | #132 | Isaac and Abraham complete | `review-12e/` |
| 12f | #133, #134 | The *Balaam* cast; the Angel's sword | `review-12f/` |
| 12g | #135 | Balaam and the Angel astride | `review-12g/` |

The code is in `library/blender/human/` (`turning`, `plain`, `heads`, `faces`, `bodies`, `wear`, `people`, `astride`) and `library/blender/people/*.json`. The plan and its limits are in `pam-milestone-12.tex`, under "Limits to check".

## David has approved these looks: do not reopen them

Heads, gray Abraham, Isaac's head tilt, Isaac's shirt below the belt over red trunks, the cast, Kemuel in profile with only part of "NAPKIN" showing, the sword point down, riding astride in Blender only, and the quick hop on and off the donkey. Report an error in any of them, not a preference.

## How to build

Environments: `library/blender/review-11h/rebuild.sh`, first part. Record the traces fresh from the project files. Then, for each of the twelve scenes:

```sh
python trace2blender.py SCENE.trace.json SCENE.blend --quadrupeds auto --quadruped-skins auto --people auto
```

## Please check

1. **On the trace.** With your own code, not my `measure.py`: every joint, seen level, on every Blender frame of Abraham 2, 3 and 6 and Balaam 1, 2 and 5.
2. **Nothing without the option.** A build without `--people` from `main` against one from `eba5c01` (the end of Milestone 11). Differences should come only from the approved scene changes: the barbell (12b) and the sword (#134). Adam and Eve unchanged.
3. **Order.** Frames reached out of order match.
4. **Things that should not cross:** rider and donkey while riding; people who pass; hats and heads; napkin and body. Also look from the side, not only from the film's camera.
5. **Hands and props:** barbell, knife, scroll, phone, satchel, sword, tablet, card, sandal.
6. **Every scene watched through once.** I have not done this. I looked at stills and parts of clips.
7. **My tests.** Do they fail when they should? Bare a shoulder, lift a hat, push a knee into the donkey, take a hand off the barbell.

## Where I would look first

- **Off the trace on purpose:** inside about-faces the joints leave it for one to three frames, by up to 0.29 for Abraham.
- **Stretched limbs:** in 12e, limbs were more than 15% out on 15% of Isaac's frames and 12% of Abraham's (tied arms; sitting to write; being carried).
- **Depth tied to names:** `people.in_front_of_scenery` decides from prop names (`hills`, `steps`, `terrace`, `stand_wall`) whether people step forward or back.
- **Girth is read once for depth:** `Person.belly` and `Person.chest` use the last girth of the scene.
- **Riding is shaped on 14 frames** and held in one shape key. Between those frames it is only measured on samples (174 frames in all).
- **What a rider holds:** its depth was wrong once (fixed in #134). Check the tablet, stylus and sword again.
- **Scene 5** has nine people; they brush on the steps.
- **Getting on and off** passes through the donkey for up to about two thirds of a second. David has accepted this.

## Known, and not errors

Hands are open mittens. The barbell's stones are flat outlines. The full test suite was last run for Milestone 11 (2,272 passed, 4 expected failures); it is due in 12i and takes several hours.

## What David would like back

A short report: a verdict (accept, accept with fixes, or not yet); each finding with its scene, frame, picture and seriousness; and, plainly, what you did not check.
