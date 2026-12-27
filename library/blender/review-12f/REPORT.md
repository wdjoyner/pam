# Milestone 12f: the Balaam cast

Claude (Opus 5.6) · December 27, 2026. **For David's Review D.** Fable's review
is still to come.

[Clip: Scene 1, the terrace, the napkin, the crown, the seam, the sandal](review-d.mp4) ·
[Frames of the film](film.jpg) · [The cast](cast.jpg)

## How to see them

The option of 12e, still off unless asked for:

```sh
python trace2blender.py SCENE.trace.json SCENE.blend --quadrupeds auto --quadruped-skins auto --people auto
```

## What is new

* **Everybody has a body:** Balaam, Balak, Kemuel, Zophar, the Angel, two guards,
  three peasants, and Nahor and Milcah for *Abraham and Isaac*. Colors are those
  of the film. The stand-ins (Balaam's back, the small Balak on the stairs, the
  Angel seen from below) use the same files, and Balaam now has his **back** to
  us on the stairs.
* **Hats fit** (`human/wear.py`). Balak's crown is a real gold crown on his hair;
  today it floats above him. It goes crooked, drops over his eyes and is pushed
  back when the script says so. The guards' caps have their peak in front.
* **Balak's cape** hangs behind him and blows back as he paces.
* **Bellies** follow the film's girth (1.1, 1.25, 1.5, 1.9), forward, as far as PAM
  draws the tunics.
* **The napkin** hangs from Kemuel's sash, is tied round his neck, is held in his
  hand, and covers the split in his tunic. In Scene 4 the seam splits.
* **Balak takes his sandal off,** and that foot stays bare.
* **Nobody goes behind a hill.** Hills, walls and steps are flat, right behind the
  people. So where two people pass, the smaller one comes toward us, instead of
  the bigger one stepping back as in *Abraham and Isaac*.
* **The Angel's sword is whole, and the Angel is barefoot,** as in PAM. Today Blender makes it 2.6 times too small, so
  the blade floats above the handle. With `--people` it is as big as in Manim.

## After Review D

David approved the cast; Kemuel stays in profile for the napkin; the sword is to be
tucked in with its point down. So in Scene 6 the cue turns it over as the Angel
sheathes it (in Manim too), and in Blender a turn of the sash goes over the blade
([picture](sword.jpg)). Also corrected: what a rider holds was moved into the
donkey's lane twice, which drew Balaam's tablet a little low (0.14).

## Not right yet

* **Balaam's legs go through the donkey.** That is 12g.
* **"NAPKIN" is only half seen on the bib** in Scene 2: Kemuel stands in profile,
  and the bib is on his chest.
* Hands are open mittens; a held thing is in front of the hand, not in it.

## Measured

Read back from the saved files on every 30th Blender frame.

| Check | Result |
|---|---|
| Joints against the trace, seen level, all 13 figures of the six scenes | 0.00001 or less |
| Soles of a planted foot against the floor | within 0.0001; the Angel in Scene 6 within 0.004 |
| The hats' lower edge against the head | at most 0.03 (crown), 0.014 (caps) |
| Points of the napkin inside him, of about 170 | 1 or 2 a frame, by less than the cloth is thick |
| Frames reached out of order | identical |

Bodies that cross, in the picture: Zophar's and Kemuel's sleeves brush in Scene 4
while Zophar hides the seam (frames 2641 to 2911), and people brush for a moment as
they pass (3 to 4 of the measured frames in Scenes 2 and 3, about 20 in Scene 5, on
the crowded steps).

Arms and legs keep their length much better than in *Abraham and Isaac*: at most 23
recorded frames in a scene are more than 15% out for any arm or leg. The worst is
Balaam's upper arm, for a moment, at 0.37 of its length (Scene 3).

`trace2blender.py`, Manim and the traces are not touched, so a build without
`--people` is as before. Isaac's and Abraham's bodies are point for point those of
Review C.

## Not checked

* The clip was made just before I closed a small gap between the shins and the feet
  of the smaller people. The pictures and the code have the fix.
* The six scenes have not been watched from beginning to end.
* The clip is at 7.5 frames a second and with coarser shadows, because this
  machine has no graphics card.
* The traces are the recordings of December 26; the project has not changed since.
* The full test suite.

## Files

`human/wear.py` hats, cape, napkin, seam · `human/bodies.py` girth, sash, bare feet ·
`human/people.py` who has which file, girths, places in depth · `people/*.json` ·
`review-12f/measure.py` · `tests/test_human_cast.py` (33 tests)
