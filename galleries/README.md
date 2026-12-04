# Galleries

Standard screenplays that show what PAM can put on stage, each in one
place, so that a change shows up where it is easy to see (the plan's
"Galleries and a catalog").  They are not part of any film.

| Gallery | What it shows |
|---|---|
| `costume/costume_gallery.json` | Phase C2: every garment type (`pam/wardrobe.py`) on four human builds (default, narrow, broad, alien), a dog and a cat; outfits from the library (`office`, `pet`) and from an `outfits` block (`shepherd`); arm movements (`wave`), a turn, a walk, the hat states (`crooked`, `over_eyes`), and the macros `take_off`, `hand_over` and `put_on` |
| `costume/region_gallery.json` | Phase C3a: every region hull (shirt, vest, jacket, lab coat, robe, tunic, skirt, dress, dog sweater) on the default, narrow and broad human builds and a dog; inner and outer garments; a turn and walks both ways (the far and near arms change places); a jacket taken off, handed over, put on over a robe and buttoned |
| `costume/places_gallery.json` | Phase C3b: the stock outfits `seer`, `associate`, `palace_guard` and `shepherd` on three builds; a wax tablet, a stylus and a scroll taken from a sash and a belt; a napkin worn, untied, tucked into a sash and laid over a split seam; a body growing rounder and another gaunter; a belt pulled one notch tighter |

| `actions/action_*.json` | Phase C4a, the first action gallery: each generic macro (`pam/macros.py`) done by a small actor (scale 0.48, narrow) and a large one (scale 0.8, broad) with no coordinates tuned by hand: `action_pick_up_place`, `action_give`, `action_throw`, `action_sit_on` (and `stand_up`), `action_open_close`, `action_read`, `action_drink`, `action_put_in_take_out`, `action_fill_empty` |
| `props/prop_gallery.json` | Phase C4a, the first prop gallery: every described prop (`library/props/`) at rest; the box, the book and the door opening and closing; the jug pouring into the cup; the cup drained; the scroll unrolled and rolled again |
| `actions/action_ride.json` | Phase C4b: `mount`, `ride_to` and `dismount`, by a small rider (scale 0.3, narrow) and a large one (scale 0.38, broad) on two placeholder donkeys (dogs) |
| `actions/action_press_produce.json` | Phase C4b: `press` and `produce`: a taxi meter on a table pressed by small, its receipt dropping to the floor; large riding the donkey, leaning to slap the meter between her ears, its receipt flying to small's face |
| `props/balak_gallery.json` | Phase C4b: the *Balak and Balaam* props: 21 altars on three hills appearing seven at a time (`prop_array`), a pen of bulls and rams that empties, a tumbleweed rolling through it, the taxi meter ticking, dinging and stopped, its receipt printed, the punch card punched, a whip, ribs, a sign and steps |
| `actions/action_climb.json` | Phase C4b2: `climb`, by a small climber (scale 0.31, narrow) and a large one (scale 0.45, broad): up eight steps together (two climbs as steps of one timed block), along the top, down again backward and at a run, up a slope by its angle and back down it gliding |
| `actions/action_read_posted.json` | Phase C4b2: a `wall` with a scroll pinned to it, read where it hangs by a placeholder donkey (`dog_read`) a large person reading it too, and a small one reading a sign; the donkey's acting poses (`dog_look_down`, `dog_lean_in`, `dog_hoof_up`) |
| `animals/animal_builds.json` | Phase C5a: every quadruped build (`library/builds/quadrupeds.json`) at life-size proportions next to a person; the kitten, cat and Siamese builds; an anthropomorphic retriever on the biped rig; a herd of bulls and one of rams thinning (`herd`, display `shown`) and a crowd raising its arms one after another (`crowd`, display `reach`); two animals talking, and the `face` step (blink, look, ears, mouth) |
| `animals/animal_behaviors.json` | Phase C5a: `lap` (a poodle at a bowl), `bark`, `growl`, `scratch_ear` (a retriever's near ear ends up flopped), `pick_up` in the mouth and `give` to a person, `hoof_over` (a donkey's forefoot over the person's foot, kept while she talks, then released) |
| `sea/sea_shark.json` | Phase C5b: Douglas the dog shark (a swimmer, build `dogshark`) floats upright with his wave idling and talks; `swim_to` across and back (he turns round; the wave rises and settles); `growl` and `bark`; a chunk of wetsuit in his teeth; `breathe` (a `bubbles` prop) |
| `sea/sea_fish_dolphin.json` | Phase C5b: a fish; a `school` of nine (a layered prop) that drifts, scatters and gathers; a dolphin that swims in, leaps, stands on its tail, talks and breathes |
| `sea/sea_clam.json` | Phase C5b: a clam whose `mouth_open` is its shell: it opens, looks about, talks, snaps shut, takes a chunk of wetsuit inside (its `inside` socket), rocks, and lets it float away |
| `sea/sea_octopus.json` | Phase C5b: an octopus rests and talks, `crawl_to`, reaches for a pearl with one arm (`constrain` on `a4_5`: FABRIK), takes it, `jet_to`, drifts down (`swim_to`) and waves |
| `staging/meeting_grid.json` | Phase C6a: a video-meeting grid (`pam/panels.py`): three windows, each a camera on its own strip of the stage, that join one by one with a BOOP!; a fourth with its video off and a caption, which leaves again; a window's own camera pushing in; a bubble on a shark's lens that magnifies one tooth and is brushed off the glass; speaker view, with a cloud of bubbles that hides the shark and stays inside his window; everybody muted under a banner |
| `acting/gesture_*.json` | Phase C6b: each gesture (`pam/gesture_macros.py`) done by a small actor (scale 0.48, narrow) and a large one (scale 0.8, broad) with no coordinates tuned by hand: `gesture_point` (at each other's heads; facing the audience, at a sign and at a rock with the arm on that side; at a place in the air, with `stay`), `gesture_beckon`, `gesture_applaud` (sideways and facing the audience), `gesture_cross_arms`, `gesture_salute` (to each other, and together as two macros of one timed block) |
| `acting/comedy_*.json` | Phase C6b: each comedy routine: `comedy_trip` (over a rock and up again; on the spot and down), `comedy_stumble`, `comedy_double_take`, `comedy_recoil`, `comedy_spit_take` (a sip, the news, the spray, in one timed block with a line and a recoil; a `spray` prop) |
| `acting/acting_modifiers.json` | Phase C6b: the optional `acting` block (`pam/acting.py`): the same walk plain, nervous, exhausted and confident; the same point plain, angry and sad; the same recoil at half and at twice the size |
| `math/math_props.json` | Phase C6b: every mathematical prop (`pam/props_math.py`) through its states: a blackboard written stroke by stroke and wiped, four cards turned face up and a deck thinning, a pointer turned, a Petersen graph, a grid and a star with vertices and edges marked and a ring moved round |
| `math/action_*.json` | Phase C6b: each educational action (`pam/teaching_macros.py`) done by a small actor and a large one: `action_write_on` (the next item, a later one by name, everything left; a board wiped), `action_point_pointer` (a pointer's tip on a circle's center and its radius, a pointer aimed at what is out of reach, a bare arm), `action_deal` (to a hand, onto a table face up, with a spin, by name), `action_demonstrate` (a path in a five-cycle marked vertex by vertex with a pointer; a star shown with a bare arm), `action_mark` (a graph marked by lists of vertices and edges, with nobody doing it: added to, taken from, cleared; a triangle marked by its labels) |
| `follow/follow_tails_ears.json` | Phase C7a, follow-through (`pam/follow.py`): two retrievers trot in and stop short, Rex with `"follow": true` and Max without, and both `wag`; a donkey with loose ears (`"follow": {"tail": 1.4, "ears": 1.3}`) trots in and halts, flops her ears back and forward (they overshoot and settle) and swishes her hanging tail; an upright retriever and a cat walk in and wag (two wags of one timed block, and one with a line of dialogue); the cat's follow-through turned off by a `follow` step |
| `follow/follow_garments.json` | Phase C7b, loose garments (`pam/wardrobe.py`, `pam/follow.py`): two caped runners run in and stop short, Rosa with `"follow": true` (her cape trails and swings on) and Bruno without (a rigid hull); Rosa turns to face the audience and back (a cape in a front view); Ann walks in with a `scarf`; Sir, in a `jacket` and `coattails` at looseness 1.6, walks in, bows and stumbles; a `follow` step turns Rosa's cloth off and both run back alike; an upright retriever in a scarf walks in and wags (tail, ears and scarf all lag) |

`costume/contact_sheet.png` is the costume gallery as it rendered when
it was made (six frames), `costume/region_contact_sheet.png` the
region gallery, and `costume/places_contact_sheet.png` the places
gallery.  `actions/contact_sheet.png` has one row of four frames for
each clip of the action gallery, and `props/contact_sheet.png` is the
prop gallery. `actions/c4b_contact_sheet.png` has a row for each of
the two Phase C4b action clips, and `props/balak_contact_sheet.png` is
the Balak and Balaam gallery (six frames). `actions/c4b2_contact_sheet.png` has a row for each of the two Phase C4b2 clips, and `animals/contact_sheet.png` a row for each of the two Phase C5a clips. `sea/contact_sheet.png` has a row of four frames for each of the four Phase C5b clips. `staging/contact_sheet.png` has twelve frames of the Phase C6a clip. `acting/contact_sheet.png` has a row of five frames for each of the eleven Phase C6b clips. `math/contact_sheet.png` has a row of five frames for each of the five clips of the second half of Phase C6b. `follow/contact_sheet.png` has a row of close-ups for each part of the Phase C7a clip (the stop, the wags, the donkey's halt, her ears, her tail, the upright retriever and the cat). `follow/garments_contact_sheet.png` has a row for each part of the Phase C7b clip (the run and the stop, the turn, the scarf, the coattails at a walk and a bow, the stumble, the upright retriever).

```bash
# from the repository root
galleries/render_gallery.sh galleries/costume/costume_gallery.json
BLENDER=1 galleries/render_gallery.sh galleries/costume/costume_gallery.json
./pam-validate galleries/costume/costume_gallery.json
```

`tests/test_wardrobe.py` validates and traces the costume gallery, and
`tests/test_wardrobe_c3a.py` and `tests/test_wardrobe_c3b.py` the region
and places galleries (nothing is rendered).  `tests/test_macros.py`
validates and traces the action and prop galleries and builds three of
the clips in Blender against the replay; each of the ten has a golden
trace (`tests/golden/`). `tests/test_c4b.py` validates and traces
the three Phase C4b clips and builds them in Blender against the replay;
each has a golden trace too. `tests/test_c4b2.py` does the same for the two
Phase C4b2 clips, and traces and builds the five scenes of
`projects/balak-balaam`; `tests/test_c5a.py` for the two Phase C5a
clips (with the frame probe: where Manim drew each animal's parts). `tests/test_c5b.py` does the same for the four Phase C5b
clips of `sea/` (each with a golden trace). `tests/test_c6a.py` validates
and traces the Phase C6a clip of `staging/` with the frame probe (the
windows and the lens Manim drew through, against the replay), builds it
in Blender (a scene per window, composited), and traces and builds
`projects/quarantine-dogs`, which is staged on a grid; the clip has a
golden trace. `tests/test_c6b.py` validates and
traces the eleven Phase C6b clips of `acting/` (each with a golden
trace) and builds each in Blender against the replay. `tests/test_c6b2.py` does the same for the five clips of `math/`.
`tests/test_c7a.py` validates and traces the Phase C7a clip of `follow/`
with the frame probe (where Manim drew each tail and ear, against the
replay) and builds it in Blender; it has a golden trace.
`tests/test_c7b.py` does the same for the Phase C7b clip (every corner of
every loose garment against the replay).
`catalog/` (generated by `python -m pam.catalog`) lists every prop and
action with an example taken from these screenplays and a thumbnail of
the clip.
