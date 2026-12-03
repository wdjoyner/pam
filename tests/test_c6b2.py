"""
Phase C6b (second half) of pam-characters-wardrobe-props_plan.tex: the
mathematical props (pam/props_math.py, pam/math_shapes.py), the
educational actions (pam/teaching_macros.py; ``point`` with a pointer,
pam/gesture_macros.py), and the five clips of the math gallery, traced
and built in Blender.

    python -m pytest -k c6b2                    # about two minutes
    python -m pytest -k "c6b2 and not traced"   # no renderer for most

The catalog has its own file, tests/test_catalog.py.
"""
import json
import math
import shutil
import subprocess
import sys

import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))
import trace_replay as tr                              # noqa: E402
from pam import gesture_macros as G                    # noqa: E402
from pam import macros as M                            # noqa: E402
from pam import math_shapes as MS                      # noqa: E402
from pam import prop_states as PS                      # noqa: E402
from pam import props_layers as PL                     # noqa: E402
from pam import props_library as plib                  # noqa: E402
from pam import teaching_macros as TM                  # noqa: E402
from pam.validate import validate_actions, validate_file   # noqa: E402

GALLERY = tt.REPO / "galleries" / "math"
CLIPS = {p.stem: p for p in sorted(GALLERY.glob("*.json"))}
PRIMITIVES = {"morph", "walk_to", "face", "wait", "react",
              "prop_transition", "constrain", "release"}
CONTENT = [{"id": "thm", "text": "a + b = c", "x": -0.44, "y": 0.3},
           {"id": "o", "circle": [-0.25, -0.15, 0.13]},
           {"id": "tri", "polyline": [[0.05, -0.32], [0.4, -0.32],
                                      [0.4, 0.1], [0.05, -0.32]]},
           {"id": "p", "dot": [-0.25, -0.15]},
           {"line": [[0, 0], [0.1, 0.1]]}]


# ── shapes, without a renderer ───────────────────────────────────────────

def test_a_board_counts_its_strokes():
    rows = MS.board_strokes(CONTENT)
    assert rows == [("thm", "text", 5), ("o", "circle", 1),
                    ("tri", "polyline", 3), ("p", "dot", 1),
                    ("item4", "line", 1)]
    assert MS.strokes_through(CONTENT, "thm") == 5
    assert MS.strokes_through(CONTENT, "tri") == 9
    assert MS.strokes_through(CONTENT) == 11
    assert MS.strokes_through(CONTENT, "nothing") is None
    assert MS.board_strokes(None) == []


def test_named_graphs():
    for layout, n, m, nv, ne in (("cycle", 5, None, 5, 5),
                                 ("path", 4, None, 4, 3),
                                 ("star", 6, None, 6, 5),
                                 ("complete", 5, None, 5, 10),
                                 ("grid", 3, 3, 9, 12),
                                 ("petersen", None, None, 10, 15)):
        V, E, problems = MS.graph_spec(layout, n, m)
        assert problems == [] and len(V) == nv and len(E) == ne, layout
        assert all(-1.0001 <= c <= 1.0001 for q in V for c in q)
        assert len(set(map(tuple, map(sorted, E)))) == ne
    # the Petersen graph is 3-regular
    V, E, _ = MS.graph_spec("petersen")
    deg = [sum(1 for e in E if v in e) for v in range(10)]
    assert deg == [3] * 10
    V, E, problems = MS.graph_spec(vertices=[[0, 1], [-1, -1], [1, -1]],
                                   edges=[[0, 1], [1, 2], [2, 0]])
    assert problems == [] and len(V) == 3 and len(E) == 3


def test_what_a_graph_refuses():
    assert "unknown layout" in MS.graph_spec("blob")[2][0]
    assert "does not join" in MS.graph_spec("cycle", 3,
                                            edges=[[0, 7]])[2][0]
    assert "does not join" in MS.graph_spec("cycle", 3,
                                            edges=[[1, 1]])[2][0]
    assert "list of [x, y]" in MS.graph_spec(vertices="abc")[2][0]
    V, E, problems = MS.graph_spec("complete", 9)       # 36 edges
    assert "at most 30" in problems[0] and len(E) <= 30


def test_a_mask_is_a_set():
    assert MS.mask([]) == 0 and MS.mask([0]) == 1
    assert MS.mask([0, 2, 5]) == 37 and MS.mask([2, 0, 5, 5]) == 37
    # the rule a layer of a marked vertex has: bit k of the field
    for value in (0, 1, 37, 273):
        for k in range(10):
            rule = {"field": "vertices", "div": 1 << k, "mod": 2, "min": 1}
            assert PL.rule_on(rule, {"vertices": value}) == bool(
                value >> k & 1)


def test_the_descriptions_and_machines():
    for ptype, aff in (("blackboard", "write"), ("chalkboard", "read"),
                       ("pointer", "pick_up"), ("card", "read"),
                       ("playing_card", "give"), ("deck", "produce"),
                       ("graph", "read")):
        assert plib.describe(ptype) is not None, ptype
        assert plib.affords(ptype, aff), (ptype, aff)
    assert not plib.affords("blackboard", "pick_up")
    assert plib.first_role("pointer", "grip") == "handle"
    assert plib.first_role("pointer", "tip") == "tip"
    assert plib.first_role("deck", "outlet") == "top"
    assert PS.MACHINES["blackboard"]["display"] == {"shown": 0}
    assert PS.MACHINES["card"]["display"] == {"face": 0}
    assert PS.MACHINES["graph"]["display"] == {"vertices": 0, "edges": 0,
                                               "cursor": 0}
    for t in ("blackboard", "chalkboard", "card", "playing_card", "deck",
              "graph"):
        assert t in PS.TYPE_MACHINE and t in PS.INTERACTIVE_TYPES
    assert "pointer" not in PS.TYPE_MACHINE      # a plain rigid prop


# ── the builders ─────────────────────────────────────────────────────────

def test_the_blackboard_is_drawn_stroke_by_stroke():
    from pam.props import build_prop
    b = build_prop("board", "blackboard", x=1.0, y=-2.6, content=CONTENT)
    model = b.pam_model
    assert model["kind"] == "layers" and model["strokes"] == 11
    assert len(model["layers"]) == 11 == len(b.pam_strokes)
    assert model["items"]["thm"] == [0, 5] and model["items"]["tri"] == [6,
                                                                         9]
    for k, layer in enumerate(model["layers"]):
        assert layer["rule"] == {"field": "shown", "min": k + 1}
    # the letters run left to right, on the board
    xs = [float(m.get_center()[0]) for m in b.pam_strokes[:5]]
    assert xs == sorted(xs)
    left, right = 1.0 - 2.1, 1.0 + 2.1
    assert all(left < x < right for x in xs)
    # named places: an item is the middle of its strokes; chalk is the
    # last stroke shown
    assert b.pam_point("p") == pytest.approx(
        tuple(b.pam_strokes[9].get_center()[:2]))
    b.pam_draw_display(None, {"shown": 3})
    assert b.pam_point("chalk") == pytest.approx(
        tuple(b.pam_strokes[2].get_center()[:2]))
    shown = [m.get_fill_opacity() > 0 or m.get_stroke_opacity() > 0
             for m in b.pam_strokes]
    assert shown == [True] * 3 + [False] * 8
    b.pam_draw_display(None, {"shown": 0})
    assert not any(m.get_fill_opacity() > 0 or m.get_stroke_opacity() > 0
                   for m in b.pam_strokes)
    assert b.pam_point("nowhere") is None


def test_a_card_has_two_sides_and_a_deck_thins():
    from pam.props import build_prop
    c = build_prop("c", "card", x=0, y=0, rank="Q", suit="hearts")
    names = [layer["name"] for layer in c.pam_model["layers"]]
    assert names == ["back", "face"]
    rules = {layer["name"]: layer["rule"] for layer in c.pam_model["layers"]}
    assert PL.rule_on(rules["back"], {"face": 0})
    assert not PL.rule_on(rules["face"], {"face": 0})
    assert PL.rule_on(rules["face"], {"face": 1})
    assert not PL.rule_on(rules["back"], {"face": 1})
    assert c.width == pytest.approx(0.30, abs=0.01)
    assert c.height == pytest.approx(0.42, abs=0.01)
    assert c.pam_model["rank"] == "Q" and c.pam_model["suit"] == "hearts"
    # the suit marks are shapes, not letters
    from pam import props_math as PM
    for suit in PM.SUITS:
        assert PM.suit_parts(suit, 0, 0, 0.2)
    assert PM.suit_parts(None, 0, 0, 0.2) == []
    d = build_prop("d", "deck", x=0, y=0, cards=12)
    rules = [layer["rule"] for layer in d.pam_model["layers"]]
    full = sum(PL.rule_on(r, {"count": 12}) for r in rules)
    half = sum(PL.rule_on(r, {"count": 6}) for r in rules)
    none = sum(PL.rule_on(r, {"count": 0}) for r in rules)
    assert full == 6 and 0 < half < full and none == 0


def test_a_graph_marks_vertices_and_edges():
    from pam.props import build_prop
    g = build_prop("g", "graph", x=2.0, y=1.0, layout="cycle", n=5,
                   size=1.5, labels=True)
    rules = {layer["name"]: layer["rule"] for layer in g.pam_model["layers"]}
    disp = {"vertices": MS.mask([0, 3]), "edges": MS.mask([4]), "cursor": 2}
    on = {n for n, r in rules.items() if PL.rule_on(r, disp)}
    assert {n for n in on if n.startswith("vertex")} == {"vertex0",
                                                         "vertex3"}
    assert {n for n in on if n.startswith("edge")} == {"edge4"}
    assert {n for n in on if n.startswith("cursor")} == {"cursor1"}
    assert {n for n in on if n.startswith("label")} == {
        f"label{k}" for k in range(5)}                  # always
    # vertex 0 of a cycle is at the top; an edge's place is its middle
    assert g.pam_point("v0") == pytest.approx((2.0, 2.5))
    a, b = g.pam_point("v0"), g.pam_point("v1")
    assert g.pam_point("e0") == pytest.approx(
        ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    assert g.pam_point("3") == pytest.approx(g.pam_point("v3"))  # a label
    g2 = build_prop("h", "graph", vertices=[[0, 1], [-1, -1], [1, -1]],
                    edges=[[0, 1], [1, 2]], labels=["a", "b", "c"])
    assert g2.pam_point("b") == pytest.approx(g2.pam_point("v1"))
    assert g2.pam_model["edges"] == [[0, 1], [1, 2]]


def test_a_pointer_has_a_handle_and_a_tip():
    from pam.props import build_prop
    p = build_prop("stick", "pointer", x=1.0, y=0.5, length=1.2)
    h, t = p.pam_point("handle"), p.pam_point("tip")
    assert t[0] - h[0] == pytest.approx(1.2 * 0.94, abs=0.03)
    assert t == pytest.approx((1.6, 0.5), abs=0.01)
    p.rotate(math.pi / 2, about_point=p.get_center())
    assert p.pam_point("tip") == pytest.approx((1.0, 1.1), abs=0.01)


# ── the macros ───────────────────────────────────────────────────────────

def _world(shown=0, cards=("ace", "ten")):
    w = PS.World()
    for n in ("ada", "bob"):
        w.rigs[n] = "human"
        w.characters.add(n)
    w.rigs["rex"] = "dog"
    w.characters.add("rex")
    w.declare("board", {"type": "blackboard", "x": 0, "y": -2.6,
                        "content": CONTENT, "display": {"shown": shown}})
    w.declare("table", {"type": "table", "x": 3, "y": -2.6})
    w.declare("deck", {"type": "deck", "x": 3, "y": -1.9, "cards": 5,
                       "display": {"count": 5}})
    for c in cards:
        w.declare(c, {"type": "card", "rank": "A", "suit": "spades",
                      "attached": {"to": "deck", "mode": "in",
                                   "hidden": True}})
    w.declare("g", {"type": "graph", "layout": "cycle", "n": 5})
    w.declare("stick", {"type": "pointer", "x": 0, "y": -2.5})
    return w


def _shown(block):
    return [s["display"]["shown"] for s in block["do"]
            if s["action"] == "prop_transition" and "shown" in s.get(
                "display", {})]


@pytest.mark.parametrize("step", [
    {"action": "write_on", "who": "ada", "prop": "board"},
    {"action": "write_on", "who": "ada", "prop": "board", "item": "all"},
    {"action": "deal", "who": "ada", "deck": "deck", "to": "bob"},
    {"action": "deal", "who": "ada", "deck": "deck", "prop": "ten",
     "x": 2.0, "y": -1.7, "face_up": True, "spin": 360},
    {"action": "demonstrate", "who": "ada", "prop": "g",
     "points": ["v0", "e0", "v1"], "mark": True},
    {"action": "demonstrate", "who": "ada", "prop": "board"},
], ids=lambda s: s["action"])
def test_each_teaching_macro_is_a_timed_block_of_primitives(step):
    st = M.Stage(world=_world())
    assert M.is_macro(step) and TM.handles(step, st)
    block, problems, after = M.expand(step, st)
    assert problems == [] and after == {}
    assert block["action"] == "parallel"
    assert block["_macro"] == step["action"] and block["do"]
    assert {s["action"] for s in block["do"]} <= PRIMITIVES
    started = {s["id"] for s in block["do"] if s["action"] == "constrain"}
    ended = {s["id"] for s in block["do"] if s["action"] == "release"}
    assert started == ended         # it lets go of everything it holds


def test_the_three_are_listed_everywhere():
    from pam import action_specs as specs
    from pam import rigs
    for a in TM.TEACHING_MACROS:
        assert a in M.MACROS and a in specs.PLAYER_ACTIONS
        assert rigs.action_needs()[a]["capability"] == "hands"


def test_what_is_written_next():
    # the next item not yet written; a later one by name writes those
    # before it too; "all" is everything that is left
    for shown, item, want in ((0, None, 5), (5, None, 6), (0, "tri", 9),
                              (5, "tri", 9), (0, "all", 11), (9, "all", 11),
                              (3, None, 5)):
        st = M.Stage(world=_world(shown))
        step = {"action": "write_on", "who": "ada", "prop": "board"}
        if item:
            step["item"] = item
        blk, problems, _ = M.expand(step, st)
        assert problems == [], (shown, item)
        assert _shown(blk)[-1] == want, (shown, item)
    for shown, item, word in ((11, None, "already written"),
                              (9, "tri", "already written"),
                              (0, "zzz", "has no item 'zzz'")):
        step = {"action": "write_on", "who": "ada", "prop": "board"}
        if item:
            step["item"] = item
        _, problems, _ = M.expand(step, M.Stage(world=_world(shown)))
        assert problems and word in problems[0], (shown, item)
    _, problems, _ = M.expand({"action": "write_on", "who": "ada",
                               "prop": "table"}, M.Stage(world=_world()))
    assert "not a blackboard" in problems[0]


def test_a_deal_takes_the_next_card_and_counts_down():
    w = _world()
    assert TM.next_card(w, "deck") == "ace"
    blk, problems, _ = M.expand({"action": "deal", "who": "ada",
                                 "deck": "deck", "to": "table",
                                 "face_up": True}, M.Stage(world=w))
    assert problems == []
    moved = [s for s in blk["do"] if s["action"] == "prop_transition"]
    assert {s["prop"] for s in moved} == {"ace", "deck"}
    assert [s["display"] for s in moved if s["prop"] == "deck"] == [
        {"count": 4}]
    assert {"face": 1} in [s.get("display") for s in moved
                           if s["prop"] == "ace"]
    lands = [s["attached"] for s in moved if s["prop"] == "ace"
             and s.get("attached", {}).get("to") == "table"]
    assert lands
    # by name; face down unless asked
    blk, problems, _ = M.expand({"action": "deal", "who": "ada",
                                 "deck": "deck", "prop": "ten", "x": 1.0},
                                M.Stage(world=w))
    assert problems == []
    assert not [s for s in blk["do"] if s.get("display") == {"face": 1}]
    assert {s["prop"] for s in blk["do"]
            if s["action"] == "prop_transition"} == {"ten", "deck"}
    for step, word in (
            ({"deck": "deck"}, "needs 'to'"),
            ({"deck": "table", "to": "bob"}, "not a deck"),
            ({"to": "bob"}, "needs 'deck'"),
            ({"deck": "deck", "prop": "stick", "to": "bob"}, "not a card"),
            ({"deck": "deck", "to": "bob", "face_up": 1}, "'face_up'")):
        _, problems, _ = M.expand({"action": "deal", "who": "ada", **step},
                                  M.Stage(world=w))
        assert any(word in p for p in problems), (step, problems)
    _, problems, _ = M.expand({"action": "deal", "who": "ada",
                               "deck": "deck", "to": "bob"},
                              M.Stage(world=_world(cards=())))
    assert "no card waits" in problems[0]


def test_a_demonstration_marks_what_it_points_at():
    st = M.Stage(world=_world())
    blk, problems, _ = M.expand(
        {"action": "demonstrate", "who": "ada", "prop": "g",
         "points": ["v0", "e0", "v1"], "mark": True}, st)
    assert problems == []
    disp = [s["display"] for s in blk["do"]
            if s["action"] == "prop_transition" and s["prop"] == "g"]
    assert disp == [{"vertices": 1, "cursor": 1}, {"edges": 1},
                    {"vertices": 3, "cursor": 2}, {"cursor": 0}]
    poses = [s["pose"] for s in blk["do"] if s["action"] == "morph"]
    assert len(poses) == 4 and all(p.startswith("point_")
                                   for p in poses[:3])
    # not marked unless asked
    blk, _, _ = M.expand({"action": "demonstrate", "who": "ada",
                          "prop": "g", "points": ["v0"]}, st)
    assert not [s for s in blk["do"] if s["action"] == "prop_transition"]
    for step, word in (
            ({"prop": "g", "points": ["v9"], "mark": True}, "no vertex 9"),
            ({"prop": "g", "points": ["e7"], "mark": True}, "no edge 7"),
            ({"prop": "board", "mark": True}, "is for a graph"),
            ({"prop": "g", "points": "v0"}, "'points' must be a list"),
            ({}, "needs 'prop'")):
        _, problems, _ = M.expand({"action": "demonstrate", "who": "ada",
                                   **step}, st)
        assert any(word in p for p in problems), (step, problems)


def test_a_pointer_in_the_hand_is_found_in_the_books():
    w = _world()
    assert G.held_pointer(w, "ada") is None
    rep = validate_actions(_scene(
        {"action": "pick_up", "who": "ada", "prop": "stick",
         "hand": "rwrist"},
        {"action": "point", "who": "ada", "target": "board",
         "socket": "tri"},
        {"action": "demonstrate", "who": "ada", "prop": "g",
         "points": ["v0", "v1"], "mark": True}))
    assert rep.errors == [] and rep.warnings == []


# ── the validator ────────────────────────────────────────────────────────

def _scene(*steps):
    chars = {"ada": {"figure_type": "human", "offset": [-2, 0, 0]},
             "bob": {"figure_type": "human", "offset": [2, 0, 0]},
             "rex": {"figure_type": "dog", "offset": [5, -1.95, 0]}}
    return [{"action": "cast", "characters": chars},
            {"action": "props", "items": {
                "board": {"type": "blackboard", "x": 0, "y": -2.6,
                          "content": CONTENT},
                "table": {"type": "table", "x": 3, "y": -2.6},
                "deck": {"type": "deck", "x": 3, "y": -1.9, "cards": 2,
                         "display": {"count": 2}},
                "ace": {"type": "card", "rank": "A", "suit": "spades",
                        "attached": {"to": "deck", "mode": "in",
                                     "hidden": True}},
                "g": {"type": "graph", "layout": "petersen"},
                "stick": {"type": "pointer", "x": 0, "y": -2.5}}},
            *({"action": "fade_in", "who": w} for w in chars), *steps]


def _found(actions, level="error"):
    rep = validate_actions(actions)
    rows = rep.errors if level == "error" else rep.warnings
    return [(f.code, f.message) for f in rows]


def test_the_steps_validate_and_the_books_follow():
    good = _scene(
        {"action": "write_on", "who": "ada", "prop": "board"},
        {"action": "write_on", "who": "ada", "prop": "board",
         "item": "tri"},
        {"action": "prop_transition", "prop": "board",
         "display": {"shown": 0}},
        {"action": "write_on", "who": "ada", "prop": "board",
         "item": "all"},
        {"action": "deal", "who": "bob", "deck": "deck", "to": "ada",
         "face_up": True},
        {"action": "prop_transition", "prop": "g",
         "display": {"vertices": MS.mask([0, 5]), "cursor": 6}},
        {"action": "demonstrate", "who": "bob", "prop": "g",
         "points": ["v1", "e0"], "mark": True})
    assert _found(good) == [] and _found(good, "warning") == []


@pytest.mark.parametrize("steps, code, word", [
    ([{"action": "write_on", "who": "rex", "prop": "board"}],
     "not-capable", "hands"),
    ([{"action": "write_on", "who": "ada", "prop": "board"},
      {"action": "write_on", "who": "ada", "prop": "board",
       "item": "thm"}], "bad-macro", "already written"),
    ([{"action": "write_on", "who": "ada", "prop": "board",
       "item": "lemma"}], "bad-macro", "has no item"),
    ([{"action": "write_on", "who": "ada", "prop": "chart"}],
     "missing-reference", "chart"),
    ([{"action": "deal", "who": "ada", "deck": "deck", "to": "bob"},
      {"action": "deal", "who": "ada", "deck": "deck", "to": "bob"}],
     "bad-macro", "no card waits"),
    ([{"action": "deal", "who": "ada", "deck": "pack", "to": "bob"}],
     "missing-prop", "pack"),
    ([{"action": "deal", "who": "ada", "deck": "deck", "to": "zed"}],
     "missing-reference", "zed"),
    ([{"action": "demonstrate", "who": "ada", "prop": "g",
       "points": ["v12"], "mark": True}], "bad-macro", "no vertex 12"),
    ([{"action": "prop_transition", "prop": "g",
       "display": {"color": 1}}], "bad-display", "color"),
    ([{"action": "prop_transition", "prop": "board",
       "display": {"shown": "all"}}], "bad-display", "whole number"),
])
def test_the_validator_on_teaching(steps, code, word):
    got = _found(_scene(*steps))
    assert any(c == code and word in m for c, m in got), got


def test_the_gallery_validates():
    assert sorted(CLIPS) == ["action_deal", "action_demonstrate",
                             "action_mark", "action_point_pointer",
                             "action_write_on", "math_props"]
    for clip, path in CLIPS.items():
        rep = validate_file(str(path))
        assert not rep.errors and not rep.warnings, (clip, rep.errors,
                                                     rep.warnings)
        assert tt.golden_path(f"galleries/math/{path.name}").exists()
    text = (GALLERY / "math_props.json").read_text()
    for ptype in ("blackboard", "pointer", "card", "deck", "graph"):
        assert f'"type": "{ptype}"' in text         # every prop is in it


# ── traced ───────────────────────────────────────────────────────────────

def _trace_all(tmp, items):
    procs = {}
    for name, src in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / src.name)
        procs[name] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for name, (work, p) in procs.items():
        log, _ = p.communicate(timeout=3000)
        assert p.returncode == 0, log[-3000:]
        out[name] = (json.loads((work / "out.trace.json").read_text()), log)
    return out


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    return _trace_all(tmp_path_factory.mktemp("c6b2"), CLIPS)


def _blocks(T, bid):
    return [b for b in T["blocks"] if b["id"] == bid]


def _display(T, name):
    return {p["name"]: p["display"] for p in T["prop_states"]}[name]


def _at(rows, frame):
    """The display in force on *frame*."""
    got = rows[0][1]
    for f, d in rows:
        if f <= frame:
            got = d
    return got


def _tip(T, r, name, frame, length=1.2):
    """Where a pointer's tip is on *frame*: half its length from its
    middle, the way it is turned."""
    import test_blender_parity as tbp
    rec = tt.prop_object(T, name)
    cx, cy = r.prop(rec["id"], frame)["box"][:2]
    a = math.radians(tbp.prop_angle(r, rec, frame))
    return (cx + length / 2 * math.cos(a), cy + length / 2 * math.sin(a)), \
        math.degrees(a)


def _built(clip, name, T, r):
    """Prop *name* of a clip, built as the clip declares it and put
    where the trace has it (for its named places)."""
    from pam.props import build_prop
    for step in json.loads(CLIPS[clip].read_text()):
        if step.get("action") == "props":
            spec = dict(step["items"][name])
            mob = build_prop(name, spec.pop("type"), **spec)
            n = int(T["duration"] * 15)
            cx, cy = r.prop(tt.prop_object(T, name)["id"], n)["box"][:2]
            mob.move_to([cx, cy, 0.0])
            return mob
    raise KeyError(name)


def test_traced_clips_record_only_primitives(traced):
    for clip, (T, log) in traced.items():
        assert "skipping" not in log and "Traceback" not in log, clip
        acts = {it["action"] for b in T.get("blocks") or []
                for it in b["items"]}
        assert not acts & set(TM.TEACHING_MACROS + G.GESTURE_MACROS), clip
        assert acts <= PRIMITIVES | {"sequence"}, (clip, acts)


def test_traced_props_go_through_their_states(traced):
    T, _ = traced["math_props"]
    n = int(T["duration"] * 15)
    board = _display(T, "board")
    counts = [d["shown"] for _, d in board]
    assert counts[0] == 0 and max(counts) == 14 and counts[-1] == 0
    up = counts[:counts.index(14) + 1]
    assert up == sorted(up) and set(range(15)) <= set(up)   # every stroke
    for c in ("c1", "c2", "c3", "c4"):
        assert max(d["face"] for _, d in _display(T, c)) == 1
    assert _at(_display(T, "c2"), n)["face"] == 0           # turned back
    assert [d["count"] for _, d in _display(T, "deck")] == [52, 26, 4]
    pete = _at(_display(T, "pete"), n)
    assert pete == {**pete, "vertices": 31, "edges": 31, "cursor": 0}
    assert _at(_display(T, "grid"), n)["vertices"] == MS.mask([0, 4, 8])
    # the pointer turned 50 degrees
    import test_blender_parity as tbp
    rec = tt.prop_object(T, "stick")
    assert tbp.prop_angle(tr.Replay(T), rec, n) == pytest.approx(50.0,
                                                                 abs=0.2)
    # layered props keep their model in the trace, for Blender
    for name, kind in (("board", "blackboard"), ("c1", "card"),
                       ("deck", "deck"), ("pete", "graph")):
        model = tt.prop_object(T, name)["model"]
        assert model["kind"] == "layers" and model["type"] == kind


def test_traced_writing_follows_the_hand(traced):
    """The hand is on each stroke when it appears, and the strokes
    appear in order, one by one."""
    T, _ = traced["action_write_on"]
    r = tr.Replay(T)
    for who, prop, bid, upto in (
            ("small", "board_s", "write_on_small_board_s", [5]),
            ("large", "board_l", "write_on_large_board_l", [5, 9, 12])):
        rows = _display(T, prop)
        blocks = _blocks(T, bid)
        assert len(blocks) == len(upto)
        done = 0
        for b, want in zip(blocks, upto):
            mine = [(f, d["shown"]) for f, d in rows
                    if b["f0"] <= f <= b["f1"] and d["shown"] > done]
            assert [v for _, v in mine] == list(range(done + 1, want + 1))
            cons = {it["params"]["id"]: it for it in b["items"]
                    if it["action"] == "constrain"}
            for f, v in mine:
                c = cons[f"{bid}.s{v - 1}"]
                J = r.joints(who, f)
                gap = math.dist(J["rwrist"], c["params"]["point"])
                assert gap < 0.3, (who, v, gap)
            # most strokes are reached exactly (the rest are a little
            # out of a short arm's reach)
            exact = sum(1 for f, v in mine if math.dist(
                r.joints(who, f)["rwrist"],
                cons[f"{bid}.s{v - 1}"]["params"]["point"]) < 0.01)
            assert exact >= 0.6 * len(mine), (who, exact, len(mine))
            done = want
            # the hand comes down again
            J = r.joints(who, b["f1"])
            assert J["rwrist"][1] < J["rshoulder"][1]
    # small's board is wiped at the end
    assert _display(T, "board_s")[-1][1]["shown"] == 0


def test_traced_pointer_tip_is_on_the_target(traced):
    T, _ = traced["action_point_pointer"]
    r = tr.Replay(T)
    b = _built("action_point_pointer", "board", T, r)
    blocks = _blocks(T, "point_large")
    for blk, place in ((blocks[0], "p"), (blocks[1], "r")):
        f = blk["f0"] + 5 + 3
        tip, _ = _tip(T, r, "stick", f)
        assert math.dist(tip, b.pam_point(place)) < 0.03, (place, tip)
        # arm and stick are in one line from the shoulder
        J = r.joints("large", f)
        a1 = math.atan2(J["rwrist"][1] - J["rshoulder"][1],
                        J["rwrist"][0] - J["rshoulder"][0])
        a2 = math.atan2(tip[1] - J["rwrist"][1], tip[0] - J["rwrist"][0])
        assert abs(math.degrees(a1 - a2)) < 3.0
        # and the stick is back as it was held when the arm is down
        _, ang = _tip(T, r, "stick", blk["f1"])
        assert ang == pytest.approx(0.0, abs=0.5) or abs(ang) == \
            pytest.approx(180.0, abs=0.5)
    # small has the pointer now and aims it at the triangle: out of
    # reach, but the stick is on the line to it
    blk = _blocks(T, "point_small")[0]
    f = blk["f0"] + 5 + 3
    tip, _ = _tip(T, r, "stick", f)
    J = r.joints("small", f)
    target = b.pam_point("tri")
    want = math.atan2(target[1] - J["rwrist"][1], target[0] - J["rwrist"][0])
    got = math.atan2(tip[1] - J["rwrist"][1], tip[0] - J["rwrist"][0])
    assert abs(math.degrees(want - got)) < 2.0
    assert math.dist(tip, target) > 0.3
    # facing the audience with a bare arm, large points with the arm on
    # the board's side
    J = r.joints("large", blocks[2]["f0"] + 8)
    assert J["rshoulder"][0] - J["lshoulder"][0] > 0.5
    assert J["lwrist"][0] < J["lshoulder"][0] - 0.5


def test_traced_cards_are_dealt(traced):
    T, _ = traced["action_deal"]
    r = tr.Replay(T)
    n = int(T["duration"] * 15)
    assert [d["count"] for _, d in _display(T, "deck")] == [3, 2, 1, 0]
    assert [d["count"] for _, d in _display(T, "deck2")] == [2, 1]

    def where(name):
        return r.prop(tt.prop_object(T, name)["id"], n)["box"][:2]

    # the ace is in small's hand, face down; the king in large's, up
    J = r.joints("small", n)
    assert math.dist(where("ace"), J["rwrist"]) < 0.3
    assert _at(_display(T, "ace"), n)["face"] == 0
    J = r.joints("large", n)
    assert math.dist(where("king"), J["rwrist"]) < 0.35
    assert _at(_display(T, "king"), n)["face"] == 1
    # the ten and the seven are on the table, face up, side by side
    for name, x in (("ten", 1.0), ("seven", 1.5)):
        cx, cy = where(name)
        assert cx == pytest.approx(x, abs=0.02)
        assert cy == pytest.approx(-1.69 + 0.21, abs=0.02)
        assert _at(_display(T, name), n)["face"] == 1
    # the queen never left small's deck
    rec = tt.prop_object(T, "queen")
    assert not r.prop(rec["id"], n)["visible"]
    # a card is out of sight until it is dealt
    b = _blocks(T, "deal_large")[1]
    rec = tt.prop_object(T, "ten")
    assert not r.prop(rec["id"], b["f0"])["visible"]
    assert r.prop(rec["id"], b["f1"])["visible"]


def test_traced_demonstration_marks_a_path(traced):
    T, _ = traced["action_demonstrate"]
    r = tr.Replay(T)
    rows = _display(T, "c5")
    marks = [(d["vertices"], d["edges"], d["cursor"]) for _, d in rows]
    assert marks == [(0, 0, 0), (16, 0, 5), (16, 8, 5), (24, 8, 4),
                     (24, 12, 4), (28, 12, 3), (28, 12, 0)]
    # the tip is on each vertex as it is marked
    g = _built("action_demonstrate", "c5", T, r)
    for (f, d), place in zip(rows[1:6], ("v4", "e3", "v3", "e2", "v2")):
        tip, _ = _tip(T, r, "stick", f + 2)
        assert math.dist(tip, g.pam_point(place)) < 0.04, (place, tip)
    # the star is shown and not marked
    assert all(d["vertices"] == 0 for _, d in _display(T, "star"))
    assert len(_blocks(T, "demonstrate_small_star")) == 2


def test_traced_golden_traces_are_the_gallery(traced):
    for clip, (T, _) in traced.items():
        G0 = json.loads(tt.golden_path(
            f"galleries/math/{clip}.json").read_text())
        assert G0["duration"] == pytest.approx(T["duration"], abs=1e-6)


@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_traced_blender_parity_of_the_math_clips(traced, tmp_path, clip):
    """Each clip built with --parity: every joint (0.002) and every
    prop (0.005: where it is, how it is turned, when it shows) against
    the replay; and a layered prop is built layer for layer."""
    import test_blender_build as tb
    if tb._command(tt.golden_path(tt.FIXTURES[0]),
                   tmp_path / "x.blend") is None:
        pytest.skip("Blender is not available")
    from test_c4b2 import _parity
    _parity(traced[clip][0], clip, tmp_path)
