# Quarantine Dogs: the PAM project

The short, compiled from the screenplay with choreography cues (Phase
C5b of `pam-characters-wardrobe-props_plan.tex`, test film 3). Three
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

The script has one scene heading, so the film is one scene (3,664 frames
at 15 fps).

## The stage: four rooms side by side

The script is a video meeting: a grid of windows, each its own set,
joined one by one, with labels, a gray camera-off window, a banner and
muting. That grid is Phase C6. Phase C5b stages the film without it:
**the four windows are four rooms side by side on one stage**, each 3.55
wide, on one floor (y = -2.6), and the camera does the work of the
windows.

| Room | x | What is in it |
|---|---|---|
| Polly's living room | -7.1 to -3.55 | an armchair (`armchair`), a sofa (`sofa_back`, `sofa`: its seat, top at y = -2.1) on which she sits, a low table (`polly_table`) with her laptop and the glass bowl with three olives (`quarantini`, `olive1` to `olive3`), a clock that reads 9:00 A.M. (`clock`, a sign) |
| Randy's room | -3.55 to 0 | a window (`window`) with a tree in it (`trunk`, `branch`, `tree`) and a squirrel on the branch (`squirrel`), curtains that close over it (`curtains`), his water bowl under it (`water_bowl`), a low table with his laptop |
| Douglas's seabed | 0 to 3.55 | `water`, `seabed`, a rock (`sea_rock`) with the clam on it, `seaweed`, a school of nine fish behind him (`fish`), the chunk of `wetsuit`, his breath (`breath`, and `cloud` for the great bark), the bubble on his lens (`lens`) |
| Mr. Mio's office | 3.55 to 7.1 | a gray panel (`ceo_window`) until his camera comes on; then a desk (`mio_desk`) on which he sits, with his laptop and his `mouse` |

Why rooms side by side, and not one window to a scene: the film is one
continuous scene whose comedy is cross-talk and things happening in two
windows at once (the clam snaps shut while Polly is talking; all three
bark together; four of them are on screen for the ending). A scene per
window could not overlap in time, and the script would have needed scene
headings it does not have. On one stage the cuts are ordinary `CAMERA`
notes, the trace is one trace, and when the grid arrives in Phase C6 the
same rooms get windows put around them: the cues stay as they are.

What the staging cannot do without the grid, and how it is done here:

- A window appears when its owner joins: here the room does (its props
  are spawned by the cue of the `BOOP!`), against a dark background.
- Labels ("Payroll", "Receiving", "Security", "CEO") and the host window
  are left out.
- The gray CEO window is a gray room; Mr. Mio's voice-over lines are
  shown as words on it, since he is not on stage yet.
- "Randy turns, bolts out of frame": a room has no edge to run out of,
  so he turns round, bolts to his window and barks there, in the frame.
- "The host has muted all participants." is PAM's `on_screen_text`, and
  the three bark without bubbles.

## Camera

The `CAMERA` notes are in the screenplay. A medium shot frames whoever
acts alone (fitted to the figures, with `MARGIN`); `armchair+Polly+Randy`
holds the two rooms that have joined, `armchair+Polly+Randy+Douglas+seaweed`
the three, and the plain wide shot all four. The cuts are placed so that
whoever speaks is in the frame. The three land animals have
`"shot_fit": true` in the sidecar, so that a fitted shot measures them
(section "Fitted shots of animals" of `pam-player_manual.md`).

## Marks

On the floor at y = -2.6 (a quadruped's offset is 0.65 above what it
stands on): Polly sits on the sofa at x = -5.6 and steps along it to
the bowl at -4.52 to lap; Randy sits at x = -1.9, bolts to -2.05 facing
left (his head at the window) and comes back; Douglas floats upright at
(2.35, -0.75), facing left; the clam is on the rock at (0.95, -2.15),
facing left; Mr. Mio sits on his desk at (6.2, -1.05), facing left.

Spacing was checked as Phase C5a checked *Balak and Balaam*
(`tests/test_c5b.py::test_everybody_keeps_to_their_own_room`): on no
frame does anything drawn of a performer reach into a neighbor's room or
touch another performer. As first staged, Randy's head went 0.16 past
his left wall when he bolted to the window, and Douglas's snout touched
the clam when he bowed to tuck the wetsuit away; and, by eye, the
armchair stood half behind the sofa, Randy sat over his water bowl with
his muzzle on his laptop, and the medium shot of Mr. Mio showed half of
Douglas's room. The marks above are the corrected ones. Every prop a
figure stands in front of (walls, floors, the window and its tree, the
water, the seabed, the rock, the furniture) has a negative `depth`.

## The beats

| Beat | What is acted |
|---|---|
| `s01_room`, `s01_polly`, `s01_laps` | the living room held; Polly looks at her laptop, blinks; steps to the bowl and laps three times (`lap`), sits again |
| `s01_meeting`, `s01_host` | the card A VIRTUAL MEETING; she looks back along her coat and blinks |
| `s01_randy_joins` | BOOP!; his room and Randy appear |
| `s01_squirrel`, `s01_bolts`, `s01_curtains` | the squirrel runs along the branch and back; Randy's ears go up, he stands, turns round (`body`, `facing`), bolts to the window and barks three times (`bark`); the curtains close; he turns, trots back, sits and pants |
| `s01_scratch` | `scratch_ear`: a back paw at his near ear, which ends up flopped back |
| `s01_boop_douglas`, `s01_douglas_joins`, `s01_wetsuit` | BOOP!; the seabed, the clam (ajar) and Douglas appear, the wetsuit in his teeth |
| `s01_muffled`, `s01_looks_down` | his first line through the wetsuit; he bends his head to look at his own mouth (`upright_look_down`) |
| `s01_pulls_chunk`, `s01_chuckles` | a fin takes the chunk from his teeth and holds it out; he chuckles and the fish scatter, then gather |
| `s01_clam_snaps` | the clam shuts in one frame (SNAP!) |
| `s01_tucks_wetsuit` | he bows and the wetsuit goes behind the clam (its hinge side); the clam opens wide, takes it inside and shuts on it; a while later it is ajar again |
| `s01_shakes_head` | Randy shakes his head; both ears flop forward |
| `s01_rumble`, `s01_rumble_again` | `growl` (rrrRRRrrr); the clam shuts |
| `s01_school_drifts` | the school drifts across behind him |
| `s01_big_breath`, `s01_lens_bubble`, `s01_brushes`, `s01_tiny_breath` | he nods and breathes out (`breathe`: bubbles rise from his mouth across his face); again, smaller, and a bubble with one enormous tooth in it sticks to the lens; a fin brushes it away; later a tiny, careful breath |
| `s01_paw_rises`, `s01_paw_drops` | Randy's back paw creeps toward his ear (`dog_scratch`, slowly) and drops |
| `s01_boop_ceo`, `s01_gray_window`, `s01_bolt_upright` | BOOP!; the gray room; Polly sits bolt upright, ears up |
| `s01_silence`, `s01_click`, `s01_can_you_see_me`, `s01_red_line`, `s01_flickers` | a hold; CLICK; his voice-over lines on the gray room; it flickers |
| `s01_mio_appears`, `s01_stare` | the office and Mr. Mio in his bow tie; Polly and Randy stare, jaws open |
| `s01_randy_barks`, `s01_polly_barks`, `s01_douglas_barks` | each barks; Douglas's bark fills his room with bubbles (`cloud`) and the fish flee |
| `s01_mio_clicks`, `s01_muted`, `s01_banner`, `s01_bark_silently` | a paw taps the mouse (`cat_paw_tap`); silence; the banner; the three bark with no bubbles |
| `s01_wetsuit_floats` | the clam opens and the wetsuit floats up past Douglas's nose |

Lines without a beat are spoken as the compiler writes them (`say`, the
mouth moving while the bubble shows).
