# The Donkey and Balaam: the PAM project

(Formerly *Balak and Balaam*; the project folder keeps its name.)

**Watch Draft 7:** [The Donkey and Balaam on YouTube](https://youtu.be/ZNvuJ1O3Pdk) (December 2026), with the "Pose and Motion Pictures presents" opening (`./pam-review ... --presenter`).

An earlier review copy, with the slate burned in (scene, shot, beat and script line on screen), is also on YouTube: [review copy](https://youtu.be/0S6_d4ESdpU). Its matching review PDF of the screenplay was not kept: the review PDF is made from the screenplay, so it was replaced when the next draft was merged.

The review PDF of the Draft 7 screenplay (made with `fountain2latex --markers`: line numbers, scenes, shots and beat ids in the margin, as a review video's slate names them) is [`The_Donkey_and_Balaam_review.pdf`](The_Donkey_and_Balaam_review.pdf); the clean screenplay PDF is in [writing-guides](https://github.com/wdjoyner/writing-guides/tree/main/shorts/balak-and-balaam).

The previous cut (Draft 6, posted December 13, 2026) is now private on YouTube.

Draft 7 of the short (Dec 2026), told from the Donkey's point of view:
a cold open on the vineyard road (Numbers 22:22–35, the Angel in the
road), the four days on the palace terrace, and an ending back on the
vineyard road.  The screenplay has six scene headings, so the project
has six scene files, compiled from the screenplay with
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
| `scene1.json` ... `scene6.json` | the scenes, **compiled**: edit the screenplay or the cues, not these |

```bash
# from the repository root
python fountain2pam.py --project projects/balak-balaam          # compile the scenes
python fountain2pam.py --project projects/balak-balaam --check  # are they up to date?
./pam-validate --project projects/balak-balaam                  # the terrace days, in order
./pam-validate projects/balak-balaam/scene1.json                # a road scene (1 or 6)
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
| 3 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s02_*` | Day 2 (Draft 3's scene 2) |
| 4 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s03_*` | Day 3 (Draft 3's scene 3 arrival, scene 4) |
| 5 | EXT. PALACE TERRACE OF MOAB - NEXT DAY | `s04_*` | Day 4 (Draft 3's scene 5, and scene 3's whip, hoof and Proverbs line) |
| 6 | EXT. VINEYARD ROAD - CONTINUOUS | `s04_road_alone`, `s04_angel_again`, `s04_hails`, `s04_fade_out` | the ending (new) |

Draft 3's Scene 3 (No Parking) is gone as a scene; its whip, its
hoof over Guard 1's toes and the Donkey's lines are in Scene 5.  The
rides home along the road below the hills were cut (after Day 3 on
Dec 11, after Days 1 and 2 on Dec 12), and with them their road set;
so was Day 2's unwanted blessing (Balaam's hands over his mouth).  Every cue has a note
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
empty.  On Day 3 (scene 4) he has come down to the roadside instead: he
stands just beyond the end of the taxi-stand wall (x = -2.6, a little
behind the road, size 0.65 on the `fade_in`), she stops nose to nose
with him, and the shot of "I just drive." is a two-shot of the pair
(`s03_ram_stares`, `s03_just_drive`); the insert on the pen before it
shows the seven of each without him.  Before she walks on to the stand he
slinks off to the left, behind her and then behind the wall (`trot_to`,
a step of its own, not part of the timed block), which hides him for
the rest of the day.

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
* Scene 6: she trots in alone from the right, going home.  The Angel in
  the road; she stops; he puts the sword in his sash and raises a hand,
  hailing a cab; he climbs on (`mount`) and she carries him off to the
  left; the closing credits, then the frame fades out.

## The Donkey's views

Four shots are seen through her eyes (`FRAMING=pov`, `FROM=Donkey`,
`ANGLE=low`: looking up, the subject a little larger and its feet cut
by the bottom of the frame), and one insert is what she reads:

1. **Scene 1, the Angel** (`s00_angel_first`), after "Buckle your
   seatbelt": he faces her, sword raised straight up.
2. **Scene 2, up the steps** (`s01_pov_steps`), Day 1: Balaam's back as
   he climbs a tread at a time, rising and growing smaller, toward
   Balak at the top, arms crossed.
3. **Scene 5, the bill** (`s04_bill`, an insert): the itemized bill,
   fresh from her meter (a scroll with seven lines).  Then, after the
   receipt flies (`s04_receipt_flies`), **Balak** far above on the
   terrace, reading the same bill (`s04_receipt_face`), before she
   trots off.
4. **Scene 6, the Angel hailing her** (`s04_hails`): he sheathes the
   sword and raises a hand.

On the stage itself the Angel stands too close to her for a view that
leaves her out, and there is no reverse angle up the steps, so each
view is shot on a small set built out of sight, 30 units above the
stage (40 for the bill), with stand-ins: `angel_pov` (the Angel facing
her, with his own sword, `sword_pov`), `balaam_back` (Balaam from
behind: dark hair, no name) and `balak_front`.  The set and its
stand-ins are made at the end of the beat before the cut (`props` with
`"rt": 0`, and `fade_in`), and taken away at the start of the beat
after it.  Meanwhile the real cast does the same thing on the stage,
off camera (the Angel appears or hails, Balaam climbs), so that the
next shot finds them where the view left them.

## Title and credits

Both are `on_screen_text` cards over the vineyard road (see the
player manual), in the cues file's `scenes` block: the title at the end
of scene 1's `before` (the cast is placed off-stage, the road is empty),
the credits in scene 6's `after`, followed by the fade to black. Each
card is Papyrus in dark bronze (`#624224`), no backing, a plain opacity
fade, about 6 seconds (1.5 s in, 3 s held, 1.5 s out); the URLs are
in a smaller serif. Where Papyrus is not installed (most Linux
machines), the cards fall back to Cinzel, then DejaVu Serif.

1. *The Donkey and Balaam*, with "(a biblical comedy)" smaller below it
2. Written by David Joyner, with AI assistance from Claude, ChatGPT and
   Gemini
3. Directed and edited by David Joyner
4. Based on Numbers 22–24
5. Animated with PAM (Pose And Motion), https://github.com/wdjoyner/pam
6. Rendered with Manim Community, https://www.manim.community/, and
   Blender, https://www.blender.org/

To change the wording, edit the cards in `cues/animation_cues.json` and
recompile (`fountain2pam.py --project projects/balak-balaam`).

## Draft 7 final assembly

Draft 7 names Jacob in Balak's requests and gives Balaam the reply
"Yes your highness, with God's permission." No cue or sidecar changes.
The eight-second presenter from the shared title-card library goes
before the existing six-second vineyard title. The existing credits
are unchanged. Draft 7 has been rendered, reviewed and uploaded (the
link at the top); it supersedes the December 13 release of Draft 6,
which is now private.

From the repository root, with the PAM environment active:

```bash
python fountain2pam.py --project projects/balak-balaam
python fountain2pam.py --project projects/balak-balaam --check
./pam-validate --project projects/balak-balaam
./pam-validate projects/balak-balaam/scene1.json
./pam-validate projects/balak-balaam/scene6.json
python -m pytest tests/test_balak_draft6.py
```

Render the changed scenes 2, 3 and 4 with the existing Manim workflow
(or all six if the matching earlier clips are unavailable). Render
at 30 fps for the final film, preserving the 15 fps PAM cue clock.
For example, from the root:

```bash
mkdir -p draft7-scenes
for n in 2 3 4; do
  PAM_SCRIPT="projects/balak-balaam/scene${n}.json" manim -qh --fps 30 \
    --media_dir draft7-scenes -o "scene${n}" pam_player.py PAMPlayer
done
```

Use matching Draft 6 renders of scenes 1, 5 and 6; otherwise render
them with the same command. The assembly script requires FFmpeg
and ffprobe on PATH, preserves audio if present (adding silence to
the presenter), and defaults to 1920 x 1080 at 30 fps. Pass scene
paths in numerical order, or pass one already assembled Draft 7
movie **without** the presenter. Do not pass the old Draft 6 movie.

```bash
python projects/balak-balaam/assemble.py path/to/draft7-without-presenter.mp4 \
  -o The_Donkey_and_Balaam_Draft7.mp4
```

`pam-review` can now do this itself, keeping the chapters, subtitles,
slate and Final Cut Pro markers in step with the opening (they move 8
seconds later); this is the simpler way:

```bash
./pam-review balak-balaam The_Donkey_and_Balaam "The Donkey and Balaam" --presenter
```

`assemble.py` re-encodes only the picture and sound, so its output has
no chapters or subtitle track, and an `.srt` or `.fcpxml` made without
the opening is 8 seconds early against it.

The output is a new file; input clips are not overwritten. Review
the opening, changed bubbles, timing, and credits before publication.
If an external subtitle file is used, regenerate the revised dialogue
timings and include the eight-second opening offset.

## Continuity

`pam_sidecar.json`'s continuity block lists the four terrace days
(`scene2` to `scene5`) and carries the wall and its
notice, the meter and the receipt waiting inside it, the punch card in
Balaam's sash, the tablet and stylus, the altars, the bulls and the
rams, and the garments of every outfit.  The ledger the scenes write
says, day by day: the altars 0, 7, 14, 21; the bulls and rams 21, 14,
7, 0; the fare climbing and the shekel turning over with each ding; the
meter stopped after Day 4; Balak's crown crooked from Day 3; Kemuel's
seam split from Day 3 (his napkin on it on Day 4); Guard 1's belt one
notch in from Day 3; the card in Balak's hand at the end.  Bodies are
set at the start of each scene (`reshape`): the associates 1.1, 1.25,
1.5, 1.9 round, the guards gaunt (0.72) on Day 4.  The two vineyard road
scenes are outside the ledger and declare their own props.
