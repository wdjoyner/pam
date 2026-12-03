# Quarantine Dogs: the PAM project

The short, compiled from the screenplay with choreography cues (Phases
C5b and C6a of `pam-characters-wardrobe-props_plan.tex`, test film 3). Three
executives meet by video call before their new CEO arrives: Polly (a
poodle, Payroll), Randy (a retriever, Receiving) and Douglas (a dog
shark, Security), who floats beside a clam and a school of fish with a
chunk of a deliveryman's wetsuit in his teeth. The CEO, Mr. Mio, turns
out to be a Siamese cat in a bow tie.

| File | What it holds |
|---|---|
| `project.json` | where everything is: the screenplay, the cue file, the sidecar, and the scene file |
| `source/script.fountain` | a copy of the screenplay; the authoritative literary version is `shorts/quarantine-dogs/quarantine-dogs.fountain` in `writing-guides`, and `project.json` records the commit it was copied from and its sha256 |
| `cues/animation_cues.json` | the hand-authored choreography, keyed by the beat notes in the screenplay (`[[beat: s01_tucks_wetsuit]]`), what the scene starts and ends with, and which side each character's uncued lines put their bubble |
| `pam_sidecar.json` | the cast (`polly`: `quadruped`, build `poodle`; `randy`: `quadruped`, build `retriever`; `douglas`: `swimmer`, build `dogshark`; `clam`: `clam`; `mr_mio`: `cat`, build `siamese`, in a `bow_tie`), and the `continuity` block with the ledger PAM writes |
| `scene1.json` | the scene, **compiled**: edit the screenplay or the cues, not this |

```bash
# from the repository root
python fountain2pam.py --project projects/quarantine-dogs          # compile the scene
python fountain2pam.py --project projects/quarantine-dogs --check  # is it up to date?
./pam-validate --project projects/quarantine-dogs
./pam-render --script projects/quarantine-dogs/scene1.json         # about four minutes of film
```

The script has one scene heading, so the film is one scene (3,597 frames
at 15 fps).

## The stage: a video meeting

The script is a video meeting, and since Phase C6a the film is staged as
one: a **meeting grid** (`pam/panels.py`; "The video-meeting grid" in
`pam-player_manual.md`). A window is a camera on its own strip of the
stage, shown in a tile of the frame. The four sets stand on one stage,
on one floor (y = -2.6), each in a strip 9 wide; a window's camera shows
the middle 5.33 (Douglas's 6) of its strip, 16 to 9.

| Window (label) | Strip, x | Its camera | What is in it |
|---|---|---|---|
| `polly` (Payroll) | -4.5 to 4.5 | (0.05, -1.35), 5.33 wide | an armchair (`armchair`), a sofa (`sofa_back`, `sofa`: its seat, top at y = -2.1) on which she sits, a low table (`polly_table`) with her laptop and the glass bowl with three olives (`quarantini`, `olive1` to `olive3`), a clock that reads 9:00 A.M. (`clock`, a sign) |
| `randy` (Receiving) | 4.5 to 13.5 | (9.0, -1.35), 5.33 wide | a window (`window`) with a tree in it (`trunk`, `branch`, `tree`) and a squirrel on the branch (`squirrel`), curtains that close over it (`curtains`), his water bowl under it (`water_bowl`), a low table with his laptop |
| `douglas` (Security) | 13.5 to 22.5 | (18.0, -1.05), 6 wide | `water`, `seabed`, a rock (`sea_rock`) with the clam on it, `seaweed`, a school of nine fish behind him (`fish`), the chunk of `wetsuit`, his breath (`breath`), the cloud of his great bark (`cloud`) |
| `mr_mio` (CEO) | 22.5 to 31.5 | (27.2, -1.35), 5.33 wide | video off until he finds the icon: a gray panel with his name; then a desk (`mio_desk`) on which he sits, with his laptop and his `mouse` |

The grid is declared in the scene's `before` (`meeting_grid`). What
C5b's four rooms side by side could not do, it does:

- **A window appears when its owner joins**, with a BOOP! (`window`,
  `join`, `word`), and the tiles are laid out again: Polly alone fills
  the frame, two stand side by side, three and four make a 2 x 2.
- **Labels** are the windows' lower thirds.
- **The CEO's gray window** is a window whose video is off; Mr. Mio's
  voice-over lines are captions on it, the CLICK a word, the flicker the
  video going on and off, and he appears when it comes on.
- **"Randy turns, bolts out of frame"**: he bolts out of the left of his
  window's view (his strip goes on past it) and barks from there; his
  bubble stays in the window.
- **The bubble on Douglas's lens** is a `lens`: a round window on the
  glass of his window, with a camera of its own on one of his teeth,
  thirty times closer. His fin brushes it off the glass.
- **His great bark** fills his window with bubbles (the `cloud`, drawn
  over him, cut off at the tile) and no other.
- **"The host has muted all participants."** is the grid's banner; the
  three windows carry the muted mark, and the three bark without bubbles.

The film still begins in Polly's living room, seen directly, before
there is a meeting: the grid opens when her window joins, under the card
A VIRTUAL MEETING.

## Camera

The `CAMERA` notes are in the screenplay. The first frames Polly in her
living room (fitted, with `MARGIN`). Once the grid is open a note
chooses the windows that are shown: `SUBJECT=ensemble` is every window
that has joined, and a character is that character's window alone in
the frame (speaker view), which is how the film cuts to Randy's ear,
Douglas's lens and Mr. Mio's mouse. The cuts are placed so that whoever
speaks is in the frame. `BUBBLE` is the size of the bubbles on the
screen: 0.7 on the grid, 0.9 in speaker view.

## Marks

On the floor at y = -2.6 (a quadruped's offset is 0.65 above what it
stands on): Polly sits on the sofa at x = -0.1 and steps along it to
the bowl at 0.98 to lap; Randy sits at x = 8.875, bolts to 4.75 facing
left (out of his window's view, which begins at 6.33) and comes back;
Douglas floats upright at (18.575, -0.75), facing left; the clam is on
the rock at (17.175, -2.15), facing left; Mr. Mio sits on his desk at
(27.875, -1.05), facing left.

Spacing was checked window by window
(`tests/test_c6a.py::test_the_film_keeps_its_spacing_window_by_window`): on no frame on
which a window is shown does anything drawn of one of its performers
cross the window's edge (but for Randy while he is out of frame on
purpose), Douglas and his clam never touch, and every speech bubble
stays inside its speaker's window. By eye, on the first staging: the
card A VIRTUAL MEETING was cut off by the top of the first shot (Polly's
window now joins before it, and it is shown over the grid); a little of
Randy still showed at the left of his window while he barked off screen
(his mark moved from 5.0 to 4.75); Polly's and Mr. Mio's lines were
white on a white bubble and could not be read (their bubble text is now
dark: `style.highlight_color` in the sidecar); the lens showed a row of
teeth, not one (its zoom went from 9 to 30); and the cloud of Douglas's
bark rose from his mouth and hid nothing (it now starts at the foot of
his window, is more solid, and is drawn over him). Every prop a figure
stands in front of (walls, floors, the window and its tree, the water,
the seabed, the rock, the furniture) has a negative `depth`.

## The beats

| Beat | What is acted |
|---|---|
| `s01_room`, `s01_polly`, `s01_laps` | the living room held; Polly looks at her laptop, blinks; steps to the bowl and laps three times (`lap`), sits again |
| `s01_meeting`, `s01_host` | her window joins and the grid opens, she alone in the frame, labeled Payroll; the card A VIRTUAL MEETING over it; she looks back along her coat and blinks |
| `s01_randy_joins` | his room and Randy are set in his strip and his window joins with a BOOP! |
| `s01_squirrel`, `s01_bolts`, `s01_curtains` | the squirrel runs along the branch and back; Randy's ears go up, he stands, turns round (`body`, `facing`), bolts out of the frame of his window and barks three times from there (`bark`; the bubble stays in the window); the curtains close; he turns, trots back, sits and pants |
| `s01_scratch` | `scratch_ear`: a back paw at his near ear, which ends up flopped back |
| `s01_boop_douglas`, `s01_douglas_joins`, `s01_wetsuit` | the seabed, the clam (ajar) and Douglas are set in his strip and his window joins with a BOOP!, the wetsuit in his teeth |
| `s01_muffled`, `s01_looks_down` | his first line through the wetsuit; he bends his head to look at his own mouth (`upright_look_down`) |
| `s01_pulls_chunk`, `s01_chuckles` | a fin takes the chunk from his teeth and holds it out; he chuckles and the fish scatter, then gather |
| `s01_clam_snaps` | the clam shuts in one frame (SNAP!) |
| `s01_tucks_wetsuit` | he bows and the wetsuit goes behind the clam (its hinge side); the clam opens wide, takes it inside and shuts on it; a while later it is ajar again |
| `s01_shakes_head` | Randy shakes his head; both ears flop forward |
| `s01_rumble`, `s01_rumble_again` | `growl` (rrrRRRrrr); the clam shuts |
| `s01_school_drifts` | the school drifts across behind him |
| `s01_big_breath`, `s01_lens_bubble`, `s01_brushes`, `s01_tiny_breath` | he nods and breathes out (`breathe`: bubbles rise from his mouth across his face); again, smaller, and a bubble sticks to the lens of his window and magnifies one tooth (a `lens`); a fin brushes it off the glass; later a tiny, careful breath |
| `s01_paw_rises`, `s01_paw_drops` | Randy's back paw creeps toward his ear (`dog_scratch`, slowly) and drops |
| `s01_boop_ceo`, `s01_gray_window`, `s01_bolt_upright` | his window joins with a BOOP!, its video off: a gray panel with his name; Polly sits bolt upright, ears up |
| `s01_silence`, `s01_click`, `s01_can_you_see_me`, `s01_red_line`, `s01_flickers` | a hold; CLICK (a word on his window); his voice-over lines as captions on the gray panel; it flickers (the video on and off) |
| `s01_mio_appears`, `s01_stare` | his video comes on: the office and Mr. Mio in his bow tie; Polly and Randy stare, jaws open |
| `s01_randy_barks`, `s01_polly_barks`, `s01_douglas_barks` | each barks; Douglas's bark fills his window with bubbles that hide him (`cloud`) and the fish flee |
| `s01_mio_clicks`, `s01_muted`, `s01_banner`, `s01_bark_silently` | a paw taps the mouse (`cat_paw_tap`); the three are muted (`grid`, `mute_all`); silence; the grid's banner; the three bark with no bubbles |
| `s01_wetsuit_floats` | the clam opens and the wetsuit floats up past Douglas's nose |

Lines without a beat are spoken as the compiler writes them (`say`, the
mouth moving while the bubble shows).
