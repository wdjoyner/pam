# Galleries

Standard screenplays that show what PAM can put on stage, each in one
place, so that a change shows up where it is easy to see (the plan's
"Galleries and a catalog").  They are not part of any film.

| Gallery | What it shows |
|---|---|
| `costume/costume_gallery.json` | Phase C2: every garment type (`pam/wardrobe.py`) on four human builds (default, narrow, broad, alien), a dog and a cat; outfits from the library (`office`, `pet`) and from an `outfits` block (`shepherd`); arm movements (`wave`), a turn, a walk, the hat states (`crooked`, `over_eyes`), and the macros `take_off`, `hand_over` and `put_on` |

`costume/contact_sheet.png` is the costume gallery as it rendered when
it was made (six frames).

```bash
# from the repository root
galleries/render_gallery.sh galleries/costume/costume_gallery.json
BLENDER=1 galleries/render_gallery.sh galleries/costume/costume_gallery.json
./pam-validate galleries/costume/costume_gallery.json
```

`tests/test_wardrobe.py` validates and traces the costume gallery
(nothing is rendered).
