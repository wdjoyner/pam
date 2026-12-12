# The Donkey and Balaam: the PAM project

(Formerly *Balak and Balaam*; the project folder keeps its name.)

Draft 6 of the short (Dec 2026), told from the Donkey's point of view:
a cold open on the vineyard road (Numbers 22:22–35, the Angel in the
road), the four days on the palace terrace, a ride home along the road
below the hills after each of the first two, and an ending back on
the vineyard road.  The screenplay has eight scene headings, so the
project has eight scene files, compiled from the screenplay with
choreography cues.  The terrace choreography is Draft 3's (Phase C4b2 of
`pam-characters-wardrobe-props_plan.tex`, test film 2, with the real
donkey of Phase C5a and the cape of Phase C7b), moved to Draft 6's
scenes; see the scene table below.

| File | What it holds |
|---|---|
| `project.json` | where everything is: the screenplay, the cue file, the sidecar, and the scene files in order |
| `source/script.fountain` | a copy of the screenplay; the authoritative literary version is `shorts/balak-and-balaam/balak-and-balaam.fountain` in `writing-guides`, and `project.json` records the commit it was copied from and its sha256 |
| `cues/animation_cues.json` | the hand-authored choreography, keyed by the beat notes in the screenplay (`[[beat: s04_hoof]]`), what each scene starts and ends with, and which side each character's uncued lines put their bubble |
| `pam_sidecar.json` | the cast (in the stock outfits `king`, `seer`, `palace_guard` and `peasant`, the associates' tunics and the Angel's white robe; the donkey and the featured ram, `"figure_type": "quadruped"`), and the `continuity` block: the props that carry over from one terrace day to the next and the ledger PAM writes |
| `scene1.json` ... `scene8.json` | the scenes, **compiled**: edit the screenplay or the cues, not these |

```bash
# from the repository root
python fountain2pam.py --project projects/balak-balaam          # compile the scenes
python fountain2pam.py --project projects/balak-balaam --check  # are they up to date?
./pam-validate --project projects/balak-balaam                  # the terrace days, in order
./pam-validate projects/balak-balaam/scene1.json                # a road scene (1, 3, 5, 7, 9)
./pam-render --script projects/balak-balaam/scene4.json         # one scene
```

`pam-validate --project` walks the scenes the continuity block lists:
the four terrace days.  The road scenes are outside the ledger (they
declare the meter, the tablet and the altars they need themselves, and
none of the terrace's props), so validate them one at a time;
`tests/test_balak_draft6.py` does.

## The scenes

| Scene | Heading | Beats | What it holds |
|---|---|---|---|
| 1 | EXT. VINEYARD ROAD - DAY | `s00_*` | the cold open (new) |
| 2 | EXT. PALACE TERRACE OF MOAB - DAY | `s01_*` | Day 1 (Draft 3's scene 1) |
| 3 | EXT. ROAD BELOW THE HILLS - CONTINUOUS | `s01_road_*`, `s01_napkin_back_on` | the ride home (new) |
| 4 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s02_*` | Day 2 (Draft 3's scene 2) |
| 5 | EXT. ROAD BELOW THE HILLS - CONTINUOUS | `s02_road_*` | the ride home (new) |
| 6 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s03_*` | Day 3 (Draft 3's scene 3 arrival, scene 4) |
| 7 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s04_*` | Day 4 (Draft 3's scene 5, and scene 3's whip, hoof and Proverbs line) |
| 8 | EXT. VINEYARD ROAD - CONTINUOUS | `s04_road_alone`, `s04_angel_again`, `s04_hails`, `s04_fade_out` | the ending (new) |

Draft 3's Scene 3 (No Parking) is gone as a scene; its whip, its
hoof over Guard 1's toes and the Donkey's lines are in Scene 7.  The
ride home after Day 3 was cut (Dec 11).  Every cue has a note
saying what it plays.

## The terrace

Left to right, on the floor at y = -2.6: the taxi stand's wall
(`stand_wall`, a `wall` from x = -7.2 to -3.6) with a scroll pinned to
it (`notice`, RACING FORM) and the VIP CHARIOT LOADING sign; the donkey
at x = -2.9, the taxi meter between her ears; the steps (`steps`, eight
treads 0.2 high, the foot at x = -1.24 and the top tread at 0.86); the
terrace (`terrace`, a `wall` from x = 1.0 to 7.2, its top at y = -1.0).
Behind them, three hills (a `prop_array` of `hill` at `depth` -4), the
21 altars on them (`altars`, seven a day), and the livestock pen with
its bulls and rams (two `herd`s, 21 each, fewer each day).  In front of
the pen's rail stands the featured ram (`ram`, a cast quadruped of the
`ram` build, size 0.2), who stares at the donkey as she passes each
morning (`face`, `look`); there is no ram on Day 4, when the pen is
empty.

On the terrace (a person's offset y 1.6): Guard 2 at x = 3.7, Balak
pacing between x = 4.25 and 5.3, Guard 1 at x = 6.4.  Each morning the
donkey trots in from the left with Balaam on her back (`ride_to`),
Kemuel and Zophar walking behind, as far as the pen (the insert on the
pen cuts in there), and on to the foot of the steps; he drops off
(`dismount`), and the three climb the steps (`climb`).  The first look
up the steps each day is over her ears (`FRAMING=ots-left`; how PAM
frames an over-the-shoulder shot from behind an animal is a camera item
of the series planning document).  On Days 1 to 3 they go down the
steps again, Balaam mounts (`mount`) and she carries him off to the
left.  She turns round to face the street on a cut each day (`body`,
`facing` left): during the napkin shot on Day 1, before reading her
scroll on Days 2 and 3.  On Day 4 she turns round on camera, ready to go
(`turn`), the three run straight past her, and after the guard, the
hoof and the receipt she trots off alone (`trot_to`).

The scale of the cast is the screenplay's times about 0.475 (Balak
0.31, Balaam and the guards 0.38, Zophar, Kemuel and the Angel 0.45,
the donkey 0.285), so that the terrace and the street fit one wide
shot.  The script's `CHARACTER` lines keep their numbers.

## The road below the hills

The same hills and altars as the terrace's backdrop (none, seven,
seven smoking), a road along the bottom.  The donkey comes in from
the right carrying Balaam, stops in the middle of the road for the
dialogue, and leaves to the left; the associates walk on past her toward
the hills.  On Day 1 Kemuel, small in the distance on the first hill
(`fade_in` with `depth` and `rescale`), ties his napkin back on.

## The vineyard road

Low stone walls (`wall`s) behind the road and in front of it, in three
stretches, each closer than the last (x < -0.6, to 2.6, beyond); green
vines behind.  The Angel (`angel`, white robe, gold sash) holds a sword
(a `knife` at scale 2.6, gold handle) out at the donkey.

* Scene 1: she plods in from the left, Balaam on her back studying his
  tablet, the associates behind.  The Angel appears three times.  The
  first time she shies (her head up, backing away) and he smacks her
  rump with the tablet (his wrist to her `spine_rear` and back); the
  second time she leans against the wall and his near foot is jammed
  up against her flank (his ankle on a point) until he smacks her and
  shakes it free; the third time she lies down in the road with him on
  her back (`dog_lying`, new: his saddle lock follows her back down)
  and he raises the tablet over his head and brings it down.  She turns
  her head to look at him and talks.  The Angel fades away; Balaam gets
  off, she gets up, he hops on his sore foot and gets back on; the
  associates dust themselves off; a toss of her head and the meter
  starts (its state `running`, flag up), and she plods on to the right.
* Scene 8: she trots in alone from the right, going home.  The Angel in
  the road; she stops; he puts the sword in his sash and raises a hand,
  hailing a cab; he climbs on (`mount`) and she carries him off to the
  left; the closing credits, then the frame fades out.

## Title and credits

Both are `on_screen_text` cards over the vineyard road (see the
player manual), in the cues file's `scenes` block: the title at the end
of scene 1's `before` (the cast is placed off-stage, the road is empty),
the credits in scene 8's `after`, followed by the fade to black. Each
card is Papyrus in dark bronze (`#624224`), no backing, a plain opacity
fade, about 6 seconds (1.5 s in, 3 s held, 1.5 s out); the two URLs are
in a smaller serif. Where Papyrus is not installed (most Linux
machines), the cards fall back to Cinzel, then DejaVu Serif.

1. *The Donkey and Balaam*
2. Written by David Joyner, with AI assistance from Claude, ChatGPT and
   Gemini
3. Directed and edited by David Joyner
4. Based on Numbers 22–24
5. Animated with PAM (Pose And Motion), https://github.com/wdjoyner/pam
6. Rendered with Manim Community, https://www.manim.community/

To change the wording, edit the cards in `cues/animation_cues.json` and
recompile (`fountain2pam.py --project projects/balak-balaam`).

## Continuity

`pam_sidecar.json`'s continuity block lists the four terrace days
(`scene2`, `scene4`, `scene6`, `scene7`) and carries the wall and its
notice, the meter and the receipt waiting inside it, the punch card in
Balaam's sash, the tablet and stylus, the altars, the bulls and the
rams, and the garments of every outfit.  The ledger the scenes write
says, day by day: the altars 0, 7, 14, 21; the bulls and rams 21, 14,
7, 0; the fare climbing and the shekel turning over with each ding; the
meter stopped after Day 4; Balak's crown crooked from Day 3; Kemuel's
seam split from Day 3 (his napkin on it on Day 4); Guard 1's belt one
notch in from Day 3; the card in Balak's hand at the end.  Bodies are
set at the start of each scene (`reshape`): the associates 1.1, 1.25,
1.5, 1.9 round, the guards gaunt (0.72) on Day 4.  The road scenes set
the meter, the associates' girth and Kemuel's split seam to match the
day they follow.
