"""
Names that float over a head once (Milestone 11a, pam/introductions.py).

A scene with an ``introductions`` step draws no name on a head.  A
character's name floats over its head from the first frame its whole
head is in the shot, holds, and fades; the time runs only while the
character is in the shot, and two characters with the same name share
one introduction.  Words printed on a prop tied to a character fade on
the same frames as its name and stay on the prop.  A scene without the
step is traced exactly as before.

    python -m pytest tests/test_introductions.py
"""
import importlib.util
import json
import subprocess

import pytest

import trace_tools as tt
from trace_replay import Replay

spec = importlib.util.spec_from_file_location(
    "_introductions", tt.REPO / "pam" / "introductions.py")
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)

HOLD_F, FADE_F = 38, 15            # 2.5 s and 1.0 s at 15 frames a second


def _person(label, x, **more):
    return dict({"pose": "standing_side", "scale": 0.5,
                 "offset": [x, 0, 0], "style": {"head_label": label}},
                **more)


def _trace(tmp_path, cast, steps, intro=None, name="scene.json"):
    acts = [{"action": "cast", "characters": cast}]
    if intro is not None:
        acts.append(dict({"action": "introductions"}, **intro))
    trace, log = tt.trace_actions(
        acts + list(steps) + [{"action": "wait", "frames": 2}], tmp_path,
        name=name)
    return trace, log


def _names(trace):
    return [o for o in trace["overlays"] if o["kind"] == "name_intro"]


def _shown(r, o, n):
    """The opacity of overlay *o* on frames 0..n."""
    return [round(r.overlay_opacity(o["id"], f), 4) for f in range(n + 1)]


def _n(trace):
    return int(round(trace["duration"] * 15))


def _label(trace, who):
    return (trace["looks"][who][0][1].get("label") or {}).get("text")


def _first_whole(trace, r, who, radius, half=0.0):
    """The first frame on which the whole head of *who* is drawn inside
    the camera frame, from the trace alone; with *half*, half the width
    of its name, the first on which the name is inside as well."""
    h_over_w = trace["frame"]["height"] / trace["frame"]["width"]
    for f in range(_n(trace) + 1):
        if r.figure_opacity(who, f) < 0.5:
            continue
        x, y = r.joints(who, f)["head"]
        c = r.camera(f)
        w, h = c["width"], c["width"] * h_over_w
        if abs(x - c["center"][0]) <= w / 2 - max(radius, half) \
                and abs(y - c["center"][1]) <= h / 2 - radius:
            return f
    return None


# ── what needs no Manim ──────────────────────────────────────────────────

def test_a_name_holds_and_then_fades_in_a_straight_line():
    assert [I.strength(a, HOLD_F, FADE_F) for a in (0, 20, 38)] == [1, 1, 1]
    assert I.strength(39, HOLD_F, FADE_F) == pytest.approx(14 / 15)
    assert I.strength(52, HOLD_F, FADE_F) == pytest.approx(1 / 15)
    assert I.strength(53, HOLD_F, FADE_F) == 0.0
    assert I.strength(500, HOLD_F, FADE_F) == 0.0
    assert (I.frames(I.HOLD), I.frames(I.FADE)) == (HOLD_F, FADE_F)
    # in all, between three and four seconds
    assert 3.0 <= (HOLD_F + FADE_F) / 15 <= 4.0


def test_the_whole_head_must_be_in_the_frame():
    cam = ((0.0, 0.0), 14.0, 8.0)
    assert I.head_in_frame((6.7, 0.0), 0.28, *cam)
    assert not I.head_in_frame((6.8, 0.0), 0.28, *cam)     # touches the edge
    assert not I.head_in_frame((-9.0, 0.0), 0.28, *cam)    # on stage, unseen
    assert not I.head_in_frame((0.0, 3.9), 0.28, *cam)


def test_each_name_is_introduced_in_its_first_scene():
    """The compiler's plan: a name belongs to the first scene whose
    steps name a character that carries it; characters that share a
    name are listed together; a character without a name never is."""
    labels = {"balaam": "Balaam", "angel": "Angel", "angel_pov": "Angel",
              "donkey": None, "extra": "", "balak": "Balak"}
    used = {"s1": ["donkey", "balaam", "angel_pov", "angel", "extra"],
            "s2": ["balak", "balaam", "angel"], "s3": ["balak"]}
    assert I.first_scenes(["s1", "s2", "s3"], used, labels) == {
        "s1": ["angel", "angel_pov", "balaam"], "s2": ["balak"], "s3": []}


def test_a_bad_step_is_reported():
    assert I.check_step({"who": ["a"], "hold": 2, "fade": 1,
                         "with": {"napkin": "kemuel"}}) == []
    assert I.check_step({"who": "a"})
    assert I.check_step({"fade": 0})
    assert I.check_step({"hold": -1})
    assert I.check_step({"with": ["napkin"]})


# ── in a scene ───────────────────────────────────────────────────────────

WALK_IN = [{"action": "fade_in", "who": "ann", "rt": 0.2},
           {"action": "wait", "frames": 6},
           {"action": "walk_to", "who": "ann", "x": 0.0},
           {"action": "wait", "frames": 70}]


def test_a_scene_without_the_step_is_as_before(tmp_path):
    trace, _ = _trace(tmp_path, {"ann": _person("Ann", -9.0)}, WALK_IN)
    assert _label(trace, "ann") == "Ann"
    assert not _names(trace)
    assert not any("print" in p for p in trace["prop_objects"])


def test_the_name_floats_from_the_frame_the_head_is_in_the_shot(tmp_path):
    """Ann is on stage, out of the frame, from the start; her name
    appears on the first frame her whole head is inside the frame and
    the name is inside it from side to side, sits
    over her head as she walks, holds 2.5 s and fades in 1 s."""
    trace, _ = _trace(tmp_path, {"ann": _person("Ann", -9.0)}, WALK_IN,
                      intro={})
    r = Replay(trace)
    assert _label(trace, "ann") is None             # nothing on the head
    (o,) = _names(trace)
    assert o["char"] == "ann" and o["joints"] == ["head"]
    # the head keeps its size when the figure is scaled; the name sits
    # 0.10 above a head of radius 0.28
    radius = 0.28
    f0 = _first_whole(trace, r, "ann", radius, o["size"][0] / 2)
    assert f0 is not None and f0 > 10               # (on stage from 3)
    # (a name wider than the head waits until it is inside too)
    assert f0 >= _first_whole(trace, r, "ann", radius)
    ops = _shown(r, o, _n(trace))
    first = next(f for f, v in enumerate(ops) if v > 0)
    assert first == f0
    assert ops[f0:f0 + HOLD_F + 1] == [1.0] * (HOLD_F + 1)
    fade = ops[f0 + HOLD_F:f0 + HOLD_F + FADE_F + 1]
    assert fade == pytest.approx([1 - k / FADE_F for k in range(FADE_F + 1)],
                                 abs=2e-4)
    assert not any(ops[f0 + HOLD_F + FADE_F:])
    # over the head, centered, just above it
    assert o["offset"][0] == pytest.approx(0.0, abs=2e-3)
    gap = o["offset"][1] - o["size"][1] / 2 - radius
    assert gap == pytest.approx(0.10, abs=2e-3)


def test_a_scene_introduces_only_who_it_is_told_to(tmp_path):
    cast = {"ann": _person("Ann", -2.0), "bob": _person("Bob", 2.0)}
    steps = [{"action": "fade_in", "who": "ann", "rt": 0.2},
             {"action": "fade_in", "who": "bob", "rt": 0.2},
             {"action": "wait", "frames": 10}]
    trace, _ = _trace(tmp_path, cast, steps, intro={"who": ["bob"]})
    assert [o["char"] for o in _names(trace)] == ["bob"]
    assert _label(trace, "ann") is None and _label(trace, "bob") is None
    trace, log = _trace(tmp_path, cast, steps, intro={"who": []},
                        name="none.json")
    assert not _names(trace)
    assert _label(trace, "ann") is None


def test_hold_and_fade_can_be_set(tmp_path):
    trace, _ = _trace(
        tmp_path, {"ann": _person("Ann", 0.0)},
        [{"action": "fade_in", "who": "ann", "rt": 0.2},
         {"action": "wait", "frames": 40}],
        intro={"hold": 1.0, "fade": 0.4})
    r = Replay(trace)
    (o,) = _names(trace)
    ops = _shown(r, o, _n(trace))
    first = next(f for f, v in enumerate(ops) if v > 0)
    assert ops[first + 15] == 1.0 and ops[first + 16] < 1.0
    assert ops[first + 15 + 6] == 0.0 and ops[first + 15 + 5] > 0.0


def test_two_characters_with_one_name_share_one_introduction(tmp_path):
    """The Angel seen from Balaam's side and the Angel himself are two
    figures with "Angel" on their heads.  The name is introduced once:
    it starts on the first, and when the first leaves and the second is
    in the shot it goes on over the second, for the time that was
    left."""
    cast = {"angel_pov": _person("Angel", -2.0),
            "angel": _person("Angel", 2.0)}
    steps = [{"action": "fade_in", "who": "angel_pov", "rt": 0.2},
             {"action": "wait", "frames": 12},
             {"action": "fade_out", "who": "angel_pov", "rt": 0.2},
             {"action": "fade_in", "who": "angel", "rt": 0.2},
             {"action": "wait", "frames": 70}]
    trace, _ = _trace(tmp_path, cast, steps,
                      intro={"who": ["angel", "angel_pov"]})
    r = Replay(trace)
    tags = _names(trace)
    assert [o["char"] for o in tags] == ["angel_pov", "angel"]
    n = _n(trace)
    a, b = (_shown(r, o, n) for o in tags)
    assert not any(x > 0 and y > 0 for x, y in zip(a, b))
    both = [max(x, y) for x, y in zip(a, b)]
    full = sum(1 for v in both if v == 1.0)
    part = sum(1 for v in both if 0 < v < 1.0)
    # the hold, give or take the frames of the change-over, then the fade
    assert HOLD_F - 1 <= full <= HOLD_F + 2
    assert part == FADE_F - 1
    last = max(f for f, v in enumerate(both) if v > 0)
    assert not any(both[last + 1:])


def test_a_name_waits_while_its_character_is_out_of_the_shot(tmp_path):
    """Taken away during the hold, the name comes back with the
    character and holds for what was left."""
    steps = [{"action": "fade_in", "who": "ann", "rt": 0.2},
             {"action": "wait", "frames": 10},
             {"action": "fade_out", "who": "ann", "rt": 0.2},
             {"action": "wait", "frames": 30},
             {"action": "fade_in", "who": "ann", "rt": 0.2},
             {"action": "wait", "frames": 70}]
    trace, _ = _trace(tmp_path, {"ann": _person("Ann", 0.0)}, steps,
                      intro={})
    r = Replay(trace)
    n = _n(trace)
    ops = [max(vals) for vals in zip(*(_shown(r, o, n)
                                       for o in _names(trace)))]
    gap = [f for f in range(n + 1) if r.figure_opacity("ann", f) < 0.01]
    assert len(gap) > 25 and not any(ops[f] for f in gap)
    full = sum(1 for v in ops if v == 1.0)
    assert HOLD_F - 1 <= full <= HOLD_F + 3
    assert sum(1 for v in ops if 0 < v < 1.0) == FADE_F - 1


def test_the_step_that_shows_a_name_again(tmp_path):
    steps = [{"action": "fade_in", "who": "ann", "rt": 0.2},
             {"action": "wait", "frames": 60},
             {"action": "introduce", "who": "ann"},
             {"action": "wait", "frames": 60}]
    trace, _ = _trace(tmp_path, {"ann": _person("Ann", 0.0)}, steps,
                      intro={"who": []})
    r = Replay(trace)
    (o,) = _names(trace)
    ops = _shown(r, o, _n(trace))
    first = next(f for f, v in enumerate(ops) if v > 0)
    assert first > 60
    assert sum(1 for v in ops if v > 0) == HOLD_F + FADE_F


# ── where a name sits ────────────────────────────────────────────────────

STAND = [{"action": "fade_in", "who": "ann", "rt": 0.2},
         {"action": "wait", "frames": 20}]


def _box_on(trace, r, o, f):
    """The name's box on frame *f*: (x0, y0, x1, y1)."""
    hx, hy = r.joints(o["char"], f)["head"]
    dx, dy = r.overlay_offset(o, f)
    w, h = o["size"]
    return (hx + dx - w / 2, hy + dy - h / 2, hx + dx + w / 2,
            hy + dy + h / 2)


def test_what_a_name_rests_on():
    """Without Manim: the highest of the heads and what they wear, and
    of the props to clear that lie under the name."""
    assert I.name_base([1.0, 1.3], [], (0.0, 1.0)) == 1.3
    assert I.name_base([1.0], [(0.2, 0.8, 2.0)], (0.0, 1.0)) == 2.0
    assert I.name_base([1.0], [(0.2, 0.8, 0.5)], (0.0, 1.0)) == 1.0
    assert I.name_base([1.0], [(1.0, 1.4, 2.0)], (0.0, 1.0)) == 1.0   # beside
    assert I.name_base([1.0], [(0.9, 1.4, 2.0)], (0.0, 1.0)) == 2.0
    assert I.group_labels({"g1": "G1", "g2": "G2", "b": "Balak"},
                          {"Guards": ["g1", "g2"]}) == {
        "g1": "Guards", "g2": "Guards", "b": "Balak"}
    assert I.check_step({"offset": {"a": [0.1, 0]}, "clear": {"a": ["p"]},
                         "groups": {"G": ["a", "b"]},
                         "after": {"a": "c"}}) == []
    assert I.check_step({"offset": {"a": [1]}})
    assert I.check_step({"clear": {"a": "p"}})
    assert I.check_step({"groups": {"G": ["a"], "H": ["a"]}})
    assert I.check_step({"after": {"a": ["b"]}})


def test_an_offset_moves_one_name(tmp_path):
    """``offset`` moves a character's name by [dx, dy] from where it
    would sit, and no one else's."""
    cast = {"ann": _person("Ann", -2.0), "bob": _person("Bob", 2.0)}
    steps = [{"action": "fade_in", "who": "ann", "rt": 0.2},
             {"action": "fade_in", "who": "bob", "rt": 0.2},
             {"action": "wait", "frames": 10}]
    plain, _ = _trace(tmp_path, cast, steps, intro={})
    moved, _ = _trace(tmp_path, cast, steps,
                      intro={"offset": {"ann": [-0.3, 0.25]}},
                      name="moved.json")
    a0, b0 = sorted(_names(plain), key=lambda o: o["char"])
    a1, b1 = sorted(_names(moved), key=lambda o: o["char"])
    assert a1["offset"][0] - a0["offset"][0] == pytest.approx(-0.3, abs=2e-4)
    assert a1["offset"][1] - a0["offset"][1] == pytest.approx(0.25, abs=2e-4)
    assert b1["offset"] == b0["offset"]
    assert "offsets" not in a1 and "offsets" not in b1


def test_a_name_floats_above_what_is_worn_on_the_head(tmp_path):
    """A crown: the name's bottom is 0.10 above the crown's top, not
    above the head's (it would sit in the crown)."""
    bare, _ = _trace(tmp_path, {"ann": _person("Ann", 0.0)}, STAND, intro={})
    cast = {"ann": _person("Ann", 0.0, outfit=[
        {"type": "tunic", "color": "#f0e6d0"},
        {"type": "crown", "color": "#e0b030"}])}
    trace, _ = _trace(tmp_path, cast, STAND, intro={}, name="crown.json")
    r = Replay(trace)
    (o,) = _names(trace)
    (o0,) = _names(bare)
    crown = next(p for p in trace["prop_objects"] if p["type"] == "crown")
    f = int(round(o["t0"] * 15)) + 5
    # (a worn garment rides on its joint: the trace's hold has where)
    hold = crown["holds"][0]
    assert hold["char"] == "ann" and hold["joints"] == ["head"]
    hx, hy = r.joints("ann", f)["head"]
    top = hy + hold["offset"][1] + crown["initial"][3] / 2
    assert top > hy + 0.28                          # over the head
    box = _box_on(trace, r, o, f)
    assert box[1] - top == pytest.approx(0.10, abs=0.01)
    assert o["offset"][1] - o0["offset"][1] == \
        pytest.approx(top - (hy + 0.28), abs=0.01)


LIFT = [{"action": "props", "rt": 0, "items": {
             "bar": {"type": "rock", "x": 0.0, "y": -2.5, "size": 0.9}}},
        {"action": "fade_in", "who": "ann", "rt": 0.2},
        {"action": "wait", "frames": 6},
        {"action": "move_prop", "prop": "bar", "y": 3.6, "rt": 0.8},
        {"action": "wait", "frames": 8},
        {"action": "move_prop", "prop": "bar", "y": -2.5, "rt": 0.8},
        {"action": "wait", "frames": 30}]


def _over(trace, r, o, pid):
    """Frames on which the name's box overlaps prop *pid*'s box."""
    out = []
    for f in range(_n(trace) + 1):
        if r.overlay_opacity(o["id"], f) <= 0 or not r.prop(pid, f)["visible"]:
            continue
        a = _box_on(trace, r, o, f)
        cx, cy, w, h = r.prop(pid, f)["box"]
        if min(a[2], cx + w / 2) - max(a[0], cx - w / 2) > 1e-3 \
                and min(a[3], cy + h / 2) - max(a[1], cy - h / 2) > 1e-3:
            out.append(f)
    return out


def test_a_name_clears_a_prop_lifted_over_the_head(tmp_path):
    """Isaac's barbell (*Abraham and Isaac* Scene 2, frames 31 to 46):
    a prop named under ``clear`` is raised past the head and lowered
    again while the name shows.  Without the key the prop passes
    through the name; with it the name rides 0.10 above the prop while
    the prop is higher than the head, and is back over the head when
    it has gone down.  The trace has the offset frame by frame."""
    cast = {"ann": _person("Ann", 0.0)}
    plain, _ = _trace(tmp_path, cast, LIFT, intro={})
    r0 = Replay(plain)
    (o0,) = _names(plain)
    bar0 = next(p for p in plain["prop_objects"] if p["name"] == "bar")
    assert len(_over(plain, r0, o0, bar0)) >= 3
    assert "offsets" not in o0

    trace, _ = _trace(tmp_path, cast, LIFT,
                      intro={"clear": {"ann": ["bar"]}}, name="clear.json")
    r = Replay(trace)
    (o,) = _names(trace)
    bar = next(p for p in trace["prop_objects"] if p["name"] == "bar")
    assert _over(trace, r, o, bar) == []
    rows = o["offsets"]
    assert o["offset"] == rows[0][1:] == o0["offset"]
    assert rows[-1][1:] == o0["offset"]             # back over the head
    high = max(rows, key=lambda row: row[2])
    assert high[2] > o0["offset"][1] + 0.5
    # on the highest frame the name's bottom is 0.10 above the prop
    cx, cy, w, h = r.prop(bar, high[0])["box"]
    assert _box_on(trace, r, o, high[0])[1] - (cy + h / 2) == \
        pytest.approx(0.10, abs=0.02)
    # rows join by straight lines: where nothing changes for a while
    # there is a row on the frame before the change
    for a, b in zip(rows, rows[1:]):
        assert b[0] - a[0] == 1 or a[1:] == b[1:]
    # the replay gives the offset on any frame
    assert r.overlay_offset(o, high[0]) == pytest.approx(high[1:], abs=1e-6)
    assert r.overlay_offset(o["id"], rows[0][0] - 3) == \
        pytest.approx(rows[0][1:])


GUARDS = {"balak": _person("Balak", 0.0),
          "g1": _person("G1", -2.5), "g2": _person("G2", 2.0)}
GUARD_STEPS = [{"action": "fade_in", "who": "g1", "rt": 0.2},
               {"action": "fade_in", "who": "g2", "rt": 0.2},
               {"action": "fade_in", "who": "balak", "rt": 0.2},
               {"action": "wait", "frames": 130}]


def test_a_group_has_one_name_over_its_middle(tmp_path):
    """The guards: "G1" and "G2" are not shown; one "Guards" sits
    centered over the pair, 53 frames."""
    trace, _ = _trace(tmp_path, GUARDS, GUARD_STEPS,
                      intro={"groups": {"Guards": ["g1", "g2"]}})
    r = Replay(trace)
    tags = _names(trace)
    assert sorted(o["char"] for o in tags) == ["balak", "g1"]
    g = next(o for o in tags if o["char"] == "g1")
    f = int(round(g["t0"] * 15)) + 5
    x1, x2 = (r.joints(c, f)["head"][0] for c in ("g1", "g2"))
    box = _box_on(trace, r, g, f)
    assert (box[0] + box[2]) / 2 == pytest.approx((x1 + x2) / 2, abs=2e-3)
    ops = _shown(r, g, _n(trace))
    assert sum(1 for v in ops if v > 0) == HOLD_F + FADE_F
    # wider than "G1" would be: it reads Guards
    solo, _ = _trace(tmp_path, GUARDS, GUARD_STEPS, intro={},
                     name="solo.json")
    g1 = next(o for o in _names(solo) if o["char"] == "g1")
    assert len(_names(solo)) == 3
    assert g["size"][0] > 2.5 * g1["size"][0]


def test_a_name_can_wait_for_another(tmp_path):
    """``after``: "Guards" starts on the frame after "Balak" has gone,
    so the two are never on screen together; without it they are."""
    intro = {"groups": {"Guards": ["g1", "g2"]}}
    for after, together in (({"g1": "balak"}, False), (None, True)):
        step = dict(intro, after=after) if after else intro
        trace, _ = _trace(tmp_path, GUARDS, GUARD_STEPS, intro=step,
                          name=f"after_{together}.json")
        r = Replay(trace)
        n = _n(trace)
        b = _shown(r, next(o for o in _names(trace)
                           if o["char"] == "balak"), n)
        g = _shown(r, next(o for o in _names(trace) if o["char"] == "g1"), n)
        assert any(x > 0 and y > 0 for x, y in zip(b, g)) is together
        assert sum(1 for v in g if v > 0) == HOLD_F + FADE_F
        if not together:
            last_b = max(f for f, v in enumerate(b) if v > 0)
            first_g = min(f for f, v in enumerate(g) if v > 0)
            assert first_g == last_b + 1


# ── words printed on a prop ──────────────────────────────────────────────

NAPKIN_CAST = {"kemuel": _person(
    "Kemuel", -9.0, outfit=[{"type": "tunic", "color": "#f0e6d0"},
                            {"type": "sash", "color": "#2e86c1"},
                            {"type": "napkin", "text": "NAPKIN"}])}


WALK_IN_K = [dict(s, who="kemuel") if "who" in s else s for s in WALK_IN]


def _napkin(trace):
    return next(p for p in trace["prop_objects"]
                if p["type"] == "napkin")


def _words(trace, f):
    """The opacity of the napkin's words on frame *f*."""
    return round(Replay(trace).prop_print(_napkin(trace)["id"], f), 4)


def test_printed_words_fade_with_their_characters_name(tmp_path):
    """NAPKIN stays on the napkin (its parts are the napkin's own) and
    fades on the frames Kemuel's name does; the cloth stays."""
    trace, _ = _trace(tmp_path, NAPKIN_CAST, WALK_IN_K,
                      intro={"with": {"kemuel_napkin": "kemuel"}})
    r = Replay(trace)
    nap = _napkin(trace)
    (o,) = _names(trace)
    words = nap["print"]["parts"]
    parts = nap["geometry"]["parts"]
    assert len(words) == 6 and all(
        parts[i]["fill"].lower() == "#1f3a6e" for i in words)
    assert all(parts[i]["fill_opacity"] == 1.0 for i in words)
    ops = _shown(r, o, _n(trace))
    first = next(f for f, v in enumerate(ops) if v > 0)
    for f in range(first, _n(trace) + 1):
        assert _words(trace, f) == pytest.approx(ops[f], abs=0.07), f
    assert _words(trace, first - 1) == 1.0          # shown until then
    assert _words(trace, _n(trace)) == 0.0
    # the napkin itself is there to the end
    assert r.prop(nap["id"], _n(trace))["op"] == 1.0
    # a prop without a "print": its words show as it does
    plain = dict(nap)
    del plain["print"]
    assert r.prop_print(plain, _n(trace)) == 1.0


def test_words_are_blank_once_introduced_and_can_be_shown_again(tmp_path):
    """In a later scene (Kemuel is not introduced there) the words are
    not drawn; ``introduce`` with the prop shows them again, and they
    hold and fade at the same rate."""
    steps = [{"action": "fade_in", "who": "kemuel", "rt": 0.2, "x": 0.0},
             {"action": "wait", "frames": 20},
             {"action": "introduce", "prop": "kemuel_napkin"},
             {"action": "wait", "frames": 70}]
    trace, _ = _trace(tmp_path, NAPKIN_CAST, steps,
                      intro={"who": [], "with": {"kemuel_napkin": "kemuel"}})
    assert not _names(trace)
    nap = _napkin(trace)
    moves = nap["print"]["opacity"]
    shown = [f for f in range(_n(trace) + 1) if _words(trace, f) > 0]
    assert shown and shown[0] > 20
    assert _words(trace, shown[0] - 2) == 0.0
    full = [f for f in shown if _words(trace, f) == 1.0]
    assert HOLD_F <= len(full) <= HOLD_F + 2
    assert len(shown) - len(full) == FADE_F - 1
    assert len(nap["geometry"]["parts"]) == 8       # words and all
    # never shown at all: an empty list
    trace, _ = _trace(tmp_path, NAPKIN_CAST, steps[:2],
                      intro={"who": [], "with": {"kemuel_napkin": "kemuel"}},
                      name="blank.json")
    assert _napkin(trace)["print"]["opacity"] == []
    assert len(_napkin(trace)["print"]["parts"]) == 6


# ── the compiler ─────────────────────────────────────────────────────────

def _project(conf):
    cast = {"ann": {"style": {"head_label": "Ann"}},
            "bob": {"style": {"head_label": "Bob"}},
            "bob2": {"style": {"head_label": "Bob"}},
            "dog": {"figure_type": "quadruped"}}
    return {"data": {"introductions": conf}, "file": "project.json",
            "cast": cast, "scenes": ["scene1", "scene2"]}


def _scenes():
    return [[{"_comment": "# one"},
             {"action": "fade_in", "who": "ann"},
             {"action": "fade_in", "who": "dog"}],
            [{"_comment": "# two"},
             {"action": "parallel", "do": [
                 {"action": "morph", "who": "bob2"},
                 {"action": "morph", "who": "ann"}]},
             {"action": "fade_in", "who": "bob"}]]


def test_the_compiler_writes_the_step_into_every_scene():
    import fountain2pam as f2p
    scenes = _scenes()
    f2p.add_introductions(_project({"with": {"napkin": "bob"},
                                    "hold": 2.0}), scenes)
    assert scenes[0][1] == {"action": "introductions", "who": ["ann"],
                            "hold": 2.0, "with": {"napkin": "bob"}}
    assert scenes[1][1] == {"action": "introductions",
                            "who": ["bob", "bob2"],
                            "hold": 2.0, "with": {"napkin": "bob"}}
    scenes = _scenes()
    f2p.add_introductions(_project(True), scenes)
    assert scenes[0][1] == {"action": "introductions", "who": ["ann"]}


def test_a_project_without_the_setting_compiles_as_before():
    import fountain2pam as f2p
    for conf in (None, False):
        scenes = _scenes()
        f2p.add_introductions(_project(conf), scenes)
        assert scenes == _scenes()


@pytest.mark.parametrize("conf", [
    {"who": ["ann"]}, {"hold": "long"}, {"with": {"napkin": "nobody"}},
    {"display": {"ann": " "}}, {"display": {"nobody": "Guard"}},
    {"speed": 2}, "yes"])
def test_a_bad_setting_stops_the_compile(conf):
    import fountain2pam as f2p
    with pytest.raises(ValueError):
        f2p.add_introductions(_project(conf), _scenes())


def test_both_films_have_introductions_on():
    """*Abraham and Isaac* and *Balak and Balaam* (David, December 23,
    2026): every scene opens with the step, each name is introduced in
    one scene, the Angel's two figures together, and the napkin's words
    are tied to Kemuel."""
    seen = {}
    for proj in ("abe-isaac", "balak-balaam"):
        pdir = tt.REPO / "projects" / proj
        conf = json.loads((pdir / "project.json").read_text())
        assert conf.get("introductions")
        cast = next(b for b in json.loads(
            (pdir / "pam_sidecar.json").read_text())
            if b.get("action") == "cast")["characters"]
        for sf in conf["scenes"]:
            steps = [s for s in json.loads((pdir / sf).read_text())
                     if s.get("action") == "introductions"]
            assert len(steps) == 1, (proj, sf)
            for who in steps[0]["who"]:
                name = cast[who]["style"]["head_label"]
                for group, members in (conf["introductions"].get("groups")
                                       or {}).items() \
                        if isinstance(conf["introductions"], dict) else ():
                    if who in members:
                        name = group
                seen.setdefault((proj, name), set()).add(sf)
    assert all(len(v) == 1 for v in seen.values()), seen
    assert seen[("balak-balaam", "Angel")] == {"scene1.json"}
    for identity in ("G1", "G2"):
        assert seen[("balak-balaam", identity)] == {"scene2.json"}
    assert seen[("abe-isaac", "Abe")] == {"scene1.json"}
    assert seen[("abe-isaac", "Isaac")] == {"scene2.json"}
    balak = json.loads((tt.REPO / "projects" / "balak-balaam"
                        / "project.json").read_text())
    assert balak["introductions"]["with"] == {"kemuel_napkin": "kemuel"}


def test_the_validator_knows_the_steps():
    from pam import validate
    ok = [{"action": "introductions", "who": ["a"]},
          {"action": "introduce", "prop": "napkin"}]
    bad = [{"action": "introductions", "fade": 0},
           {"action": "introduce"}]
    found = validate.validate_actions(ok).findings
    assert not [f for f in found if f.code in ("bad-key", "unknown-action")]
    # (a name the scene does not have is reported, as for any step)
    assert {f.code for f in found} == {"missing-reference"}
    found = [f.code for f in validate.validate_actions(bad).findings]
    assert found.count("bad-key") == 2 and "unknown-action" not in found


# ── in Blender ───────────────────────────────────────────────────────────

def test_the_name_and_the_words_fade_in_blender(tmp_path):
    """The built scene has the name as a decal over the head, keyed to
    fade on Blender frame 1 + 2 f, and the napkin's words as objects of
    their own that fade with it while the cloth does not."""
    import test_blender_build as tb
    if tb._command(tt.golden_path(tt.FIXTURES[0]),
                   tmp_path / "x.blend") is None:
        pytest.skip("Blender is not available")
    trace, _ = _trace(tmp_path, NAPKIN_CAST, WALK_IN_K,
                      intro={"with": {"kemuel_napkin": "kemuel"}})
    r = Replay(trace)
    (o,) = _names(trace)
    ops = _shown(r, o, _n(trace))
    first = next(f for f, v in enumerate(ops) if v > 0)
    mid = first + HOLD_F + 7
    tr = tmp_path / "names.trace.json"
    tr.write_text(json.dumps(trace))
    out = tmp_path / "names.blend"
    tb._build(tr, out, tmp_path)
    frames = [1 + 2 * (first + 5), 1 + 2 * mid,
              1 + 2 * (first + HOLD_F + FADE_F + 2)]
    probe = tmp_path / "names.json"
    proc = subprocess.run(
        tb._run(tt.REPO / "tests" / "blender_fade_probe.py", out, probe,
                ",".join(map(str, frames))),
        cwd=tmp_path, env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-4000:]
    mats = json.loads(probe.read_text())["materials"]
    name = [m for k, m in mats.items() if f"overlay.{o['id']}.name_intro" in k]
    words = [m for k, m in mats.items() if ".print]" in k]
    assert name and words
    for m in name + words:
        v = m["values"]
        assert v[str(frames[0])] == 1.0
        assert v[str(frames[1])] == pytest.approx(ops[mid], abs=0.07)
        assert v[str(frames[2])] == 0.0
    assert all(".print" in u for m in words for u in m["users"])


# ── the stored traces (library/blender/review-11a-names) ─────────────────

NAMES = tt.REPO / "library" / "blender" / "review-11a-names"
BASE = tt.REPO / "library" / "blender" / "review-11a" / "traces"


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, NAMES / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("before, after, labels", [
    ("balak-balaam_scene1_staged", "balak-balaam_scene1_names",
     {"balaam", "kemuel", "zophar", "angel", "angel_pov"}),
    ("abe-isaac_scene3", "abe-isaac_scene3_names", {"abraham", "isaac"}),
    ("abe-isaac_scene6_staged", "abe-isaac_scene6_names",
     {"abraham", "isaac"})])
def test_only_the_names_changed_in_the_reference_scenes(before, after,
                                                        labels):
    """Each reference scene traced with introductions on, against the
    trace approved before: the names are off the heads, and nothing
    else differs (every joint, the camera, every prop and bubble)."""
    C = _tool("compare_names")
    rep = C.compare(C.load(BASE / f"{before}.trace.json.gz"),
                    C.load(NAMES / "traces" / f"{after}.trace.json.gz"))
    assert rep["other"] == {}
    assert set(rep["labels_removed"]) == labels
    assert all(new == [None] for _, new in rep["labels_removed"].values())
    stored = json.loads((NAMES / "measurements" / "compare.json").read_text())
    key = after[:-len("_names")]
    assert stored[key]["other"] == {} and stored[key]["exit"] == 0


def test_compare_names_finds_anything_else_that_moved():
    C = _tool("compare_names")
    a = C.load(NAMES / "traces" / "abe-isaac_scene1_names.trace.json.gz")
    b = json.loads(json.dumps(a))
    assert C.compare(a, b)["other"] == {}
    b["camera_initial"] = dict(b["camera_initial"], width=9.0) \
        if isinstance(b["camera_initial"], dict) else [0, 0, 9.0]
    b["prop_objects"][0]["initial"] = [9, 9, 1, 1]
    other = C.compare(a, b)["other"]
    assert "camera_initial" in other
    assert any(k.startswith("prop_objects.") for k in other)


def test_the_names_of_balak_scene_1_start_when_they_are_seen():
    """Astra's finding on #110: Kemuel is on stage from frame 39 and in
    the shot from about 200, Zophar from 45 and 345.  Each name starts
    when its character is in the shot, shows 53 frames unless a cut
    takes the character away during the fade, and is never cut by the
    frame; the Angel's two figures share one introduction; NAPKIN fades
    on the frames of Kemuel's name."""
    K = _tool("check_names")
    res = K.check(K.load(NAMES / "traces"
                         / "balak-balaam_scene1_names.trace.json.gz"))
    assert res["heads"] == []
    by = {n["char"]: n for n in res["names"]}
    assert set(by) == {"balaam", "kemuel", "zophar", "angel", "angel_pov"}
    assert (by["kemuel"]["active"], by["kemuel"]["head_in_frame"]) == (39, 200)
    assert (by["zophar"]["active"], by["zophar"]["head_in_frame"]) == (45, 345)
    for who in ("balaam", "kemuel", "zophar", "angel_pov"):
        assert by[who]["first"] == by[who]["in_shot"], who
        assert 0 <= by[who]["first"] - by[who]["head_in_frame"] <= 4
    assert all(n["cut_frames"] == 0 for n in res["names"])
    assert by["balaam"]["frames"] == by["zophar"]["frames"] == 53
    # the cut to the Angel comes while Kemuel's name is fading
    assert by["kemuel"]["full"] == 39 and by["kemuel"]["frames"] == 51
    # one "Angel", passed from the one figure to the other
    assert by["angel"]["first"] == by["angel_pov"]["last"] + 1
    assert by["angel_pov"]["frames"] + by["angel"]["frames"] == 53
    nap = res["prints"]["kemuel_napkin"]
    assert nap["parts"] == 6
    fade = [m for m in nap["moves"] if m[2] > m[3]]
    assert fade[0][0] == by["kemuel"]["first"] + 38
    assert fade[-1][1] == by["kemuel"]["last"] + 1


def test_the_stored_measurements_are_of_the_stored_traces():
    K = _tool("check_names")
    stored = json.loads((NAMES / "measurements" / "names.json").read_text())
    traces = sorted((NAMES / "traces").glob("*.trace.json.gz"))
    assert {t.name for t in traces} == set(stored)
    for t in traces:
        assert K.check(K.load(t)) == stored[t.name], t.name
    # in Abraham and Isaac: Abe in Scene 1, Isaac in Scene 2, no one after
    got = {k: [n["char"] for n in v["names"]] for k, v in stored.items()}
    assert got["abe-isaac_scene1_names.trace.json.gz"] == ["abraham"]
    assert got["abe-isaac_scene2_names.trace.json.gz"] == ["isaac"]
    assert got["abe-isaac_scene3_names.trace.json.gz"] == []
    assert got["abe-isaac_scene6_names.trace.json.gz"] == []


def test_napkin_is_read_again_in_the_insert():
    """*Balak*, the insert on the napkin over the split seam (the
    script: "The word 'NAPKIN' is still visible").  Kemuel was
    introduced four scenes earlier, so the word is blank in this scene
    until the cue's ``introduce`` step: it is at full strength for the
    whole insert and fades after it, 53 frames in all."""
    K = _tool("check_names")
    T = K.load(NAMES / "traces" / "balak-balaam_scene5_names.trace.json.gz")
    r = Replay(T)
    res = K.check(T)
    assert res["names"] == [] and res["heads"] == []
    nap = next(p for p in T["prop_objects"] if p["name"] == "kemuel_napkin")
    beat = next(e["frame"] for e in T["events"]
                if (e.get("params") or {}).get("beat") == "napkin_seam")
    insert = [f for f in range(beat, beat + 24)]
    assert all(r.camera(f)["width"] < 2.0 for f in insert[1:])
    assert all(r.prop_print(nap, f) == 1.0 for f in insert)
    assert r.prop_print(nap, beat - 2) == 0.0
    assert res["prints"]["kemuel_napkin"]["shown_frames"] == 53


def test_a_name_that_moves_is_keyed_in_blender(tmp_path):
    """The name that rises over a lifted prop, and a group's name, sit
    in the built scene where the trace has them on every frame probed
    (Blender frame 1 + 2 f): the same offset from the head, across and
    up, in front of the figure."""
    import test_blender_build as tb
    if tb._command(tt.golden_path(tt.FIXTURES[0]),
                   tmp_path / "x.blend") is None:
        pytest.skip("Blender is not available")
    cast = dict(GUARDS, ann=_person("Ann", 5.0))
    steps = [LIFT[0], {"action": "move_prop", "prop": "bar", "x": 5.0,
                       "rt": 0}] + [
        dict(s, who=w) for s in GUARD_STEPS[:3] for w in [s["who"]]] + LIFT[1:]
    trace, _ = _trace(tmp_path, cast, steps, intro={
        "groups": {"Guards": ["g1", "g2"]}, "clear": {"ann": ["bar"]},
        "offset": {"balak": [0.2, 0.3]}})
    r = Replay(trace)
    by = {o["char"]: o for o in _names(trace)}
    assert set(by) == {"ann", "balak", "g1"}
    assert by["ann"].get("offsets") and not by["balak"].get("offsets")
    tr = tmp_path / "moves.trace.json"
    tr.write_text(json.dumps(trace))
    out = tmp_path / "moves.blend"
    tb._build(tr, out, tmp_path)
    rows = by["ann"]["offsets"]
    pam = sorted({rows[0][0], rows[len(rows) // 3][0],
                  max(rows, key=lambda q: q[2])[0], rows[-1][0]})
    probe = tmp_path / "moves.json"
    proc = subprocess.run(
        tb._run(tt.REPO / "tests" / "blender_name_probe.py", out, probe,
                ",".join(str(1 + 2 * f) for f in pam)),
        cwd=tmp_path, env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-4000:]
    got = json.loads(probe.read_text())["names"]
    assert len(got) == 3
    for who, o in by.items():
        vals = got[f"overlay.{o['id']}.name_intro"]
        for f in pam:
            dx, dy = r.overlay_offset(o, f)
            bx, by_, bz = vals[str(1 + 2 * f)]
            assert bx == pytest.approx(dx, abs=2e-3), (who, f)
            assert bz == pytest.approx(dy, abs=2e-3), (who, f)
            assert by_ < -0.3                       # in front


# ── the collisions Astra found on #113 (December 23, 2026) ──────────────

def _stored(name):
    K = _tool("check_names")
    T = K.load(NAMES / "traces" / f"{name}_names.trace.json.gz")
    return K, T, K.check(T)


def test_no_name_touches_what_its_character_wears_or_carries():
    """In every stored trace, no name's box overlaps a prop worn on a
    head or carried: Balak's crown, the guards' caps, Isaac's barbell,
    the Angel's sword."""
    stored = json.loads((NAMES / "measurements" / "names.json").read_text())
    assert len(stored) == 7
    for scene, res in stored.items():
        for n in res["names"]:
            assert n["prop_frames"] == {}, (scene, n["char"])


def test_isaacs_name_rides_over_the_barbell():
    """*Abraham* 2: Isaac presses the barbell overhead on frames 31 to
    46, while his name shows (15 to 67).  The name is over his head
    before and after, and above the barbell in between."""
    K, T, res = _stored("abe-isaac_scene2")
    (n,) = res["names"]
    assert (n["char"], n["first"], n["last"]) == ("isaac", 15, 67)
    assert n["moves"] and n["cut_frames"] == 0
    o = next(o for o in T["overlays"] if o["kind"] == "name_intro")
    rows = o["offsets"]
    rest = o["offset"][1]
    up = [row[0] for row in rows if row[2] > rest + 0.05]
    assert 30 <= min(up) and max(up) <= 46
    assert max(row[2] for row in rows) - rest > 0.4
    assert rows[-1][1:] == o["offset"]
    # with the offset left out (as #113 first had it) the checker finds
    # the collision Astra saw, on those frames
    was = json.loads(json.dumps(T))
    for q in was["overlays"]:
        q.pop("offsets", None)
    hit = K.check(was)["names"][0]["prop_frames"]
    assert set(hit) == {"barbell.left", "barbell.log", "barbell.right"}
    assert hit["barbell.left"][:2] == [31, 46]


def test_balak_then_the_guards():
    """Each guard gets the same text above his own cap after Balak."""
    K, T, res = _stored("balak-balaam_scene2")
    r = Replay(T)
    by = {n["char"]: n for n in res["names"]}
    assert set(by) == {"balak", "guard1", "guard2"}
    assert (by["balak"]["first"], by["balak"]["last"]) == (24, 76)
    assert (by["guard2"]["first"], by["guard2"]["last"]) == (77, 129)
    ov = {o["char"]: o for o in T["overlays"] if o["kind"] == "name_intro"}
    assert ov["guard1"]["shape"] == ov["guard2"]["shape"]
    for who in ("guard1", "guard2"):
        assert (by[who]["first"], by[who]["last"]) == (77, 129)
        for f in range(77, 130):
            assert abs(r.overlay_offset(ov[who], f)[0]) < 0.002
    for who, hats, f in (("balak", ["balak_crown"], 40),
                         ("guard1", ["guard1_cap"], 100),
                         ("guard2", ["guard2_cap"], 100)):
        o = ov[who]
        hy = r.joints(who, f)["head"][1]
        bottom = hy + r.overlay_offset(o, f)[1] - o["size"][1] / 2
        tops = []
        for p in T["prop_objects"]:
            if p["name"] in hats:
                tops.append(K.prop_box(T, r, p, f)[3])
        assert len(tops) == len(hats)
        assert bottom - max(tops) == pytest.approx(0.10, abs=0.02), who


def test_the_angels_name_stands_clear_of_his_sword():
    """*Balak* 1, the shot from Balaam's side: the name is moved 0.3 to
    the left (``offset``), so there is a gap between it and the sword
    raised beside the head.  Without the offset they touched."""
    K, T, res = _stored("balak-balaam_scene1")
    r = Replay(T)
    o = next(o for o in T["overlays"]
             if o["kind"] == "name_intro" and o["char"] == "angel_pov")
    assert o["offset"][0] == pytest.approx(-0.3, abs=1e-3)
    f = 260
    right = r.joints("angel_pov", f)["head"][0] + o["offset"][0] \
        + o["size"][0] / 2
    sword = [K.prop_box(T, r, p, f) for p in T["prop_objects"]
             if p["name"].startswith("sword_pov")]
    assert len(sword) == 2 and all(sword)
    left = min(b[0] for b in sword)
    assert left - right == pytest.approx(0.30, abs=0.01)
    # the Angel himself, after the cut, has no offset
    a = next(q for q in T["overlays"]
             if q["kind"] == "name_intro" and q["char"] == "angel")
    assert a["offset"][0] == 0.0


def test_the_films_settings():
    balak = json.loads((tt.REPO / "projects" / "balak-balaam"
                        / "project.json").read_text())["introductions"]
    assert balak["display"] == {"guard1": "Guard", "guard2": "Guard"}
    assert balak["after"] == {"guard1": "balak", "guard2": "balak"}
    assert balak["offset"] == {"angel_pov": [-0.3, 0.0]}
    abe = json.loads((tt.REPO / "projects" / "abe-isaac"
                      / "project.json").read_text())["introductions"]
    assert abe == {"clear": {"isaac": ["barbell"]}}
    # the later NAPKIN beats stay (Astra, point 5)
    cues = json.loads((tt.REPO / "projects" / "balak-balaam" / "cues"
                       / "animation_cues.json").read_text())["cues"]
    for cue in ("s01_napkin", "s04_napkin_seam"):
        assert {"action": "introduce", "prop": "kemuel_napkin"} \
            in cues[cue]["steps"]

def test_matching_display_text_preserves_independent_tags(tmp_path):
    trace, _ = _trace(tmp_path, GUARDS, GUARD_STEPS,
                      intro={"display": {"g1": "Guard", "g2": "Guard"}})
    tags = {o["char"]: o for o in _names(trace)}
    assert set(tags) == {"balak", "g1", "g2"}
    assert tags["g1"]["shape"] == tags["g2"]["shape"]
    assert tags["g1"]["size"][0] > 0.5
