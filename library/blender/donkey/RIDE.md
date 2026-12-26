# Balaam on the donkey · Review D

Claude (Opus 5.6) · Milestone 11f · December 25, 2026. Balaam is the rigid
figure he was. The meter has moved
(below). David passed Review D on December 25. Fable's
review is open.

## Review D

[Clip: side and three-quarter views, full and half speed](review-d.mp4).
*Balak and Balaam* Scene 1, PAM 296 to 392, in one take: a speaking gesture
("The road is that way!"), the mounted hold, the departure at PAM 341, the
trot, and the stop at PAM 379. The camera and gray floor are for study only.
The clip shows the meter in its new place.

## The meter

| Before | Now |
| --- | --- |
| ![Before](ride_stills/meter-now.jpg) | ![Now](ride_stills/meter-proposed.jpg) |

The meter stood 0.3 behind the middle of her head, in the air beyond the far
ear: the depth PAM gives a prop drawn behind its owner. The film's side
camera could not show this; any other view did.

David approved the move on December 25. On a finished donkey
(`--quadruped-skins`) it stands on the middle of her head, 0.042 higher, which
is what the camera's 8 degree tilt takes away, so it keeps its place on the
film's screen. The far ear now passes behind it. What it prints moves with it
(`importer.seat_on_head`). Builds without the skins, and `--parity` builds,
are unchanged. The ears clear it by 0.074, 0.073 and 0.072 in Balak 1, 2 and 5.

## Her gait

David, December 25: her hooves do not look planted, as Shepard's do. They are
not: in the default trot every hoof stays on the floor and slides the whole
distance. After seeing her first ride both ways he chose the planted walk,
which replaces his Review B decision for the donkey. It changes the films'
cues, so it is a separate pull request.

## Seen in the clip: the tail

At the stop (about PAM 382) her tail swings forward under her, between the
hind legs. It is the follow-through recorded in the trace (Phase C7), drawn
as recorded. David accepts it.

## Measured

`donkey/ride.py`, on every trace frame of each ride and 12 before and after
it (each time he gets on or off is included), on builds made with
`--quadrupeds auto --quadruped-skins auto`. Worst values, scene units:

| Check | Balak 1 | Balak 2 | Balak 5 | Limit |
|---|---:|---:|---:|---:|
| Frames | 763 | 192 | 179 | |
| His joints against the trace | 0.0003 | 0.0002 | 0.0002 | 0.02 |
| The same less the seat's error (mount added twice, gesture lost) | 0.0003 | 0.0001 | 0.0001 | 0.02 |
| Depth against his lane | 0 | 0 | 0 | 0.0001 |
| Seat joint against the saddle | 0.0001 | 0.0002 | 0.0002 | 0.005 |
| Carried props against what carries them | 0.0003 | 0.0002 | 0.0002 | 0.02 |
| Meter off the middle of her head | 0 | 0 | 0 | 0.02 |
| Jump of the seat on getting on or off | 0.0001 | 0.0001 | 0.0002 | 0.02 |

The seat is one lock to the saddle socket. The donkey's movement reaches
him once.

`tests/test_donkey_ride.py`: a clean ride passes and seven deliberate faults
are caught (the mount's movement added twice, a lifted rider, a lost gesture,
a wrong lane, a dropped tablet, a dropped meter, a
meter floating beside her head).

## Contacts

`quadruped/clearance.py` with the finished skin, sampled every sixth or ninth
Blender frame of the rides.

| What touches | When (Blender) | Disposition |
|---|---|---|
| Balaam's thighs, shins, chest block and tunic through her body | every riding frame | Milestone 12: he cannot straddle |
| His right shoe and ankle through her belly | Balak 1, 814 to 1075 | Milestone 12 |
| Tablet in his sash against the side of the saddle | Balak 2 and 5, whole rides | Intended: its face shows in full and it reads as resting on the leather |
| Balaam through her body as he gets off | one sample each: Balak 2, 361; Balak 5, 504 | He changes depth lane over four trace frames. Milestone 12 |
| Balaam through Zophar as he gets on | Balak 2, 157; heads only in Balak 5, 198 | Not caused by the skin: the same lane change, passing a person in the people's plane |
| His head and `shape.s1` | Balak 1, 1437 | Known since 11b.2; also in the rigid build |

The stylus and sleeves touch nothing on her. Nobody else is touched while he
rides.

Correction, December 26 (found by Fable in 11g, confirmed in 11h): this report
said the meter touches nothing on her. The lower part of its base is inside
her head on every frame she wears it, by about 0.11 of its height of 0.25
(up to 0.15 by Fable's measure). It is a flat picture on the middle plane of
her head, let in between the ears. That is the look David approved in Review
D, so nothing was moved.

## For Milestone 12

* Straddling: hips apart, knees outside the barrel, feet beside the girth.
* The sash, stylus, tablet and sandals stand 0.2 in front of his joints, for
  the side view. A figure seen from other angles needs them on the body.
* His arms share one depth, so both sleeves lie in the same plane.
* The collars (issue #108): cloth over the front and back of the shoulders,
  in each character's color. David, December 25.

## Not checked

* The full test suite. Balak 3, 4 and 6. `--parity` builds with the skins.
* Contacts on the frames between the samples.

## Rebuild

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
T=library/blender/review-11a-names/traces/balak-balaam_scene1_names.trace.json.gz
gzip -dc "$T" > /tmp/b1.json
python trace2blender.py /tmp/b1.json /tmp/b1.blend --quadrupeds auto --quadruped-skins auto
python -m library.blender.donkey.ride /tmp/b1.blend /tmp/b1.json
python -m library.blender.quadruped.clearance /tmp/b1.blend /tmp/b1.json /tmp/c.json --frames 121-1381 --step 9
python -m library.blender.donkey.ride_study /tmp/b1.blend /tmp/frames --frames 593-783 --views side tq
python -m pytest -q tests/test_donkey_ride.py
```
