"""
Phase C1: anatomy and sockets (pam/rigs.py, library/rigs/).

Rig descriptions for the five figure classes, the format they share
(also for the families still to come), sockets on figures and props,
the validator's new checks, and the phase's completion tests: a cat's
paw placed on a prop by the solver, and the validator rejecting a dog
that holds a briefcase "in its hand".  The tests near the top need no
renderer; the traced ones at the bottom run pam_trace.py.
"""
import copy
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import trace_tools as tt
from pam import rigs
from pam.validate import validate_actions

RIGS = Path(__file__).resolve().parent / "rigs"


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


# ── the rig descriptions ─────────────────────────────────────────────────

def test_every_rig_description_is_well_formed():
    assert set(rigs.names()) == {"human", "alien", "dog", "cat",
                                 "governor",
                                 # Phase C5a: the quadruped builds
                                 "quadruped", "swimmer", "clam",
                                 "octopus"}
    for name in rigs.names():
        assert rigs.check(rigs.load(name)) == [], name


def test_every_figure_class_has_its_rig():
    from pam.figure import HumanGraph, AlienGraph, DogGraph, GovernorGraph
    from pam.cat import CatGraph
    want = {HumanGraph: "human", AlienGraph: "alien", DogGraph: "dog",
            CatGraph: "cat", GovernorGraph: "governor"}
    for cls, name in want.items():
        assert rigs.rig_name_for(object.__new__(cls)) == name
    for ft, name in (("human", "human"), (None, "human"), ("alien", "alien"),
                     ("dog", "dog"), ("quadruped", "dog"), ("cat", "cat"),
                     ("dodecahedron", "governor")):
        assert rigs.rig_name_for_type(ft) == name
    assert rigs.rig_name_for_type("human", "alien_female") == "alien"


def test_rig_joints_are_the_skeletons_joints():
    from pam.poses import JOINTS, ALIEN_JOINTS, DOG_JOINTS
    assert rigs.load("human")["joints"] == list(JOINTS)
    assert rigs.load("alien")["joints"] == list(ALIEN_JOINTS)
    assert rigs.load("dog")["joints"] == list(DOG_JOINTS)
    assert rigs.load("cat")["joints"] == list(DOG_JOINTS)  # extends dog
    assert rigs.load("governor")["joints"] == []
    assert rigs.load("governor")["ground_joint"] is None


def test_human_chains_are_the_solvers_old_table():
    from pam.constraints import CHAINS
    assert CHAINS == {
        "lwrist": ("lshoulder", "lelbow", "lwrist"),
        "rwrist": ("rshoulder", "relbow", "rwrist"),
        "lankle": ("lhip", "lknee", "lankle"),
        "rankle": ("rhip", "rknee", "rankle"),
    }
    human = rigs.load("human")
    assert rigs.straight_bend(human, "lwrist") == "back"
    assert rigs.straight_bend(human, "rankle") == "forward"


def test_dogs_and_cats_have_leg_chains():
    for name in ("dog", "cat"):
        chains = rigs.two_bone_chains(rigs.load(name))
        assert chains["fl_paw"] == ("fl_hip", "fl_knee", "fl_paw")
        assert set(chains) == {"fl_paw", "fr_paw", "rl_paw", "rr_paw"}
    # the tail is a chain the two-bone solver does not move
    assert rigs.solver_of(rigs.chain_spec(rigs.load("dog"), "tail")) \
        == "none"


def test_cat_extends_the_dog():
    cat, dog = rigs.load("cat"), rigs.load("dog")
    assert cat["sockets"] == dog["sockets"]
    assert cat["scale"] == "size" and dog["scale"] == "depth"
    assert rigs.role(cat, "manipulator")[0] == "paw_fl"
    assert rigs.role(dog, "manipulator")[0] == "mouth"


@pytest.mark.parametrize("name", ["swimmer", "octopus", "clam"])
def test_format_covers_the_families_to_come(name):
    """A figure that floats, limbs of many segments, a single hinge."""
    rig = rigs.load_file(RIGS / f"{name}.json")
    assert rigs.check(rig) == []
    if name == "swimmer":
        assert rig["ground_joint"] is None
        assert len(rig["chains"]["tail"]["joints"]) == 6
        assert rigs.two_bone_chains(rig) == {}
    if name == "octopus":
        assert all(rigs.solver_of(rigs.chain_spec(rig, c)) == "fabrik"
                   for c in rig["chains"])
    if name == "clam":
        assert rig["hinges"]["shell"]["joint"] == "hinge"


@pytest.mark.parametrize("change, says", [
    ({"family": "fish"}, "'family'"),
    ({"ground_joint": "foot"}, "ground_joint"),
    ({"chains": {"rwrist": {"joints": ["rshoulder", "rwrist"],
                            "solver": "two_bone"}}}, "three joints"),
    ({"chains": {"rwrist": {"joints": ["relbow", "rwrist", "lwrist"]}}},
     "must end at"),
    ({"chains": {"rwrist": {"joints": ["rshoulder", "relbow", "rwrist"],
                            "straight_bend": "sideways"}}}, "straight_bend"),
    ({"sockets": {"hat": {"joint": "crown"}}}, "'crown'"),
    ({"sockets": {"hat": {"joint": "head", "spin": 1}}}, "unknown key"),
    ({"roles": {"manipulator": ["claw"]}}, "'claw'"),
    ({"roles": {"juggler": ["hand_r"]}}, "unknown role"),
    ({"hinges": {"jaw": {"joint": "head", "parts": ["upper"]}}}, "two"),
    ({"tail_wag": True}, "unknown key"),
])
def test_check_reports_a_bad_rig(change, says):
    rig = copy.deepcopy(rigs.load("human"))
    rig.update(change)
    bad = rigs.check(rig)
    assert bad and any(says in b for b in bad), bad


# ── sockets on figures ───────────────────────────────────────────────────

def _old_on_head_of(fig, hat):
    """pam_player.py's spawn_prop placement before Phase C1."""
    sp = fig._apply_scale(fig.pose)
    hpos = sp["head"] + fig.offset
    head_r = fig.style.get("head_radius", 0.28) * fig._scale_sy
    return (float(hpos[0]),
            float(hpos[1]) + (head_r + 0.03 if hat else 0.0))


def _old_on_torso_of(fig):
    sp = fig._apply_scale(fig.pose)
    spos = sp["lshoulder"] + fig.offset
    hpos = sp["lhip"] + fig.offset
    return float(fig.offset[0]), float((spos[1] + hpos[1]) / 2)


@pytest.mark.parametrize("kind, build, scale, gender", [
    ("human", "default", 1.0, None),
    ("human", "broad", 0.8, "male"),
    ("human", "narrow", 0.48, "female"),
    ("human", "medium", 0.95, None),
    ("alien", "alien", 0.7, None),
])
def test_on_head_of_and_on_torso_of_place_props_as_before(kind, build,
                                                         scale, gender):
    from pam.figure import HumanGraph, AlienGraph
    from pam.poses import POSES
    cls = AlienGraph if kind == "alien" else HumanGraph
    poses = [None] if kind == "alien" else ["standing_front",
                                            "standing_side", "sitting"]
    for pose in poses:
        if pose is not None and pose not in POSES:
            continue
        fig = cls(offset=[0.7, -0.2, 0], build=build, scale_sx=scale * 1.1,
                  scale_sy=scale, gender=gender)
        if pose is not None:
            fig.set_pose(POSES[pose])
            fig.pose = POSES[pose]
        rig = rigs.rig_for(fig)
        got = rigs.socket_xy(fig, "head_top", from_pose=True)
        assert got == pytest.approx(_old_on_head_of(fig, True), abs=1e-12)
        got = rigs.socket_xy(fig, "head", from_pose=True)
        assert got == pytest.approx(_old_on_head_of(fig, False), abs=1e-12)
        got = rigs.socket_xy(fig, "chest", rig, from_pose=True)
        assert got == pytest.approx(_old_on_torso_of(fig), abs=1e-12)


def test_a_hand_socket_is_the_wrist():
    from pam.figure import HumanGraph
    fig = HumanGraph(offset=[1.0, 0, 0], scale_sx=0.6, scale_sy=0.6)
    c = fig.dots["rwrist"].get_center()
    assert rigs.socket_xy(fig, "hand_r") == pytest.approx((c[0], c[1]))


def test_a_dogs_mouth_is_on_the_side_it_faces():
    from pam.figure import DogGraph
    for facing, sign in (("right", 1), ("left", -1)):
        dog = DogGraph(offset=[0.5, -1.0, 0], facing=facing)
        h = dog.dots["head"].get_center()
        m = rigs.socket_xy(dog, "mouth")
        assert sign * (m[0] - h[0]) > 0          # in front of the head
        assert m[1] < h[1]                       # and below its center
        assert dist(m, h) == pytest.approx(dog.dots["head"].width / 2)
        back = rigs.socket_xy(dog, "back")       # offset [0, 0.1]
        sm = dog.dots["spine_mid"].get_center()
        assert back == pytest.approx((sm[0], sm[1] + 0.1))


def test_a_cats_sockets_grow_with_the_cat():
    from pam.cat import CatGraph
    small = CatGraph(offset=[0, 0, 0], size=0.5)
    big = CatGraph(offset=[0, 0, 0], size=1.0)
    d = [dist(rigs.socket_xy(c, "mouth"), c.dots["head"].get_center())
         for c in (small, big)]
    assert d[0] == pytest.approx(d[1] / 2, rel=1e-6)
    off = [rigs.socket_xy(c, "back")[1] - c.dots["spine_mid"].get_center()[1]
           for c in (small, big)]
    assert off == pytest.approx([0.05, 0.1])


def test_an_unknown_socket_is_a_key_error():
    from pam.figure import DogGraph
    with pytest.raises(KeyError):
        rigs.socket_xy(DogGraph(), "hand_r")


# ── the validator ────────────────────────────────────────────────────────

def _scene(*steps, dog="rex"):
    return [
        {"action": "cast", "characters": {
            "bob": {"pose": "standing_front", "offset": [-1.0, 0, 0]},
            dog: {"figure_type": "dog", "offset": [1.5, -1.2, 0]},
            "mio": {"figure_type": "cat", "offset": [3.0, -1.2, 0]}}},
        {"action": "props", "items": {
            "briefcase": {"type": "briefcase", "x": 0.0, "y": -2.0},
            "rock": {"type": "rock", "x": 2.4, "y": -2.2}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "fade_in", "who": dog},
        {"action": "fade_in", "who": "mio"},
        *steps]


def _found(actions, level="error"):
    return [(f.code, f.message) for f in validate_actions(actions).findings
            if f.level == level]


def test_validator_rejects_a_dog_holding_a_briefcase_in_its_hand():
    """The completion test of Phase C1 (validator half)."""
    bad = _found(_scene({"action": "prop_transition", "prop": "briefcase",
                         "attached": {"to": "rex", "joint": "rwrist"}}))
    assert len(bad) == 1
    code, msg = bad[0]
    assert code == "invalid-joint"
    assert "'rex' is a dog (quadruped) and has no joint 'rwrist'" in msg
    assert "'mouth'" in msg                      # and says what it can do
    bad = _found(_scene({"action": "prop_transition", "prop": "briefcase",
                         "attached": {"to": "rex", "socket": "hand_r"}}))
    assert [c for c, _ in bad] == ["unknown-socket"]
    assert "has no socket 'hand_r'" in bad[0][1] and "mouth" in bad[0][1]
    bad = _found(_scene({"action": "pick_up", "who": "rex",
                         "prop": "briefcase"}))
    assert ("not-capable" in [c for c, _ in bad]
            and "cannot pick_up" in bad[0][1])


def test_a_dog_may_hold_it_in_its_mouth():
    for att in ({"to": "rex", "socket": "mouth"}, {"to": "rex"}):
        steps = _scene({"action": "prop_transition", "prop": "briefcase",
                        "attached": att})
        assert _found(steps) == []
    # with no joint and no socket, a dog holds it with its mouth
    from pam.prop_states import World
    w = World()
    w.characters.add("rex")
    w.rigs["rex"] = "dog"
    norm = w.normalize({"to": "rex"})
    assert norm["socket"] == "mouth" and norm["joint"] == "head"
    w.rigs["bob"] = "human"
    w.characters.add("bob")
    assert w.normalize({"to": "bob"}) == {"to": "bob", "kind": "character",
                                          "joint": "rwrist", "mode": "held"}


def test_constraints_use_the_followers_own_limbs():
    def con(who, joint):
        return {"action": "sequence", "id": "s", "do": [
            {"action": "constrain", "id": "c", "type": "joint_to_prop",
             "who": who, "joint": joint, "prop": "rock", "point": "top"},
            {"action": "wait", "frames": 2}]}
    assert _found(_scene(con("mio", "fl_paw"))) == []
    assert _found(_scene(con("bob", "rwrist"))) == []
    bad = _found(_scene(con("rex", "rwrist")))
    assert [c for c, _ in bad] == ["invalid-joint"]
    assert "fl_paw" in bad[0][1]
    bad = _found(_scene(con("bob", "fl_paw")))
    assert [c for c, _ in bad] == ["invalid-joint"]


@pytest.mark.parametrize("step", [
    {"action": "walk_to", "who": "rex", "x": 1.0},
    {"action": "run_to", "who": "mio", "x": 1.0},
    {"action": "wave", "who": "rex"},
    {"action": "sit_down", "who": "rex"},
    {"action": "hand_to", "who": "bob", "target": "rex",
     "prop": "briefcase"},
    {"action": "pull_immovable", "who": "bob", "target": "rex"},
])
def test_an_action_the_rig_cannot_perform_is_an_error(step):
    bad = _found(_scene(step))
    assert "not-capable" in [c for c, _ in bad], bad


def test_actions_the_rig_can_perform_are_not_reported():
    ok = _scene({"action": "walk_to", "who": "bob", "x": 1.0},
                {"action": "trot_to", "prop": "rex", "x": 0.5},
                {"action": "say", "who": "rex", "text": "Woof."},
                {"action": "pick_up", "who": "bob", "prop": "briefcase"})
    assert [c for c, _ in _found(ok)] == []


def test_sockets_and_grips_on_props():
    good = {"action": "prop_transition", "prop": "briefcase",
            "attached": {"to": "rock", "socket": "top", "grip": "bottom"}}
    assert _found(_scene(good)) == []
    for att, code in (({"to": "rock", "socket": "lid"}, "unknown-socket"),
                      ({"to": "rock", "socket": "top", "point": "top"},
                       "bad-attach"),
                      ({"to": "rock", "grip": "top", "by": "bottom"},
                       "bad-attach"),
                      ({"to": "bob", "socket": "hand_r", "joint": "rwrist"},
                       "bad-attach")):
        bad = _found(_scene({"action": "prop_transition",
                             "prop": "briefcase", "attached": att}))
        assert [c for c, _ in bad] == [code], (att, bad)
    from pam.prop_states import World
    w = World()
    w.note_prop("rock", "rock")
    assert w.normalize({"to": "rock", "socket": "top", "grip": "bottom"}) \
        == {"to": "rock", "kind": "prop", "socket": "top", "point": "top",
            "mode": "on", "grip": "bottom", "by": "bottom"}


def test_reparent_prop_with_an_attachment_is_a_transition():
    from pam.prop_states import rewrite_reparents, uses_states
    step = {"action": "reparent_prop", "prop": "briefcase",
            "parent": {"to": "bob", "socket": "hand_r", "grip": "top"},
            "frames": 6}
    acts = rewrite_reparents([step, {"action": "parallel", "do": [step]}])
    assert acts[0] == {"action": "prop_transition", "prop": "briefcase",
                       "attached": step["parent"], "frames": 6}
    assert acts[1]["do"][0] == acts[0]
    assert uses_states(acts)
    legacy = [{"action": "reparent_prop", "prop": "briefcase",
               "parent": "rock"}]
    assert rewrite_reparents(legacy) is legacy
    assert _found(_scene(step)) == []
    bad = _found(_scene({**step, "parent": {"to": "rex",
                                            "socket": "hand_r"}}))
    assert [c for c, _ in bad] == ["unknown-socket"]


def test_build_aliases():
    from pam.builds import get_build, resolve_build, BUILDS
    assert resolve_build("medium") == "default"
    assert resolve_build("Stocky") == "broad"
    assert get_build("medium") == BUILDS["default"]
    bad = _found([{"action": "cast", "characters": {
        "a": {"build": "medium"}, "b": {"build": "stocky"},
        "c": {"build": "wiry"},
        "d": {"figure_type": "dog", "build": "stocky"}}}])
    assert [c for c, _ in bad] == ["unknown-build"]
    assert "'c'" in bad[0][1]


def test_fountain_quadruped_trots():
    sys.path.insert(0, str(tt.REPO))
    import fountain2pam as f2p
    acts = [{"action": "walk_to", "who": "donkey", "x": 1.0},
            {"action": "parallel", "do": [
                {"action": "run_to", "who": "donkey", "x": 2.0},
                {"action": "walk_to", "who": "balaam", "x": 2.0}]}]
    out = f2p._quadruped_locomotion(acts, {"donkey"})
    assert out[0] == {"action": "trot_to", "prop": "donkey", "x": 1.0}
    assert out[1]["do"][0] == {"action": "trot_to", "prop": "donkey",
                               "x": 2.0}
    assert out[1]["do"][1] == acts[1]["do"][1]


FOUNTAIN = """Title: Rigs

[[ CHARACTER: name=balaam type=human gender=male build=medium scale=0.80 label=Balaam ]]
[[ CHARACTER: name=donkey type=quadruped gender=female build=stocky scale=0.60 label=Donkey ]]

EXT. TERRACE - DAY

BALAAM walks to the steps.

DONKEY
Meter's running.

BALAAM
Already?
"""


def test_fountain_character_lines_make_a_four_legged_figure(tmp_path):
    pytest.importorskip("screenplain")
    src = tmp_path / "rigs.fountain"
    src.write_text(FOUNTAIN)
    proc = subprocess.run(
        [sys.executable, str(tt.REPO / "fountain2pam.py"), str(src)],
        cwd=tmp_path, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-2000:]
    acts = json.loads((tmp_path / "rigs.json").read_text())
    cast = next(s for s in acts if s.get("action") == "cast")["characters"]
    assert cast["donkey"]["figure_type"] == "dog"
    assert cast["donkey"]["build"] == "stocky"
    assert cast["balaam"]["figure_type"] == "human"
    assert cast["balaam"]["build"] == "medium"
    assert cast["donkey"]["pose"] == "dog_standing"
    rep = validate_actions(acts)
    assert rep.errors == [], [f.format() for f in rep.errors]
    # and it plays: the donkey is a dog for now (Phase C5 gives her a
    # build of her own)
    trace, _ = tt.trace_actions(acts, tmp_path, name="rigs_run.json")
    assert trace["cast"]["donkey"]["class"] == "DogGraph"
    assert trace["cast"]["balaam"]["class"] == "HumanGraph"


# ── traced: the completion test and sockets in the trace ────────────────

C1_SCENE = [
    {"action": "cast", "characters": {
        "mio": {"figure_type": "cat", "offset": [-1.0, -1.2, 0]},
        "rex": {"figure_type": "dog", "offset": [2.0, -1.2, 0]},
        "bob": {"pose": "standing_front", "offset": [0.4, 0, 0],
                "scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"}}}},
    {"action": "props", "rt": 0.2, "items": {
        "ball": {"type": "rock", "x": -0.35, "y": -1.55},
        "mug": {"type": "bowl", "x": 1.0, "y": -2.0},
        "bone": {"type": "quill", "x": 2.6, "y": -2.0}}},
    {"action": "fade_in", "who": "mio", "rt": 0.2},
    {"action": "fade_in", "who": "rex", "rt": 0.2},
    {"action": "fade_in", "who": "bob", "rt": 0.2},
    {"action": "sequence", "id": "paw", "do": [
        {"action": "constrain", "id": "pat", "type": "joint_to_prop",
         "who": "mio", "joint": "fl_paw", "prop": "ball", "point": "top",
         "blend": 4},
        {"action": "wait", "frames": 10}]},
    {"action": "prop_transition", "prop": "bone",
     "attached": {"to": "rex", "socket": "mouth"}},
    {"action": "reparent_prop", "prop": "mug",
     "parent": {"to": "bob", "socket": "hand_r", "grip": "bottom"},
     "frames": 6},
    {"action": "wait", "frames": 4},
]


@pytest.fixture(scope="module")
def c1_trace(tmp_path_factory):
    d = tmp_path_factory.mktemp("c1")
    trace, log = tt.trace_actions(C1_SCENE, d)
    trace["_dir"] = str(d)
    return trace


def test_validator_accepts_the_traced_scene():
    assert validate_actions(C1_SCENE).errors == []


def test_cats_paw_placed_on_a_prop_by_the_solver(c1_trace):
    """The completion test of Phase C1 (solver half)."""
    (c,) = c1_trace["constraints"]
    assert c["joints"] == ["fl_hip", "fl_knee", "fl_paw"]
    assert c["max_shortfall"] == pytest.approx(0.0)
    (piece,) = [p for p in c1_trace["tracks"]["mio"]
                if p["kind"] == "sampled"]
    rec = tt.prop_object(c1_trace, "ball")
    first = piece["frames"][0]
    l1 = dist(first["fl_hip"], first["fl_knee"])
    l2 = dist(first["fl_knee"], first["fl_paw"])
    for i, fr in enumerate(piece["frames"]):
        f = piece["f0"] + i
        x, y, w, h = tt.prop_box(c1_trace, rec, f)
        if i >= 4:                              # after the blend
            assert dist(fr["fl_paw"], (x, y + h / 2)) < 2e-3
        assert dist(fr["fl_hip"], fr["fl_knee"]) == pytest.approx(l1,
                                                                 abs=2e-3)
        assert dist(fr["fl_knee"], fr["fl_paw"]) == pytest.approx(l2,
                                                                 abs=2e-3)


def test_sockets_are_recorded_and_placed(c1_trace):
    atts = {e["prop"]: e["attach"] for e in c1_trace["events"]
            if e.get("event") == "prop_attached"}
    assert atts["bone"]["socket"] == "mouth"
    assert atts["bone"]["joint"] == "head"
    assert atts["mug"]["socket"] == "hand_r"
    assert atts["mug"]["grip"] == "bottom"
    last = int(round(c1_trace["duration"] * c1_trace["fps"])) - 1
    rex = tt.figure_frames(c1_trace, "rex")[last]
    bob = tt.figure_frames(c1_trace, "bob")[last]
    hr = c1_trace["cast"]["rex"]["head_radius"]
    x, y, w, h = tt.prop_box(c1_trace, tt.prop_object(c1_trace, "bone"),
                             last)
    assert dist((x, y), rex["head"]) == pytest.approx(hr, abs=3e-3)
    assert x > rex["head"][0] and y < rex["head"][1]   # faces right
    x, y, w, h = tt.prop_box(c1_trace, tt.prop_object(c1_trace, "mug"), last)
    assert dist((x, y - h / 2), bob["rwrist"]) < 2e-3


def _blender_cmd(script, *args):
    import importlib.util
    if importlib.util.find_spec("bpy") is not None:
        return [sys.executable, str(script), *map(str, args)]
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        return [blender, "--background", "--python-exit-code", "1",
                "--python", str(script), "--", *map(str, args)]
    return None


def test_sockets_resolve_to_the_same_places_in_blender(c1_trace, tmp_path):
    d = Path(c1_trace["_dir"])
    trace = d / "scene.trace.json"
    blend = tmp_path / "scene.blend"
    cmd = _blender_cmd(tt.REPO / "trace2blender.py", trace, blend,
                       "--parity")
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    probe = tmp_path / "probe.json"
    proc = subprocess.run(
        _blender_cmd(tt.REPO / "tests" / "blender_parity_probe.py", blend,
                     trace, probe),
        cwd=tmp_path, env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    P = json.loads(probe.read_text())
    last = len(P["frames"]) - 1
    for name in ("bone", "mug"):
        rec = tt.prop_object(c1_trace, name)
        x, y, w, h = tt.prop_box(c1_trace, rec, last)
        key = next(k for k, root in P["props"].items()
                   if root.startswith(f"prop.{name}."))
        loc = P["frames"][last]["props"][key]["loc"]
        assert dist(loc, (x, y)) < 2e-3, name


# ── two fixes found during Phase C1 ─────────────────────────────────────

FACING_SCENE = [
    {"action": "cast", "characters": {
        "mio": {"figure_type": "cat", "offset": [-1.5, -1.2, 0],
                "facing": "left", "size": 0.8},
        "rex": {"figure_type": "dog", "offset": [1.5, -1.2, 0],
                "facing": "left"},
        "max": {"figure_type": "dog", "offset": [4.0, -1.2, 0]}}},
    {"action": "props", "rt": 0.2, "items": {
        "bone": {"type": "quill", "x": 0.0, "y": -2.2}}},
    {"action": "fade_in", "who": "mio", "rt": 0.2},
    {"action": "fade_in", "who": "rex", "rt": 0.2},
    {"action": "fade_in", "who": "max", "rt": 0.2},
    {"action": "prop_transition", "prop": "bone",
     "attached": {"to": "rex", "socket": "mouth"}},
    {"action": "wait", "frames": 6},
]


@pytest.fixture(scope="module")
def facing_trace(tmp_path_factory):
    d = tmp_path_factory.mktemp("facing")
    trace, _ = tt.trace_actions(FACING_SCENE, d)
    trace["_dir"] = str(d)
    return trace


def _last(trace):
    return int(round(trace["duration"] * trace["fps"])) - 1


def test_a_dog_in_the_cast_faces_the_way_it_is_told(facing_trace):
    """Before, the cast's default pose made every dog face right."""
    f = _last(facing_trace)
    rex = tt.figure_frames(facing_trace, "rex")[f]
    mx = tt.figure_frames(facing_trace, "max")[f]
    assert rex["head"][0] < rex["tail"][0]          # faces left
    assert mx["head"][0] > mx["tail"][0]            # the default: right
    x, y, w, h = tt.prop_box(facing_trace,
                             tt.prop_object(facing_trace, "bone"), f)
    assert x < rex["head"][0]                       # in its mouth, in front


def test_a_cat_is_on_stage_after_it_fades_in(facing_trace):
    """Before, the tracer read a cat's hidden neck edge and called it off
    stage."""
    rows = facing_trace["visibility"]["mio"]
    assert rows[-1][1] is True and rows[-1][2] == pytest.approx(1.0)
    mio = tt.figure_frames(facing_trace, "mio")[_last(facing_trace)]
    assert mio["head"][0] < mio["tail"][0]          # a cat faced left too


def test_the_cat_is_built_in_blender(facing_trace, tmp_path):
    d = Path(facing_trace["_dir"])
    trace = d / "scene.trace.json"
    blend = tmp_path / "scene.blend"
    cmd = _blender_cmd(tt.REPO / "trace2blender.py", trace, blend,
                       "--parity")
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    probe = tmp_path / "probe.json"
    proc = subprocess.run(
        _blender_cmd(tt.REPO / "tests" / "blender_parity_probe.py", blend,
                     trace, probe),
        cwd=tmp_path, env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    P = json.loads(probe.read_text())
    f = len(P["frames"]) - 1
    want = tt.figure_frames(facing_trace, "mio")[f]
    got = P["frames"][f]["figures"]["mio"]
    assert got["vis"] is True
    for j in ("head", "fl_paw", "tail"):
        assert dist(got["joints"][j], want[j]) < 2e-3, j
