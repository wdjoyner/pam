"""
Phase C5b: the sea creatures.  The three families and their builds
(library/builds/sea.json, pam/sea_shapes.py, pam/sea.py), the swim wave
and the body step, FABRIK (pam/constraints.py), swim_to, jet_to,
crawl_to and breathe (pam/sea_macros.py), the underwater set
(pam/props_sea.py), a quadruped build that turns round, the four clips
of the sea gallery, and test film 3 (projects/quarantine-dogs).

The first tests need no renderer.  The traced ones record the four
clips with the frame probe (in parallel) and the film; the Blender ones
need bpy or a blender program.
"""
import hashlib
import json
import math
import shutil
import subprocess
import sys

import numpy as np
import pytest

import trace_tools as tt

pytest.importorskip("manim")

import fountain2pam as f2p                             # noqa: E402
import trace_replay as tr                              # noqa: E402
import trace2blender as t2b                            # noqa: E402
from pam import constraints as C                       # noqa: E402
from pam import face as F                              # noqa: E402
from pam import macros as M                            # noqa: E402
from pam import prop_states as PS                      # noqa: E402
from pam import rigs                                   # noqa: E402
from pam import sea_macros as SM                       # noqa: E402
from pam import sea_shapes as S                        # noqa: E402
from pam.figure import DogGraph, HumanGraph            # noqa: E402
from pam.props import build_prop                       # noqa: E402
from pam.quadruped import QuadrupedGraph               # noqa: E402
from pam.sea import (ClamGraph, OctopusGraph, SeaGraph,  # noqa: E402
                     SwimmerGraph, make_sea)
from pam.validate import validate_actions, validate_file   # noqa: E402

GALLERY = tt.REPO / "galleries" / "sea"
CLIPS = {p.stem: p for p in sorted(GALLERY.glob("sea_*.json"))}
PROJECT = tt.REPO / "projects" / "quarantine-dogs"
BUILDS = {n: S.family_of(n) for n in S.builds()}
PRIMITIVES = {"morph", "body", "face", "prop_transition", "say"}


# ── builds, poses, parts ─────────────────────────────────────────────────

def test_every_sea_build_is_complete():
    assert set(BUILDS) == {"dogshark", "fish", "dolphin", "clam", "octopus"}
    assert sorted(set(BUILDS.values())) == ["clam", "octopus", "swimmer"]
    for n, fam in BUILDS.items():
        B = S.build(n)
        assert B["name"] == n and B["length"] > 0
        assert B["standing"] in S.POSES[fam]
        for pose in S.pose_names(fam):
            P = S.pose(B, pose)
            assert set(P) == set(S.JOINTS[fam]), (n, pose)
            L = S.pose(B, pose, "left")
            for j in P:         # a left-facing pose is the mirror image
                assert L[j][0] == pytest.approx(-P[j][0])
                assert L[j][1] == pytest.approx(P[j][1])
    assert S.build("donkey") is None and S.family_of("poodle") is None


def test_scale_means_life_size():
    """A cast scale of 1 is life size beside a person at scale 1: the
    build's length in stage units."""
    for n, fam in BUILDS.items():
        g = make_sea(fam, build=n, scale=0.5)
        assert g.size == pytest.approx(0.5 * S.build(n)["length"]
                                       / S.POSE_LENGTH[fam])
    d = SwimmerGraph("dogshark", scale=0.5)
    J = {j: d.dots[j].get_center() for j in ("snout", "tail")}
    assert math.dist(J["snout"][:2], J["tail"][:2]) == pytest.approx(
        0.5 * 4.2, rel=0.03)      # (a little less: the upright curl)


def test_a_swimmer_floats_and_the_others_stand_on_the_floor():
    for n, fam in BUILDS.items():
        g = make_sea(fam, build=n, offset=[1.0, 2.0, 0], scale=0.4)
        ys = [float(d.get_center()[1]) for d in g.dots.values()]
        if fam == "swimmer":
            assert min(ys) < 2.0 < max(ys)      # about its middle
        else:
            assert min(ys) == pytest.approx(2.0, abs=0.35 * g.size)
            assert min(ys) >= 2.0 - 1e-6
        assert rigs.rig_name_for(g) == fam
        assert isinstance(g, SeaGraph) and isinstance(g, DogGraph)


def test_the_parts_of_each_family():
    d = SwimmerGraph("dogshark")
    parts, A = d._parts_now()
    names = {p["name"] for p in parts}
    assert {"body", "belly", "tail_fin", "dorsal", "fin_near", "fin_far",
            "mouth", "teeth_upper", "eye_near", "gill_0"} <= names
    assert "blowhole" in {p["name"] for p in
                          SwimmerGraph("dolphin")._parts_now()[0]}
    assert "teeth_upper" not in {p["name"] for p in
                                 SwimmerGraph("fish")._parts_now()[0]}
    assert {f"spine_{i}" for i in range(8)} <= set(A)
    c = ClamGraph()
    assert {"shell_lower", "shell_upper", "inside", "eye_near",
            "eye_far"} <= {p["name"] for p in c._parts_now()[0]}
    o = OctopusGraph()
    parts, A = o._parts_now()
    assert {f"arm_{i}" for i in range(1, 9)} <= {p["name"] for p in parts}
    assert len([a for a in A if a.startswith("a") and "_" in a
                and a[1].isdigit()]) == 48
    # near arms are drawn over far ones, and the body over both
    z = {p["name"]: p["z"] for p in parts}
    assert z["arm_6"] < z["arm_2"] < z["body"]
    # the skeleton never shows: no dot has ink, no line a stroke
    for g in (d, c, o):
        assert all(float(m.get_fill_opacity()) == 0 for m in
                   g.dots.values())
        assert all(float(m.get_stroke_width()) == 0 for m in
                   g.lines.values())


def test_the_swim_wave_runs_down_the_spine():
    B = S.build("dogshark")
    d = SwimmerGraph("dogshark", pose="swim")
    d.wave, d.phase = 1.0, 0.7
    A = d._parts_now()[1]
    off = [math.dist(A[f"spine_{i}"], d.dots[j].get_center()[:2])
           for i, j in enumerate(S.SPINE)]
    assert off[0] == off[1] == 0.0          # the head holds still
    assert max(off) == pytest.approx(max(off[5:]))   # the tail swings most
    assert 0.02 < max(off) <= 1.0 * B["wave"]["amp"] * 1.01
    # the wave travels: a quarter of a cycle later the same joint is
    # somewhere else, and the joints themselves have not moved
    before = {j: d.dots[j].get_center().copy() for j in d.dots}
    d.phase += math.pi / 2
    A2 = d._parts_now()[1]
    assert math.dist(A["spine_6"], A2["spine_6"]) > 0.01
    assert all(np.allclose(before[j], d.dots[j].get_center())
               for j in d.dots)
    d.wave = 0.0
    A0 = d._parts_now()[1]
    assert all(math.dist(A0[f"spine_{i}"], d.dots[j].get_center()[:2])
               < 1e-9 for i, j in enumerate(S.SPINE))
    # the mouth and the fin are sockets measured on the drawn parts
    assert d.pam_socket_xy("mouth") == pytest.approx(tuple(A0["mouth"]))
    assert rigs.socket_xy(d, "fin") == pytest.approx(
        tuple(A0["fin_near_tip"]))


def test_the_clam_opens_on_its_hinge():
    c = ClamGraph(offset=[0, 0, 0], facing="right")
    B = c.sea_spec
    c.mouth_open = 0.0
    A0 = c._parts_now()[1]
    c.mouth_open = 1.0
    A1 = c._parts_now()[1]
    assert A0["_sizes"]["gap"] < 0.01 < A1["_sizes"]["gap"]
    assert tuple(A0["hinge"]) == tuple(A1["hinge"])
    # the upper lip has turned about the hinge by the build's angle
    v0, v1 = A0["lip_upper"] - A0["hinge"], A1["lip_upper"] - A1["hinge"]
    ang = math.degrees(math.atan2(v1[1], v1[0]) - math.atan2(v0[1], v0[0]))
    assert ang == pytest.approx(B["shell"]["open"], abs=0.5)
    assert np.linalg.norm(v0) == pytest.approx(np.linalg.norm(v1))
    # a clam facing left opens toward the left
    left = ClamGraph(offset=[0, 0, 0], facing="left")
    left.mouth_open = 1.0
    AL = left._parts_now()[1]
    assert AL["lip_upper"][0] == pytest.approx(-A1["lip_upper"][0])
    assert AL["lip_upper"][1] == pytest.approx(A1["lip_upper"][1])
    # its eyes peek out only when it is open; 'inside' is between the
    # shells, 'top' on the upper one
    assert A0["_sizes"]["eye_white"] < 0.001 < A1["_sizes"]["eye_white"]
    assert A1["lip_lower"][1] < A1["inside"][1] < A1["lip_upper"][1]
    assert A1["top"][1] > A0["top"][1]
    assert {"inside", "top", "mouth"} <= set(rigs.sockets(rigs.load("clam")))


# ── FABRIK ───────────────────────────────────────────────────────────────

def _lengths(pts):
    return [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def test_fabrik_reaches_a_point_and_keeps_its_bones():
    chain = [(0.0, 0.0), (0.2, 0.0), (0.4, 0.0), (0.6, 0.0), (0.8, 0.0),
             (1.0, 0.0)]
    for target in ((0.5, 0.6), (-0.3, 0.4), (0.1, -0.7), (0.9, 0.2)):
        pts, short = C.solve_fabrik(chain, target)
        assert short == 0.0
        assert pts[0] == (0.0, 0.0)                     # the root stays
        assert math.dist(pts[-1], target) < 1e-3
        assert _lengths(pts) == pytest.approx([0.2] * 5, abs=1e-6)
        # the same input gives the same limb
        assert C.solve_fabrik(chain, target)[0] == pts
        # a limb already on its target is left as it is
        again, _ = C.solve_fabrik(pts, target)
        assert max(math.dist(a, b) for a, b in zip(again, pts)) < 1e-3


def test_fabrik_out_of_reach_straightens_and_stops_short():
    chain = [(1.0, 1.0), (1.0, 1.3), (1.2, 1.5), (1.5, 1.5)]
    L = _lengths(chain)
    pts, short = C.solve_fabrik(chain, (5.0, 1.0))
    assert short == pytest.approx(4.0 - sum(L))
    assert [p[1] for p in pts] == pytest.approx([1.0] * 4)
    assert _lengths(pts) == pytest.approx(L)
    # bones of different lengths, given
    pts, short = C.solve_fabrik(chain, (1.3, 1.2), lengths=[0.4, 0.2, 0.1])
    assert short == 0.0
    assert _lengths(pts) == pytest.approx([0.4, 0.2, 0.1], abs=1e-6)


def test_an_octopus_arm_is_a_limb_the_solver_moves():
    rig = rigs.load("octopus")
    many = rigs.fabrik_chains(rig)
    assert len(many) == 8 and many["a4_5"] == tuple(
        f"a4_{j}" for j in range(6))
    assert rigs.two_bone_chains(rig) == {}
    o = OctopusGraph(offset=[0, 0, 0], scale=0.6)
    before = {j: o.dots[j].get_center()[:2].copy() for j in o.dots}
    root = before["a4_0"]
    target = (float(root[0]) + 0.5, float(root[1]) + 0.35)
    c = C.JointToPoint("reach", "octo", o, "a4_5", target)
    assert c.joints == many["a4_5"]
    c.start(0)
    placed = c.apply(0)
    tip = o.dots["a4_5"].get_center()[:2]
    assert math.dist(tip, target) < 1e-3 and c.shortfall == 0.0
    assert set(placed) == set(many["a4_5"])
    after = [o.dots[j].get_center()[:2] for j in many["a4_5"]]
    assert _lengths(after) == pytest.approx(
        _lengths([before[j] for j in many["a4_5"]]), abs=1e-6)
    # nothing else moved, and no line of the skeleton came to show
    assert all(np.allclose(before[j], o.dots[j].get_center()[:2])
               for j in o.dots if not j.startswith("a4_") or j == "a4_0")
    assert all(float(m.get_stroke_width()) == 0 for m in o.lines.values())
    with pytest.raises(ValueError, match="does not end a two-bone limb"):
        C.JointToPoint("x", "octo", o, "head", (0, 0))
    # a person's and a dog's limbs are still two-bone limbs
    h = C.JointToPoint("h", "bob", HumanGraph(), "rwrist", (1.0, 1.0))
    assert h.chain is None and len(h.joints) == 3


# ── the face and the body state ──────────────────────────────────────────

def test_the_new_families_have_the_face():
    for g in (SwimmerGraph("dogshark"), ClamGraph(), OctopusGraph()):
        f = F.get_face(g)
        assert f["mouth_open"] == 0.0 and f["blink"] == 0.0 \
            and f["look"] == [0.0, 0.0]
        assert not F.has_ears(g) and F.has_body(g) and F.can_turn(g)
        F.set_face(g, {"mouth_open": 0.7, "blink": 0.4, "look": [0.5, -1]})
        assert g.face_state()["mouth_open"] == 0.7
        assert g.face_state()["look"] == [0.5, -1.0]
        with pytest.raises(ValueError, match="no ears"):
            F.target(g, {"ears": "up"})
        assert g.talk                       # it talks unless told not to
    assert F.has_ears(QuadrupedGraph()) and not F.has_body(QuadrupedGraph())
    assert not F.has_body(HumanGraph()) and not F.can_turn(HumanGraph())


def test_the_body_step():
    d = SwimmerGraph("dogshark")
    assert d.wave == S.build("dogshark")["wave"]["idle"]
    want = F.body_target(d, {"wave": 1.0, "rate": 2.0})
    mid = F.blend(d, F.get_face(d), want, 0.5)
    assert mid["wave"] == pytest.approx((d.wave + 1.0) / 2)
    F.set_face(d, want)
    assert (d.wave, d.rate) == (1.0, 2.0)
    o = OctopusGraph()
    F.set_face(o, F.body_target(o, {"squeeze": 1.0}))
    w0 = OctopusGraph()._parts_now()[1]["_sizes"]["mantle"]
    assert o._parts_now()[1]["_sizes"]["mantle"] < 0.7 * w0
    for step, msg in (({}, "needs at least one"),
                      ({"wave": 3}, "'wave' must be a number from 0"),
                      ({"rate": "fast"}, "'rate' must be"),
                      ({"squeeze": -1}, "'squeeze' must be"),
                      ({"facing": "up"}, "'facing' must be left or right")):
        assert any(msg in p for p in F.body_problems(step)), step
    with pytest.raises(ValueError, match="no body state"):
        F.body_target(HumanGraph(), {"wave": 1.0})
    with pytest.raises(ValueError, match="no body state"):
        F.body_target(QuadrupedGraph(), {"wave": 1.0})


@pytest.mark.parametrize("make", [
    lambda: SwimmerGraph("dogshark", offset=[1, 0, 0], facing="left"),
    lambda: ClamGraph(offset=[1, 0, 0], facing="left"),
    lambda: OctopusGraph(offset=[1, 0, 0], facing="left"),
    lambda: QuadrupedGraph("retriever", offset=[1, 0, 0], facing="left"),
])
def test_turning_round_mirrors_the_pose(make):
    g = make()
    before = {j: g.dots[j].get_center()[:2].copy() for j in g.dots}
    F.set_face(g, F.body_target(g, {"facing": "right"}))
    assert g.facing == "right" and g.sign == 1.0
    flip = {"fl": "fr", "fr": "fl", "rl": "rr", "rr": "rl"}
    for j, p in before.items():
        q = g.dots[j].get_center()[:2]
        if isinstance(g, QuadrupedGraph) and j[:2] in flip:
            continue            # (near and far legs change places)
        assert q[0] - 1.0 == pytest.approx(-(p[0] - 1.0), abs=1e-6), j
        assert q[1] == pytest.approx(p[1], abs=1e-6), j
    if isinstance(g, QuadrupedGraph):
        # it trots, and stands, the new way from here on
        from pam.poses import DOG_TROT_CYCLE
        assert g._trot_cycle is DOG_TROT_CYCLE
        assert g.dots["head"].get_center()[0] > g.dots["tail"].get_center()[0]
    F.set_face(g, {"facing": "right"})      # already there: nothing moves
    assert g.facing == "right"


# ── the validator ────────────────────────────────────────────────────────

def _scene(*steps, **cast):
    chars = {"douglas": {"figure_type": "swimmer", "build": "dogshark",
                         "scale": 0.4, "offset": [2, 0, 0]},
             "clam": {"figure_type": "clam", "offset": [0, -2.6, 0]},
             "octo": {"figure_type": "octopus", "offset": [-2, -2.6, 0]},
             "rex": {"figure_type": "dog", "offset": [-4, -1.95, 0]},
             "bob": {"figure_type": "human", "offset": [4, 0, 0]}}
    chars.update(cast)
    return [{"action": "cast", "characters": chars},
            {"action": "props", "items": {
                "breath": {"type": "bubbles", "x": 0, "y": 0},
                "rock": {"type": "rock", "x": 1, "y": -2.6},
                "fish": {"type": "school", "x": 0, "y": 1}}},
            *({"action": "fade_in", "who": w} for w in chars), *steps]


def _found(actions, level="error"):
    rep = validate_actions(actions)
    rows = rep.errors if level == "error" else rep.warnings
    return [(f.code, f.message) for f in rows]


def test_the_sea_steps_validate():
    good = _scene(
        {"action": "swim_to", "who": "douglas", "x": -1.0, "y": 0.5},
        {"action": "swim_to", "who": "octo", "y": 1.0},
        {"action": "jet_to", "who": "octo", "x": 3.0},
        {"action": "crawl_to", "who": "octo", "x": -1.0},
        {"action": "breathe", "who": "douglas", "prop": "breath"},
        {"action": "bark", "who": "douglas", "text": "WOOF!"},
        {"action": "growl", "who": "douglas"},
        {"action": "body", "who": "douglas", "wave": 1.0, "rate": 2,
         "frames": 3},
        {"action": "body", "who": "octo", "squeeze": 1.0},
        {"action": "morph", "who": "douglas", "pose": "upright_fin_up",
         "frames": 4},
        {"action": "face", "who": "clam", "mouth_open": 1.0, "frames": 3},
        {"action": "parallel", "do": [
            {"action": "constrain", "id": "c", "type": "joint_to_prop",
             "who": "octo", "joint": "a4_5", "prop": "rock"},
            {"action": "body", "who": "douglas", "facing": "right",
             "at": 2},
            {"action": "prop_transition", "prop": "fish", "at": 3,
             "display": {"scatter": 2}},
            {"action": "wait", "frames": 6}]},
        {"action": "prop_transition", "prop": "rock",
         "attached": {"to": "clam", "socket": "inside"}})
    assert _found(good) == []


@pytest.mark.parametrize("step, code", [
    ({"action": "swim_to", "who": "rex", "x": 1}, "not-capable"),
    ({"action": "swim_to", "who": "clam", "x": 1}, "not-capable"),
    ({"action": "jet_to", "who": "douglas", "x": 1}, "not-capable"),
    ({"action": "crawl_to", "who": "bob", "x": 1}, "not-capable"),
    ({"action": "breathe", "who": "octo", "prop": "breath"}, "not-capable"),
    ({"action": "body", "who": "bob", "wave": 1}, "not-capable"),
    ({"action": "body", "who": "douglas", "wave": 9}, "bad-body"),
    ({"action": "body", "who": "douglas"}, "bad-body"),
    ({"action": "morph", "who": "douglas", "pose": "dog_sitting"},
     "unknown-pose"),
    ({"action": "morph", "who": "clam", "pose": "swim"}, "unknown-pose"),
    ({"action": "swim_to", "who": "douglas"}, "bad-macro"),
    ({"action": "swim_to", "who": "douglas", "x": 1, "pose": "jet"},
     "bad-macro"),
    ({"action": "breathe", "who": "douglas"}, "bad-macro"),
    ({"action": "prop_transition", "prop": "rock",
      "attached": {"to": "clam", "socket": "arm_1"}}, "unknown-socket"),
])
def test_the_validator_on_sea_steps(step, code):
    assert code in [c for c, _ in _found(_scene(step))], _found(
        _scene(step))


@pytest.mark.parametrize("spec, code", [
    ({"figure_type": "swimmer", "build": "donkey"}, "unknown-build"),
    ({"figure_type": "clam", "build": "fish"}, "unknown-build"),
    ({"figure_type": "swimmer", "build": "fish", "ears": "up"},
     "bad-behavior"),
    ({"figure_type": "octopus", "scale": -1}, "bad-scale"),
    ({"figure_type": "swimmer", "build": "fish", "talk": "yes"},
     "bad-behavior"),
    ({"figure_type": "swimmer", "build": "fish", "pose": "standing_side"},
     "unknown-pose"),
])
def test_the_validator_on_sea_casts(spec, code):
    assert code in [c for c, _ in _found(_scene(zed=spec))]


def test_a_constraint_on_a_joint_that_ends_no_limb():
    bad = _found(_scene({"action": "parallel", "do": [
        {"action": "constrain", "id": "c", "type": "joint_to_prop",
         "who": "octo", "joint": "a4_3", "prop": "rock"},
        {"action": "wait", "frames": 2}]}))
    assert [c for c, _ in bad] == ["invalid-joint"] and "a4_5" in bad[0][1]


def test_the_gallery_validates():
    assert len(CLIPS) == 4
    for name, path in CLIPS.items():
        rep = validate_file(str(path))
        assert rep.errors == [] and rep.warnings == [], (
            name, [f.format() for f in rep.findings])


# ── macros ───────────────────────────────────────────────────────────────

def _world():
    w = PS.World()
    for n, r in (("douglas", "swimmer"), ("octo", "octopus"),
                 ("clam", "clam"), ("rex", "dog"), ("bob", "human")):
        w.rigs[n] = r
        w.characters.add(n)
    return w


@pytest.mark.parametrize("step", [
    {"action": "swim_to", "who": "douglas", "x": 2.0, "y": 1.0},
    {"action": "swim_to", "who": "octo", "x": 2.0},
    {"action": "jet_to", "who": "octo", "x": -3.0, "y": 0.5},
    {"action": "crawl_to", "who": "octo", "x": 2.0, "frames_go": 20},
    {"action": "breathe", "who": "douglas", "prop": "breath", "puffs": 5},
    {"action": "bark", "who": "douglas", "count": 2, "text": "WOOF!"},
    {"action": "growl", "who": "douglas"},
])
def test_each_sea_macro_is_a_timed_block_of_primitives(step):
    st = M.Stage(world=_world())
    assert M.is_macro(step) and SM.handles(step, st)
    block, problems, after = M.expand(step, st)
    assert problems == [] and after == {}
    assert block["action"] == "parallel" and block["_macro"] == \
        step["action"]
    assert {s["action"] for s in block["do"]} <= PRIMITIVES
    assert all(s.get("who", "douglas") in ("douglas", "octo")
               for s in block["do"])


def test_a_dog_still_barks_as_a_dog():
    st = M.Stage(world=_world())
    assert not SM.handles({"action": "bark", "who": "rex"}, st)
    block, problems, _ = M.expand({"action": "bark", "who": "rex"}, st)
    assert problems == []
    assert any(s.get("pose") == "dog_bark" for s in block["do"])


def test_the_macros_measure_the_stage():
    """With live figures: a swim the other way turns the swimmer round
    first; a jet leads with the mantle; a crawl steps by turns; breathe
    puts the bubbles at the mouth."""
    d = SwimmerGraph("dogshark", offset=[3, 0, 0], facing="left",
                     scale=0.4)
    o = OctopusGraph(offset=[0, -2.6, 0], facing="right", scale=0.5)
    bub = build_prop("breath", type="bubbles", x=0, y=-5)
    st = M.Stage(get_fig={"douglas": d, "octo": o}.get,
                 get_prop={"breath": bub}.get)
    b, p, _ = M.expand({"action": "swim_to", "who": "douglas", "x": 5.0},
                       st)
    assert p == []
    acts = [(s["action"], s.get("at", 0)) for s in b["do"]]
    turn = [s for s in b["do"] if s.get("facing")][0]
    assert turn["facing"] == "right" and turn["at"] == 3
    glide = [s for s in b["do"] if s.get("dx")][0]
    assert glide["dx"] == pytest.approx(2.0) and glide["pose"] == "swim"
    assert glide["at"] == 3 and ("body", 3) in acts
    assert b["do"][-1]["pose"] == "upright"     # the pose it was in
    b, p, _ = M.expand({"action": "swim_to", "who": "douglas", "x": 1.0},
                       st)
    assert not [s for s in b["do"] if s.get("facing")]
    b, _, _ = M.expand({"action": "jet_to", "who": "octo", "x": -3.0}, st)
    assert {s["pose"] for s in b["do"] if s.get("dx")} == {"jet"}
    b, _, _ = M.expand({"action": "jet_to", "who": "octo", "x": 3.0}, st)
    assert {s["pose"] for s in b["do"] if s.get("dx")} == {"jet_fwd"}
    b, _, _ = M.expand({"action": "crawl_to", "who": "octo", "x": 1.4},
                       st)
    steps = [s for s in b["do"] if s.get("dx")]
    assert [s["pose"] for s in steps][:4] == ["crawl_a", "crawl_b",
                                             "crawl_a", "crawl_b"]
    assert sum(s["dx"] for s in steps) == pytest.approx(1.4, abs=1e-3)
    b, p, _ = M.expand({"action": "breathe", "who": "douglas",
                        "prop": "breath"}, st)
    assert p == []
    put = [s for s in b["do"] if s.get("attached")][0]
    mouth = SM.socket_in_pose(d, "mouth", "upright_breath")
    assert (put["attached"]["x"], put["attached"]["y"]) == pytest.approx(
        mouth, abs=1e-3)
    puffs = [s["display"]["puff"] for s in b["do"]
             if s["action"] == "prop_transition" and "attached" not in s]
    assert puffs == list(range(1, bub.pam_puffs + 2))
    b, p, _ = M.expand({"action": "breathe", "who": "douglas",
                        "prop": "octo"}, M.Stage(
                            get_fig={"douglas": d}.get,
                            get_prop={"octo": o.group}.get))
    assert any("not a bubbles prop" in m for m in p)


# ── the underwater set ───────────────────────────────────────────────────

def test_a_school_scatters_and_bubbles_rise():
    from pam import props_layers as L
    sch = build_prop("fish", type="school", x=1.0, y=0.5, count=7)
    assert sch.pam_model["type"] == "school" and sch.pam_model["count"] == 7
    layers = sch.pam_model["layers"]
    assert len(layers) == 21
    for scatter, shown in ((0, 7), (1, 7), (2, 7), (3, 0)):
        on = [ly["name"] for ly in layers
              if L.rule_on(ly["rule"], {"scatter": scatter})]
        assert len(on) == shown
        assert all(n.endswith(f"_{scatter}") for n in on)
    box0 = (sch.width, sch.height)
    sch.pam_draw_display(None, {"scatter": 2})
    assert (sch.width, sch.height) == box0      # the prop keeps its size
    with pytest.raises(ValueError, match="not a swimmer build"):
        build_prop("x", type="school", build="clam")
    bub = build_prop("breath", type="bubbles", x=0, y=0, count=5, steps=6)
    layers = bub.pam_model["layers"]
    assert len(layers) == 30
    assert not [ly for ly in layers if L.rule_on(ly["rule"], {"puff": 0})]
    seen = set()
    for puff in range(1, bub.pam_puffs + 2):
        on = [ly["name"] for ly in layers
              if L.rule_on(ly["rule"], {"puff": puff})]
        assert len(on) <= 5
        seen |= set(on)
    assert len(seen) == 30                       # every place, once
    assert not [ly for ly in layers
                if L.rule_on(ly["rule"], {"puff": bub.pam_puffs + 1})]
    assert PS.TYPE_MACHINE["school"] == "school"
    assert PS.MACHINES["bubbles"]["display"] == {"puff": 0}
    for t in ("water", "seabed", "seaweed", "wetsuit", "lens_bubble"):
        assert build_prop(t, type=t).pam_type == t


# ── Fountain ─────────────────────────────────────────────────────────────

def test_fountain_knows_the_sea_types_and_two_word_names(tmp_path):
    src = tmp_path / "s.fountain"
    src.write_text("""Title: t

[[ CHARACTER: name=douglas type=swimmer build=dogshark scale=0.40 label=Douglas ]]
[[ CHARACTER: name=mr_mio type=cat build=siamese scale=0.70 label=Mr. Mio ]]

INT. SEA - DAY

DOUGLAS
Hello, sir.

MR. MIO (V.O.)
Can you see me?

MR. MIO
Good morning.
""")
    out = tmp_path / "s.json"
    proc = subprocess.run([sys.executable, str(tt.REPO / "fountain2pam.py"),
                           str(src), "-o", str(out)], cwd=tmp_path,
                          capture_output=True, text=True, env=tt._env())
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    acts = json.loads(out.read_text())
    cast = [a for a in acts if a.get("action") == "cast"][0]["characters"]
    assert cast["douglas"]["figure_type"] == "swimmer"
    assert cast["douglas"]["build"] == "dogshark"
    assert cast["douglas"]["scale"] == 0.4 and "pose" not in cast["douglas"]
    assert cast["mr_mio"]["figure_type"] == "cat"
    says = [(a["who"], a["text"]) for a in acts if a.get("action") == "say"]
    assert says == [("douglas", "Hello, sir."),
                    ("mr_mio", "Can you see me?"),
                    ("mr_mio", "Good morning.")]
    # the voice-over does not bring him on stage; his own line does
    order = [(a["action"], a.get("who")) for a in acts
             if a.get("action") in ("say", "fade_in")]
    assert order.index(("fade_in", "mr_mio")) > order.index(
        ("say", "mr_mio"))
    assert f2p._sea_locomotion(
        [{"action": "walk_to", "who": "d", "x": 1},
         {"action": "run_to", "who": "o", "x": 2},
         {"action": "walk_to", "who": "c", "x": 3}],
        {"d": "swimmer", "o": "octopus", "c": "clam"}) == [
            {"action": "swim_to", "who": "d", "x": 1},
            {"action": "crawl_to", "who": "o", "x": 2}]


# ── the project ──────────────────────────────────────────────────────────

def test_the_project_is_compiled_and_up_to_date():
    """The completion test, first half: the scene file is what the
    screenplay and the cue file compile to, every beat has its cue and
    every cue its beat, and the scene validates with no error."""
    proc = subprocess.run([sys.executable, "fountain2pam.py", "--project",
                           str(PROJECT), "--check"], cwd=tt.REPO,
                          capture_output=True, text=True, env=tt._env())
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    assert "0 orphaned, 0 beat(s) without a cue" in proc.stdout
    side = (PROJECT / "pam_sidecar.json").read_text()
    rep = validate_file(str(PROJECT / "scene1.json"))
    assert rep.errors == [], [f.format() for f in rep.errors]
    assert (PROJECT / "pam_sidecar.json").read_text() == side


def test_the_script_copy_is_recorded():
    pj = json.loads((PROJECT / "project.json").read_text())
    src = PROJECT / pj["source"]["file"]
    assert hashlib.sha256(src.read_bytes()).hexdigest() == \
        pj["source"]["copy_of"]["sha256"]
    assert len(pj["source"]["copy_of"]["commit"]) == 40


def test_the_script_keeps_every_line_of_dialogue_and_action():
    """The notes added for PAM (CHARACTER, CAMERA, beat) are whole lines
    of their own: with them taken out, nothing but blank lines is left
    over, so no line of dialogue or action was touched."""
    lines = (PROJECT / "source" / "script.fountain").read_text().split("\n")
    notes = [ln for ln in lines if ln.startswith("[[")]
    assert all(ln.endswith("]]") and ln.count("[[") == 1 for ln in notes)
    assert {ln.split(":")[0].strip("[ ") for ln in notes} == {
        "CHARACTER", "CAMERA", "beat"}
    assert not [ln for ln in lines if "[[" in ln and not ln.startswith("[[")]
    assert len([ln for ln in notes if "CHARACTER" in ln]) == 5


def test_props_behind_the_figures_have_a_negative_depth():
    """Backdrops, walls, water, the seabed, rocks, furniture: whatever a
    figure stands in front of is behind it in depth, so it never draws
    over anyone."""
    cues = json.loads((PROJECT / "cues" / "animation_cues.json").read_text())
    behind = ("backdrop", "water", "seabed", "seaweed", "school", "hill",
              "sign", "desk", "chair")
    n = 0

    def walk(x):
        nonlocal n
        if isinstance(x, dict):
            if x.get("action") == "props":
                for name, item in x["items"].items():
                    if item.get("type") in behind or name == "sea_rock":
                        assert item.get("depth", 0) < 0, name
                        n += 1
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(cues)
    assert n >= 20


# ── traced: the gallery ──────────────────────────────────────────────────

def _trace_all(tmp, items, frames=False):
    procs = {}
    for name, (src, extra) in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        for e in extra:
            shutil.copy(e, work / e.name)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / src.name)
        if frames:
            env["PAM_TRACE_FRAMES"] = str(work / "frames.json")
        procs[name] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for name, (work, p) in procs.items():
        log, _ = p.communicate(timeout=6000)
        assert p.returncode == 0, log[-3000:]
        fr = json.loads((work / "frames.json").read_text()) if frames \
            else None
        out[name] = (json.loads((work / "out.trace.json").read_text()), log,
                     fr)
    return out


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    return _trace_all(tmp_path_factory.mktemp("c5b"),
                      {k: (v, ()) for k, v in CLIPS.items()}, frames=True)


def _n(T):
    return int(math.floor(T["duration"] * 15 + 0.5))


def _talk_frames(T, who):
    rows = T["faces"][who]
    out = set()
    for i, (f, row) in enumerate(rows):
        f1 = rows[i + 1][0] if i + 1 < len(rows) else f + 1
        if row["mouth_open"] > 0.05:
            out |= set(range(f, f1))
    return out


def _block(T, bid):
    return [b for b in T["blocks"] if b["id"] == bid][0]


def test_the_clips_record_only_primitives(traced):
    for clip, (T, log, _) in traced.items():
        assert "skipping" not in log, clip
        acts = {it["action"] for b in T.get("blocks") or []
                for it in b["items"]}
        assert not acts & set(SM.SEA_MACROS + SM.VOICE_MACROS), clip
        for who, info in T["cast"].items():
            assert info["animal"]["family"] in S.FAMILIES
            assert info["animal"]["spec"]["name"] in BUILDS
            assert T["faces"][who][0][1]["facing"] in ("left", "right")


def test_the_shark_swims(traced):
    """Clip 1.  The wave idles while he floats, rises for the swim and
    settles; it moves on by the same amount on every frame, also across
    plays, so a reader finds the phase of any frame from the last row;
    he turns round to swim the other way; the tail swings and the head
    does not; the wetsuit rides in his mouth."""
    T, _, probe = traced["sea_shark"]
    r = tr.Replay(T)
    rows = T["faces"]["douglas"]
    idle = S.build("dogshark")["wave"]["idle"]
    assert rows[0][1]["wave"] == idle
    b = _block(T, "swim_to_douglas")
    mid = (b["f0"] + b["f1"]) // 2
    assert r.face("douglas", mid)["wave"] == 1.0
    assert r.face("douglas", mid)["rate"] == pytest.approx(1.5)
    assert r.face("douglas", b["f1"] + 6)["wave"] == idle
    # the phase of any frame, from the rows alone: what Manim had
    seen = 0
    for row in probe["frames"]:
        f = row["f"]
        d = (row.get("figures") or {}).get("douglas")
        if not d or "animal" not in d or f < b["f0"] or f > b["f1"]:
            continue
        A = r.animal_points("douglas", f)
        assert math.dist(d["animal"]["spine_7"], A["spine_7"]) < 0.002, f
        seen += 1
    assert seen > 20
    # fewer rows than frames: the wave alone writes none
    assert len(rows) < 0.6 * _n(T)
    # he faced left, and swims to the right facing right
    facings = [row["facing"] for _, row in rows]
    assert facings[0] == "left" and "right" in facings
    # the tail swings about its joint, the head stays on its own
    swing = [math.dist(r.animal_points("douglas", f)["spine_7"],
                       r.joints("douglas", f)["tail"])
             for f in range(b["f0"] + 4, b["f1"] - 4)]
    assert max(swing) > 0.05 and min(swing) < 0.3 * max(swing)
    assert all(math.dist(r.animal_points("douglas", f)["spine_1"],
                         r.joints("douglas", f)["head"]) < 1e-6
               for f in range(b["f0"], b["f1"]))
    # the wetsuit goes from the rock to his mouth and to the floor
    suit = tt.prop_object(T, "wetsuit")
    tos = [a.get("to") for _, a in suit["attachments"]]
    assert tos == [None, "douglas", None]
    t0 = _block(T, "takes_wetsuit")["f1"] + 4
    for f in range(t0, _block(T, "drops_wetsuit")["f0"]):
        box = r.prop(suit, f)["box"]
        assert math.dist(box[:2], r.animal_points("douglas", f)["mouth"]) \
            < 0.25, f


def test_the_swimmers_talk_bark_and_breathe(traced):
    T, _, _ = traced["sea_shark"]
    r = tr.Replay(T)
    talk = _talk_frames(T, "douglas")
    spoken = set()
    for b in T["bubbles"]:
        if b.get("owner") == "douglas":
            spoken |= {f for f in range(_n(T) + 1)
                       if r.bubble_opacity(b["id"], f) > 0.01}
    assert len(talk & spoken) > 30
    # a bark throws the jaws wide; a growl narrows the eyes (and, with
    # words, the mouth talks as it does for any line)
    bark = _block(T, "bark_douglas")
    assert max(r.face("douglas", f)["mouth_open"]
               for f in range(bark["f0"], bark["f1"])) > 0.9
    growl = _block(T, "growl_douglas")
    g = [r.face("douglas", f)["mouth_open"]
         for f in range(growl["f0"] + 5, growl["f1"] - 5)]
    assert min(g) >= 0.1
    assert all(abs(r.face("douglas", f)["blink"] - 0.35) < 0.01
               for f in range(growl["f0"] + 5, growl["f1"] - 5))
    # the breath: the bubbles start at his mouth and puff counts up
    br = _block(T, "breathe_douglas_breath") if any(
        b["id"] == "breathe_douglas_breath" for b in T["blocks"]) \
        else _block(T, "breathe_douglas")
    st = [s for s in T["prop_states"] if s["name"] == "breath"][0]
    puffs = [d["puff"] for f, d in st["display"] if f >= br["f0"]]
    assert puffs == sorted(puffs) and puffs[-1] >= 12
    bub = tt.prop_object(T, "breath")
    box = r.prop(bub, br["f0"] + 6)["box"]
    mouth = r.animal_points("douglas", br["f0"] + 6)["mouth"]
    assert abs(box[0] - mouth[0]) < 0.1
    assert abs((box[1] - box[3] / 2) - mouth[1]) < 0.1


def test_the_school_drifts_scatters_and_gathers(traced):
    T, _, _ = traced["sea_fish_dolphin"]
    r = tr.Replay(T)
    st = [s for s in T["prop_states"] if s["name"] == "school"][0]
    assert [d["scatter"] for _, d in st["display"]] == [0, 1, 2, 3, 2, 1, 0]
    sch = tt.prop_object(T, "school")
    drift = _block(T, "school_drifts")
    x0 = r.prop(sch, drift["f0"])["box"][0]
    x1 = r.prop(sch, drift["f1"])["box"][0]
    assert x0 - x1 == pytest.approx(3.2, abs=0.05)
    # one school, one prop: nine fish are not nine figures
    assert sorted(T["cast"]) == ["dolly", "finn"]
    assert sch["model"]["kind"] == "layers" and sch["model"]["count"] == 9
    # the dolphin leaps: up and over, and down again
    leap = _block(T, "leap")
    ys = [r.joints("dolly", f)["head"][1]
          for f in range(leap["f0"], leap["f1"])]
    assert max(ys) - ys[0] > 1.5 and max(ys) - ys[-1] > 1.0
    # and stands on its tail: head over tail
    J = r.joints("dolly", leap["f1"] + 2)
    assert abs(J["snout"][0] - J["tail"][0]) < 0.1
    assert J["snout"][1] - J["tail"][1] > 2.5
    assert len(_talk_frames(T, "dolly")) > 10
    assert len(_talk_frames(T, "finn")) > 10


def test_the_clam_talks_snaps_and_takes_the_wetsuit(traced):
    T, _, _ = traced["sea_clam"]
    r = tr.Replay(T)
    n = _n(T)
    # its shell is its mouth: the drawn upper lip rises with mouth_open
    gap = [(r.face("clam", f)["mouth_open"],
            r.animal_points("clam", f)["_sizes"]["gap"]) for f in range(n)]
    assert max(g for _, g in gap) > 0.8
    assert all(g < 0.01 for m, g in gap if m == 0.0)
    assert sorted(gap) == sorted(gap, key=lambda t: t[1])
    # it talks while its bubble shows, opening and closing
    talk = _talk_frames(T, "clam")
    b = [b for b in T["bubbles"] if b.get("owner") == "clam"][0]
    shown = [f for f in range(n) if r.bubble_opacity(b["id"], f) > 0.01]
    vals = {r.face("clam", f)["mouth_open"] for f in shown}
    assert len(vals) > 5 and set(shown) <= talk | {shown[0], shown[-1]} \
        | set(range(shown[0], shown[0] + 3))
    # it snaps shut in one frame
    snap = [f for f in range(1, n)
            if r.face("clam", f - 1)["mouth_open"] > 0.5
            and r.face("clam", f + 1)["mouth_open"] == 0.0]
    assert snap
    # the wetsuit is inside it while it is shut on it
    suit = tt.prop_object(T, "wetsuit")
    tos = [a.get("to") for _, a in suit["attachments"]]
    assert "clam" in tos and tos[-1] is None
    blk = _block(T, "takes_wetsuit")
    for f in range(blk["f1"] - 8, blk["f1"]):
        A = r.animal_points("clam", f)
        assert math.dist(r.prop(suit, f)["box"][:2], A["inside"]) < 0.02, f
    assert r.prop(suit, n - 1)["box"][1] > 2.5      # and floats away


def test_the_octopus_reaches_with_fabrik(traced):
    """Clip 4.  The arm's tip is on the pearl while the constraint
    holds, all six joints placed by the solver (a sampled piece) and
    its bones the lengths they were; it crawls on the floor, jets
    mantle first and squeezed, and carries the pearl in the arm that
    took it."""
    T, log, _ = traced["sea_octopus"]
    r = tr.Replay(T)
    con = [c for c in T["constraints"] if c["id"] == "reach"][0]
    assert con["joints"] == [f"a4_{j}" for j in range(6)]
    assert con["max_shortfall"] == pytest.approx(0.0, abs=1e-3)
    pieces = [p for p in T["tracks"]["octo"] if p.get("kind") == "sampled"]
    assert pieces and pieces[0]["joints"] == con["joints"]
    pearl = tt.prop_object(T, "pearl")
    blend = con["f0"] + 8
    rest = _lengths([r.joints("octo", con["f0"] - 1)[j]
                     for j in con["joints"]])
    for f in range(blend, con["f1"]):
        J = r.joints("octo", f)
        assert math.dist(J["a4_5"], r.prop(pearl, f)["box"][:2]) < 0.01, f
        assert _lengths([J[j] for j in con["joints"]]) == pytest.approx(
            rest, abs=2e-3)
    # the reach bends the arm: it is no straight line
    J = r.joints("octo", con["f1"] - 1)
    chord = math.dist(J["a4_0"], J["a4_5"])
    assert chord < 0.97 * sum(rest)
    # the pearl goes with the arm's tip afterward
    tos = [a.get("to") for _, a in pearl["attachments"]]
    assert tos[-1] == "octo"
    f = _block(T, "jet_to_octo")["f1"]
    assert math.dist(r.prop(pearl, f)["box"][:2],
                     r.joints("octo", f)["a4_5"]) < 0.02
    # crawling: on the floor all the way, the arms stepping by turns
    cr = _block(T, "crawl_to_octo")
    floor = min(p[1] for p in r.joints("octo", cr["f0"]).values())
    xs = []
    for f in range(cr["f0"], cr["f1"]):
        J = r.joints("octo", f)
        assert min(p[1] for j, p in J.items() if j != "mantle") \
            == pytest.approx(floor, abs=0.02)
        xs.append(J["head"][0])
    assert xs[-1] - xs[0] > 3.5 and xs == sorted(xs)
    poses = [it["params"]["pose"] for it in cr["items"]
             if it["action"] == "morph"]
    assert poses[:4] == ["crawl_a", "crawl_b", "crawl_a", "crawl_b"]
    # the jet: squeezed, fast, the mantle leading
    jet = _block(T, "jet_to_octo")
    mid = (jet["f0"] + jet["f1"]) // 2
    assert r.face("octo", mid)["squeeze"] == 1.0
    J = r.joints("octo", mid)
    assert J["mantle"][0] < J["head"][0] < J["a4_5"][0]   # going left
    assert r.face("octo", jet["f1"] + 6).get("squeeze", 0.0) == 0.0
    assert "skipping" not in log


def test_manim_draws_the_parts_where_the_trace_puts_them(traced):
    """The replay half of parity, as for the land animals: the points
    every sea creature's parts were drawn on, frame by frame (the frame
    probe), are the points worked out from the replayed joints, the
    traced face and the body state (the swim wave's phase included),
    within the prop tolerance."""
    for clip in CLIPS:
        T, _, probe = traced[clip]
        r = tr.Replay(T)
        n = 0
        for row in probe["frames"]:
            for k in range(row.get("n", 1)):
                f = row["f"] + k
                for who, d in (row.get("figures") or {}).items():
                    if "animal" not in d:
                        continue
                    q = r.joints(who, f)
                    for j, xy in d["joints"].items():
                        assert math.dist(xy, q[j]) <= \
                            tr.TOLERANCES["joint"], (clip, f, who, j)
                    A = r.animal_points(who, f)
                    for p, xy in d["animal"].items():
                        assert math.dist(xy, A[p]) <= \
                            tr.TOLERANCES["prop"], (clip, f, who, p)
                        n += 1
        assert n > 2000, clip


# ── Blender ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_blender_parity_of_the_sea_clips(traced, tmp_path, clip):
    """Each clip built with --parity: every joint (0.002; the octopus's
    arm as FABRIK placed it), every point a sea creature's body hangs
    on (0.005: the shark's drawn spine with its swim wave, the clam's
    upper lip as it talks) and every prop (0.005), against the replay;
    and each family built: a swimmer's body in segments along its
    spine, the clam's two shells, the octopus's eight arms."""
    from test_c4b2 import _parity
    T = traced[clip][0]
    _parity(T, clip, tmp_path)
    probe = json.loads((tmp_path / "probe.json").read_text())
    animals = {nm for nm, i in T["cast"].items() if i.get("animal")}
    seen = {}
    for row in probe["frames"]:
        for who, d in row["figures"].items():
            if d["vis"] and d.get("animal"):
                seen[who] = max(seen.get(who, 0), len(d["animal"]))
    assert set(seen) == animals
    want = {"swimmer": 20, "clam": 10, "octopus": 50}
    for who in animals:
        assert seen[who] >= want[T["cast"][who]["animal"]["family"]]


def test_blender_builds_each_family(traced, tmp_path):
    """What the Blender scene is made of (read back with bpy): a
    swimmer's seven body segments, tail and fins; the clam's two shells
    on its hinge, the upper one stretched to the keyed upper lip; the
    octopus's forty arm segments; none of the skeleton."""
    import test_blender_build as tb
    T = dict(traced["sea_octopus"][0])
    trace = tmp_path / "o.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / "o.blend"
    cmd = tb._run(tt.REPO / "trace2blender.py", trace, blend)
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    assert "'family': 'octopus'" in proc.stdout
    script = tmp_path / "names.py"
    script.write_text(
        "import bpy, json, sys\n"
        "bpy.ops.wm.open_mainfile(filepath=sys.argv[-2])\n"
        "json.dump(sorted(o.name for o in bpy.data.objects),"
        " open(sys.argv[-1], 'w'))\n")
    out = tmp_path / "names.json"
    proc = subprocess.run(tb._run(script, blend, out), cwd=tmp_path,
                          env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    names = json.loads(out.read_text())
    arms = [n for n in names if n.startswith("octo.animal_part.arm_")
            and not n.endswith(".a")]
    assert len(arms) == 40
    assert "octo.animal_part.mantle" in names
    assert not [n for n in names if n.endswith(".ball")
                and n.startswith("octo.")]
    assert not [n for n in names if n.startswith("octo.a4_")
                and "-" in n]


# ── the film ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def film(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("quarantine_dogs")
    return _trace_all(tmp, {"scene1": (PROJECT / "scene1.json",
                                       (PROJECT / "pam_sidecar.json",))})


ROOMS = {"polly": (-7.1, -3.55), "randy": (-3.55, 0.0),
         "douglas": (0.0, 3.55), "clam": (0.0, 3.55),
         "mr_mio": (3.55, 7.1)}


def test_the_film_plays_every_gag(film):
    """The completion test, second half: Polly, Randy, Douglas, the
    clam, the fish and Mr. Mio all perform."""
    T, log, _ = film["scene1"]
    r = tr.Replay(T)
    n = _n(T)
    assert "skipping" not in log
    cast = T["cast"]
    assert sorted(cast) == ["clam", "douglas", "mr_mio", "polly", "randy"]
    assert cast["polly"]["animal"]["build"] == "poodle"
    assert cast["randy"]["animal"]["build"] == "retriever"
    assert cast["douglas"]["animal"]["build"] == "dogshark"
    assert cast["clam"]["animal"]["family"] == "clam"
    assert cast["mr_mio"]["animal"]["style"]["markings"] == "points"
    # everybody who has lines talks, the mouth moving under the bubble
    for who in ("polly", "randy", "douglas", "mr_mio"):
        assert len(_talk_frames(T, who)) > 40, who
    # Polly laps at her bowl
    lap = _block(T, "lap_polly_quarantini")
    bowl = tt.prop_object(T, "quarantini")
    top = r.prop(bowl, lap["f0"])["box"]
    near = min(math.dist(r.animal_points("polly", f)["mouth"],
                         (top[0], top[1] + top[3] / 2))
               for f in range(lap["f0"], lap["f1"]))
    assert near < 0.12
    # Randy turns round, bolts to the window and barks; comes back; and
    # scratches: one ear flopped, then both the other way
    bolt = _block(T, "s01_bolts")
    assert r.face("randy", bolt["f1"])["facing"] == "left"
    assert r.joints("randy", bolt["f1"])["head"][0] < -2.3
    back = _block(T, "s01_returns")
    assert r.face("randy", back["f1"])["facing"] == "right"
    ears = [row.get("ears") for _, row in T["faces"]["randy"]]
    assert [95.0, 170.0] in ears and [-95.0, -95.0] in ears
    sc = _block(T, "scratch_ear_randy")
    assert min(math.dist(r.joints("randy", f)["rl_paw"],
                         r.animal_points("randy", f)["ear_near_base"])
               for f in range(sc["f0"], sc["f1"])) < 0.12
    # Douglas: the wetsuit from his teeth to his fin, behind the clam,
    # into the clam, and up past his nose at the end
    suit = tt.prop_object(T, "wetsuit")
    tos = [a.get("to") for _, a in suit["attachments"]]
    assert tos == ["douglas", "douglas", None, "clam", None]
    assert [a.get("socket") for _, a in suit["attachments"]][:2] == [
        "mouth", "fin"]
    assert r.prop(suit, n - 1)["box"][1] > r.animal_points(
        "douglas", n - 1)["snout_tip"][1]
    # he growls twice and barks, and breathes bubbles three times and a
    # cloud of them
    ids = [b["id"] for b in T["blocks"]]
    for bid in ("s01_rumble", "s01_rumble_again"):
        g = _block(T, bid)
        low = [r.face("douglas", f)["mouth_open"]
               for f in range(g["f0"] + 6, g["f0"] + 17)]
        assert 0.1 < min(low) and max(low) < 0.4, bid
        assert any(it["params"].get("pose") == "upright_growl"
                   for it in g["items"] if it["action"] == "morph")
    assert "bark_douglas" in ids
    breaths = [s for s in T["prop_states"] if s["name"] == "breath"][0]
    assert max(d["puff"] for _, d in breaths["display"]) >= 12
    cloud = [s for s in T["prop_states"] if s["name"] == "cloud"][0]
    assert max(d["puff"] for _, d in cloud["display"]) >= 12
    # the clam snaps shut at each growl, and holds the wetsuit
    shuts = [f for f in range(1, n)
             if r.face("clam", f - 1)["mouth_open"] > 0.3
             and r.face("clam", f)["mouth_open"] == 0.0]
    assert len(shuts) >= 4
    # the fish scatter (twice) and drift
    fish = [s for s in T["prop_states"] if s["name"] == "fish"][0]
    sc = [d["scatter"] for _, d in fish["display"]]
    assert sc.count(3) == 2 and sc[-1] == 3
    # Mr. Mio comes on last, in a bow tie (worn at his collar from the
    # frame he appears, where Manim draws it), and clicks his mouse
    first = {who: min(f for f in range(n) if r.figure_opacity(who, f) > 0.5)
             for who in cast}
    assert first["polly"] < first["randy"] < first["douglas"] \
        < first["mr_mio"]
    tie = tt.prop_object(T, "mr_mio_bow_tie")
    assert r.prop(tie, n - 1)["visible"]
    assert tie["attachments"][0][1]["socket"] == "collar"
    for f in range(first["mr_mio"] + 6, n, 40):
        assert math.dist(r.prop(tie, f)["box"][:2],
                         r.joints("mr_mio", f)["neck"]) < 0.25, f
    assert any(it["params"].get("pose") == "cat_paw_tap"
               for b in T["blocks"] for it in b["items"]
               if it["action"] == "morph") or "cat_paw_tap" in json.dumps(
                   T["actions"])


def test_everybody_keeps_to_their_own_room(film):
    """Spacing, as tests/test_c4b2.py::crowded checks it for the people
    of Balak and Balaam: here each performer has a room 3.55 wide, and
    on no frame does anything drawn of one of them (its joints and the
    points its parts hang on) reach into a neighbor's room or touch
    another performer, but for Douglas and his clam, who share a room
    and never touch."""
    T, _, _ = film["scene1"]
    r = tr.Replay(T)
    n = _n(T)

    def box(who, f):
        pts = list(r.joints(who, f).values())
        A = r.animal_points(who, f) or {}
        pts += [v for k, v in A.items() if not k.startswith("_")]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    bad = []
    for f in range(0, n + 1, 2):
        boxes = {who: box(who, f) for who in T["cast"]
                 if r.figure_opacity(who, f) > 0.5}
        for who, b in boxes.items():
            lo, hi = ROOMS[who]
            if b[0] < lo + 0.02 or b[2] > hi - 0.02:
                bad.append((f, who, "leaves its room"))
        names = sorted(boxes)
        for i, a in enumerate(names):
            for c in names[i + 1:]:
                A, B = boxes[a], boxes[c]
                if A[0] < B[2] + 0.05 and B[0] < A[2] + 0.05 \
                        and A[1] < B[3] + 0.05 and B[1] < A[3] + 0.05:
                    bad.append((f, a, c))
    assert bad == []


def test_blender_parity_of_the_film(film, tmp_path):
    """The film built with --parity, against the replay of its trace:
    joints, every animal's points, every prop."""
    from test_c4b2 import _parity
    _parity(film["scene1"][0], "scene1", tmp_path)
