"""Milestone 11d: the opt-in walk with straight forelegs
(pam/quadruped_gait.py), measured by tests/quadruped_walk_probe.py, which
reads footfalls and lengths off the joints and knows nothing of the
planner.

  * in the trace of the three fixtures (tests/milestone11d): both ways,
    two sizes of each species, a short approach, a turn on the frame of
    arrival, a stop straight into a sit, and riders;
  * in Blender, every output frame of the same scenes (needs bpy);
  * the probe itself: a bent foreleg, a sliding, floating or dragging
    foot, a shrunk leg and a hop each trip their own check;
  * what is refused, and that it is refused before anything plays;
  * the trot without the key is the trot of before.
"""
import copy
import json
import subprocess
import sys

import numpy as np
import pytest

import quadruped_walk_probe as probe
import trace_tools as tt
from pam import quadruped_gait as qg
from pam.validate import validate_actions
from trace_replay import Replay

HERE = tt.REPO / "tests" / "milestone11d"
SCENES = {"sheepdog": 4, "donkey": 4, "mounted": 2}      # walks in each


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    out = {}
    for name in SCENES:
        work = tmp_path_factory.mktemp(name)
        path = work / "scene.trace.json"
        tt.record_trace((HERE / f"{name}.json").relative_to(tt.REPO), path,
                        work)
        out[name] = path
    return out


@pytest.mark.parametrize("name", SCENES)
def test_the_walks_in_the_trace(traced, name):
    T = json.loads(traced[name].read_text())
    R = Replay(T)
    walks = probe.walks(T)
    assert len(walks) == SCENES[name]
    for who, f0, f1, x in walks:
        frames = probe.in_trace(R, who, f0, f1)
        m = probe.measure(frames, frames[0], (f1 - f0) / 15)
        assert probe.failures(m) == [], (who, f0)
        assert m["landing"] < 0.1
        # diagonal pairs, taking turns
        order = m["order"]
        pairs = [frozenset(order[i:i + 2]) for i in range(0, len(order), 2)]
        assert set(pairs) == {frozenset(("fr", "rl")),
                              frozenset(("fl", "rr"))}
        assert all(a != b for a, b in zip(pairs, pairs[1:]))
        # it arrives where and when it was told, standing as it set out
        assert R.joints(who, f1)["spine_mid"][0] == pytest.approx(
            x, abs=2e-4)
        a, b = frames[0], frames[-1]
        for j in a:
            assert b[j][1] == pytest.approx(a[j][1], abs=2e-4)
            assert b[j][0] - b["spine_mid"][0] == pytest.approx(
                a[j][0] - a["spine_mid"][0], abs=2e-4)
        # nobody skates in the frame before or after
        assert R.joints(who, f0 - 1)["fl_paw"] == pytest.approx(
            a["fl_paw"], abs=2e-4)


@pytest.mark.parametrize("name", SCENES)
@pytest.mark.parametrize("args", [(), ("--parity",)])
def test_the_walks_in_blender(traced, name, args, tmp_path):
    pytest.importorskip("bpy")
    blend = tmp_path / "scene.blend"
    for cmd in ([str(tt.REPO / "trace2blender.py"), str(traced[name]),
                 str(blend), "--quadrupeds", "auto", *args],
                [str(tt.REPO / "tests" / "quadruped_walk_probe.py"),
                 str(blend), str(traced[name])],
                ["-m", "library.blender.quadruped.verify_import",
                 str(blend), str(traced[name])]):
        proc = subprocess.run([sys.executable, *cmd], cwd=tt.REPO,
                              env=tt._env(), capture_output=True, text=True)
        assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]


# ── the probe catches faults ─────────────────────────────────────────────

def _good():
    rest = qg.standing("sheepdog", 0.7, "right")
    path, _ = qg.walk(rest, 2.0, 60)
    frames = [{k: v.tolist() for k, v in rest.items()}] + [
        {k: (v + [t, 0.0]).tolist() for k, v in p.items()} for p, t in path]
    return probe.halfway(frames)


def _fail(frames):
    m = probe.measure(frames, frames[0], 4.0)
    return " ".join(probe.failures(m))


def test_the_probe_passes_a_good_walk():
    assert _fail(_good()) == ""


@pytest.mark.parametrize("fault,says", [
    ("bend", "foreleg_bend"), ("shrink", "stretch"), ("slide", "drift"),
    ("float", "gap"), ("drag", "clears the floor"), ("hop", "feet down")])
def test_the_probe_catches(fault, says):
    frames = copy.deepcopy(_good())
    # a stretch of frames on which the near foreleg is planted
    ys = [p["fl_paw"][1] for p in frames]
    xs = [p["fl_paw"][0] for p in frames]
    still = [i for i in range(20, 90) if abs(xs[i + 1] - xs[i]) < 1e-9
             and abs(xs[i] - xs[i - 1]) < 1e-9]
    if fault == "bend":
        frames[still[2]]["fl_knee"][0] += 0.02
    elif fault == "shrink":
        frames[50]["rl_knee"][1] += 0.01
    elif fault == "slide":
        for n, i in enumerate(still):
            frames[i]["fl_paw"][0] += 0.0012 * n
    elif fault == "float":
        for i in range(still[0], len(frames)):
            frames[i]["fl_paw"][1] += 0.008
    elif fault == "drag":
        for i, y in enumerate(ys):
            frames[i]["fl_paw"][1] = ys[0]
    else:
        f = still[3]
        for leg in probe.LEGS:
            for i in (f, f + 1):
                frames[i][leg + "_paw"][1] += 0.05
    assert says in _fail(frames)


# ── what is refused ──────────────────────────────────────────────────────

CAST = [{"action": "cast", "characters": {
    "rex": {"figure_type": "quadruped", "build": "sheepdog", "scale": 0.55,
            "offset": [0, -1.95, 0], "facing": "right"},
    "tom": {"figure_type": "cat", "build": "cat", "offset": [3, -2, 0]},
    "ann": {"figure_type": "human", "offset": [2, 0, 0]}}},
    {"action": "fade_in", "who": "rex", "rt": 0.2}]


def _walk(**k):
    step = {"action": "trot_to", "who": "rex", "x": 2.0, "frames": 60,
            "gait": "straight", **k}
    return {x: v for x, v in step.items() if v is not None}


def _in_block(*steps):
    return CAST + [{"action": "parallel", "id": "b", "do": list(steps)}]


def _said(actions):
    return " ".join(f.message for f in validate_actions(actions).errors)


def test_a_good_walk_validates():
    assert validate_actions(_in_block(_walk())).errors == []


@pytest.mark.parametrize("actions,says", [
    (_in_block(_walk(gait="moonwalk")), "unknown gait 'moonwalk'"),
    (_in_block(_walk(gait="natural")), "unknown gait 'natural'"),
    (_in_block(_walk(frames=None), {"action": "wait", "frames": 5}),
     "needs 'frames'"),
    (_in_block(_walk(frames=0)), "needs 'frames'"),
    (_in_block(_walk(frames=2.5)), "needs 'frames'"),
    (_in_block(_walk(stride=0.35)), "'stride' cannot be used"),
    (_in_block(_walk(depth=1)), "'depth' cannot be used"),
    (CAST + [_walk()], "timed parallel block"),
    (_in_block(_walk(x=6.0)), "too long for its legs"),
    (_in_block(_walk(x=0.4, frames=6)), "no time for two steps"),
    (_in_block(_walk(x=-2.0)), "backward"),
    (_in_block({"action": "walk_to", "who": "ann", "x": 3, "frames": 30,
                "gait": "straight"}), "is an animal's"),
    # what the cast shows (a cat, a person) is known before it plays
    (_in_block(_walk(who="tom", x=4.0)), "only a quadruped with a build"),
    (_in_block(_walk(who="ann", x=4.0)), "only a quadruped with a build"),
    # the second of two moves: the check follows the animal
    (_in_block({"action": "sequence", "do": [
        _walk(), _walk(x=9.0, frames=30)]}), "from x=2 to x=9"),
    (_in_block({"action": "trot_to", "who": "rex", "x": 5.0, "frames": 9},
               _walk(at=9, x=5.4, frames=6)), "from x=5 to x=5.4"),
])
def test_refused_by_the_validator(actions, says):
    assert says in _said(actions)


def test_the_message_says_what_would_do():
    said = _said(_in_block(_walk(x=6.0)))
    frames = int(said.split(" frames would do")[0].split()[-1])
    units = float(said.split("so would ")[1].split()[0])
    assert _said(_in_block(_walk(x=6.0, frames=frames))) == ""
    assert _said(_in_block(_walk(x=units))) == ""


def test_the_player_refuses_before_anything_plays(tmp_path):
    late = CAST + [{"action": "wait", "frames": 5}] + [
        _in_block(_walk(x=6.0))[-1]]
    with pytest.raises(RuntimeError) as e:
        tt.trace_actions(late, tmp_path)
    assert "too long for its legs" in str(e.value)
    assert "step 3 (trot_to)" in str(e.value)
    assert not (tmp_path / "scene.trace.json").exists()


@pytest.mark.parametrize("before,step,says", [
    ({"action": "morph", "who": "rex", "pose": "dog_sitting", "rt": 0.4},
     _walk(), "not standing")])
def test_what_only_the_stage_shows(tmp_path, before, step, says):
    acts = CAST + [before, _in_block(step)[-1]]
    with pytest.raises(RuntimeError) as e:
        tt.trace_actions(acts, tmp_path)
    assert says in str(e.value)


def test_ride_to_passes_the_gait_through():
    from pam import macros
    st = macros.Stage()
    st.seated["bob"] = ("bob", "jenny", 0.0, 1, "ride")
    ride = {"action": "ride_to", "who": "bob", "x": 2.0}
    for more, mount in (({}, {}), ({"frames_ride": 40}, {"frames": 40}),
                        ({"frames_ride": 40, "gait": "straight"},
                         {"frames": 40, "gait": "straight"})):
        block, problems, _ = macros.expand({**ride, **more}, st)
        assert problems == []
        assert block["do"] == [{"action": "trot_to", "who": "jenny",
                                "x": 2.0, **mount}]
    _, problems, _ = macros.expand({**ride, "gait": "straight"}, st)
    assert "needs 'frames_ride'" in " ".join(problems)


def test_an_impossible_ride_is_refused():
    acts = json.loads((HERE / "mounted.json").read_text())
    assert validate_actions(acts).errors == []
    ride = next(s for s in acts if s.get("action") == "ride_to")
    ride["frames_ride"] = 12
    assert "'jenny', from x=-3" in _said(acts)


# ── the plan ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("build,k", [("sheepdog", 0.733), ("sheepdog", 0.44),
                                     ("donkey", 1.034), ("poodle", 1.0)])
def test_every_plan_offered_is_walked_well(build, k):
    """A sweep of distances and durations: whatever the planner accepts
    passes the probe, and it refuses rather than bend a leg."""
    rest = qg.standing(build, k, "left")
    took = refused = 0
    for frames in (10, 13, 20, 31, 47, 75, 120):
        for speed in (0.05, 0.2, 0.4, 0.7, 1.0, 1.6):
            d = speed * k * frames / 15
            try:
                path, info = qg.walk(rest, -d, frames)
            except qg.GaitError:
                refused += 1
                continue
            took += 1
            assert len(path) == frames
            got = [{j: v.tolist() for j, v in rest.items()}] + [
                {j: (v + [t, 0.0]).tolist() for j, v in p.items()}
                for p, t in path]
            m = probe.measure(probe.halfway(got), got[0], frames / 15)
            assert probe.failures(m) == [], (frames, d, info)
            assert m["swings"]["fl"] + m["swings"]["fr"] == info["steps"]
    assert took > 8 and refused > 5


def test_no_distance_is_a_hold():
    assert qg.walk(qg.standing("donkey", 1.0, "right"), 0.0, 30)[0] == []


def test_unbuild_inverts_the_build():
    from pam.quadruped import QuadrupedGraph
    fig = QuadrupedGraph("donkey", offset=[1, -2, 0], size=0.8)
    pose = {j: np.asarray(v, float) + [0.03 * i, 0.02 * i, 0]
            for i, (j, v) in enumerate(fig._standing_pose.items())}
    back = qg.unbuild(fig._apply_scale(pose), fig.build_spec, fig.size)
    for j, v in pose.items():
        assert back[j] == pytest.approx(v, abs=1e-9)


# ── from the review of #118 ──────────────────────────────────────────────

def _turned(a, b, joint, root):
    """Degrees *joint* turns about *root* between two frames."""
    ang = [np.arctan2(p[joint][1] - p[root][1], p[joint][0] - p[root][0])
           for p in (a, b)]
    return abs(np.degrees((ang[1] - ang[0] + np.pi) % (2 * np.pi) - np.pi))


@pytest.mark.parametrize("frames,x", [(60, 2.0), (12, 0.4)])
def test_a_lowered_head_comes_up_gently(tmp_path, frames, x):
    """It used to jump by 0.34 units in the first frame."""
    acts = CAST + [{"action": "morph", "who": "rex", "pose": "dog_look_down",
                    "rt": 0.4}, _in_block(_walk(x=x, frames=frames))[-1]]
    T, _ = tt.trace_actions(acts, tmp_path)
    R = Replay(T)
    (who, f0, f1, _), = probe.walks(T)
    P = [R.joints(who, f) for f in range(f0, f1 + 1)]
    low = P[0]["neck"][1] - P[0]["head"][1]
    assert low > 0.1                                    # it does start low
    for a, b in zip(P, P[1:]):
        for joint, root in (("neck", "spine_front"), ("head", "neck")):
            assert _turned(a, b, joint, root) < 16
        assert abs((b["head"][1] - b["spine_front"][1])
                   - (a["head"][1] - a["spine_front"][1])) < 0.09
    assert P[-1]["head"][1] > P[-1]["neck"][1] - low
    # and the walk under it is as good as any
    F = probe.in_trace(R, who, f0, f1)
    m = probe.measure(F, F[-1], frames / 15, body=False)
    assert probe.failures(m) == []


@pytest.mark.parametrize("build", ["sheepdog", "donkey", "poodle"])
def test_small_animals_keep_their_bones_or_are_refused(build):
    """With the trace's rounding, wherever they stand."""
    rng = np.random.default_rng(118)
    for k in (0.08, 0.12, 0.15, 0.2, 0.3, 0.733):
        rest = qg.standing(build, k, "right")
        for frames in (12, 20, 31, 47):
            for speed in (0.2, 0.4, 0.6, 0.8, 1.0):
                try:
                    path, _ = qg.walk(rest, speed * k * frames / 15, frames)
                except qg.GaitError:
                    continue
                at = np.array([rng.uniform(-6, 6), rng.uniform(-3, 0)])
                got = [{j: np.round(v + at + [t, 0], 4).tolist()
                        for j, v in p.items()}
                       for p, t in [(rest, 0.0)] + path]
                m = probe.measure(
                    probe.halfway(got),
                    {j: (v + at).tolist() for j, v in rest.items()},
                    frames / 15)
                assert m["stretch"] <= 0.005, (build, k, frames, speed)


def test_a_tiny_animal_is_told_so():
    with pytest.raises(qg.GaitError, match="too small to walk"):
        qg.walk(qg.standing("sheepdog", 0.1, "right"), 0.1, 30)


@pytest.mark.parametrize("distance,frames", [(14.0, 10), (3.0, 900)])
def test_a_refusal_does_not_try_everything(monkeypatch, distance, frames):
    """These took 18 to 42 seconds.  Counted, not timed: how many walks
    are laid out before the answer."""
    seen, real = [], qg._lay_out
    monkeypatch.setattr(qg, "_lay_out",
                        lambda *a: seen.append(1) or real(*a))
    with pytest.raises(qg.GaitError, match="frames would do"):
        qg.walk(qg.standing("sheepdog", 0.733, "right"), distance, frames)
    assert len(seen) < 3000


def test_the_check_follows_where_an_animal_fades_in():
    """Balak 6: she is cast at the left, facing right, and comes in at the
    right, facing left. The walk left is forward, and one right is not."""
    cast = {"action": "cast", "characters": {"jenny": {
        "figure_type": "quadruped", "build": "donkey", "scale": 0.3,
        "offset": [-5, 0, 0], "facing": "right"}}}
    comes_in = {"action": "fade_in", "who": "jenny", "x": 5.0,
                "facing": "left"}

    def walk(x):
        return {"action": "parallel", "id": "w", "do": [
            {"action": "trot_to", "who": "jenny", "x": x, "frames": 60,
             "gait": "straight"}]}

    assert qg.check([cast, comes_in, walk(1.0)]) == []
    (found,) = qg.check([cast, comes_in, walk(9.0)])
    assert "backward" in found[2]
