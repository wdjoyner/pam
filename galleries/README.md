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

`costume/contact_sheet.png` is the costume gallery as it rendered when
it was made (six frames), `costume/region_contact_sheet.png` the
region gallery, and `costume/places_contact_sheet.png` the places
gallery.  `actions/contact_sheet.png` has one row of four frames for
each clip of the action gallery, and `props/contact_sheet.png` is the
prop gallery. `actions/c4b_contact_sheet.png` has a row for each of
the two Phase C4b action clips, and `props/balak_contact_sheet.png` is
the Balak and Balaam gallery (six frames). `actions/c4b2_contact_sheet.png` has a row for each of the two Phase C4b2 clips, and `animals/contact_sheet.png` a row for each of the two Phase C5a clips.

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
clips (with the frame probe: where Manim drew each animal's parts).
