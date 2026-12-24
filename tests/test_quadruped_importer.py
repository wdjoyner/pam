"""Milestone 11b.2: the quadruped importer
(library/blender/quadruped/importer.py, trace2blender.py --quadrupeds).

Without a renderer:
  * --quadrupeds SPEC ("auto", names, name=asset) and what it refuses;
    the lanes David approved (Shepard -0.85, the donkey -1.0) and
    --quadruped-lanes;
  * the trace frame a Blender frame shows; which way an animal faces on
    a frame between two trace frames at a turn; a rider's lane rows
    (into the lane while the lock blends in, out after the release,
    staying when the ride runs to the end); which figure a prop is on;
  * trace2blender.py: the options are off by default, and a build
    without them never imports the importer.

Traced (tests/milestone11b/quadrupeds.json: both species, both facings,
two sizes each, a sit, a turn, a lying dog, speech, an ear cue, a fade,
a meter on a donkey's head, a rider):
  * the samples the importer hands the solver: every Blender frame, the
    control's joints, the face row of the trace frame shown, and at the
    turn the facing the body has.

In Blender (bpy, a blender program on PATH, or BLENDER):
  * the fixture built by default and with --parity, reopened and
    checked by library/blender/quadruped/verify_import.py: joints,
    inferred controls and sockets, soles on the film floor, lanes, no
    double scaling, visibility, the rider on the saddle, and frames
    sought out of order;
  * everything that is not an animal, its rider or what they carry is
    where a build without --quadrupeds puts it; the rigid animals are
    hidden, or kept with --quadruped-control.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                               # noqa: E402
from trace_replay import Replay                           # noqa: E402
from library.blender.quadruped import contract as c, importer  # noqa: E402

FIXTURE = tt.REPO / "tests" / "milestone11b" / "quadrupeds.json"
QUAD = tt.REPO / "library" / "blender" / "quadruped"


def _cast(**builds):
    return {"cast": {n: ({"animal": {"build": b}} if b else {})
                     for n, b in builds.items()}}


# ── options ──────────────────────────────────────────────────────────────

def test_which_animals_get_an_armature():
    T = _cast(shepard="sheepdog", donkey="donkey", polly="poodle",
              isaac=None)
    assert importer.asset_names(T, "auto") == [("shepard", "shepard"),
                                               ("donkey", "donkey")]
    assert importer.asset_names(T, "donkey") == [("donkey", "donkey")]
    assert importer.asset_names(T, "shepard=shepard, donkey") == [
        ("shepard", "shepard"), ("donkey", "donkey")]
    assert importer.asset_names(_cast(isaac=None), "auto") == []
    for spec, msg in (("isaac", "not an animal"), ("nobody", "not an animal"),
                      ("polly", "no quadruped asset"),
                      ("donkey=horse", "no quadruped asset"),
                      ("donkey=shepard", "is a sheepdog")):
        with pytest.raises(ValueError, match=msg):
            importer.asset_names(T, spec)


def test_the_lanes():
    names = [("shepard", "shepard"), ("jenny", "donkey")]
    assert importer.LANES == {"shepard": -0.85, "donkey": -1.0}
    assert importer.parse_lanes(None, names) == {"shepard": -0.85,
                                                 "jenny": -1.0}
    assert importer.parse_lanes("jenny=-1.2", names) == {"shepard": -0.85,
                                                         "jenny": -1.2}
    for spec, msg in (("isaac=1", "not one of the animals"),
                      ("jenny=near", "not a number"),
                      ("jenny=nan", "not a number")):
        with pytest.raises(ValueError, match=msg):
            importer.parse_lanes(spec, names)


def test_the_options_are_off_by_default():
    opt = t2b.Options()
    assert opt.quadrupeds is None and opt.quadruped_lanes is None
    assert opt.quadruped_control is False
    src = (tt.REPO / "trace2blender.py").read_text()
    # the importer is imported in one place, behind the option
    assert src.count("quadruped import importer") == 1
    assert "if opt.quadrupeds:" in src
    body = src.split("def build_quadrupeds")[1].split("\ndef ")[0]
    assert "from library.blender.quadruped import importer" in body


# ── frames, turns, riders, props ─────────────────────────────────────────

def test_the_trace_frame_a_blender_frame_shows():
    assert [importer.trace_frame(b, 30, 15) for b in (1, 2, 3, 4, 21)] == [
        0, 0, 1, 1, 10]
    assert [importer.trace_frame(b, 15, 15) for b in (1, 2, 3)] == [0, 1, 2]


def test_facing_between_two_trace_frames():
    right = {"spine_front": (1.0, 0.0), "spine_rear": (0.2, 0.0)}
    left = {"spine_front": (0.2, 0.0), "spine_rear": (1.0, 0.0)}
    flat = {"spine_front": (0.5, 0.0), "spine_rear": (0.5, 0.0)}
    assert importer.facing_of(left, "right", "right") == "right"   # agreed
    assert importer.facing_of(right, "right", "left") == "right"
    assert importer.facing_of(left, "right", "left") == "left"
    assert importer.facing_of(flat, "right", "left") == "right"


def _ride(f0, f1, blend=4, who="balaam", on="donkey"):
    return dict(who=who, on=on, f0=f0, f1=f1, blend=blend, joint="lhip",
                socket="saddle", offset=[0.0, 0.0])


def test_a_riders_lane():
    lanes = {"donkey": -1.0}
    # Balak Scene 1: on at 63, off at 677, on again at 716 to the end
    rides = [_ride(63, 677), _ride(716, 828, blend=10)]
    keys = importer.lane_keys(rides, lanes, "balaam", 828)
    assert keys == [(0, 0.0), (63, 0.0), (67, -1.0), (677, -1.0),
                    (681, 0.0), (716, 0.0), (726, -1.0), (828, -1.0)]
    assert importer.lane_at(keys, 0) == 0.0
    assert importer.lane_at(keys, 65) == pytest.approx(-0.5)
    assert importer.lane_at(keys, 400) == -1.0
    assert importer.lane_at(keys, 679) == pytest.approx(-0.5)
    assert importer.lane_at(keys, 900) == -1.0
    assert importer.lane_keys(rides, lanes, "kemuel", 828) == [(0, 0.0)]


def _in_lane(rides, lanes, who, last):
    """The keyed lane on every trace frame, with what a lock demands:
    exactly the animal's lane on every frame the lock holds."""
    keys = importer.lane_keys(rides, lanes, who, last)
    assert [f for f, _ in keys] == sorted({f for f, _ in keys})
    got = [importer.lane_at(keys, f) for f in range(last + 1)]
    for f in range(last + 1):
        assert got[f] == pytest.approx(
            importer.ride_lane(rides, lanes, who, f, last), abs=1e-12)
    for r in rides:
        for f in range(min(r["f0"] + r["blend"], r["f1"]), r["f1"] + 1):
            assert got[f] == pytest.approx(lanes[r["on"]], abs=1e-12), f
    return got


def test_getting_back_on_before_the_ramp_out_has_ended():
    """Astra's case: off at 20, on again at 22 with a blend of one
    frame.  The rider was at -0.25 on frame 23; the lock holds there."""
    lanes = {"donkey": -1.0}
    got = _in_lane([_ride(5, 20), _ride(22, 40, blend=1)], lanes,
                   "balaam", 60)
    assert got[20] == -1.0 and got[21] == pytest.approx(-0.75)
    assert got[22] == pytest.approx(-0.5) and got[23] == -1.0
    assert got[40] == -1.0 and got[44] == 0.0 and got[60] == 0.0
    # the same frame, and one frame apart, and overlapping locks
    for gap in (0, 1, 2, 3, 4, 5):
        for blend in (0, 1, 2, 4, 9):
            got = _in_lane([_ride(5, 20), _ride(20 + gap, 50, blend=blend)],
                           lanes, "balaam", 70)
            assert min(got) == -1.0 and max(got) == 0.0
            assert all(-1.0 <= y <= 0.0 for y in got)


def test_a_mount_with_no_blend():
    lanes = {"donkey": -1.0, "shepard": -0.85}
    got = _in_lane([_ride(10, 30, blend=0)], lanes, "balaam", 50)
    assert got[9] == 0.0 and got[10] == -1.0 and got[30] == -1.0
    assert got[32] == pytest.approx(-0.5) and got[34] == 0.0
    # a lock shorter than its blend, a ride from the first frame, a
    # ride to the last, and a change of animal with no gap
    _in_lane([_ride(10, 12, blend=6)], lanes, "balaam", 30)
    got = _in_lane([_ride(0, 8, blend=0), _ride(40, 50, blend=0)], lanes,
                   "balaam", 50)
    assert got[0] == -1.0 and got[50] == -1.0 and got[20] == 0.0
    got = _in_lane([_ride(5, 20), _ride(21, 40, blend=0, on="shepard")],
                   lanes, "balaam", 60)
    assert got[20] == -1.0 and got[21] == -0.85 and got[40] == -0.85


@pytest.mark.parametrize("new_lane", [-0.5, 0.0, 0.25])
def test_locked_lane_beats_releasing_mount(new_lane):
    lanes = {"donkey": -1.0, "shepard": new_lane}
    rides = [_ride(5, 20), _ride(21, 40, blend=0, on="shepard")]
    for order in (rides, rides[::-1]):
        got = _in_lane(order, lanes, "balaam", 60)
        assert got[21] == new_lane


def test_the_lane_keyed_in_blender():
    """The rider's root, keyed and read back on every Blender frame."""
    bpy = pytest.importorskip("bpy")
    lanes = {"donkey": -1.0, "shepard": -0.5}
    for rides, last in (([_ride(5, 20), _ride(22, 40, blend=1)], 60),
                        ([_ride(10, 30, blend=0)], 50),
                        ([_ride(5, 20), _ride(21, 40, blend=0, on="shepard")], 60),
                        ([_ride(5, 20), _ride(20, 50, blend=0)], 70)):
        keys = importer.lane_keys(rides, lanes, "balaam", last)
        root = bpy.data.objects.new("rider", None)
        importer.set_lane(root, keys, 30, 15)
        fc = next(fc for fc in root.animation_data.action.fcurves
                  if fc.data_path == "location" and fc.array_index == 1)
        for f in range(last + 1):
            want = importer.ride_lane(rides, lanes, "balaam", f, last)
            assert fc.evaluate(1 + 2 * f) == pytest.approx(want, abs=1e-6)
            if f < last:            # and halfway on the frame between
                nxt = importer.ride_lane(rides, lanes, "balaam", f + 1, last)
                assert fc.evaluate(2 + 2 * f) == pytest.approx(
                    (want + nxt) / 2, abs=1e-6)
        bpy.data.objects.remove(root)
    assert fc is not None


def test_the_drop_that_reaches_the_floor():
    base = 0.12
    # the animal is the lowest foot on stage: the floor is base under it
    assert importer.floor_drop(-2.6, -2.72, base) == pytest.approx(0.12)
    # Abraham Scene 6: the floor was laid from people standing 0.016
    # higher and is not laid again for so small a step
    assert importer.floor_drop(-2.6, -2.704, base) == pytest.approx(0.104)
    assert importer.floor_drop(-2.584, -2.72, base) == pytest.approx(0.136)
    # another level of the set, a parked floor, no floor: the base
    assert importer.floor_drop(-2.6, -1.12, base) == base
    assert importer.floor_drop(-2.6, -7.52, base) == base
    assert importer.floor_drop(-2.6, -2.79, base) == base
    assert importer.floor_drop(-2.6, None, base) == base
    assert importer.floor_drop(None, -2.72, base) == base
    assert importer.first_shown([(0.0, False), (1.4, True), (3, False)]) == 1.4
    assert importer.first_shown([(0.0, False)]) is None
    T = {"cast": {"s": {"joints": ["fl_paw", "rr_paw", "head"]}},
         "initial": {"s": {"fl_paw": [0, -2.5], "head": [0, -9.0]}},
         "tracks": {"s": [{"to": {"rr_paw": [1, -2.6]}}, {"kind": "cut"}]}}
    assert importer.lowest_paw(T, "s") == -2.6


def test_the_tip_of_a_tail():
    assert importer.tail_tip([[-1.42, -0.15], [-1.32, -0.15],
                              [-1.37, -0.27]]) == 2
    assert importer.tail_tip([[0.1, 0.3], [0.0, 0.15], [0.2, 0.15]]) == 0


def test_the_rides_of_a_trace():
    T = _cast(donkey="donkey", balaam=None, kemuel=None)
    T["constraints"] = [
        dict(type="root_lock", who="balaam", target="donkey", joint="lhip",
             socket="saddle", offset=[0.0, 0.0114], blend=4, f0=63, f1=677),
        dict(type="root_lock", who="balaam", target=None, f0=677, f1=683),
        dict(type="root_lock", who="kemuel", target="bench", f0=1, f1=9),
        dict(type="hand_on", who="kemuel", target="donkey", f0=1, f1=9)]
    got = importer.riders(T, [("donkey", "donkey")])
    assert [(r["who"], r["on"], r["f0"], r["f1"], r["blend"], r["socket"])
            for r in got] == [("balaam", "donkey", 63, 677, 4, "saddle")]
    assert importer.riders(T, []) == []


def test_which_figure_a_prop_is_on():
    worn = {"to": "balaam", "kind": "character", "mode": "worn"}
    recs = [
        dict(name="tunic", id=1, attachments=[[2.6, worn]]),
        dict(name="tablet", id=2, attachments=[
            [1.0, {"to": "kemuel", "kind": "character", "mode": "held"}],
            [3.0, None],
            [4.0, {"to": "balaam", "kind": "character", "mode": "held"}]]),
        dict(name="seal", id=3, attachments=[
            [0.0, {"to": "tablet", "kind": "prop"}]]),
        dict(name="rock", id=4, attachments=[])]
    by = {r["name"]: r for r in recs}
    at = lambda n, t: importer.owner_at({}, by, by[n], t)   # noqa: E731
    assert at("tunic", 2.0) is None and at("tunic", 2.6) == "balaam"
    assert [at("tablet", t) for t in (0.5, 1.0, 3.5, 4.0)] == [
        None, "kemuel", None, "balaam"]
    assert [at("seal", t) for t in (0.5, 2.0, 5.0)] == [
        None, "kemuel", "balaam"]
    assert at("rock", 9.0) is None


# ── traced ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    work = tmp_path_factory.mktemp("m11b2")
    out = work / "quad.trace.json"
    tt.record_trace(FIXTURE.relative_to(tt.REPO), out, work)
    return out, json.loads(out.read_text())


def test_the_fixture_is_what_the_exit_evidence_needs(traced):
    T = traced[1]
    seen = {}
    for name in ("rex", "pup", "jenny", "jack"):
        A = T["cast"][name]["animal"]
        rows = [r for _, r in T["faces"][name]]
        facings = {r.get("facing", A["facing"]) for r in rows} | {A["facing"]}
        seen.setdefault(A["build"], []).append(
            (facings, {round(r.get("k", A["size"]), 4) for r in rows}))
    for build in ("sheepdog", "donkey"):
        assert set.union(*(f for f, _ in seen[build])) == {"left", "right"}
        assert len(set.union(*(k for _, k in seen[build]))) == 2
    assert importer.asset_names(T, "auto") == [
        ("rex", "shepard"), ("pup", "shepard"), ("jenny", "donkey"),
        ("jack", "donkey")]
    rides = importer.riders(T, importer.asset_names(T, "auto"))
    assert [(r["who"], r["on"], r["socket"]) for r in rides] == [
        ("ann", "jenny", "saddle")]


def test_the_samples_handed_to_the_solver(traced):
    T = traced[1]
    R = Replay(T)
    fps_t = int(T["fps"])
    last = int(round(T["duration"] * fps_t))
    frames = np.arange(1, 2 * last + 2)
    joints = T["cast"]["rex"]["joints"]
    # the control here: the replay on the trace's frames, and the mean
    # of its neighbors between them
    X = np.zeros((len(frames), len(joints), 2))
    for i, b in enumerate(frames):
        f, half = divmod(int(b) - 1, 2)
        A = R.joints("rex", f)
        B = R.joints("rex", min(f + 1, last)) if half else A
        X[i] = [[(A[j][0] + B[j][0]) / 2, (A[j][1] + B[j][1]) / 2]
                for j in joints]
    A = T["cast"]["rex"]["animal"]
    way = lambda f: R.face("rex", f).get("facing", A["facing"])  # noqa: E731
    rows = importer.samples(T, R, "rex", X, frames, 30)
    assert [s["b"] for s in rows] == list(frames)
    assert [s["f"] for s in rows] == [(int(b) - 1) // 2 for b in frames]
    turned = 0
    for s in rows:
        native = (s["b"] - 1) % 2 == 0
        face = R.face("rex", s["f"])
        if native:
            assert s["facing"] == way(s["f"])
            assert s["face"] == face
            assert s["joints"] == {
                j: pytest.approx(R.joints("rex", s["f"])[j]) for j in joints}
        dx = s["joints"]["spine_front"][0] - s["joints"]["spine_rear"][0]
        if not native and s["f"] < last \
                and way(s["f"] + 1) != way(s["f"]):
            turned += 1
            assert s["facing"] == ("right" if dx > 0 else "left")
        assert s["k"] == pytest.approx(face.get("k", A["size"]))
    assert turned == 1                         # rex turns once
    assert {s["facing"] for s in rows} == {"left", "right"}
    m = c.load("shepard")
    for s in rows[::7]:                        # and the solver takes them
        p = c.solve(m["build"], s["joints"], s["facing"], s["k"], s["face"],
                    T["cast"]["rex"]["head_radius"], -0.85,
                    support_drop=0.12)
        assert p["fl_paw"][2] - p["fl_sole"][2] == pytest.approx(0.12)
        assert p["spine_mid"][1] == pytest.approx(-0.85)


# ── Blender ──────────────────────────────────────────────────────────────

def _blender(script, *args, module=None, cwd=None):
    import test_blender_build as tb
    cmd = tb._run(script, *args)
    if cmd is None:
        pytest.skip("Blender is not available")
    if module and cmd[0] == sys.executable:
        cmd = [sys.executable, "-m", module, *map(str, args)]
    elif module:
        pytest.skip("the checker runs as a module: it needs bpy in Python")
    proc = subprocess.run(cmd, cwd=str(cwd or tt.REPO), env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, (proc.stdout[-3000:], proc.stderr[-3000:])
    return proc.stdout


@pytest.fixture(scope="module")
def built(traced, tmp_path_factory):
    trace, T = traced
    work = tmp_path_factory.mktemp("m11b2_blend")
    out = {}
    for key, args in (("plain", []),
                      ("quad", ["--quadrupeds", "auto"]),
                      ("parity", ["--parity", "--quadrupeds", "auto"]),
                      ("control", ["--quadrupeds", "jenny,rex",
                                   "--quadruped-control",
                                   "--quadruped-lanes", "rex=-0.6"])):
        blend = work / f"{key}.blend"
        log = _blender(tt.REPO / "trace2blender.py", trace, blend, *args,
                       cwd=work)
        out[key] = (blend, log)
    return out


def _stats(log):
    line = [x for x in log.splitlines() if x.startswith("quadrupeds:")]
    assert len(line) == 1
    return eval(line[0].split(":", 1)[1], {"__builtins__": {}})


def test_what_the_build_reports(built):
    assert "quadrupeds:" not in built["plain"][1]
    S = _stats(built["quad"][1])
    assert {n: (s["asset"], s["lane"]) for n, s in S.items()
            if not n.startswith("_")} == {
        "rex": ("shepard", -0.85), "pup": ("shepard", -0.85),
        "jenny": ("donkey", -1.0), "jack": ("donkey", -1.0)}
    for n in ("rex", "pup", "jenny", "jack"):
        assert S[n]["support_drop"] == pytest.approx(0.12)
        assert S[n]["bones"] == 50 and S[n]["control"] == "hidden"
        assert sum(S[n]["facing"].values()) == S[n]["frames"]   # every frame
    assert S["rex"]["facing"]["left"] and S["rex"]["facing"]["right"]
    assert S["jack"]["facing"]["left"] and S["jack"]["facing"]["right"]
    assert S["_riders"]["ann"]["on"] == ["jenny"]
    assert [y for _, y in S["_riders"]["ann"]["lane"]] == [
        0.0, 0.0, -1.0, -1.0, 0.0, 0.0]
    # every animal of the fixture fades in: the proxies fade with them
    assert all(S[n]["faded"] > 0 for n in ("rex", "pup", "jenny", "jack"))
    # the three lines are rex's, ann's (riding) and jenny's: each tail
    # is moved by what the lane moves its speaker on the screen
    assert len(S["_tails"]) == 3
    assert sorted(S["_tails"].values())[0] == pytest.approx(
        -math.sin(math.radians(8)), abs=2e-3)
    assert max(S["_tails"].values()) == pytest.approx(
        -0.85 * math.sin(math.radians(8)), abs=2e-3)
    assert list(S["_props"]) == ["prop.meter.1"]
    P = _stats(built["parity"][1])                 # in the picture plane
    assert {P[n]["lane"] for n in ("rex", "pup", "jenny", "jack")} == {0.0}
    assert "_tails" not in P
    C = _stats(built["control"][1])
    assert sorted(n for n in C if not n.startswith("_")) == ["jenny", "rex"]
    assert C["rex"]["lane"] == -0.6 and C["rex"]["control"] == "shown"


@pytest.mark.parametrize("key", ["quad", "parity"])
def test_the_saved_scene_against_the_trace(built, traced, tmp_path, key):
    """Reopened: on every frame an armature is shown, and 60 of them
    again out of order."""
    report = tmp_path / "verify.json"
    _blender(QUAD / "verify_import.py", built[key][0], traced[0], "--json",
             report, module="library.blender.quadruped.verify_import")
    R = json.loads(report.read_text())
    assert R["failed"] == []
    W = R["worst"]
    for n in ("rex", "pup", "jenny", "jack"):
        w = W[n]
        assert w["parity"] is (key == "parity")
        assert w["frames"] > 400 and w["sought"] > 40 and w["seek"] == 0
        assert w["shown"] == 0
        assert w["solve"] < 0.002 and w["scale"] < 1e-4
        assert w["sole"] < 0.005 and w["level"] < 0.005
        assert w["lane"] < 1e-4
        assert w["floor"] < 0.005 and w["floor_frames"] > 400
        assert w["faded"] and w["fade"] < 0.002
        assert w["control"] < 0.02 and w["between"] < 0.02
        if key == "parity":
            assert w["joint"] < 0.002 and w["socket"] < 0.002
            assert w["control"] < 0.002 and w["between"] < 0.002
        else:                           # reported, not limited
            assert w["joint"] == 0 and w["trace"] >= 0
    assert W["rex"]["facing"] == ["left", "right"]
    assert W["jack"]["facing"] == ["left", "right"]
    assert len({k for n in ("rex", "pup") for k in W[n]["k"]}) == 2
    assert len({k for n in ("jenny", "jack") for k in W[n]["k"]}) == 2
    assert W["ann"]["locked"] > 60 and W["ann"]["rider"] < 0.005
    assert W["ann"]["rider_lane"] < 1e-4
    if key == "quad":
        assert [W[n]["tails"] for n in ("rex", "jenny", "ann")] == [1, 1, 1]
        assert max(W[n]["tail"] for n in ("rex", "jenny", "ann")) < 0.002


def test_nothing_else_moves(built, tmp_path):
    """Everything but the animals, the rider and the meter is where the
    plain build has it; the rigid animals are hidden, or kept."""
    out = {}
    for key in ("plain", "quad", "control"):
        dest = tmp_path / f"{key}.json"
        _blender(QUAD / "scene_digest.py", built[key][0], "--step", "7",
                 "--skip", "rex,pup,jenny,jack,ann,prop.meter,socket.meter",
                 "--json",
                 dest)
        out[key] = json.loads(dest.read_text())
    assert out["plain"]["digest"] == out["quad"]["digest"]
    assert out["plain"]["digest"] == out["control"]["digest"]
    assert out["plain"]["objects"] == out["quad"]["objects"] > 10
    assert out["plain"]["skipped"]["quad"] == 0
    assert out["quad"]["skipped"]["quad"] == 8          # 4 rigs, 4 proxies
    assert out["control"]["skipped"]["quad"] == 4
    # rigid animal meshes: all shown at some time in the plain build,
    # never with the armatures, and kept with --quadruped-control
    for n in ("rex", "jenny"):
        assert out["plain"]["rendered"][n] > 0
        assert out["quad"]["rendered"][n] == 0
        assert out["control"]["rendered"][n] == out["plain"]["rendered"][n]
    assert out["control"]["rendered"]["pup"] == out["plain"]["rendered"]["pup"]
    assert out["quad"]["rendered"]["pup"] == 0
