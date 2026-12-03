"""
The ``mark`` step (Phase C6b of pam-characters-wardrobe-props_plan.tex,
pam/teaching_macros.py): a graph marked by lists of vertices and edges,
in place of the sums of 2^k its display holds.

    python -m pytest -k mark        # a few seconds; one test traces
"""
import json
import subprocess
import sys

import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))
from pam import macros as M                            # noqa: E402
from pam import math_shapes as MS                      # noqa: E402
from pam import prop_states as PS                      # noqa: E402
from pam import teaching_macros as TM                  # noqa: E402
from pam.validate import validate_actions, validate_file   # noqa: E402

CLIP = tt.REPO / "galleries" / "math" / "action_mark.json"


def _world(display=None):
    w = PS.World()
    w.declare("g", {"type": "graph", "layout": "cycle", "n": 5,
                    "labels": ["a", "b", "c", "d", "e"],
                    "display": display or {}})
    w.declare("rock", {"type": "rock", "x": 0, "y": -2.6})
    return w


def _mark(step, display=None, stage=None):
    st = stage or M.Stage(world=_world(display))
    blk, problems, after = M.expand({"action": "mark", "prop": "g", **step},
                                    st)
    assert after == {} and blk["_macro"] == "mark"
    assert len(blk["do"]) <= 1
    disp = blk["do"][0]["display"] if blk["do"] else None
    if blk["do"]:
        assert blk["do"][0] == {"action": "prop_transition", "prop": "g",
                                "display": disp}
    return disp, problems


def test_mark_is_one_prop_transition():
    step = {"action": "mark", "prop": "g", "vertices": [0, 2]}
    assert M.is_macro(step) and TM.handles(step)
    assert "mark" in M.MACROS and "mark" in TM.PROP_MACROS
    assert "mark" not in TM.TEACHING_MACROS         # it needs nobody
    assert _mark({"vertices": [0, 2]}) == ({"vertices": 5}, [])


def test_vertices_and_edges_by_number_name_label_and_pair():
    assert _mark({"vertices": [0, "v2", "e"]}) == (
        {"vertices": MS.mask([0, 2, 4])}, [])
    # the edges of a 5-cycle: 0-1, 1-2, 2-3, 3-4, 4-0
    assert _mark({"edges": [0, "e2", [4, 0], ["c", "b"]]}) == (
        {"edges": MS.mask([0, 2, 4, 1])}, [])
    assert _mark({"cursor": "c"}) == ({"cursor": 3}, [])
    assert _mark({"cursor": 0}) == ({"cursor": 1}, [])
    assert _mark({"cursor": None}) == ({"cursor": 0}, [])


def test_a_set_replaces_unless_added_or_removed():
    had = {"vertices": MS.mask([0, 1]), "edges": MS.mask([3]), "cursor": 2}
    # a set that is given replaces; one that is not is left as it is
    assert _mark({"vertices": [4]}, had)[0] == {"vertices": 16}
    assert _mark({"vertices": [4], "add": True}, had)[0] == {
        "vertices": MS.mask([0, 1, 4])}
    assert _mark({"vertices": [0, 3], "remove": True}, had)[0] == {
        "vertices": MS.mask([1])}
    assert _mark({"edges": [0], "add": True}, had)[0] == {
        "edges": MS.mask([0, 3])}
    assert _mark({"clear": True}, had)[0] == {"vertices": 0, "edges": 0,
                                              "cursor": 0}
    # clear, then what the step gives
    assert _mark({"clear": True, "vertices": [2], "cursor": 2}, had)[0] == {
        "vertices": 4, "edges": 0, "cursor": 3}
    assert _mark({"vertices": []}, had)[0] == {"vertices": 0}


def test_marks_of_one_block_add_up():
    """The macros of a timed block are all worked out when it starts; a
    mark that adds still adds to what the marks listed before it
    leave."""
    st = M.Stage(world=_world())
    block = {"action": "parallel", "id": "b", "do": [
        {"action": "mark", "prop": "g", "vertices": [0], "cursor": 0},
        {"action": "mark", "prop": "g", "vertices": [1], "edges": [[0, 1]],
         "add": True, "at": 4},
        {"action": "mark", "prop": "g", "vertices": [2], "edges": [[1, 2]],
         "add": True, "at": 8},
        {"action": "wait", "frames": 12}]}
    assert M.has_macro(block)
    flat, problems, _ = M.flatten_block(block, st)
    assert problems == []
    got = [(s.get("at", 0), s["display"]) for s in flat["do"]
           if s["action"] == "prop_transition"]
    assert got == [(0, {"vertices": 1, "cursor": 1}),
                   (4, {"vertices": 3, "edges": 1}),
                   (8, {"vertices": 7, "edges": 3})]
    # a step on its own starts from the books
    assert _mark({"vertices": [3], "add": True})[0] == {"vertices": 8}


@pytest.mark.parametrize("step, word", [
    ({"vertices": [7]}, "no vertex 7"),
    ({"vertices": ["z"]}, "no vertex 'z'"),
    ({"vertices": 3}, "'vertices' must be a list"),
    ({"edges": [9]}, "no edge 9"),
    ({"edges": [[0, 2]]}, "no edge [0, 2]"),
    ({"edges": ["e5"]}, "no edge 'e5'"),
    ({"cursor": 9}, "no vertex 9"),
    ({"vertices": [0], "add": True, "remove": True}, "cannot both"),
    ({"vertices": [0], "add": "yes"}, "'add' must be true or false"),
    ({"vertices": [0], "who": "ada"}, "does not use 'who'"),
    ({}, "needs 'vertices', 'edges', 'cursor' or 'clear'"),
])
def test_what_a_mark_refuses(step, word):
    _, problems = _mark(step)
    assert any(word in p for p in problems), problems


def test_the_validator_on_marks():
    def found(*steps):
        rep = validate_actions([
            {"action": "props", "items": {
                "g": {"type": "graph", "layout": "petersen"},
                "rock": {"type": "rock", "x": 0, "y": -2.6}}}, *steps])
        return [(f.code, f.message) for f in rep.errors], rep.warnings
    good = found(
        {"action": "mark", "prop": "g", "vertices": [0, 5], "cursor": 5},
        {"action": "mark", "prop": "g", "edges": [[0, 5]], "add": True},
        {"action": "parallel", "id": "b", "do": [
            {"action": "mark", "prop": "g", "vertices": [1], "add": True},
            {"action": "mark", "prop": "g", "clear": True, "at": 6},
            {"action": "wait", "frames": 8}]})
    assert good == ([], [])
    for step, code, word in (
            ({"action": "mark", "prop": "rock", "vertices": [0]},
             "bad-macro", "not a graph"),
            ({"action": "mark", "prop": "h", "vertices": [0]},
             "missing-reference", "'h'"),
            ({"action": "mark", "prop": "g", "vertices": [10]},
             "bad-macro", "no vertex 10"),
            ({"action": "mark", "vertices": [0]}, "bad-macro",
             "needs 'prop'")):
        errors, _ = found(step)
        assert any(c == code and word in m for c, m in errors), (step,
                                                                 errors)


def test_the_clip_marks_what_its_lists_say(tmp_path):
    rep = validate_file(str(CLIP))
    assert not rep.errors and not rep.warnings
    assert tt.golden_path("galleries/math/action_mark.json").exists()
    env = tt._env()
    env["PAM_SCRIPT"] = str(CLIP)
    proc = subprocess.run([sys.executable, str(tt.REPO / "pam_trace.py"),
                           str(tmp_path / "out.json")], cwd=tmp_path,
                          env=env, capture_output=True, text=True)
    assert proc.returncode == 0, (proc.stdout + proc.stderr)[-2000:]
    T = json.loads((tmp_path / "out.json").read_text())
    acts = {it["action"] for b in T["blocks"] for it in b["items"]}
    assert acts <= {"prop_transition", "wait"}      # only primitives
    rows = {p["name"]: [(d["vertices"], d["edges"], d["cursor"])
                        for _, d in p["display"]] for p in T["prop_states"]}
    outer = MS.mask(range(5))
    assert rows["pete"] == [
        (0, 0, 0), (1, 0, 1), (3, 1, 2), (7, 3, 3), (15, 7, 4),
        (outer, outer, 5),                      # round the outside
        (outer, MS.mask(range(10)), 0),         # the spokes added
        (0, MS.mask(range(10)), 0),             # the outer vertices off
        (0, 0, 0)]                              # cleared
    # the triangle, by its labels: a and c and the edge between them,
    # then b and its two edges
    assert rows["tri"] == [(0, 0, 0), (MS.mask([0, 2]), MS.mask([2]), 1),
                           (MS.mask([1]), MS.mask([0, 1]), 2)]
    # four frames between the marks of the block
    frames = [f for f, _ in next(p for p in T["prop_states"]
                                 if p["name"] == "pete")["display"]]
    assert [b - a for a, b in zip(frames[1:5], frames[2:6])] == [4] * 4
