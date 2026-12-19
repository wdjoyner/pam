"""Milestone 10b: body scales in the trace and the human armature importer.

Without a renderer (a second or two, plus one short trace):
  * the pose mapping (library/blender/human/pose.py): a bone's pose
    matrix, its roll toward +y, lambda, a rejected zero-length target;
    facing read from the shoulders (right, left, a front view keeping
    the facing it had, a figure lying down); the foreshortening test of
    the plan (thigh 1.201 in standing_side and sit_side, 0.602 in
    sitting_down, reported only there);
  * "body_scales" (pam_trace.py): every golden trace of a scaled person
    carries its cast scale and no unscaled person has rows; the test
    screenplay (tests/milestone10b/scales_and_turns.json) writes a row
    on the first frame and on the scale step's first frame, a depth
    scale for a figure at a depth, nothing for an unscaled person;
    Replay.body_scale reads them; the importer's scale curve follows
    the joints through the scale step.

In Blender (bpy, a blender program on PATH, or BLENDER), built with
trace2blender.py --armatures:
  * the test screenplay: every deforming bone's world head and tail on
    every frame of the trace against trace_replay (PARITY_TOLERANCES
    "joint"), its z axis toward +y, both variants posed alike, the
    object scale following the scale step, one variant shown at a time
    and the switch inside each turn; the same frames read out of order
    (direct seeks) equal to the frames read in order;
  * Pebble Trouble Scene 1 (the film repository alg-graph-thry, beside
    this one or at PAM_FILM_REPO; skipped without it): traced, built
    with --parity and by default, every bone on every visible frame
    against the replay (parity) and against the rigid figure's joints
    (default), Adam facing right throughout, Eve switching inside her
    turn at the end of the walk, no target rejected, Adam's and Eve's
    scales 0.85 and 0.799.
"""
import importlib.util
import json
import math
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import trace_tools as tt
from trace_replay import Replay

sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                          # noqa: E402
from library.blender.human import armature, build_human, importer, pose  # noqa: E402

TOL = t2b.PARITY_TOLERANCES["joint"]
FIXTURE = tt.REPO / "tests" / "milestone10b" / "scales_and_turns.json"
BLOCK_FIXTURE = tt.REPO / "tests" / "milestone10b" / "scale_in_block.json"


# ── the pose mapping, without Blender ───────────────────────────────────

def _joints3(J):
    return pose.points(J)


def test_bone_pose_matrix():
    data = build_human.load_asset("adam")
    J = {k: (v[0], v[2]) for k, v in data["rest_joints"].items()}
    s = 0.85
    Js = {k: (x * s + 1.0, z * s) for k, (x, z) in J.items()}
    P = pose.points(Js)
    out = pose.bone_poses(data["bones"], P, s)
    assert set(out) == set(data["bones"])
    for k, (M, lam) in out.items():
        b = data["bones"][k]
        assert abs(lam - 1.0) < 1e-9                   # the rest pose, scaled
        assert np.allclose(M[:3, 3], P[b["head"]] / s)
        tail = M[:3, 3] + M[:3, 1] * b["length"]
        assert np.allclose(tail, P[b["tail"]] / s)
        assert np.allclose(M[:3, 2], [0, 1, 0])        # roll toward +y
        assert abs(np.linalg.det(M[:3, :3]) - lam) < 1e-9
    bad = dict(Js, lknee=Js["lhip"])
    with pytest.raises(ValueError):
        pose.bone_poses(data["bones"], pose.points(bad), s)
    with pytest.raises(ValueError):
        pose.points(dict(Js, head=(float("nan"), 0.0)))


def test_smooth_is_manims():
    from manim import smooth
    for u in np.linspace(0, 1, 41):
        assert pose.smooth(u) == pytest.approx(float(smooth(u)), abs=1e-12)


def test_scale_of_a_row():
    assert pose.scale_of((0.6, 0.6, 1.0)) == pytest.approx(0.6)
    assert pose.scale_of((0.92, 0.8, 1.0)) == pytest.approx(0.8)   # height
    assert pose.scale_of((1.0, 1.0, 0.8621)) == pytest.approx(0.8621)
    for bad in ((1.0, 0.0, 1.0), (1.0, -0.5, 1.0), (1.0, 1.0, float("nan")),
                (float("inf"), 1.0, 1.0)):
        with pytest.raises(ValueError):
            pose.scale_of(bad)


def _rest_frames(n, s=0.85):
    data = build_human.load_asset("adam")
    joints = list(armature.RIG["joints"])
    J = {k: (v[0] * s, v[2] * s) for k, v in data["rest_joints"].items()}
    X = np.array([[J[j] for j in joints]] * n, float)
    for i in range(n):
        X[i, :, 0] += 0.1 * i                   # walking right
    bones = armature.bones(armature.variant_joints(data, "right"))
    return X, np.full(n, s), joints, bones


def test_rejected_frames_hold_the_last_world_pose():
    X, S, joints, bones = _rest_frames(8)
    X[3, joints.index("lknee")] = X[3, joints.index("lhip")]    # zero length
    X[4, joints.index("head"), 0] = float("nan")
    S[5] = 0.0                                                   # bad scale
    S[6] = 0.95                                                  # a new scale
    Y, T, rej = importer.hold_rejected(X, S, joints, bones)
    assert [i for i, _ in rej] == [3, 4, 5]
    for i in (3, 4, 5):                       # joints and scale both held
        assert np.array_equal(Y[i], X[2]) and T[i] == S[2]
    assert np.array_equal(Y[6], X[6]) and T[6] == 0.95
    # rejected before the first valid frame: held back from it
    X2, S2, _, _ = _rest_frames(3)
    X2[0, joints.index("neck"), 1] = float("inf")
    Y2, T2, rej2 = importer.hold_rejected(X2, S2, joints, bones)
    assert [i for i, _ in rej2] == [0] and np.array_equal(Y2[0], X2[1])
    # nothing valid: an explicit error, never zero quaternions
    S2[:] = -1.0
    with pytest.raises(ValueError):
        importer.hold_rejected(X2, S2, joints, bones)


def test_scale_provenance():
    X, _, joints, bones = _rest_frames(20, s=0.6)
    # a trace recorded before 10b (no "body_scales" key at all): warn
    src, warn = importer.scale_provenance({}, "tom", X, joints, bones)
    assert src == "none" and warn and "0.600" in warn
    # a 10b trace in which tom is not scaled: no warning
    src, warn = importer.scale_provenance({"body_scales": {"ann": [[0, .5,
                                          .5, 1.0]]}}, "tom", X, joints, bones)
    assert (src, warn) == ("none", None)
    # rows for tom
    src, warn = importer.scale_provenance(
        {"body_scales": {"tom": [[0, .6, .6, 1.0]]}}, "tom", X, joints, bones)
    assert (src, warn) == ("body_scales", None)
    # an old trace of an unscaled person: no warning
    X1, _, _, _ = _rest_frames(20, s=1.0)
    assert importer.scale_provenance({}, "tom", X1, joints, bones) == \
        ("none", None)


def _pam_pose(name, build="default"):
    from pam.builds import get_build
    from pam.poses import build_poses
    poses = build_poses(get_build(build)["proportions"], 0.7)
    if name not in poses:
        from pam.poses import POSES
        poses = POSES
    return {k: (float(v[0]), float(v[1])) for k, v in poses[name].items()}


def test_facing_from_the_shoulders():
    P = _joints3(_pam_pose("standing_side"))
    assert pose.facing(P, 1.0, "left") == ("right", "side")
    left = {k: (-x, y) for k, (x, y) in _pam_pose("standing_side").items()}
    assert pose.facing(_joints3(left), 1.0, "right") == ("left", "side")
    front = _joints3(_pam_pose("standing_front"))
    assert pose.facing(front, 1.0, "left") == ("left", "front")
    assert pose.facing(front, 1.0, "right") == ("right", "front")
    # lying down: the forward axis turns with the spine
    rot = {k: (-y, x) for k, (x, y) in _pam_pose("standing_side").items()}
    assert pose.facing(_joints3(rot), 1.0, "left")[0] == "right"
    # scaled: the same answer
    small = {k: (x * 0.3, y * 0.3) for k, (x, y) in left.items()}
    assert pose.facing(_joints3(small), 0.3, "right") == ("left", "side")


def test_foreshortening():
    """The plan's test: PAM's unscaled thigh is 1.201 in standing_side
    and sit_side and 0.602 in sitting_down (a front view, thighs toward
    the camera); the planar mapping reports only the last."""
    bones = build_human.load_asset("adam")["bones"]
    lengths = {}
    for name in ("standing_side", "sit_side", "sitting_down"):
        J = _pam_pose(name)
        lengths[name] = math.dist(J["lhip"], J["lknee"])
        lam = pose.foreshortening(bones, J)
        thighs = (lam["lhip-lknee"], lam["rhip-rknee"])
        flagged = any(pose.outside_band(v) for v in thighs)
        assert flagged == (name == "sitting_down"), (name, thighs)
    assert lengths["standing_side"] == pytest.approx(1.201, abs=1e-3)
    assert lengths["sit_side"] == pytest.approx(1.201, abs=1e-3)
    assert lengths["sitting_down"] == pytest.approx(0.602, abs=1e-3)
    assert bones["lhip-lknee"]["length"] == pytest.approx(1.201, abs=1e-3)
    sd = pose.foreshortening(bones, _pam_pose("sitting_down"))
    assert sd["lhip-lknee"] == pytest.approx(0.602 / 1.201, abs=1e-3)
    assert pose.facing(_joints3(_pam_pose("sitting_down")), 1.0)[1] == \
        "front"


# ── body scales in the trace ────────────────────────────────────────────

def _declared_scales(fixture):
    """{name: (sx, sy)} from every cast block of a screenplay."""
    out = {}
    for st in json.loads((tt.REPO / fixture).read_text()):
        if isinstance(st, dict) and st.get("action") == "cast":
            for n, spec in (st.get("characters") or {}).items():
                sc = spec.get("scale") if isinstance(spec, dict) else None
                if isinstance(sc, dict):
                    out.setdefault(n, (float(sc.get("sx", 1.0)),
                                       float(sc.get("sy", 1.0))))
                elif isinstance(sc, (int, float)):
                    out.setdefault(n, (float(sc), float(sc)))
    return out


@pytest.mark.parametrize("fixture", tt.FIXTURES)
def test_golden_body_scales_are_the_cast_scales(fixture):
    """A golden trace has rows for exactly its scaled people, starting
    at their cast scale."""
    T = json.loads(tt.golden_path(fixture).read_text())
    rows = T.get("body_scales") or {}
    declared = _declared_scales(fixture)
    people = {n for n, c in T["cast"].items()
              if c.get("class") in ("HumanGraph", "AlienGraph")
              and "animal" not in c}
    want = {n for n in people if declared.get(n, (1.0, 1.0)) != (1.0, 1.0)}
    assert set(rows) == want, fixture
    for n, r in rows.items():
        sx, sy = declared[n]
        assert r[0][1:3] == [pytest.approx(sx), pytest.approx(sy)], (fixture, n)
        assert all(len(x) == 4 for x in r)
        assert [x[0] for x in r] == sorted({x[0] for x in r})


@pytest.fixture(scope="module")
def scales_trace(tmp_path_factory):
    work = tmp_path_factory.mktemp("m10b")
    script = work / FIXTURE.name
    shutil.copyfile(FIXTURE, script)
    out = work / "scales.trace.json"
    tt.trace_script(script, out, work)
    return out


def test_body_scale_rows(scales_trace):
    T = json.loads(scales_trace.read_text())
    rows = T["body_scales"]
    assert set(rows) == {"tom", "kim"}                  # ann: never scaled
    tom = rows["tom"]
    assert tom[0][1:] == [0.6, 0.6, 1.0]
    step = next(a for a in T["actions"] if a["action"] == "scale")
    assert len(tom) == 2 and tom[1][1:] == [0.8, 0.8, 1.0]
    assert abs(tom[1][0] - step["t0"] * 15) <= 1        # on its first frame
    kim = rows["kim"]
    assert len(kim) == 1 and kim[0][1:3] == [1.0, 1.0]
    assert kim[0][3] == pytest.approx(1 / (1 + 0.08 * 2.0), abs=1e-4)
    R = Replay(T)
    assert R.body_scale("ann", 10) == (1.0, 1.0, 1.0)
    assert R.body_scale("tom", 0) == (0.6, 0.6, 1.0)
    assert R.body_scale("tom", R.frames - 1) == (0.8, 0.8, 1.0)


def test_scale_curve_follows_the_joints(scales_trace):
    """Across the scale step the armature's scale grows with the joints:
    the drawn height of the standing figure over s stays the rest
    height."""
    T = t2b.load_trace(str(scales_trace))
    rates = t2b.load_rates(T)
    R = Replay(json.loads(scales_trace.read_text()))
    step = next(a for a in T["actions"] if a["action"] == "scale")
    # (the turn that follows squashes the figure, so stop at the step's
    # last frame)
    frames = np.arange(int(step["t0"] * 15) - 2, int(round(step["t1"] * 15)) + 1)
    S = importer.scale_curve(T, "tom", R, frames / 15.0, rates["smooth"])
    rest = build_human.load_asset("adam")["bones"]
    for f, s in zip(frames, S):
        J = R.joints("tom", int(f))
        lam = pose.foreshortening(rest, J, s)
        assert max(abs(v - 1) for v in lam.values()) < 0.02, (f, s, lam)


def test_scale_curve_in_a_timed_block(tmp_path):
    """A scale step that is a step of a timed parallel block: its row is
    written on its first frame, and the armature's scale follows the
    joints over the step's frames."""
    script = tmp_path / BLOCK_FIXTURE.name
    shutil.copyfile(BLOCK_FIXTURE, script)
    out = tmp_path / "block.trace.json"
    tt.trace_script(script, out, tmp_path)
    T = t2b.load_trace(str(out))
    raw = json.loads(out.read_text())
    R = Replay(raw)
    (item,) = [it for b in raw["blocks"] for it in b["items"]
               if it["action"] == "scale"]
    rows = raw["body_scales"]["tom"]
    assert rows[0][1:] == [0.6, 0.6, 1.0]
    assert rows[1] == [item["f0"], 0.9, 0.9, 1.0]
    assert importer.scale_steps(T, "tom") == [(item["f0"] / 15,
                                               item["f1"] / 15)]
    rates = t2b.load_rates(T)
    frames = np.arange(item["f0"] - 3, item["f1"] + 3)
    # a timed block keeps no rate table for the step: the importer falls
    # back on Manim's smooth (pose.smooth), as PAM eases it
    assert "smooth" not in rates
    S = importer.scale_curve(T, "tom", R, frames / 15.0, pose.smooth)
    assert S[0] == pytest.approx(0.6) and S[-1] == pytest.approx(0.9)
    assert np.all(np.diff(S) >= -1e-12)
    rest = build_human.load_asset("adam")["bones"]
    for f, s in zip(frames, S):
        lam = pose.foreshortening(rest, R.joints("tom", int(f)), s)
        assert max(abs(v - 1) for v in lam.values()) < 0.02, (f, s)


# ── in Blender ──────────────────────────────────────────────────────────

def _run(script, *args):
    if importlib.util.find_spec("bpy") is not None:
        return [sys.executable, str(script), *map(str, args)]
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        return [blender, "--background", "--python-exit-code", "1",
                "--python", str(script), "--", *map(str, args)]
    return None


def _need_blender():
    if _run(tt.REPO / "trace2blender.py") is None:
        pytest.skip("Blender is not available (no bpy module, no blender "
                    "program on PATH, BLENDER not set)")


def _call(cmd, cwd):
    proc = subprocess.run(cmd, cwd=cwd, env=tt._env(), capture_output=True,
                          text=True)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]
    return proc.stdout


def _build(trace, blend, spec, *extra):
    out = _call(_run(tt.REPO / "trace2blender.py", trace, blend, *extra,
                     "--armatures", spec), blend.parent)
    line = next(ln for ln in out.splitlines() if ln.startswith("armatures:"))
    import ast
    return ast.literal_eval(line.split(":", 1)[1].strip())


def _probe(blend, frames=None):
    out = blend.with_suffix(".probe.json")
    args = [blend, out] + ([",".join(map(str, frames))] if frames else [])
    _call(_run(tt.REPO / "tests" / "blender_armature_probe.py", *args),
          blend.parent)
    return json.loads(out.read_text())["frames"]


def _endpoint_errors(rows, joints_of, shown_of, names):
    """Worst distance of a bone's head or tail from its joint, over the
    frames where the figure is shown; and the worst roll error."""
    worst, roll = {}, 0.0
    for row in rows:
        b = row["frame"]
        for rig in row["rigs"].values():
            n = rig["figure"]
            if n not in names or not shown_of(n, b):
                continue
            P = pose.points(joints_of(n, b))
            for k, v in rig["bones"].items():
                h, t = k.split("-")
                e = max(np.linalg.norm(np.array(v["head"]) - P[h]),
                        np.linalg.norm(np.array(v["tail"]) - P[t]))
                if e > worst.get(n, (0.0,))[0]:
                    worst[n] = (e, b, k, rig["facing"])
                roll = max(roll, 1.0 - v["z"][1])
    return worst, roll


@pytest.fixture(scope="module")
def scales_built(scales_trace):
    _need_blender()
    blend = scales_trace.with_name("scales.parity.blend")
    stats = _build(scales_trace, blend, "tom=adam,ann=eve,kim=adam",
                   "--parity")
    return blend, stats


def test_armatures_follow_the_trace(scales_trace, scales_built):
    blend, stats = scales_built
    R = Replay(json.loads(scales_trace.read_text()))
    rows = _probe(blend)
    worst, roll = _endpoint_errors(
        rows, lambda n, b: R.joints(n, (b - 1) // 2),
        lambda n, b: (b - 1) % 2 == 0
        and R.figure_opacity(n, (b - 1) // 2) > 0.01,
        {"tom", "ann", "kim"})
    assert set(worst) == {"tom", "ann", "kim"}
    for n, w in worst.items():
        assert w[0] <= TOL, (n, w)
    assert roll < 1e-6
    # one variant shown at a time, and only while the figure is
    for row in rows:
        for n in ("tom", "ann", "kim"):
            shown = [r for r in row["rigs"].values()
                     if r["figure"] == n and r["shown"]]
            on = R.figure_opacity(n, (row["frame"] - 1) // 2) > 0.01
            assert len(shown) == (1 if on else 0), (row["frame"], n)
    # both variants are posed alike
    for row in rows[::7]:
        for n in ("tom", "kim"):
            a, b = (row["rigs"][f"{n}_facing_{s}"]["bones"]
                    for s in ("right", "left"))
            for k in a:
                assert np.allclose(a[k]["head"], b[k]["head"], atol=1e-5)
                assert np.allclose(a[k]["tail"], b[k]["tail"], atol=1e-5)
    # tom's two turns switch the variant inside each turn, on frames
    # that show a trace frame (--parity)
    turns = [a for a in json.loads(scales_trace.read_text())["actions"]
             if a["action"] == "turn" and a["name"] == "tom"]
    sw = stats["tom"]["switches"]
    assert len(sw) == len(turns) == 2
    for b, a in zip(sw, turns):
        assert 1 + a["t0"] * 30 < b <= 1 + a["t1"] * 30 + 1, (b, a)
        assert (b - 1) % 2 == 0, b
    assert stats["ann"]["switches"] == [] and stats["ann"]["front_frames"]
    assert "lhip-lknee" in stats["ann"]["right"]["stretch"]   # sitting_down
    for n in ("tom", "kim"):
        assert stats[n]["right"]["stretch"] == {}, stats[n]
    assert stats["kim"]["scale"] == [pytest.approx(0.8621, abs=1e-4)]
    assert min(stats["tom"]["scale"]) == 0.6
    assert max(stats["tom"]["scale"]) == 0.8


def test_direct_seeks_equal_playback(scales_built):
    blend, _ = scales_built
    frames = list(range(1, 131))
    seq = {r["frame"]: r for r in _probe(blend, frames)}
    random.Random(10).shuffle(frames)
    rnd = {r["frame"]: r for r in _probe(blend, frames)}
    for b in frames:
        for name, rig in seq[b]["rigs"].items():
            other = rnd[b]["rigs"][name]
            assert rig["shown"] == other["shown"]
            for k, v in rig["bones"].items():
                assert np.allclose(v["head"], other["bones"][k]["head"])
                assert np.allclose(v["tail"], other["bones"][k]["tail"])


# ── Pebble Trouble, Scene 1 ─────────────────────────────────────────────

def _film_project():
    root = os.environ.get("PAM_FILM_REPO") or (tt.REPO.parent /
                                               "alg-graph-thry")
    p = Path(root) / "games" / "pebble-trouble" / "animation" / "pam"
    return p if (p / "scene1.json").is_file() else None


@pytest.fixture(scope="module")
def scene1(tmp_path_factory):
    _need_blender()
    project = _film_project()
    if project is None:
        pytest.skip("the film repository alg-graph-thry is not beside PAM "
                    "(set PAM_FILM_REPO)")
    work = tmp_path_factory.mktemp("pt") / "pam"
    shutil.copytree(project, work, ignore=shutil.ignore_patterns(
        "review", "build", "*.mp4", "*.wav"))
    trace = work / "scene1.trace.json"
    tt.trace_script(work / "scene1.json", trace, work)
    return trace


@pytest.mark.parametrize("mode", ("parity", "default"))
def test_scene1_endpoints(scene1, mode):
    T = t2b.load_trace(str(scene1))
    R = Replay(json.loads(scene1.read_text()))
    blend = scene1.with_name(f"scene1.{mode}.blend")
    extra = ["--parity"] if mode == "parity" else []
    stats = _build(scene1, blend, "adam,eve", *extra)
    rows = _probe(blend)
    if mode == "parity":
        def joints_of(n, b):
            return R.joints(n, (b - 1) // 2)

        def shown_of(n, b):
            return (b - 1) % 2 == 0 and R.figure_opacity(n, (b - 1) // 2) \
                > 0.01
    else:
        # by default the rigid figures walk on splines with foot locking:
        # the armature follows the rigid figure's joints, on every frame
        opt = t2b.Options()
        T["_floor_lift"] = opt.floor_lift
        rates = t2b.load_rates(T)
        t2b.apply_prop_contacts(T, rates, opt)
        frames = np.array([r["frame"] for r in rows])
        X = {n: t2b.sample_character(n, T, rates, opt, frames)
             for n in ("adam", "eve")}
        idx = {b: i for i, b in enumerate(frames)}
        for n in ("adam",):
            j = T["cast"][n]["joints"]
            li, ri = j.index("lhip"), j.index("rhip")
            mid = (X[n][:, li] + X[n][:, ri]) / 2
            X[n][:, li] = mid + (X[n][:, li] - mid) * opt.hips
            X[n][:, ri] = mid + (X[n][:, ri] - mid) * opt.hips

        def joints_of(n, b):
            j = T["cast"][n]["joints"]
            return {k: X[n][idx[b], i] for i, k in enumerate(j)}

        def shown_of(n, b):
            return R.figure_opacity(n, (b - 1) // 2) > 0.01
    worst, roll = _endpoint_errors(rows, joints_of, shown_of,
                                   {"adam", "eve"})
    tol = TOL if mode == "parity" else 1e-4
    for n in ("adam", "eve"):
        assert worst[n][0] <= tol, (mode, n, worst[n])
    assert roll < 1e-6
    assert stats["adam"]["scale"] == [0.85]
    assert stats["eve"]["scale"] == [0.799]
    assert stats["adam"]["switches"] == []
    turn = next(e for e in json.loads(scene1.read_text())["events"]
                if e.get("action") == "turn" and e.get("who") == "eve")
    (sw,) = stats["eve"]["switches"]
    if mode == "parity":
        assert (sw - 1) % 2 == 0, sw        # on a frame that shows a trace frame
    assert 1 + 2 * turn["frame"] < sw <= 1 + 2 * (turn["frame"]
                                                    + turn["frames"])
    for n in ("adam", "eve"):
        for side in ("right", "left"):
            assert "rejected_count" not in stats[n][side]
        assert stats[n]["rejected_count"] == 0
        assert stats[n]["scale_source"] == "body_scales"
        assert stats[n]["warning"] is None
        assert stats[n]["front_frames"] == 0
