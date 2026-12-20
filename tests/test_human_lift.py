"""Milestone 10d: out-of-plane bone reconstruction (pam-milestone-10.tex,
2.9), the importer's --lift.

Without a renderer (library/blender/human/pose.py):
  * the band: a limb bone drawn at 0.85 or more of its length stays in
    the picture plane, at 0.70 or less it gets its full length, and
    between the two the length it is given has no jump; band (1, 1) is
    the plain rule (every bone drawn short lifted in full);
  * the plan's foreshortening test with lifting on: sitting_down's
    thighs (drawn at 0.602 of 1.201) keep their rest length, the knees
    move 1.039 toward the camera and still project onto the traced
    knees, the ankles inherit the knees' depth; standing_side and
    sit_side are posed exactly as the planar mapping poses them;
  * directions: a front view lifts toward the camera; a side view lifts
    the near limbs toward it and the far ones away, near being the
    right limbs facing right and the left ones facing left; a
    character's own table changes that, by words or numbers, for a
    limb or for its two bones apart, and "off" keeps a limb in the
    plane; the spine, neck and collarbones never move; a bone drawn
    too long is not lifted;
  * roll: a lifted limb's lower bone turns about its own z axis only
    (what 10c's correctives read), by the bend between the two bones;
    a limb in the plane rolls toward +y as before; a bone pointing
    straight at the camera takes the fallback and is logged;
  * the checks: a segment's distance to a box; a far leg lifted away
    into a chair is reported, the same leg lifted toward the camera is
    not, and an intersection the planar figure already has is not;
  * --lift needs --armatures and is refused with --parity.

In Blender (the bpy module, a blender program on PATH, or BLENDER):
  * tests/blender_lift_study.py (a front view sitting down, then
    profiles with foreshortened forearms, built through the importer):
    every bone's head and tail projects onto its joint on every frame,
    in both variants; the seated thigh has its rest length times the
    scale; every limb's lower bone turns about z only; the importer's
    report counts the lifted frames and the depth reached; frames read
    out of order equal the frames read in order;
  * the golden trace action_sit_on.trace.json built by trace2blender.py
    with --lift: on every traced frame every bone still projects onto
    the replayed joint (PARITY_TOLERANCES "joint"), and the far leg
    lifted into the chair is reported.
"""
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))
import trace2blender as t2b                                   # noqa: E402
from library.blender.human import armature, build_human, importer, pose  # noqa: E402
from pam_pose_tools import pam_pose                            # noqa: E402
from trace_replay import Replay                                # noqa: E402

TOL = t2b.PARITY_TOLERANCES["joint"]
BONES = build_human.load_asset("adam")["bones"]
LIMBS = [k for k, b in BONES.items() if b["limb"]]
LOWER = [k for k in LIMBS if k.split("-")[0][1:] in ("elbow", "knee")]


def _lifted(name, s=1.0, facing="right", view=None, table=None,
            band=pose.LIFT_BAND, mirror=False):
    J = pam_pose(name)
    if mirror:
        J = {k: (-x, y) for k, (x, y) in J.items()}
    P = pose.points({k: (x * s, y * s) for k, (x, y) in J.items()})
    if view is None:
        view = pose.facing(P, s)[1]
    P3, depths = pose.lift(P, BONES, s, facing, view, table, band)
    return P, P3, depths


def _unit(M):
    R = M[:3, :3]
    return R / np.linalg.norm(R, axis=0)


# ── without a renderer ──────────────────────────────────────────────────

def test_band():
    assert pose.lifted_stretch(1.0) == 1.0
    assert pose.lifted_stretch(0.9) == 0.9          # stays in the plane
    assert pose.lifted_stretch(0.85) == 0.85
    assert pose.lifted_stretch(0.70) == 1.0         # full length
    assert pose.lifted_stretch(0.3) == 1.0
    assert pose.lifted_stretch(1.2) == 1.2          # too long: not lifted
    xs = np.linspace(0.6, 0.95, 701)
    ys = np.array([pose.lifted_stretch(x) for x in xs])
    assert np.abs(np.diff(ys)).max() < 0.005        # no jump
    assert np.all(ys >= xs - 1e-12) and np.all(ys <= 1.0 + 1e-12)
    # the plain rule of 2.9
    assert pose.lifted_stretch(0.999, (1.0, 1.0)) == 1.0
    assert pose.lifted_stretch(1.0, (1.0, 1.0)) == 1.0


def test_foreshortening_lifted():
    """The plan's test, second half: with 2.9 on, the lifted thigh
    keeps its rest length while its knee projects onto the traced
    knee."""
    for s in (1.0, 0.85):
        P, P3, depths = _lifted("sitting_down", s)
        for k in P:                                 # projections unchanged
            assert P3[k][0] == P[k][0] and P3[k][2] == P[k][2], k
        for side in "lr":
            thigh = f"{side}hip-{side}knee"
            L = s * BONES[thigh]["length"]
            hip, knee = P3[side + "hip"], P3[side + "knee"]
            assert np.linalg.norm(knee - hip) == pytest.approx(L, abs=1e-9)
            assert depths[thigh] == pytest.approx(-1.039 * s, abs=2e-3)
            assert knee[1] == pytest.approx(-1.039 * s, abs=2e-3)
            # the shin is drawn too long to lift: it inherits the depth
            assert f"{side}knee-{side}ankle" not in depths
            assert P3[side + "ankle"][1] == knee[1]
        for k in ("head", "neck", "torso", "lshoulder", "rshoulder",
                  "lhip", "rhip", "pelvis"):
            assert P3[k][1] == 0.0, k
        poses = pose.bone_poses(BONES, P3, s, pose.limb_rolls(P3))
        assert poses["lhip-lknee"][1] == pytest.approx(1.0, abs=1e-9)
    for name in ("standing_side", "sit_side"):      # nothing to lift
        P, P3, depths = _lifted(name)
        assert depths == {}
        plain = pose.bone_poses(BONES, P, 1.0)
        lifted = pose.bone_poses(BONES, P3, 1.0, pose.limb_rolls(P3))
        for k in plain:
            assert np.allclose(plain[k][0], lifted[k][0], atol=1e-12), k
            assert np.allclose(lifted[k][0][:3, 2], [0, 1, 0]), k


def _short_forearms(mirror=False):
    J = dict(pam_pose("standing_side"))
    for s in "lr":
        e, w = np.array(J[s + "elbow"]), np.array(J[s + "wrist"])
        J[s + "wrist"] = tuple(e + (w - e) / 2)
    if mirror:
        J = {k: (-x, y) for k, (x, y) in J.items()}
    return pose.points(J)


def test_directions():
    # a front view: toward the camera
    _, P3, depths = _lifted("sitting_down")
    assert all(v < 0 for v in depths.values()) and depths
    # a side view: near limbs toward the camera, far ones away
    P = _short_forearms()
    assert pose.facing(P, 1.0) == ("right", "side")
    P3, depths = pose.lift(P, BONES, 1.0, "right", "side")
    assert depths["relbow-rwrist"] < 0 < depths["lelbow-lwrist"]
    assert set(depths) == {"relbow-rwrist", "lelbow-lwrist"}
    Pm = _short_forearms(mirror=True)
    assert pose.facing(Pm, 1.0) == ("left", "side")
    P3, depths = pose.lift(Pm, BONES, 1.0, "left", "side")
    assert depths["lelbow-lwrist"] < 0 < depths["relbow-rwrist"]
    # a character's own table
    table = pose.lift_table({"side": {"arm_far": "camera"}})
    _, depths = pose.lift(P, BONES, 1.0, "right", "side", table)
    assert depths["lelbow-lwrist"] < 0 and depths["relbow-rwrist"] < 0
    table = pose.lift_table({"side": {"arm_near": "off", "arm_far": 1}})
    _, depths = pose.lift(P, BONES, 1.0, "right", "side", table)
    assert set(depths) == {"lelbow-lwrist"}
    table = pose.lift_table({"front": {"leg": ["camera", "away"],
                                       "arm": "off"}})
    _, _, depths = _lifted("sitting_down", table=table)
    assert set(depths) == {"lhip-lknee", "rhip-rknee"}
    for bad in ({"back": {}}, {"front": {"tail": 1}},
                {"front": {"leg": "up"}}, {"side": {"leg_near": [1, 1, 1]}}):
        with pytest.raises(ValueError):
            pose.lift_table(bad)
    assert build_human.lift_overrides("adam") is None      # the defaults
    assert pose.lift_table(None) == pose.LIFT_TABLE


def test_lower_bone_turns_about_z_only():
    """10c's correctives read the bend as the lower bone's rotation
    about its own z axis.  Lifted or not, the lower bone's axes are the
    upper bone's turned about z by the bend between the two bones."""
    cases = [_lifted("sitting_down")[1], _lifted("sitting_down", 0.85)[1],
             _lifted("sitting_mid")[1], _lifted("hands_hips")[1],
             _lifted("sit_side")[1], _lifted("standing_front")[1],
             pose.lift(_short_forearms(), BONES, 1.0, "right", "side")[0]]
    a, b = pam_pose("standing_front"), pam_pose("sitting_down")
    for k in range(1, 12):                          # sitting down
        J = {j: tuple(np.array(a[j]) + (np.array(b[j]) - np.array(a[j]))
                      * k / 12) for j in a}
        cases.append(pose.lift(pose.points(J), BONES, 1.0, "right",
                               "front")[0])
    for P3 in cases:
        poses = pose.bone_poses(BONES, P3, 1.0, pose.limb_rolls(P3))
        for low in LOWER:
            up = BONES[low]["parent"]
            rel = _unit(poses[up][0]).T @ _unit(poses[low][0])
            # a rotation about z: z stays, and x, y turn in their plane
            assert abs(rel[2, 2] - 1.0) < 2e-4, (low, rel)
            assert abs(rel[2, 0]) < 0.02 and abs(rel[0, 2]) < 0.02, low
            d1 = P3[up.split("-")[1]] - P3[up.split("-")[0]]
            d2 = P3[low.split("-")[1]] - P3[low.split("-")[0]]
            bend = math.atan2(np.linalg.norm(np.cross(d1, d2)), d1 @ d2)
            assert abs(math.atan2(rel[1, 0], rel[0, 0])) == \
                pytest.approx(bend, abs=0.02), low


def test_roll_fallback():
    """An arm pointing straight at the camera: both bones drawn as
    points almost, no hinge, no z toward +y.  The roll comes from world
    +z and the bone is logged; the planar mapping still refuses."""
    P = pose.points(pam_pose("standing_side"))
    P3 = {k: v.copy() for k, v in P.items()}
    P3["relbow"] = P3["rshoulder"] + np.array([0.0, -1.0, 0.0])
    P3["rwrist"] = P3["relbow"] + np.array([0.0, -0.8, 0.0])
    log = []
    poses = pose.bone_poses(BONES, P3, 1.0, pose.limb_rolls(P3), log)
    assert log == ["rshoulder-relbow", "relbow-rwrist"]
    M = _unit(poses["rshoulder-relbow"][0])
    assert np.allclose(M[:, 1], [0, -1, 0]) and np.allclose(M[:, 2], [0, 0, 1])
    with pytest.raises(ValueError):
        pose.bone_poses(BONES, P3, 1.0)


def test_added_intersections():
    lo, hi = np.array([0.0, 0.0, 0.0]), np.array([1.0, 1.0, 1.0])
    p, q = np.array([2.0, 0.5, 0.5]), np.array([3.0, 0.5, 0.5])
    assert pose.box_distance(p, q, lo, hi) == pytest.approx(1.0)
    assert pose.box_distance(np.array([-1.0, 0.5, 0.5]), p, lo, hi) == 0.0
    assert pose.box_distance(np.array([2.0, 2.0, 0.5]),
                             np.array([0.5, 3.5, 0.5]), lo, hi) == \
        pytest.approx(math.sqrt(2.0), abs=1e-6)
    # a seated profile whose thighs are drawn short, a chair behind it
    J = dict(pam_pose("sit_side"))
    for s in "lr":
        h, k = np.array(J[s + "hip"]), np.array(J[s + "knee"])
        J[s + "knee"] = tuple(h + (k - h) / 2)
    P = pose.points(J)
    chair = [("chair", (0.0, 0.10, -2.6), (1.4, 0.60, -1.2))]
    P3, depths = pose.lift(P, BONES, 1.0, "right", "side")
    assert depths["lhip-lknee"] > 0 > depths["rhip-rknee"]
    torso = pose.torso_box(P, 1.0, 0.5, 0.12)
    added = pose.added_intersections(P, P3, depths, 1.0, 0.2, chair, torso)
    assert ("lhip-lknee", "chair") in added
    assert all(bone[0] == "l" for bone, _ in added)        # the far leg
    table = pose.lift_table({"side": {"leg_far": "camera"}})
    P3, depths = pose.lift(P, BONES, 1.0, "right", "side", table)
    assert pose.added_intersections(P, P3, depths, 1.0, 0.2, chair,
                                    torso) == []
    # a box the planar leg already meets is the rigid build's defect
    plane = [("desk", (0.0, -0.3, -2.6), (1.4, 0.9, -1.2))]
    P3, depths = pose.lift(P, BONES, 1.0, "right", "side")
    assert pose.added_intersections(P, P3, depths, 1.0, 0.2, plane) == []


def test_lift_report():
    joints = armature.RIG["joints"]
    sit = pam_pose("sitting_down")
    stand = pam_pose("standing_side")
    X = np.array([[stand[j] for j in joints], [sit[j] for j in joints],
                  [sit[j] for j in joints]])
    rep = importer.lift_report(X, np.ones(3), joints, BONES, [1, 2, 3],
                               ["right"] * 3, ["side", "front", "front"],
                               pose.LIFT_TABLE, pose.LIFT_BAND)
    assert rep["frames"] == 2 and rep["added_count"] == 0
    assert rep["bones"]["lhip-lknee"] == (2, pytest.approx(-1.039, abs=2e-3))
    assert rep["depth"][0] == pytest.approx(-1.039, abs=2e-3)
    assert rep["depth"][1] == 0.0


def test_options():
    def parse(*a):
        return t2b.parse_args(["trace2blender.py", "t.json", *a])[2]
    opt = parse("--armatures", "adam", "--lift")
    assert opt.lift and opt.lift_band is None
    assert parse("--armatures", "adam", "--lift", "--lift-band",
                 "1,1").lift_band == (1.0, 1.0)
    assert not parse("--armatures", "adam").lift            # off by default
    for bad in (("--lift",), ("--armatures", "adam", "--lift", "--parity"),
                ("--parity", "--armatures", "adam", "--lift"),
                ("--armatures", "adam", "--lift-band", "0.8,0.7"),
                ("--armatures", "adam", "--lift", "--lift-band", "0.7,0.8")):
        with pytest.raises(SystemExit):
            parse(*bad)
    opt = t2b.Options()
    opt.lift, opt.parity = True, True
    with pytest.raises(ValueError):                         # the importer too
        importer.add_armatures(None, None, {}, opt, [], None, None, None,
                               None)


# ── in Blender ──────────────────────────────────────────────────────────

def _run(script, *args, dashes=True):
    args = [str(a) for a in args]
    if importlib.util.find_spec("bpy") is not None:
        return [sys.executable, str(script), *(["--"] if dashes else []),
                *args]
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        return [blender, "--background", "--python-exit-code", "1",
                "--python", str(script), "--", *args]
    return None


def _call(cmd, cwd):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]
    return proc.stdout


def _need_blender():
    if _run("x") is None:
        pytest.skip("Blender is not available (no bpy module, no blender "
                    "program on PATH, BLENDER not set)")


def _probe(blend, frames=None):
    out = blend.with_suffix(".probe.json")
    args = [blend, out] + ([",".join(map(str, frames))] if frames else [])
    _call(_run(REPO / "tests" / "blender_armature_probe.py", *args,
               dashes=False), blend.parent)
    return json.loads(out.read_text())["frames"]


@pytest.fixture(scope="module")
def study(tmp_path_factory):
    _need_blender()
    tmp = tmp_path_factory.mktemp("lift")
    blend, info = tmp / "study.blend", tmp / "study.json"
    _call(_run(REPO / "tests" / "blender_lift_study.py", blend, info), tmp)
    return blend, json.loads(info.read_text()), _probe(blend)


def test_study_projects_onto_the_joints(study):
    _, info, rows = study
    joints, X, s = info["joints"], np.array(info["targets"]), info["scale"]
    assert len(rows) == len(X) == 24
    for row in rows:
        P = pose.points({j: X[row["frame"] - 1, k]
                         for k, j in enumerate(joints)})
        assert len(row["rigs"]) == 2
        for rig in row["rigs"].values():
            assert rig["scale"] == pytest.approx([s] * 3, abs=1e-6)
            for k, v in rig["bones"].items():
                h, t = k.split("-")
                for end, j in (("head", h), ("tail", t)):
                    e = math.hypot(v[end][0] - P[j][0], v[end][2] - P[j][2])
                    assert e < TOL, (row["frame"], k, end, e)
        a, b = row["rigs"].values()                 # both variants alike
        for k in a["bones"]:
            assert np.allclose(a["bones"][k]["tail"], b["bones"][k]["tail"],
                               atol=1e-5), (row["frame"], k)


def test_study_lifts_the_seated_thighs(study):
    _, info, rows = study
    s = info["scale"]
    for row in rows:
        f = row["frame"]
        rig = row["rigs"]["adam_facing_right"]["bones"]
        for side in "lr":
            thigh = rig[f"{side}hip-{side}knee"]
            n = math.dist(thigh["head"], thigh["tail"])
            if 14 <= f <= 20:                       # seated
                assert n == pytest.approx(s * BONES["lhip-lknee"]["length"],
                                          abs=1e-4)
                assert thigh["tail"][1] == pytest.approx(-1.039 * s, abs=2e-3)
                assert rig[f"{side}knee-{side}ankle"]["tail"][1] == \
                    pytest.approx(thigh["tail"][1], abs=1e-5)
            if f <= 3 or f >= 23:                   # standing: in the plane
                assert abs(thigh["tail"][1]) < 1e-5
        for k in ("pelvis-torso", "torso-neck", "neck-head",
                  "neck-lshoulder", "neck-rshoulder"):
            assert abs(rig[k]["tail"][1]) < 1e-5 and abs(rig[k]["head"][1]) < 1e-5
        if f == 21:                                 # facing right
            assert rig["relbow-rwrist"]["tail"][1] < -0.3
            assert rig["lelbow-lwrist"]["tail"][1] > 0.3
        if f == 22:                                 # facing left
            assert rig["lelbow-lwrist"]["tail"][1] < -0.3
            assert rig["relbow-rwrist"]["tail"][1] > 0.3


def test_study_bends_about_z_only(study):
    """What a driver reads from a lower limb bone (its local rotation
    as XYZ Euler angles, its y scale): the bend is all on z."""
    _, _, rows = study
    for row in rows:
        for rig in row["rigs"].values():
            for low in LOWER:
                rx, ry, rz = rig["bones"][low]["rot"]
                assert abs(rx) < 0.02 and abs(ry) < 0.02, (row["frame"], low,
                                                         rx, ry)
    seated = rows[15]["rigs"]["adam_facing_right"]["bones"]
    stand = rows[0]["rigs"]["adam_facing_right"]["bones"]
    for side in "lr":
        low = f"{side}knee-{side}ankle"

        def bend(b):
            up = b[f"{side}hip-{side}knee"]
            d1 = np.array(up["tail"]) - np.array(up["head"])
            d2 = np.array(b[low]["tail"]) - np.array(b[low]["head"])
            return math.atan2(np.linalg.norm(np.cross(d1, d2)), d1 @ d2)
        turned = abs(seated[low]["rot"][2] - stand[low]["rot"][2])
        assert turned == pytest.approx(bend(seated) - bend(stand), abs=0.06)
        assert turned > 1.2                         # some 75 degrees


def test_study_report_and_seeks(study):
    blend, info, rows = study
    st = info["stats"]["adam"]
    lift = st["lift"]
    assert lift["band"] == list(pose.LIFT_BAND)
    assert lift["added_count"] == 0
    assert lift["bones"]["lhip-lknee"][0] == lift["bones"]["rhip-rknee"][0] >= 7
    assert lift["depth"][0] == pytest.approx(-1.039 * info["scale"], abs=2e-3)
    assert lift["depth"][1] == pytest.approx(0.59, abs=0.01)   # frame 21
    assert st["right"]["roll_fallback"] == 0
    played = {r["frame"]: r for r in rows}
    for row in _probe(blend, [16, 5, 22, 1, 21, 9]):
        ref = played[row["frame"]]
        for name, rig in row["rigs"].items():
            for k, v in rig["bones"].items():
                for key in ("head", "tail", "z", "rot"):
                    assert np.allclose(v[key], ref["rigs"][name]["bones"][k][key],
                                       atol=1e-6), (row["frame"], k, key)


def test_golden_sit_on_lifted(tmp_path):
    """trace2blender.py --armatures --lift on a stored trace of two
    people sitting down in profile."""
    _need_blender()
    trace = REPO / "tests" / "golden" / "action_sit_on.trace.json"
    blend = tmp_path / "sit.blend"
    out = _call(_run(REPO / "trace2blender.py", trace, blend, "--armatures",
                     "small=adam,large=adam", "--lift", "--hips", "1",
                     dashes=False), tmp_path)
    import ast
    stats = ast.literal_eval(next(ln for ln in out.splitlines()
                                  if ln.startswith("armatures:")
                                  ).split(":", 1)[1].strip())
    R = Replay(json.loads(trace.read_text()))
    worst, lifted, checked = 0.0, 0, 0
    for row in _probe(blend):
        b = row["frame"]
        if b % 2 == 0:
            continue                                # between trace frames
        f = (b - 1) // 2
        for rig in row["rigs"].values():
            n = rig["figure"]
            if not rig["shown"] or R.figure_opacity(n, f) <= 0.01:
                continue
            P = pose.points(R.joints(n, f))
            checked += 1
            for k, v in rig["bones"].items():
                h, t = k.split("-")
                for end, j in (("head", h), ("tail", t)):
                    worst = max(worst, math.hypot(v[end][0] - P[j][0],
                                                  v[end][2] - P[j][2]))
                lifted += abs(v["tail"][1]) > 0.05
    assert checked > 200 and lifted > 100
    assert worst < TOL, worst
    for n in ("small", "large"):
        lift = stats[n]["lift"]
        assert lift["frames"] > 20 and lift["bones"]["lhip-lknee"][1] > 0.3
    # the far leg, lifted away from the camera, meets the chair behind
    # the figure: reported, with the chair's name
    assert stats["small"]["lift"]["added_count"] > 0
    assert stats["small"]["lift"]["added"][0][1:] == ("lhip-lknee", "chair_s")
    assert "WARNING: small: lifting adds" in out
