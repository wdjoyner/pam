"""
Balak and Balaam, Draft 3 revised (Dec 2026): the props and staging the
revision asked for, checked without rendering.

* Kemuel's napkin has NAPKIN printed on it (the garment key ``text``),
  and the words still read left to right when he faces left.
* The punch card's ``free`` draws FREE CURSE! under the tenth bolt, for
  a close insert; ``front`` draws it over the figures.  Without them
  the card is drawn as before.
* The compiled scenes: the donkey carries Balaam off in Scenes 1, 2 and
  4 and brings him back in Scenes 2, 3 and 5; in Scene 5 the three run
  off on foot and her head toss stops the meter; each turn round is on
  a cut; the camera note for Guard 1's parking line cuts before it.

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


# ── the compiled scenes ──────────────────────────────────────────────────

def test_the_donkey_carries_him_off_every_day_but_the_last():
    for n in (1, 2, 3, 4):
        steps = list(_walk(_scene(n)))
        mounts = [s for s in steps if s.get("action") == "mount"]
        rides = [s for s in steps if s.get("action") == "ride_to"]
        dismounts = [s for s in steps if s.get("action") == "dismount"]
        # every scene
        # opens with him on her back, off stage
        assert mounts and mounts[0]["who"] == "balaam"
        if n in (1, 2, 3, 4):
            assert dismounts, n         # she brings him back
        if n in (1, 2, 3):
            # he mounts again and she carries him off the stage left
            assert len(mounts) == 2, n
            assert min(r["x"] for r in rides) < -9.0, n
        else:
            assert len(mounts) == 1, n
    # Scene 4: the three run off on foot, and her wall nudge stops the
    # meter before the receipt flies
    s5 = list(_walk(_scene(4)))
    runs = {s["who"] for s in s5 if s.get("action") == "run_to"
            and s.get("x", 0) < -9.0}
    assert runs == {"balaam", "kemuel", "zophar"}
    stop = [i for i, s in enumerate(s5) if s.get("action") ==
            "prop_transition" and s.get("prop") == "meter"
            and s.get("to") == "stopped"]
    fly = [i for i, s in enumerate(s5) if s.get("action") == "produce"]
    assert stop and fly and stop[0] < fly[0]
    assert any(s.get("action") == "walk_to" and s.get("who") == "donkey"
               and s.get("x", 0) < -9 for s in s5)


def test_every_turn_round_is_on_a_cut():
    """The donkey turns round at once (the body step); each turn is the
    first step after a camera cut, or in a shot she is not in."""
    off_shot = {1: "Balaam+Zophar+Kemuel", 2: "Balaam+Zophar+Kemuel", 4: "kemuel_napkin"}
    for n in (1, 2, 3, 4):
        sc = _scene(n)
        shot = None
        last_marker = None
        turns = 0
        for i, s in enumerate(sc):
            if "_subscene_marker" in s:
                shot = s["_shot_meta"]["subject"]
                last_marker = i
                continue
            for t in _walk([s]):
                if t.get("action") == "body" and t.get("who") == "donkey":
                    turns += 1
                    between = [x for x in sc[last_marker + 1:i]
                               if "action" in x]
                    assert shot == off_shot.get(n) or not between, (n, i)
        assert turns == 1, n


def test_the_parking_line_is_said_in_its_two_shot():
    sc = _scene(4)
    i = [k for k, s in enumerate(sc) if s.get("action") == "say"
         and s.get("who") == "guard1"
         and "parking" in s.get("text", "").lower()][0]
    shots = [s for s in sc[:i] if "_subscene_marker" in s]
    meta = shots[-1]["_shot_meta"]
    assert meta["subject"] == "Balak+Guard1" and meta["margin"] == 0.18
