"""
Phase C5a: the land animals.  The shared face (pam/face.py), quadruped
builds (library/builds/quadrupeds.json, pam/animal_shapes.py,
pam/quadruped.py), herds and crowds (pam/props_animals.py), the dog and
donkey behaviors and the macros for mouths and paws
(pam/animal_macros.py), natural and anthropomorphic animals, the
kittens drawn exactly as before, and the Blender side.

The tests near the top need no renderer; the traced ones run
pam_trace.py on the two animal gallery clips, and the last ones build
them in Blender.  The completion test (Balak and Balaam with its real
donkey) is in test_c4b2.py, with the film.
"""
import importlib.util
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import trace_tools as tt
from pam import animal_shapes as S
from pam import face as F
from pam import macros
from pam import animal_macros as AM
from pam import rigs
from pam import prop_states as ps
from pam.cat import CatGraph
from pam.figure import DogGraph
from pam.poses import POSES, DOG_JOINTS, CAT_POSES
from pam.quadruped import (QuadrupedGraph, UprightAnimalGraph, make_animal,
                           quadruped_pose)
from pam.validate import validate_actions, validate_file

sys.path.insert(0, str(tt.REPO))
import trace_replay as tr                         # noqa: E402
import trace2blender as t2b                       # noqa: E402

GALLERY = tt.REPO / "galleries" / "animals"
CLIPS = {"animal_behaviors": GALLERY / "animal_behaviors.json",
         "animal_builds": GALLERY / "animal_builds.json"}
QUAD = [n for n in S.builds() if S.family_of(n) == "quadruped"]
CATS = [n for n in S.builds() if S.family_of(n) == "cat"]
DOG_POSES = sorted(n for n, p in POSES.items() if "spine_mid" in p
                   and not n.endswith("_left") and n.startswith("dog_"))


# ── builds ───────────────────────────────────────────────────────────────

def test_every_build_is_complete():
    assert set(QUAD) == {"poodle", "retriever", "donkey", "bull", "ram", "sheepdog"}
    assert set(CATS) == {"kitten", "cat", "siamese"}
    for n in QUAD:
        B = S.build(n)
        assert B["withers"] > 0
        assert B["ears"]["style"] in S.EAR_REST
        assert B["colors"]["coat"].startswith("#")
    assert S.build("stocky") is None and S.family_of("stocky") is None


@pytest.mark.parametrize("build", QUAD)
@pytest.mark.parametrize("pose", ["dog_standing", "dog_sitting",
                                  "dog_trot_a", "dog_hoof_up", "dog_lap"])
def test_a_build_keeps_its_feet_on_the_floor(build, pose):
    """A build stretches a pose about the floor: what stood on the floor
    still does, at any size."""
    B = S.build(build)
    p = POSES[pose]
    q = S.build_pose(p, B)
    for j in DOG_JOINTS:
        if abs(p[j][1] - S.FLOOR) < 1e-9:
            assert q[j][1] == pytest.approx(S.FLOOR, abs=1e-9)
    for size in (0.4, 1.0, 1.7):
        g = QuadrupedGraph(build, offset=[1.0, 2.0, 0], size=size)
        g.set_pose(g.facing_pose(pose))
        for j in DOG_JOINTS:
            if abs(p[j][1] - S.FLOOR) < 1e-9:
                assert g.dots[j].get_center()[1] == pytest.approx(
                    2.0 + S.FLOOR, abs=1e-6)


def test_scale_means_what_it_means_for_a_person():
    """A cast scale of 1 is life size next to a person at scale 1: the
    back at the shoulders is ``withers`` above the floor."""
    for n in QUAD:
        B = S.build(n)
        g = QuadrupedGraph(n, offset=[0, 0, 0], scale=0.5)
        top = g.pam_socket_xy("withers")[1] - S.FLOOR
        spine = g.dots["spine_front"].get_center()[1] - S.FLOOR
        assert spine == pytest.approx(0.5 * B["withers"], rel=1e-6)
        assert top > spine


def test_a_left_facing_build_is_a_mirror_image():
    for n in QUAD:
        r = QuadrupedGraph(n, offset=[0, 0, 0], facing="right")
        l_ = QuadrupedGraph(n, offset=[0, 0, 0], facing="left")
        for j in DOG_JOINTS:
            a, b = r.dots[j].get_center(), l_.dots[j].get_center()
            assert a[0] == pytest.approx(-b[0]) and a[1] == pytest.approx(b[1])
        pr, ar = r._parts_now()
        pl, al = l_._parts_now()
        for k in ("muzzle_tip", "ear_near_tip", "mouth", "tail_3"):
            assert ar[k][0] == pytest.approx(-al[k][0], abs=1e-9)
            assert ar[k][1] == pytest.approx(al[k][1], abs=1e-9)


def test_the_parts_of_each_build():
    want = {"donkey": {"mane", "hoof_fl", "tuft", "ear_inner"},
            "bull": {"horn_near", "horn_far", "hoof_rr", "tuft"},
            "ram": {"horn_near", "hoof_fl"},
            "poodle": {"topknot", "tail_pompom", "pompom_fl"},
            "retriever": set()}
    common = {"body", "neck", "tail", "muzzle", "nose", "mouth", "eye_near",
              "eye_far", "ear_near", "ear_far"}
    for n, extra in want.items():
        g = QuadrupedGraph(n)
        assert common | extra <= set(g.parts), n
    # a donkey's mouth and ears are measured on her drawn muzzle and ears
    d = QuadrupedGraph("donkey", offset=[0, 0, 0], facing="right")
    _, A = d._parts_now()
    assert rigs.socket_xy(d, "mouth") == pytest.approx(tuple(A["mouth"]))
    assert rigs.socket_xy(d, "saddle") == pytest.approx(tuple(A["back"]))
    assert A["muzzle_tip"][0] > d.dots["head"].get_center()[0] + 0.9 * \
        d.dots["head"].width


def test_the_ears_move():
    d = QuadrupedGraph("retriever", facing="right")
    tip0 = d._parts_now()[1]["ear_near_tip"]
    F.set_face(d, F.target(d, {"ears": "flop_back", "ear": "near"}))
    A = d._parts_now()[1]
    # flopped back: the near ear sticks out behind, the far one hangs
    assert A["ear_near_tip"][0] < A["ear_near_base"][0] - 0.05
    assert abs(A["ear_near_tip"][1] - A["ear_near_base"][1]) < 0.05
    assert d.ears[1] == pytest.approx(S.EAR_REST["floppy"][1])
    F.set_face(d, F.target(d, {"ears": "rest"}))
    assert d._parts_now()[1]["ear_near_tip"] == pytest.approx(tip0)
    # a donkey's long ears stand up, and pin back when she is cross
    j = QuadrupedGraph("donkey", facing="right")
    A = j._parts_now()[1]
    assert A["ear_near_tip"][1] > A["ear_near_base"][1] + 0.2
    F.set_face(j, F.target(j, {"ears": "back"}))
    A = j._parts_now()[1]
    assert A["ear_near_tip"][0] < A["ear_near_base"][0] - 0.2


def test_the_mouth_opens():
    d = QuadrupedGraph("donkey")
    h0 = d._parts_now()[1]["_sizes"]["mouth_h"]
    w0 = d.parts["mouth"].width
    F.set_face(d, {"mouth_open": 1.0})
    assert d._parts_now()[1]["_sizes"]["mouth_h"] > 4 * h0
    assert d.parts["mouth"].width > w0
    e0 = d.parts["eye_near"].height
    F.set_face(d, {"blink": 1.0})
    assert d.parts["eye_near"].height < 0.15 * e0


# ── the kittens: exactly as before ───────────────────────────────────────

def _reference_cat():
    path = Path(__file__).resolve().parent / "reference" / \
        "cat_before_c5a.py"
    spec = importlib.util.spec_from_file_location("cat_before_c5a", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CatGraph


def _points(c):
    out = []
    for m in c.group.family_members_with_points():
        out.append((np.round(m.points, 9).tobytes(),
                    round(float(m.get_fill_opacity()), 9),
                    round(float(m.get_stroke_width()), 9), m.z_index,
                    str(m.get_fill_color()), str(m.get_stroke_color())))
    return out


@pytest.mark.parametrize("facing", ["right", "left"])
@pytest.mark.parametrize("markings", [None, "tabby", "tuxedo"])
def test_a_kitten_draws_exactly_as_before(facing, markings):
    """The kitten episodes render frame for frame as before: CatGraph
    with no build draws every pose, size, marking and face exactly as
    pam/cat.py did before Phase C5a (a copy is kept in
    tests/reference/)."""
    Old = _reference_cat()
    for size in (0.8, 1.0, 1.6):
        old = Old(offset=[0.3, -1.2, 0], facing=facing, size=size,
                  style={"markings": markings})
        new = CatGraph(offset=[0.3, -1.2, 0], facing=facing, size=size,
                       style={"markings": markings})
        for name in sorted(CAT_POSES):
            for mo, bl, lk in ((0, 0, (0, 0)), (1, 0.6, (0.4, -0.2))):
                for c in (old, new):
                    c.mouth_open, c.blink, c.look = mo, bl, lk
                    c.set_pose(c.facing_pose(name))
                assert _points(new) == _points(old), (facing, markings,
                                                      size, name)


def test_a_cat_from_the_player_is_the_same_cat():
    """A cast cat with no build is CatGraph as before (no talking
    muzzle); a cat build is CatGraph with the build's coat."""
    c = make_animal("cat", offset=[0, 0, 0], size=1.3)
    assert type(c) is CatGraph and c.talk is False and c.size == 1.3
    s = make_animal("cat", build="siamese", scale=0.5)
    assert type(s) is CatGraph and s.cat_style["markings"] == "points"
    assert s.size == pytest.approx(0.5 * S.build("siamese")["withers"]
                                   / 0.67)
    d = make_animal("dog", build="stocky")
    assert type(d) is DogGraph
    assert type(make_animal("quadruped")) is DogGraph
    assert type(make_animal("dog", build="retriever")) is QuadrupedGraph


def test_the_cat_parts_blender_builds_are_where_manim_draws_them():
    for size in (0.7, 1.3):
        for facing in ("right", "left"):
            c = CatGraph(offset=[0.5, -1, 0], facing=facing, size=size,
                         style={"markings": "points"})
            c.mouth_open, c.blink, c.look = 0.7, 0.3, (0.4, -0.2)
            for pose in ("cat_bow", "cat_standing", "cat_paw_up"):
                c.set_pose(c.facing_pose(pose))
                J = {n: d.get_center()[:2] for n, d in c.dots.items()}
                A = S.cat_anchors(J, c.sign, size, c.dots["head"].width / 2,
                                  c.face_state())
                for k, v in c.drawn_points().items():
                    assert np.allclose(v, A[k], atol=1e-9), (k, pose)


# ── the face ─────────────────────────────────────────────────────────────

def test_every_family_has_the_face():
    from pam.figure import HumanGraph, GovernorGraph
    for fig in (HumanGraph(), DogGraph(), CatGraph(), QuadrupedGraph()):
        f = F.get_face(fig)
        assert set(f) >= {"mouth_open", "blink", "look"}
        F.set_face(fig, {"mouth_open": 0.5, "blink": 0.2, "look": [0.3, 0]})
        assert F.get_face(fig)["mouth_open"] == 0.5
    g = GovernorGraph()
    F.set_face(g, {"mouth_open": 0.4})
    assert F.get_face(g)["mouth_open"] == 0.4
    assert F.has_ears(QuadrupedGraph()) and not F.has_ears(CatGraph())


@pytest.mark.parametrize("step, msg", [
    ({"action": "face", "who": "x"}, "at least one"),
    ({"action": "face", "who": "x", "mouth_open": 2}, "from 0 to 1"),
    ({"action": "face", "who": "x", "look": [1]}, "[x, y]"),
    ({"action": "face", "who": "x", "ears": "sideways"}, "unknown ear"),
    ({"action": "face", "who": "x", "ear": "near"}, "'ears' is missing"),
])
def test_the_face_step_says_what_is_wrong(step, msg):
    assert any(msg in m for m in F.check(step))


def test_ear_states_by_style():
    assert S.ear_angle("long", "rest") == S.EAR_REST["long"][0]
    assert S.ear_angle("floppy", "rest", 1) == S.EAR_REST["floppy"][1]
    assert S.ear_angle("floppy", "flop_back") == 95.0
    assert S.ear_angle("small", 33) == 33.0
    with pytest.raises(KeyError):
        S.ear_angle("long", "sideways")


# ── the validator ────────────────────────────────────────────────────────

def _scene(*steps, **cast):
    chars = {"bob": {"figure_type": "human", "offset": [-3, 0, 0]},
             "rex": {"figure_type": "dog", "offset": [1.5, -1.95, 0]},
             "jenny": {"figure_type": "quadruped", "build": "donkey",
                       "scale": 0.3, "offset": [3.0, -1.95, 0]},
             "mio": {"figure_type": "cat", "offset": [-1.0, -1.95, 0]}}
    chars.update(cast)
    return [{"action": "cast", "characters": chars},
            {"action": "props", "items": {
                "bowl": {"type": "bowl", "x": 0.0, "y": -2.6},
                "rock": {"type": "rock", "x": 2.4, "y": -2.5}}},
            *[{"action": "fade_in", "who": n} for n in chars],
            *steps]


def _found(actions, level="error"):
    return [(f.code, f.message) for f in validate_actions(actions).findings
            if f.level == level]


def test_the_animal_steps_validate():
    ok = _scene({"action": "face", "who": "jenny", "ears": "back",
                 "frames": 4},
                {"action": "face", "who": "bob", "mouth_open": 0.5},
                {"action": "lap", "who": "rex", "prop": "bowl"},
                {"action": "bark", "who": "rex", "count": 3},
                {"action": "growl", "who": "jenny", "frames_growl": 10},
                {"action": "scratch_ear", "who": "rex"},
                {"action": "hoof_over", "who": "jenny", "target": "bob"},
                {"action": "pick_up", "who": "rex", "prop": "rock",
                 "hand": "mouth"},
                {"action": "give", "who": "rex", "prop": "rock",
                 "to": "bob"},
                {"action": "drink", "who": "mio", "prop": "bowl"})
    assert _found(ok) == []
    assert _found(ok, "warning") == []


@pytest.mark.parametrize("step, code", [
    ({"action": "face", "who": "rex", "ears": "up"}, "bad-face"),
    ({"action": "face", "who": "mio", "ears": "up"}, "bad-face"),
    ({"action": "lap", "who": "bob", "prop": "bowl"}, "bad-macro"),
    ({"action": "bark", "who": "bob"}, "bad-macro"),
    ({"action": "hoof_over", "who": "jenny"}, "bad-macro"),
    ({"action": "hoof_over", "who": "jenny", "target": "ghost"},
     "missing-character"),
    ({"action": "bark", "who": "rex", "count": 0}, "bad-macro"),
    ({"action": "pick_up", "who": "rex", "prop": "rock",
      "hand": "tail"}, "bad-macro"),
])
def test_the_validator_on_animal_steps(step, code):
    assert code in [c for c, _ in _found(_scene(step))]


@pytest.mark.parametrize("spec, code", [
    ({"figure_type": "quadruped", "build": "donkey", "behavior": "wild"},
     "bad-behavior"),
    ({"figure_type": "cat", "build": "siamese",
      "behavior": "anthropomorphic"}, "bad-behavior"),
    ({"figure_type": "human", "talk": True}, "bad-behavior"),
    ({"figure_type": "quadruped", "build": "donkey", "ears": "sideways"},
     "bad-face"),
    ({"figure_type": "quadruped", "build": "donkey", "scale": -1},
     "bad-scale"),
])
def test_the_validator_on_animal_casts(spec, code):
    assert code in [c for c, _ in _found(_scene(zed=spec))]
    w = _found(_scene(zed={"figure_type": "quadruped", "build": "unicorn"}),
               "warning")
    assert any(c == "unknown-build" for c, _ in w)


def test_the_galleries_validate():
    for p in CLIPS.values():
        rep = validate_file(str(p), sidecar=False)
        assert [f for f in rep.findings if f.level in ("error", "warning")] \
            == []


# ── behaviors are macros of primitives ───────────────────────────────────

PRIMITIVES = {"trot_to", "morph", "face", "constrain", "release",
              "prop_transition", "say", "wait"}


def _world():
    w = ps.World()
    for n, r in (("rex", "dog"), ("jenny", "quadruped"), ("bob", "human"),
                 ("mio", "cat")):
        w.characters.add(n)
        w.rigs[n] = r
    w.note_prop("bowl", "bowl")
    w.note_prop("rock", "rock")
    return w


@pytest.mark.parametrize("step", [
    {"action": "lap", "who": "rex", "prop": "bowl", "count": 3},
    {"action": "drink", "who": "mio", "prop": "bowl"},
    {"action": "bark", "who": "rex", "count": 2, "text": "WOOF!"},
    {"action": "growl", "who": "jenny"},
    {"action": "scratch_ear", "who": "jenny", "ears": "flop_back"},
    {"action": "scratch_ear", "who": "rex"},
    {"action": "hoof_over", "who": "jenny", "target": "bob"},
    {"action": "pick_up", "who": "rex", "prop": "rock", "hand": "mouth"},
])
def test_each_behavior_is_a_timed_block_of_primitives(step):
    blk, problems, _ = macros.expand(step, macros.Stage(world=_world()))
    assert problems == []
    assert blk["action"] == "parallel" and blk["do"]
    assert {s["action"] for s in blk["do"]} <= PRIMITIVES
    ids = {s["id"] for s in blk["do"] if s["action"] == "constrain"}
    rel = {s["id"] for s in blk["do"] if s["action"] == "release"}
    assert ids == rel                   # every constraint is let go


def test_a_hoof_kept_over_a_foot_is_let_go_by_the_author():
    blk, _, _ = macros.expand({"action": "hoof_over", "who": "jenny",
                               "target": "bob", "release": False},
                              macros.Stage(world=_world()))
    assert [s["id"] for s in blk["do"] if s["action"] == "constrain"] == \
        ["hoof_over_jenny.hoof"]
    assert not [s for s in blk["do"] if s["action"] == "release"]


def test_a_person_does_not_lap_and_a_dog_does_not_open():
    _, p, _ = macros.expand({"action": "lap", "who": "bob", "prop": "bowl"},
                            macros.Stage(world=_world()))
    assert any("four-legged" in m for m in p)
    assert not AM.handles({"action": "open", "who": "rex", "prop": "bowl"},
                          macros.Stage(world=_world()))


# ── herds and crowds ─────────────────────────────────────────────────────

def test_a_herd_thins_and_a_crowd_reaches():
    from pam.props import build_prop
    h = build_prop("bulls", type="herd", build="bull", x=0, y=0, count=9,
                   rows=3, size=0.2, display={"shown": 9})
    assert h.pam_model["kind"] == "layers" and h.pam_model["count"] == 9
    rules = [r for _, _, r in h.pam_layers]
    assert rules[0] == {"field": "shown", "min": 1}
    from pam.props_layers import rule_on
    assert sum(rule_on(r, {"shown": 4}) for r in rules) == 4
    assert abs(float(h.get_bottom()[1])) < 0.02     # standing on y
    c = build_prop("crowd", type="crowd", build="narrow", x=0, y=-2.6,
                   count=5, scale=0.3)
    rules = [r for _, _, r in c.pam_layers]
    assert len(rules) == 10
    for k in range(6):
        shown = [i for i, r in enumerate(rules) if rule_on(r, {"reach": k})]
        assert len(shown) == 5          # each person once, standing or up
        assert sum(1 for i in shown if i % 2 == 1) == k
    with pytest.raises(ValueError):
        build_prop("x", type="herd", build="siamese")


# ── rigs, natural and anthropomorphic ────────────────────────────────────

def test_the_rigs_of_the_animals():
    assert rigs.rig_name_for(QuadrupedGraph()) == "quadruped"
    assert rigs.rig_name_for_type("quadruped", "donkey") == "quadruped"
    assert rigs.rig_name_for_type("dog", "retriever") == "quadruped"
    assert rigs.rig_name_for_type("cat", "siamese") == "cat"
    assert rigs.rig_name_for_type("quadruped") == "dog"
    assert rigs.rig_name_for_type("dog", "donkey", "anthropomorphic") \
        == "human"
    q = rigs.load("quadruped")
    for cap in ("carry_rider", "hold_in_mouth", "lap", "scratch", "bark",
                "growl", "hoof", "ears"):
        assert cap in rigs.capabilities(q)


def test_an_anthropomorphic_animal_stands_on_the_biped_rig():
    u = make_animal("quadruped", build="retriever",
                    behavior="anthropomorphic", offset=[0, 0, 0],
                    scale=0.38)
    assert isinstance(u, UprightAnimalGraph)
    assert rigs.rig_name_for(u) == "human"
    assert {"muzzle", "ear_near", "tail", "mouth"} <= set(u.parts)
    _, A = u._parts_now()
    # its tail is behind its hips, its muzzle in front of its head
    hips = (u.dots["lhip"].get_center()[0] + u.dots["rhip"].get_center()[0]) \
        / 2
    assert A["tail_3"][0] < hips
    assert A["muzzle_tip"][0] > u.dots["head"].get_center()[0]
    with pytest.raises(ValueError):
        make_animal("cat", build="siamese", behavior="anthropomorphic")


# ── traced ───────────────────────────────────────────────────────────────

def _trace_all(tmp, items, frames=False):
    procs = {}
    for name, src in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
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
        log, _ = p.communicate(timeout=3000)
        assert p.returncode == 0, log[-3000:]
        fr = None
        if frames:
            fr = json.loads((work / "frames.json").read_text())
        out[name] = (json.loads((work / "out.trace.json").read_text()), log,
                     fr)
    return out


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    return _trace_all(tmp_path_factory.mktemp("c5a"), CLIPS, frames=True)


def _talk_frames(T, who):
    rows = T["faces"][who]
    out = set()
    for i, (f, row) in enumerate(rows):
        f1 = rows[i + 1][0] if i + 1 < len(rows) else f + 1
        if row["mouth_open"] > 0.05:
            out |= set(range(f, f1))
    return out


def test_the_animals_talk_while_their_bubbles_show(traced):
    T, _, _ = traced["animal_builds"]
    r = tr.Replay(T)
    for who in ("jenny", "mio"):
        talk = _talk_frames(T, who)
        b = [b for b in T["bubbles"] if b.get("owner") == who][0]
        shown = {f for f in range(int(T["duration"] * 15) + 1)
                 if r.bubble_opacity(b["id"], f) > 0.01}
        assert len(talk) >= 8, who
        # the mouth moves only while the bubble shows (and shuts on the
        # frame it has gone)
        assert talk <= shown, (who, sorted(talk - shown))
        # the mouth moves: open and shut by turns
        vals = [row["mouth_open"] for f, row in T["faces"][who]]
        assert max(vals) > 0.8 and len(set(vals)) > 4
    # the others keep their mouths shut until the face step opens them
    assert T["faces"]["ferdinand"][0][1]["mouth_open"] == 0.0


def test_the_behaviors_put_mouths_and_paws_where_they_belong(traced):
    T, log, _ = traced["animal_behaviors"]
    r = tr.Replay(T)
    n = int(T["duration"] * 15)
    # Polly's mouth reaches the bowl's rim
    bowl = tt.prop_object(T, "bowl")
    top = r.prop(bowl, n - 1)["box"]
    near = min(math.dist(r.animal_points("polly", f)["mouth"],
                         (top[0], top[1] + top[3] / 2)) for f in range(n))
    assert near < 0.12
    # Randy's hind paw reaches his ear, and his ear ends up flopped back
    best = min(math.dist(r.joints("randy", f)["rl_paw"],
                         r.animal_points("randy", f)["ear_near_base"])
               for f in range(n))
    assert best < 0.12
    ears = [row.get("ears") for f, row in T["faces"]["randy"]]
    assert [95.0, 170.0] in ears
    # the bone goes from the floor to his mouth to Alice's hand
    bone = tt.prop_object(T, "bone")
    tos = [a.get("to") for _, a in bone["attachments"]]
    assert "randy" in tos and tos[-1] == "alice"
    # Jenny's forefoot is over Alice's foot
    ok = [f for f in range(n)
          if min(math.dist(r.joints("jenny", f)["fl_paw"],
                           (r.joints("alice", f)[a][0],
                            r.joints("alice", f)[a][1] + 0.1))
                 for a in ("lankle", "rankle")) < 0.08]
    assert len(ok) > 10
    assert "skipping" not in log


def test_herds_thin_and_crowds_reach_in_the_trace(traced):
    T, _, _ = traced["animal_builds"]
    r = tr.Replay(T)
    n = int(T["duration"] * 15)
    assert r.prop_state("bulls", 0)["display"]["shown"] == 12
    assert r.prop_state("bulls", n)["display"]["shown"] == 5
    assert r.prop_state("crowd", n)["display"]["reach"] == 7
    reach = [r.prop_state("crowd", f)["display"]["reach"]
             for f in range(n)]
    # one after another
    assert len(set(reach)) == 8


def test_manim_draws_the_parts_where_the_trace_puts_them(traced):
    """The replay half of parity: the points every animal's parts were
    drawn on, frame by frame (the frame probe), are the points worked
    out from the joints Manim drew and the traced face
    (trace_replay.animal_points), within the prop tolerance; and on
    every frame where the replayed joints are Manim's, from the replay
    alone.  (The in-between frames of a trot or a walk whose keyframes
    are not on the 15 fps clock replay a few hundredths off, for a plain
    DogGraph or a person as well: an open item of the replay, not of the
    animals.)"""
    for clip in CLIPS:
        T, _, probe = traced[clip]
        r = tr.Replay(T)
        n = n_replay = 0
        for row in probe["frames"]:
            for k in range(row.get("n", 1)):
                f = row["f"] + k
                for who, d in (row.get("figures") or {}).items():
                    if "animal" not in d:
                        continue
                    J = {j: tuple(v) for j, v in d["joints"].items()}
                    A = r.animal_points(who, f, joints=J)
                    for p, xy in d["animal"].items():
                        assert math.dist(xy, A[p]) <= \
                            tr.TOLERANCES["prop"], (clip, f, who, p)
                        n += 1
                    q = r.joints(who, f)
                    if max(math.dist(J[j], q[j]) for j in J) \
                            > tr.TOLERANCES["joint"]:
                        continue
                    A = r.animal_points(who, f)
                    for p, xy in d["animal"].items():
                        assert math.dist(xy, A[p]) <= \
                            tr.TOLERANCES["prop"], (clip, f, who, p)
                        n_replay += 1
        assert n > 1000 and n_replay > 0.9 * n


# ── Blender ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_blender_parity_of_the_animals(traced, tmp_path, clip):
    """Built with --parity: every joint (0.002) and every point an
    animal's body, ears, muzzle, tail, eyes and mouth hang on (0.005);
    the talking muzzle's mouth opens in Blender as it does in the
    trace."""
    import test_blender_build as tb
    T = traced[clip][0]
    trace = tmp_path / f"{clip}.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / f"{clip}.blend"
    cmd = tb._run(tt.REPO / "trace2blender.py", trace, blend, "--parity")
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    probe = tmp_path / "probe.json"
    proc = subprocess.run(tb._run(tt.REPO / "tests" /
                                  "blender_parity_probe.py", blend, trace,
                                  probe),
                          cwd=tmp_path, env=tt._env(), capture_output=True,
                          text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    P = json.loads(probe.read_text())
    r = tr.Replay(T)
    TOL = t2b.PARITY_TOLERANCES
    n = 0
    animals = {nm for nm, i in T["cast"].items() if i.get("animal")}
    seen = set()
    for row in P["frames"]:
        f = row["f"]
        for who, d in row["figures"].items():
            if not d["vis"]:
                continue
            q = r.joints(who, f)
            for j, xy in d["joints"].items():
                assert math.dist(xy, q[j]) <= TOL["joint"], (clip, f, who, j)
            if who in animals:
                A = r.animal_points(who, f)
                assert d.get("animal"), (clip, who)
                for p, xy in d["animal"].items():
                    assert math.dist(xy, A[p]) <= TOL["prop"], (clip, f, who,
                                                                p)
                    n += 1
                seen.add(who)
    assert n > 1000 and seen == animals
