# Galleries

Standard screenplays that show what PAM can put on stage, each in one
place, so that a change shows up where it is easy to see (the plan's
"Galleries and a catalog").  They are not part of any film.

| Gallery | What it shows |
|---|---|
| `costume/costume_gallery.json` | Phase C2: every garment type (`pam/wardrobe.py`) on four human builds (default, narrow, broad, alien), a dog and a cat; outfits from the library (`office`, `pet`) and from an `outfits` block (`shepherd`); arm movements (`wave`), a turn, a walk, the hat states (`crooked`, `over_eyes`), and the macros `take_off`, `hand_over` and `put_on` |
| `costume/region_gallery.json` | Phase C3a: every region hull (shirt, vest, jacket, lab coat, robe, tunic, skirt, dress, dog sweater) on the default, narrow and broad human builds and a dog; inner and outer garments; a turn and walks both ways (the far and near arms change places); a jacket taken off, handed over, put on over a robe and buttoned |
| `costume/places_gallery.json` | Phase C3b: the stock outfits `seer`, `associate`, `palace_guard` and `shepherd` on three builds; a wax tablet, a stylus and a scroll taken from a sash and a belt; a napkin worn, untied, tucked into a sash and laid over a split seam; a body growing rounder and another gaunter; a belt pulled one notch tighter |

`costume/contact_sheet.png` is the costume gallery as it rendered when
it was made (six frames), `costume/region_contact_sheet.png` the
region gallery, and `costume/places_contact_sheet.png` the places
gallery.

```bash
# from the repository root
galleries/render_gallery.sh galleries/costume/costume_gallery.json
BLENDER=1 galleries/render_gallery.sh galleries/costume/costume_gallery.json
./pam-validate galleries/costume/costume_gallery.json
```

`tests/test_wardrobe.py` validates and traces the costume gallery, and
`tests/test_wardrobe_c3a.py` and `tests/test_wardrobe_c3b.py` the region
and places galleries (nothing is rendered).
