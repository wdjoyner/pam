"""
The Donkey and Balaam (formerly Balak and Balaam), Draft 6 (Dec 2026): the film told from the Donkey's
point of view, checked without rendering.

* Six scene files, one per scene heading: the cold open on the
  vineyard road (scene1), the four days on the terrace (scenes 2 to 5)
  and the ending on the vineyard road (scene6).  (The rides home after
  Days 1, 2 and 3 were cut, Dec 11-12.)  The continuity ledger carries
  the terrace days only; the two road scenes declare their own props.
* The donkey carries Balaam onto the terrace every morning and off it
  after every visit but the last; on the last day the three run off on
  foot and she leaves on her own.
* Each morning a ram in the pen stares at her (the featured ram, gone on
  the last day with the rest of the pen).
* The cold open: the Angel stands in the road three times; she shies,
  jams Balaam's foot and lies down with him on her back
  (dog_lying, new); he smacks her three times; the meter starts.
* The ending: the Angel hails her; she carries him off.
* The opening title and closing credits: on_screen_text cards over the
  vineyard road, the title before the cast enters, the credits after
  the Donkey and the Angel have gone, then the fade to black.
* The new poses: dog_lying and hands_mouth, both ways.
* The Donkey's views (Dec 12): four FRAMING=pov shots seen through her
  eyes (the Angel twice, Balaam's back on the steps, Balak with the
  bill) and an insert of the itemized bill; the sets and stand-ins for
  them are built out of sight above the stage and gone after the cut.

The traced checks of the film are in ``test_c4b2.py``.
"""
from __future__ import annotations

import json

import pytest

import trace_tools as tt
from pam.validate import validate_file

PROJECT = tt.REPO / "projects" / "balak-balaam"
TERRACE = (2, 3, 4, 5)


def _scene(n):
    return json.loads((PROJECT / f"scene{n}.json").read_text())


def _walk(steps):
    for s in steps:
        if not isinstance(s, dict):
            continue
        yield s
        if s.get("action") == "parallel":
            yield from _walk(s.get("do") or ())


def _acts(n, action, **match):
    return [s for s in _walk(_scene(n)) if s.get("action") == action
            and all(s.get(k) == v for k, v in match.items())]


# ── the project ──────────────────────────────────────────────────────────

def test_six_scenes_one_per_heading():
    pj = json.loads((PROJECT / "project.json").read_text())
    assert pj["scenes"] == [f"scene{i}.json" for i in range(1, 7)]
    heads = [ln for ln in (PROJECT / "source" / "script.fountain")
             .read_text().splitlines() if ln.startswith(("EXT.", "INT."))]
    assert len(heads) == 6
    side = json.loads((PROJECT / "pam_sidecar.json").read_text())
    cont = [b for b in side if b.get("action") == "continuity"][0]
    assert cont["scenes"] == [f"scene{n}" for n in TERRACE]


@pytest.mark.parametrize("n", (1, 6))
def test_the_road_scenes_validate(n):
    """The project validator walks the ledger's scenes (the terrace);
    the road scenes, outside the ledger, are validated here."""
    rep = validate_file(str(PROJECT / f"scene{n}.json"))
    assert rep.errors == [], [f.format() for f in rep.errors]
    assert not [f for f in rep.findings if f.code == "review-comment"]


# ── the donkey and Balaam ────────────────────────────────────────────────

def test_she_brings_him_each_morning_and_carries_him_home():
    for n in TERRACE:
        mounts = _acts(n, "mount", who="balaam")
        dismounts = _acts(n, "dismount", who="balaam")
        rides = _acts(n, "ride_to", who="balaam")
        assert mounts and dismounts, n          # she brings him in
        if n != 5:
            assert len(mounts) == 2, n          # and carries him off
            # past the edge of the wide shot (-7.1), tail and all
            assert min(r["x"] for r in rides) <= -8.4, n
        else:
            assert len(mounts) == 1
    # the last day: the three run off on foot, then she trots off alone
    s8 = list(_walk(_scene(5)))
    runs = {s["who"] for s in s8 if s.get("action") == "run_to"
            and s.get("x", 0) < -9.0}
    assert runs == {"balaam", "kemuel", "zophar"}
    stop = [i for i, s in enumerate(s8) if s.get("action") ==
            "prop_transition" and s.get("prop") == "meter"
            and s.get("to") == "stopped"]
    fly = [i for i, s in enumerate(s8) if s.get("action") == "produce"]
    off = [i for i, s in enumerate(s8) if s.get("action") == "trot_to"
           and s.get("who") == "donkey" and s.get("x", 0) < -9.0]
    assert stop and fly and off and stop[0] < fly[0] < off[0]


def test_every_turn_round_is_on_a_cut_but_the_last():
    """The donkey turns round at once (the body step); each morning's
    turn is the first step after a camera cut or in a shot she is not
    in.  On the last day she turns round on camera, ready to go (turn,
    which turns an animal round since pam #51)."""
    off_shot = {2: "Balaam+Zophar+Kemuel"}
    for n in (2, 3, 4):
        sc = _scene(n)
        shot, last_marker, turns = None, None, 0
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
    turns = _acts(5, "turn", who="donkey")
    assert len(turns) == 1 and turns[0]["pose"] == "dog_standing_left"
    assert not _acts(5, "body", who="donkey")


def test_the_ram_stares_each_morning():
    for n in (2, 3, 4):
        assert _acts(n, "fade_in", who="ram"), n
        looks = [s for s in _acts(n, "face", who="ram")
                 if s.get("look") == [-1.0, 0.0]]
        assert looks, n
    assert not _acts(5, "fade_in", who="ram")
    # Day 3: she tells him "I just drive."
    says = _acts(4, "say", who="donkey")
    assert [s["text"] for s in says] == ["I just drive."]
    # ... and he has come down to the road to hear it (Dec 13): larger
    # and lower than by the pen on Days 1 and 2, and off behind the
    # taxi-stand wall when she walks on
    by_pen = _acts(3, "fade_in", who="ram")[0]
    by_road = _acts(4, "fade_in", who="ram")[0]
    assert "size" not in by_pen and by_pen["y"] > 0
    assert by_road["size"] >= 0.6 and by_road["y"] < -1.5
    assert by_road["x"] > -3.6                  # past the end of the wall
    off = _acts(4, "trot_to", who="ram")
    assert len(off) == 1 and -7.2 < off[0]["x"] < -4.5
    # the pen insert has no ram in it; the shot after it is the two-shot
    shots = [s["_shot_meta"] for s in _scene(4) if "_shot_meta" in s]
    assert shots[1]["framing"] == "insert" and shots[1]["subject"] == "pen"
    assert shots[2]["subject"] == "Donkey+Ram"


def test_a_cue_line_in_a_fitted_shot_has_the_shots_bubble_size():
    """Dec 13: a shot's BUBBLE sizes its uncued lines only; a cue's own
    ``say`` steps keep what they say, so in a shot with BUBBLE the cue
    must say it too, or its bubble is magnified with the shot and can
    leave the frame.  Balaam's goodbyes on Days 2 and 3 are the cue
    lines in medium shots of Balaam and Balak (BUBBLE=0.5)."""
    for n, text in ((3, "Same as before. See you back here tomorrow."),
                    (4, "Love the commitment."),
                    (4, "See you tomorrow, your highness.")):
        (say,) = _acts(n, "say", who="balaam", text=text)
        assert say.get("bubble_scale") == 0.5, text


def test_the_parking_line_is_said_in_its_two_shot():
    sc = _scene(5)
    i = [k for k, s in enumerate(sc) if s.get("action") == "say"
         and s.get("who") == "guard1"
         and "parking" in s.get("text", "")][0]
    shots = [s for s in sc[:i] if "_subscene_marker" in s]
    meta = shots[-1]["_shot_meta"]
    assert meta["subject"] == "Balak+Guard1" and meta["margin"] == 0.18


# ── the vineyard road ────────────────────────────────────────────────────

def test_the_cold_open():
    s1 = list(_walk(_scene(1)))
    angels = [s for s in s1 if s.get("action") == "fade_in"
              and s.get("who") == "angel"]
    assert len(angels) == 3
    lie = [i for i, s in enumerate(s1) if s.get("action") == "morph"
           and s.get("who") == "donkey" and s.get("pose") == "dog_lying"]
    mounts = [i for i, s in enumerate(s1) if s.get("action") == "mount"]
    dism = [i for i, s in enumerate(s1) if s.get("action") == "dismount"]
    # she lies down with him on her back, then he gets off and on again
    assert lie and mounts[0] < lie[0] < dism[0] < mounts[1]
    smacks = [s for s in s1 if s.get("action") == "constrain"
              and s.get("who") == "balaam"
              and s.get("target_joint") == "spine_rear"]
    assert len(smacks) == 3
    # she shies, backing away from the Angel the first time
    assert [s for s in s1 if s.get("action") == "trot_to"
            and s.get("x", 0) < -4.5]
    # she jams his foot against her flank the second time, until he
    # smacks her and shakes it free
    pinned = [s for s in s1 if s.get("action") == "constrain"
              and s.get("id") == "s00_pinned"]
    freed = [s for s in s1 if s.get("action") == "release"
             and s.get("id") == "s00_pinned"]
    assert pinned and freed and pinned[0]["joint"] == "rankle"
    meter = [s for s in s1 if s.get("action") == "prop_transition"
             and s.get("prop") == "meter" and s.get("to") == "running"]
    assert meter
    rides = [s for s in s1 if s.get("action") == "ride_to"]
    assert rides[-1]["x"] > 9.0             # on toward Moab


def test_the_ending():
    s9 = list(_walk(_scene(6)))
    assert [s for s in s9 if s.get("action") == "mount"
            and s.get("who") == "angel" and s.get("on") == "donkey"]
    says = [(s["who"], s["text"]) for s in s9 if s.get("action") == "say"]
    assert says == [("angel", "Taxi?"),
                    ("donkey", "For you, the meter's off.")]
    assert [s for s in s9 if s.get("action") == "screen_fade"
            and s.get("to") == "out"]


# ── the title and the credits ───────────────────────────────────────────

def _cards(n):
    return [s for s in _walk(_scene(n)) if s.get("action") == "on_screen_text"]


def test_the_opening_title():
    s1 = list(_walk(_scene(1)))
    cards = _cards(1)
    assert len(cards) == 1
    t = cards[0]
    assert t["lines"][:2] == ["The Donkey", "and Balaam"]
    assert t["lines"][2]["text"] == "(a biblical comedy)"
    assert t["lines"][2]["font_size"] < t["font_size"]
    assert t["backing"] is False and t["fade"] == "opacity"
    assert t["font"] == "Papyrus" and t["font_fallback"]
    # over the empty road: after the cast is placed off-stage, before
    # the plod in
    i = s1.index(t)
    assert [s for s in s1[:i] if s.get("action") == "mount"]
    assert [s for s in s1[i:] if s.get("action") == "ride_to"]


def test_the_closing_credits_come_before_the_fade():
    s8 = list(_walk(_scene(6)))
    cards = _cards(6)
    assert len(cards) == 5
    text = " ".join(l if isinstance(l, str) else l["text"]
                    for c in cards for l in c["lines"])
    for must in ("David Joyner", "Claude, ChatGPT and Gemini",
                 "Directed and edited by", "Numbers 22",
                 "https://github.com/wdjoyner/pam",
                 "https://www.manim.community/"):
        assert must in text
    first = s8.index(cards[0])
    fades = [k for k, s in enumerate(s8) if s.get("action") == "screen_fade"
             and s.get("to") == "out"]
    assert fades and min(fades) > s8.index(cards[-1])
    # the Angel rides off before the credits
    rides = [k for k, s in enumerate(s8) if s.get("action") == "ride_to"
             and s.get("who") == "angel"]
    assert rides and max(rides) < first


# ── the new poses ────────────────────────────────────────────────────────

def test_dog_lying_lowers_the_back_both_ways():
    from pam.poses import POSES
    for k in ("dog_lying", "dog_lying_left"):
        p = POSES[k]
        st = POSES["dog_standing" if k == "dog_lying"
                   else "dog_standing_left"]
        assert p["spine_mid"][1] < st["spine_mid"][1] - 0.3
        # the paws stay on the ground
        for paw in ("fl_paw", "fr_paw", "rl_paw", "rr_paw"):
            assert p[paw][1] == pytest.approx(-0.65, abs=0.02)
    assert POSES["dog_lying_left"]["head"][0] == pytest.approx(
        -POSES["dog_lying"]["head"][0])


def test_hands_mouth_both_ways():
    from pam import acting_poses as ap
    assert {"hands_mouth", "hands_mouth_left"} <= ap.names()


# ── the Donkey's views ───────────────────────────────────────────────────

def _metas(n):
    return [s["_shot_meta"] for s in _scene(n) if "_shot_meta" in s]


def test_four_shots_through_her_eyes():
    pov = [(n, m["subject"]) for n in range(1, 7) for m in _metas(n)
           if m.get("framing") == "pov"]
    assert pov == [(1, "angel_pov+sword_pov"),
                   (2, "balaam_back+balak_front"),
                   (5, "Balak"), (6, "angel_pov")]
    for n in (1, 2, 5, 6):
        for m in _metas(n):
            if m.get("framing") == "pov":
                assert m["pov_from"] == "Donkey" and m["pov_angle"] == "low"
                assert m["fit"] == "bounds"
    bill = [m for m in _metas(5) if m.get("subject") == "itemized_bill"]
    assert bill and bill[0]["framing"] == "insert"


def test_the_stand_ins_are_in_the_cast():
    side = json.loads((PROJECT / "pam_sidecar.json").read_text())
    cast = side[0]["characters"]
    assert {"balaam_back", "balak_front", "angel_pov"} <= set(cast)
    # the back of Balaam's head: no name, dark hair
    assert cast["balaam_back"]["style"]["head_label"] == ""


@pytest.mark.parametrize("n,built,gone", [
    (1, "angel_pov", "sword_pov"), (2, "balaam_back", "rv_tread7"),
    (5, "itemized_bill", "itemized_bill"), (6, "angel_pov", "sword_pov")])
def test_each_view_is_built_before_its_cut_and_gone_after(n, built, gone):
    sc = list(_walk(_scene(n)))
    marks = [i for i, s in enumerate(sc) if "_shot_meta" in s
             and (s["_shot_meta"].get("framing") == "pov"
                  or s["_shot_meta"].get("subject") == "itemized_bill")]
    first = min(marks)
    made = [i for i, s in enumerate(sc)
            if (s.get("action") == "fade_in" and s.get("who") == built)
            or (s.get("action") == "props" and built in s.get("items", {}))]
    assert made and min(made) < first
    removed = [i for i, s in enumerate(sc)
               if s.get("action") == "remove_prop" and s.get("prop") == gone]
    assert removed and min(removed) > first
    # and on a set out of sight, 30 or more units above the stage
    for s in sc:
        if s.get("action") == "fade_in" and s.get("who") == built:
            assert s["y"] >= 30
