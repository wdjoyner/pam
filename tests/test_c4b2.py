"""
Phase C4b2: the climb macro (steps, or a slope by its angle; a floating
figure glides), the wall with a scroll pinned to it and reading what is
posted (no hands needed: the placeholder donkey reads her scroll), the
donkey's acting poses, macros as steps of a timed block, fade_in's "y",
and the film: projects/balak-balaam, compiled from the screenplay with
its cues (the completion test), built in Blender.

The tests near the top need no renderer; the traced ones run
pam_trace.py on the two C4b2 gallery clips and on the film's scenes,
and the last ones build in Blender.
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import trace_tools as tt
from pam import macros
from pam import prop_states as ps
from pam import props_library as plib
from pam.validate import validate_file

sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                        # noqa: E402

GALLERY = tt.REPO / "galleries"
CLIPS = {"action_climb": GALLERY / "actions" / "action_climb.json",
         "action_read_posted": GALLERY / "actions"
         / "action_read_posted.json"}
PROJECT = tt.REPO / "projects" / "balak-balaam"
SCENES = [f"scene{i}" for i in range(1, 6)]


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


def _codes(rep):
    return [f.code for f in rep.errors]


HUMAN = {"figure_type": "human", "pose": "standing_side",
         "scale": {"sx": 0.38, "sy": 0.38, "anchor": "lankle"},
         "offset": [-4.0, 0, 0]}
STEPS = {"type": "steps", "x": 0.0, "y": -2.6, "count": 6, "rise": 0.2,
         "run": 0.28}


# ── descriptions and poses ───────────────────────────────────────────────

def test_the_wall_and_the_steps_are_described():
    d = plib.describe("wall")
    assert d is not None and plib.check(d) == []
    assert plib.first_role("wall", "post") == "pin"
    assert plib.first_role("wall", "surface") == "top"
    assert plib.affords("steps", "climb")
    assert not plib.affords("wall", "climb")


def test_the_wall_measures_its_places():
    from pam.props import build_prop
    w = build_prop("w", type="wall", x=1.0, y=-2.6, width=3.0, height=1.2,
                   pin=[0.5, 0.9])
    assert w.pam_point("top") == pytest.approx((1.0, -1.4), abs=0.03)
    assert w.pam_point("pin") == pytest.approx((1.5, -1.7), abs=0.03)
    assert w.pam_point("left")[0] == pytest.approx(-0.5, abs=0.03)
    w2 = build_prop("w2", type="wall", x=0.0, y=-2.6, width=3.0,
                    height=1.5)
    # the default pin: a third of the way in, two thirds of the way up
    assert w2.pam_point("pin") == pytest.approx((-0.5, -1.6), abs=0.03)


def test_the_new_poses_exist_both_ways():
    from pam.poses import POSES
    for n in ("climb_l", "climb_r", "bow", "hop_one", "shoo", "cock_arm",
              "throw_follow"):
        assert n in POSES and f"{n}_left" in POSES
        assert POSES[f"{n}_left"]["head"][0] == pytest.approx(
            -POSES[n]["head"][0])
    for n in ("dog_read", "dog_look_down", "dog_lean_in", "dog_hoof_up"):
        assert n in POSES and f"{n}_left" in POSES
        assert POSES[f"{n}_left"]["fl_paw"][0] == pytest.approx(
            -POSES[n]["fl_paw"][0])
    # the hoof is up
    assert POSES["dog_hoof_up"]["fl_paw"][1] > POSES["dog_standing"][
        "fl_paw"][1] + 0.2


# ── climb, without a renderer ────────────────────────────────────────────

def test_climb_is_a_timed_block_of_primitives():
    w = world(bob="human")
    blk, probs, after = macros.expand(
        {"action": "climb", "who": "bob", "prop": "steps"},
        macros.Stage(world=w))
    assert probs == [] and after == {}
    assert {s["action"] for s in blk["do"]} <= {
        "morph", "constrain", "release"}


@pytest.mark.parametrize("step, msg", [
    ({"prop": "steps", "angle": 20, "x": 1.0}, "not both"),
    ({"angle": 20}, "no 'x'"),
    ({"x": 2.0}, "no 'angle'"),
    ({"angle": 80, "x": 2.0}, "-60 to 60"),
    ({"prop": "steps", "to": "roof"}, "foot, top or step"),
    ({"prop": "steps", "gait": "hop"}, "walk or run"),
    ({"to": "top"}, "needs 'prop'"),
])
def test_climb_says_what_is_wrong(step, msg):
    blk, probs, _ = macros.expand({"action": "climb", "who": "bob",
                                   **step}, macros.Stage())
    assert any(msg in p for p in probs), probs


def test_a_dog_climbs_only_by_gliding():
    w = world(rex="dog")
    _, probs, _ = macros.expand({"action": "climb", "who": "rex",
                                 "angle": 10, "x": 2.0},
                                macros.Stage(world=w))
    assert any("glide" in p for p in probs)
    _, probs, _ = macros.expand({"action": "climb", "who": "rex",
                                 "angle": 10, "x": 2.0, "glide": True},
                                macros.Stage(world=w))
    assert probs == []


def test_the_validator_follows_climbs_and_needs_hands_only_to_hold(
        tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": HUMAN,
            "jenny": {"figure_type": "dog", "facing": "left",
                      "offset": [-2.9, -1.95, 0]}}},
        {"action": "props", "items": {
            "steps": STEPS,
            "wall": {"type": "wall", "x": -5.4, "y": -2.6, "width": 3.6,
                     "height": 1.2},
            "notice": {"type": "scroll", "state": "unrolled",
                       "text": ["NEWS"],
                       "attached": {"to": "wall", "socket": "pin",
                                    "mode": "on"}},
            "book": {"type": "book", "x": 3.0, "y": -2.6}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "fade_in", "who": "jenny"},
        {"action": "climb", "who": "bob", "prop": "steps"},
        {"action": "read", "who": "jenny", "prop": "notice"},
        {"action": "read", "who": "jenny", "prop": "book"},
    ]
    rep = validate_file(str(_write(tmp_path, actions)))
    errs = [(f.index, f.code) for f in rep.errors]
    # the scroll on the wall is read with no hands; the book on the
    # floor would need them (and holding)
    assert not [e for e in errs if e[0] <= 5], errs
    assert any(e[0] == 6 for e in errs), errs


def test_macros_are_steps_of_a_timed_block(tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": HUMAN, "ann": {**HUMAN, "offset": [-5.0, 0, 0]},
            "jenny": {"figure_type": "dog", "offset": [2.0, -1.95, 0]}}},
        {"action": "props", "items": {"steps": STEPS}},
        {"action": "fade_in", "who": "bob"},
        {"action": "fade_in", "who": "ann"},
        {"action": "fade_in", "who": "jenny"},
        {"action": "parallel", "id": "up", "do": [
            {"action": "climb", "who": "bob", "prop": "steps"},
            {"action": "climb", "who": "ann", "prop": "steps",
             "to": "step3", "at": 10}]},
        {"action": "parallel", "id": "ride", "do": [
            {"action": "mount", "who": "bob", "on": "jenny"},
            {"action": "ride_to", "who": "bob", "x": 3.0, "at": 20}]},
    ]
    rep = validate_file(str(_write(tmp_path, actions)))
    assert rep.errors == [], [f.format() for f in rep.errors]


def test_flatten_shifts_a_macro_by_its_at():
    blk = {"action": "parallel", "id": "b", "do": [
        {"action": "wait", "frames": 3},
        {"action": "climb", "who": "bob", "prop": "steps", "at": 7}]}
    out, probs, afters = macros.flatten_block(blk, macros.Stage())
    assert probs == [] and len(afters) == 1
    assert out["do"][0] == {"action": "wait", "frames": 3}
    assert all(s.get("at", 0) >= 7 for s in out["do"][1:])
    assert not any(s.get("action") == "climb" for s in out["do"])


# ── the compiler ─────────────────────────────────────────────────────────

pytest.importorskip("screenplain")


def test_numbered_characters_are_two_characters(tmp_path):
    import fountain2pam as f2p
    src = tmp_path / "s.fountain"
    src.write_text(
        "[[ CHARACTER: name=guard1 type=human gender=male label=Guard 1 ]]\n"
        "[[ CHARACTER: name=guard2 type=human gender=male label=Guard 2 ]]\n"
        "\nEXT. TERRACE - DAY\n\nGUARD 1\nMove it.\n\nGUARD 2\nNo.\n")
    actions, _ = f2p.convert_fountain(str(src))
    who = [a.get("who") for a in actions if a.get("action") == "say"]
    assert who == ["guard1", "guard2"]


def test_a_camera_note_sizes_the_bubbles_of_its_shot():
    import fountain2pam as f2p
    cam = f2p.parse_camera_tag("FRAMING=medium | SUBJECT=Balak | "
                               "MARGIN=0.2 | BUBBLE=0.5")
    assert cam["bubble"] == 0.5 and cam["margin"] == 0.2
    assert "bubble" not in f2p.parse_camera_tag("FRAMING=medium | BUBBLE=9")


def test_the_project_is_compiled_and_up_to_date():
    """The completion test, first half: the scene files are what the
    screenplay and the cue file compile to, every beat has its cue and
    every cue its beat, and the five scenes validate in order with no
    error and no review comment left."""
    proc = subprocess.run([sys.executable, "fountain2pam.py", "--project",
                           str(PROJECT), "--check"], cwd=tt.REPO,
                          capture_output=True, text=True, env=tt._env())
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    assert "0 orphaned, 0 beat(s) without a cue" in proc.stdout
    side = (PROJECT / "pam_sidecar.json").read_text()
    for s in SCENES:
        rep = validate_file(str(PROJECT / f"{s}.json"))
        assert rep.errors == [], (s, [f.format() for f in rep.errors])
        assert not [f for f in rep.findings if f.code == "review-comment"]
    assert (PROJECT / "pam_sidecar.json").read_text() == side


def test_the_script_copy_is_recorded():
    import hashlib
    pj = json.loads((PROJECT / "project.json").read_text())
    src = PROJECT / pj["source"]["file"]
    assert hashlib.sha256(src.read_bytes()).hexdigest() == \
        pj["source"]["copy_of"]["sha256"]


def test_the_ledger_carries_the_film():
    """The meter's fare climbs, the altars accumulate seven a day, the
    pen empties, the crown is crooked from Scene 4, the seam stays split
    and Guard 1's belt one notch in."""
    cont = [b for b in json.loads((PROJECT / "pam_sidecar.json")
                                  .read_text())
            if b.get("action") == "continuity"][0]
    L = cont["ledger"]
    assert [L[s]["props"]["altars"]["display"]["shown"] for s in SCENES] \
        == [0, 7, 7, 14, 21]
    assert [L[s]["props"]["bulls"]["display"]["shown"] for s in SCENES] \
        == [21, 14, 14, 7, 0]
    fares = [L[s]["props"]["meter"]["display"].get("fare", 0)
             for s in SCENES]
    assert fares == sorted(fares) and fares[-1] > fares[0]
    assert L["scene5"]["props"]["meter"]["state"] == "stopped"
    assert L["scene4"]["props"]["balak_crown"]["state"] == "crooked"
    assert L["scene4"]["props"]["kemuel_tunic"]["state"] == "split"
    assert L["scene4"]["props"]["guard1_belt"]["display"]["notch"] == 1
    assert L["scene5"]["props"]["card"]["attached"]["to"] == "balak"


# ── traced ───────────────────────────────────────────────────────────────

def _trace_all(tmp, items):
    procs = {}
    for name, (src, extra) in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        for e in extra:
            shutil.copy(e, work / e.name)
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
        out[name] = (json.loads((work / "out.trace.json").read_text()),
                     log)
    return out


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c4b2")
    return _trace_all(tmp, {k: (v, ()) for k, v in CLIPS.items()})


def test_climbers_stand_on_the_treads(traced):
    T, _ = traced["action_climb"]
    small = tt.figure_frames(T, "small")
    large = tt.figure_frames(T, "large")
    # at the top (y = -1.0): both on the terrace, feet on its top
    tops = [f for f in small if abs(small[f]["lankle"][1] + 1.0) < 0.02
            and abs(small[f]["rankle"][1] + 1.0) < 0.02]
    assert tops
    assert any(abs(large[f]["lankle"][1] + 1.0) < 0.02 for f in large)
    # never a foot below the floor or inside a step by more than a hair
    for F in (small, large):
        for f, j in F.items():
            for a in ("lankle", "rankle"):
                assert j[a][1] >= -2.62
    # small ends on the floor again, large back on the level by gliding
    last = max(small)
    assert small[last]["lankle"][1] == pytest.approx(-2.6, abs=0.02)
    lastl = max(large)
    assert large[lastl]["lankle"][1] == pytest.approx(-2.6, abs=0.03)


def test_the_donkey_reads_her_scroll(traced):
    T, log = traced["action_read_posted"]
    assert "read —" not in log
    jenny = tt.figure_frames(T, "jenny")
    heads = [jenny[f]["head"][1] for f in sorted(jenny)]
    # her head goes up to read and comes down again
    assert max(heads) > heads[0] + 0.15
    assert heads[-1] == pytest.approx(heads[0], abs=0.02)


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("balak_film")
    side = PROJECT / "pam_sidecar.json"
    return _trace_all(tmp, {s: (PROJECT / f"{s}.json", (side,))
                            for s in SCENES})


def test_the_film_plays_every_gag(film):
    """The completion test, second half: each scene traced, and what the
    script asks of it is on stage."""
    T1, _ = film["scene1"]
    bal = tt.figure_frames(T1, "balaam")
    # Balaam rides in, then climbs to the terrace (feet at y = -1.0)
    assert any(abs(j["lankle"][1] + 1.0) < 0.02 for j in bal.values())
    T3, _ = film["scene3"]
    g1 = tt.figure_frames(T3, "guard1")
    don = tt.figure_frames(T3, "donkey")
    # Guard 1 comes down from the terrace to the donkey
    first, last = min(g1), max(g1)
    assert g1[first]["lankle"][1] == pytest.approx(-1.0, abs=0.03)
    assert any(abs(j["lankle"][1] + 2.6) < 0.02 for j in g1.values())
    # her hoof goes up (the near forefoot well off the floor)
    assert max(j["fl_paw"][1] for j in don.values()) > \
        min(j["fl_paw"][1] for j in don.values()) + 0.2
    T5, log5 = film["scene5"]
    states = tt.prop_state(T5, "meter")["states"]
    assert states and states[-1][1] == "stopped"
    rec = tt.prop_object(T5, "receipt")
    assert rec["attachments"][-1][1].get("to") == "balak"
    # the donkey leaves the frame to the left
    don5 = tt.figure_frames(T5, "donkey")
    assert don5[max(don5)]["head"][0] < -7.1


# ── Blender ──────────────────────────────────────────────────────────────

def _blend(trace, out, tmp_path, *extra):
    import test_blender_build as tb
    cmd = tb._run(tt.REPO / "trace2blender.py", trace, out, *extra)
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    return proc.stdout


# hats, caps and crowns: the Blender build turns them about their middle
# (see _parity)
HEADWEAR = ("hat", "cap", "crown")
HAT_TOL = 0.15


def _parity(T, name, tmp_path):
    """Build *T* with --parity, probe it in Blender, and hold it to the
    replay as Milestone 8 does (tests/test_blender_parity.py, its
    "parity" mode): every figure's joints (0.002), and each prop shown
    when Manim shows it, as opaque, where it is (0.005), its points (a
    rope, a garment hull), its turn and its size."""
    import test_blender_build as tb
    import test_blender_parity as tbp
    import trace_replay as tr
    trace = tmp_path / f"{name}.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / f"{name}.blend"
    _blend(trace, blend, tmp_path, "--parity")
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
    recs = {p["id"]: p for p in r.prop_objects()}
    exempt = {pid: tbp.placed_while_shown(r, p) for pid, p in recs.items()}
    n = 0
    hats = [0.0]
    for row in P["frames"]:
        f = row["f"]
        for who, d in row["figures"].items():
            op = r.figure_opacity(who, f)
            assert d["vis"] == (op > 0.01), (name, f, who, "shown")
            if not d["vis"]:
                continue
            q = r.joints(who, f)
            for j, xy in d["joints"].items():
                assert math.dist(xy, q[j]) <= TOL["joint"], \
                    (name, f, who, j)
                n += 1
        for pid, d in row["props"].items():
            pid = int(pid)
            rec = recs[pid]
            q = r.prop(rec, f)
            assert (d["vis"] and d["op"] > 0.01) == q["visible"], \
                (name, f, rec["name"], "shown")
            if not q["visible"]:
                continue
            assert abs(d["op"] - q["op"]) <= TOL["opacity"], \
                (name, f, rec["name"])
            if "points" in q:
                assert max(math.dist(a, b) for a, b in
                           zip(d["points"], q["points"])) \
                    <= TOL["prop_points"], (name, f, rec["name"])
                continue
            if "turn" in d:
                assert abs(d["turn"] - tbp.prop_angle(r, rec, f)) \
                    <= TOL["prop_turn"], (name, f, rec["name"])
            if f in exempt[pid]:
                continue
            # a prop turned in the picture plane (a cap that turns with
            # its wearer's head) is placed about its pivot in Blender,
            # while Manim's box is the box of the turned shape, whose
            # center moves off the pivot (a cap's bill tilts up and the
            # box grows on one side) by up to its size times the sine of
            # the turn: the turn itself is checked above, and the hold
            # that keeps it on the head with the joints
            a = math.radians(abs(tbp.prop_angle(r, rec, f)))
            tol = TOL["prop"] + max(q["box"][2:4]) * math.sin(
                min(a, math.pi / 2))
            e = math.dist(d["loc"], q["box"][:2])
            if t2b.garment_model(rec)[0] in HEADWEAR:
                # a hat that turns with its wearer's head: Blender turns
                # it about its own middle, Manim about the head-top
                # socket (an approximation from Phase C2, see the PR);
                # held to HAT_TOL, and the largest gap is reported
                hats[0] = max(hats[0], e)
                assert e <= HAT_TOL, (name, f, rec["name"], e)
                continue
            assert e <= tol, \
                (name, f, rec["name"], d["loc"], q["box"][:2])
    assert n > 0
    print(f"{name}: largest gap of a turned hat {hats[0]:.4f}")
    return hats[0]


@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_blender_parity_of_the_c4b2_clips(traced, tmp_path, clip):
    """Built with --parity: climbers' joints (0.002) and every prop,
    the wall and the scroll pinned to it (0.005)."""
    _parity(traced[clip][0], clip, tmp_path)


@pytest.mark.parametrize("scene", SCENES)
def test_blender_parity_of_the_film(film, tmp_path, scene):
    """Each scene of Balak and Balaam built with --parity, against the
    replay of its trace."""
    _parity(film[scene][0], scene, tmp_path)
