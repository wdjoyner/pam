"""
Balak and Balaam, Draft 3 revised (Dec 2026): the props and staging the
revision asked for, checked without rendering.

* Kemuel's napkin has NAPKIN printed on it (the garment key ``text``),
  and the words still read left to right when he faces left.
* The punch card's ``free`` draws FREE CURSE! under the tenth bolt, for
  a close insert; ``front`` draws it over the figures.  Without them
  the card is drawn as before.
* (The checks of the compiled Draft 3 scenes moved, for Draft 6, to
  ``test_balak_draft6.py``.)

The traced checks of the film are in ``test_c4b2.py``.
"""
from __future__ import annotations

import json

import pytest

import trace_tools as tt

PROJECT = tt.REPO / "projects" / "balak-balaam"


def _scene(n):
    return json.loads((PROJECT / f"scene{n}.json").read_text())


def _walk(steps):
    for s in steps:
        if not isinstance(s, dict):
            continue
        yield s
        if s.get("action") == "parallel":
            yield from _walk(s.get("do") or ())


# ── the napkin ───────────────────────────────────────────────────────────

def test_the_napkin_prints_its_text_and_keeps_it_readable():
    from pam import wardrobe as W
    mob = W._build("n", "napkin", x=1.0, y=0.0, size=0.45, text="NAPKIN")
    words = [m for m in mob.get_family() if getattr(m, "pam_readable",
                                                    False)]
    assert len(words) == 1
    w = words[0]
    # the words sit on the cloth, as wide as most of it
    assert w.width == pytest.approx(0.8 * 0.45, rel=0.02)
    assert mob[0].get_left()[0] < w.get_left()[0] < w.get_right()[0] \
        < mob[0].get_right()[0]
    first, last = w.submobjects[0], w.submobjects[-1]
    assert first.get_center()[0] < last.get_center()[0]
    # mirrored (the wearer faces left): still N...K, left to right
    W.mirror_mob(mob, -1, (1.0, 0.0))
    assert first.get_center()[0] < last.get_center()[0]
    W.mirror_mob(mob, 1, (1.0, 0.0))
    assert first.get_center()[0] < last.get_center()[0]


def test_a_napkin_without_text_is_drawn_as_before():
    from pam import wardrobe as W
    mob = W._build("n", "napkin", x=0.0, y=0.0, size=0.45)
    assert len(mob.submobjects) == 2
    assert not any(getattr(m, "pam_readable", False)
                   for m in mob.get_family())


def test_kemuels_napkin_says_napkin():
    side = json.loads((PROJECT / "pam_sidecar.json").read_text())
    cast = [b for b in side if b.get("action") == "cast"][0]["characters"]
    napkins = [g for g in cast["kemuel"]["outfit"]
               if isinstance(g, dict) and g.get("type") == "napkin"]
    assert napkins and napkins[0].get("text") == "NAPKIN"


# ── the punch card ───────────────────────────────────────────────────────

def _texts(mob):
    from manim import Text
    return [m.text for m in mob.get_family() if isinstance(m, Text)]


def test_the_card_reads_free_curse_under_the_tenth():
    from pam import props_balak as PB
    card = PB.build_punch_card("card", x=0.0, y=0.0,
                               title="BALAAM BUDDIES CLUB",
                               free="FREE CURSE!", front=True,
                               display={"punched": 3})
    assert "FREE CURSE!" in "".join(_texts(card)) \
        or any("FREECURSE" in t.replace(" ", "") for t in _texts(card))
    assert card.height == pytest.approx(PB.CARD_FREE["height"], abs=0.01)
    assert card.pam_z_lift == 20.0
    # ten holes, three of them shown
    holes = [n for n, _, _ in card.pam_layers if n.startswith("hole")]
    assert len(holes) == 10
    assert card.pam_display_now == {"punched": 3}


def test_a_card_without_free_is_drawn_as_before():
    from pam import props_balak as PB
    card = PB.build_punch_card("card", x=0.0, y=0.0, title="BALAAM",
                               display={"punched": 3})
    assert card.height == pytest.approx(PB.CARD["height"], abs=0.01)
    assert not hasattr(card, "pam_z_lift")
    assert not any("FREE" in t for t in _texts(card))


def test_the_films_card_is_drawn_for_the_insert():
    side = json.loads((PROJECT / "pam_sidecar.json").read_text())
    cont = [b for b in side if b.get("action") == "continuity"][0]
    card = cont["props"]["card"]
    assert card["free"] == "FREE CURSE!" and card["front"] is True


# The compiled scenes of the film (Draft 6 since Dec 11 2026) are checked
# in test_balak_draft6.py.
