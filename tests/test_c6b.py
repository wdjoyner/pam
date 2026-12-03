"""
Phase C6b (first half) of pam-characters-wardrobe-props_plan.tex:
gestures and comedy routines as macros (pam/gesture_macros.py), the
optional acting modifiers (pam/acting.py), the spray of a spit take
(pam/props_acting.py), and the eleven clips of the acting gallery,
traced and built in Blender.

    python -m pytest -k c6b                  # about three minutes
    python -m pytest -k "c6b and not traced"  # no renderer, a second

The capability matrix has its own file, tests/test_capabilities.py.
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
from pam import acting as A                            # noqa: E402
from pam import acting_poses as AP                     # noqa: E402
from pam import gesture_macros as G                    # noqa: E402
from pam import macros as M                            # noqa: E402
from pam import prop_states as PS                      # noqa: E402
from pam import props_acting as PA                     # noqa: E402
from pam.poses import POSES                            # noqa: E402
from pam.validate import validate_actions, validate_file   # noqa: E402

GALLERY = tt.REPO / "galleries" / "acting"
CLIPS = {p.stem: p for p in sorted(GALLERY.glob("*.json"))}
PRIMITIVES = {"morph", "walk_to", "run_to", "face", "wait", "react",
              "prop_transition", "constrain", "release", "say"}
STEPS = [
    {"action": "point", "who": "bob", "target": "alice"},
    {"action": "point", "who": "bob", "target": [3.0, 1.0], "stay": True},
    {"action": "beckon", "who": "bob", "target": "alice", "count": 3},
    {"action": "applaud", "who": "bob", "count": 5, "view": "front"},
    {"action": "cross_arms", "who": "bob", "frames_hold": 20},
    {"action": "salute", "who": "bob", "target": "alice"},
    {"action": "trip", "who": "bob", "prop": "rock", "then": "up"},
    {"action": "stumble", "who": "bob", "count": 3, "dx": 0.8},
    {"action": "double_take", "who": "bob", "target": "rock"},
    {"action": "recoil", "who": "bob", "target": "alice"},
    {"action": "spit_take", "who": "bob", "spray": "spray",
     "target": "alice"},
]


def _world():
    w = PS.World()
    for n, r in (("bob", "human"), ("alice", "human"), ("rex", "dog")):
        w.rigs[n] = r
        w.characters.add(n)
    return w


def _known(pose):
    """A pose name the player knows: ``<pose>_right`` is the pose
    itself, for one that has a ``_left`` form."""
    if pose.endswith("_right") and pose[:-6] + "_left" in POSES:
        pose = pose[:-6]
    return pose in POSES


def _length(block):
    return max(int(s.get("at", 0)) + int(s.get("frames", 0))
               for s in block["do"])


# ── poses ────────────────────────────────────────────────────────────────

def test_the_new_poses_exist_both_ways():
    for name in ("beckon_out", "beckon_in", "clap_open", "clap_shut",
                 "arms_crossed", "salute", "trip_pitch", "trip_catch",
                 "trip_down", "wobble_fwd", "wobble_back", "take_snap",
                 "recoil", "spit_fwd", "glance"):
        assert name in POSES and f"{name}_left" in POSES, name
        for j, p in POSES[name].items():
            q = POSES[f"{name}_left"][j]
            assert p[0] == pytest.approx(-q[0]) and p[1] == pytest.approx(
                q[1]), (name, j)
    for name in ("clap_open_front", "clap_shut_front",
                 "arms_crossed_front", "salute_front"):
        assert name in POSES


def test_a_fall_pose_is_the_builds_own():
    """trip_pitch, trip_catch and trip_down are the stumble, fall_catch
    and on_hands_knees PAM had, under names that have a mirror."""
    for new, old in (("trip_pitch", "stumble"), ("trip_catch", "fall_catch"),
                     ("trip_down", "on_hands_knees")):
        for j, p in POSES[old].items():
            assert tuple(POSES[new][j][:2]) == pytest.approx(tuple(p[:2]))


def test_a_pointing_arm_is_straight_and_at_its_angle():
    for a in AP.POINT_ANGLES:
        p = POSES[AP.point_name(a)]
        sh, el, wr = p["rshoulder"], p["relbow"], p["rwrist"]
        got = math.degrees(math.atan2(wr[1] - sh[1], wr[0] - sh[0]))
        assert got == pytest.approx(a, abs=0.5), a
        # straight: the elbow is on the line
        cross = (el[0] - sh[0]) * (wr[1] - sh[1]) \
            - (el[1] - sh[1]) * (wr[0] - sh[0])
        assert abs(cross) < 1e-6
        # the front poses: the right arm to stage right, the left to
        # stage left
        r = POSES[AP.point_name(a, "front", "r")]
        ll = POSES[AP.point_name(a, "front", "l")]
        assert r["rwrist"][0] >= r["rshoulder"][0] - 1e-9
        assert ll["lwrist"][0] <= ll["lshoulder"][0] + 1e-9
    assert AP.point_name(7) == "point_level"
    assert AP.point_name(8) == "point_up15"
    assert AP.point_name(-200) == "point_dn75"
    assert AP.point_name(40, "front", "l") == "point_front_l_up45"


# ── the macros ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("step", STEPS, ids=lambda s: s["action"])
def test_each_macro_is_a_timed_block_of_primitives(step):
    st = M.Stage(world=_world())
    assert M.is_macro(step) and G.handles(step, st)
    block, problems, after = M.expand(step, st)
    assert problems == [] and after == {}
    assert block["action"] == "parallel"
    assert block["_macro"] == step["action"]
    assert block["do"]
    assert {s["action"] for s in block["do"]} <= PRIMITIVES
    # it starts no constraint, so there is none to forget
    assert not [s for s in block["do"] if s["action"] == "constrain"]
    for s in block["do"]:
        if s["action"] == "morph":
            assert _known(s["pose"]), s["pose"]


def test_the_ten_are_listed_everywhere():
    from pam import action_specs as specs
    from pam import rigs
    assert len(G.GESTURE_MACROS) == 10
    for a in G.GESTURE_MACROS:
        assert a in M.MACROS and a in specs.PLAYER_ACTIONS
        assert a in rigs.action_needs()


def test_stay_leaves_the_pose():
    st = M.Stage(world=_world())
    for act, extra in (("point", {"target": [2, 1]}), ("cross_arms", {}),
                       ("salute", {}), ("recoil", {"target": [2, 1]})):
        a, _, _ = M.expand({"action": act, "who": "bob", **extra}, st)
        b, _, _ = M.expand({"action": act, "who": "bob", "stay": True,
                            **extra}, st)
        assert len(b["do"]) == 1 and b["do"][0]["action"] == "morph"
        assert a["do"][0] == b["do"][0]
        assert a["do"][-1]["pose"].startswith("standing_")


def test_counts_and_frames_set_the_length():
    st = M.Stage(world=_world())
    two, _, _ = M.expand({"action": "applaud", "who": "bob", "count": 2}, st)
    five, _, _ = M.expand({"action": "applaud", "who": "bob", "count": 5},
                          st)
    assert _length(five) - _length(two) == 3 * 4
    quick, _, _ = M.expand({"action": "applaud", "who": "bob", "count": 5,
                            "frames_beat": 2}, st)
    assert _length(five) - _length(quick) == 5 * 2
    shuts = [s for s in five["do"] if s.get("pose") == "clap_shut"]
    assert len(shuts) == 5
    a, _, _ = M.expand({"action": "salute", "who": "bob"}, st)
    assert a["do"][0]["frames"] == 3        # a salute snaps up
    assert _length(a) == 3 + 12 + 6


def test_a_trip_stays_down_unless_told_to_get_up():
    st = M.Stage(world=_world())
    down, _, _ = M.expand({"action": "trip", "who": "bob"}, st)
    up, _, _ = M.expand({"action": "trip", "who": "bob", "then": "up"}, st)
    assert [s["pose"] for s in down["do"]] == ["trip_pitch", "trip_catch",
                                                "trip_down"]
    assert sum(s["frames"] for s in down["do"]) == 9
    assert up["do"][-1]["pose"] == "standing_side_right"
    assert all(s.get("dx", 0) > 0 for s in down["do"])


def test_a_spit_take_sips_then_sprays():
    w = _world()
    w.types["mug"] = "cup"
    w.types["spray"] = "spray"
    st = M.Stage(world=w)
    blk, problems, _ = M.expand(
        {"action": "spit_take", "who": "bob", "spray": "spray"}, st)
    assert problems == []
    puffs = [s["display"]["puff"] for s in blk["do"]
             if s["action"] == "prop_transition"]
    assert puffs == list(range(1, 8))       # six places, then none
    wide = [s for s in blk["do"] if s["action"] == "face"]
    assert wide[0]["mouth_open"] == 1.0 and wide[-1]["mouth_open"] == 0.0
    _, problems, _ = M.expand(
        {"action": "spit_take", "who": "bob", "spray": "mug"}, st)
    assert any("not a spray" in p for p in problems)


# ── the spray ────────────────────────────────────────────────────────────

def test_the_spray_flies_out_and_falls():
    rows = PA.spray_layout(14, 1.5, 6, 0.035)
    assert len(rows) == 14 * 6
    for i in range(14):
        mine = [r for r in rows if r[0] == i]
        xs = [r[2] for r in mine]
        assert xs == sorted(xs) and xs[0] > 0       # ever further out
        assert mine[-1][4] < mine[0][4]             # and smaller
    assert max(r[2] for r in rows) <= 1.5
    assert rows == PA.spray_layout(14, 1.5, 6, 0.035)   # the same anywhere
    assert PS.TYPE_MACHINE["spray"] == "spray"
    assert PS.MACHINES["spray"]["display"] == {"puff": 0, "puff_left": 0}


# ── acting modifiers ─────────────────────────────────────────────────────

def test_acting_is_off_by_default():
    """A step without the block is not touched: a walk is the action it
    always was, and a gesture's block is the same as with a neutral
    block's numbers."""
    assert not M.is_macro({"action": "walk_to", "who": "bob", "x": 2.0})
    assert not M.is_macro({"action": "run_to", "who": "bob", "x": 2.0})
    assert M.is_macro({"action": "walk_to", "who": "bob", "x": 2.0,
                       "acting": {"emotion": "sad"}})
    off = A.resolve(None)
    assert off["on"] is False
    assert A.tempo(7, off) == 7 and A.hold(7, off) == 7
    assert A.reach(1.5, off) == 1.5
    st = M.Stage(world=_world())
    for step in STEPS:
        plain, _, _ = M.expand(step, st)
        neutral, _, _ = M.expand({**step, "acting": {}}, st)
        assert plain["do"] == neutral["do"], step["action"]


def test_energy_is_tempo_and_exaggeration_is_size():
    st = M.Stage(world=_world())
    step = {"action": "recoil", "who": "bob", "target": [2.0, 1.0],
            "dx": 1.0}
    plain, _, _ = M.expand(step, st)
    fast, _, _ = M.expand({**step, "acting": {"energy": 2.0}}, st)
    big, _, _ = M.expand({**step, "acting": {"exaggeration": 2.0}}, st)
    back = lambda b: [s for s in b["do"] if s["action"] == "morph"][-1]
    assert back(fast)["frames"] == back(plain)["frames"] // 2
    assert back(big)["frames"] == back(plain)["frames"]
    assert big["do"][0]["dx"] == pytest.approx(2 * plain["do"][0]["dx"])
    assert fast["do"][0]["dx"] == pytest.approx(plain["do"][0]["dx"])
    hold = lambda b: [s for s in b["do"] if s["action"] == "wait"][0]
    assert hold(big)["frames"] == 2 * hold(plain)["frames"]


def test_an_emotion_resolves_to_primitives():
    st = M.Stage(world=_world())
    for emo in A.EMOTIONS:
        blk, problems, _ = M.expand(
            {"action": "walk_to", "who": "bob", "x": 2.0, "frames": 20,
             "acting": {"emotion": emo}}, st)
        assert problems == [], emo
        acts = [s["action"] for s in blk["do"]]
        assert set(acts) <= PRIMITIVES and acts.count("walk_to") == 1
        walk = [s for s in blk["do"] if s["action"] == "walk_to"][0]
        assert walk["frames"] == max(1, round(
            20 / A.resolve({"emotion": emo})["energy"]))
        faces = [s for s in blk["do"] if s["action"] == "face"]
        if A.EMOTIONS[emo].get("face"):
            # the face goes on, and comes off again
            assert len(faces) == 2
            assert all(v == 0.0 for k, v in faces[1].items()
                       if k in ("blink", "mouth_open"))
        for s in blk["do"]:
            if s["action"] == "morph":
                assert _known(s["pose"])
            if s["action"] == "react":
                from pam.tics import get_fragment
                assert get_fragment(s["fragment"]) is not None
    # exhausted is slower than plain, nervous quicker
    n = lambda e: [s for s in M.expand(
        {"action": "walk_to", "who": "bob", "x": 2.0, "frames": 20,
         "acting": {"emotion": e}}, st)[0]["do"]
        if s["action"] == "walk_to"][0]["frames"]
    assert n("exhausted") > n("neutral") > n("nervous")


def test_what_an_acting_block_refuses():
    assert A.check({"emotion": "nervous", "energy": 1.5,
                    "exaggeration": 0.5, "attention": "bob"}) == []
    assert A.check({"attention": [1.0, 2.0]}) == []
    for bad, word in (({"emotion": "smug"}, "unknown emotion"),
                      ({"energy": 9}, "'energy'"),
                      ({"exaggeration": 0}, "'exaggeration'"),
                      ({"energy": True}, "'energy'"),
                      ({"attention": 3}, "'attention'"),
                      ({"mood": "x"}, "does not use"),
                      ("nervous", "must be an object")):
        got = A.check(bad)
        assert got and word in got[0], bad


# ── the validator ────────────────────────────────────────────────────────

def _scene(*steps):
    chars = {"bob": {"figure_type": "human", "offset": [-2, 0, 0]},
             "alice": {"figure_type": "human", "offset": [2, 0, 0]},
             "rex": {"figure_type": "dog", "offset": [4, -1.95, 0]}}
    return [{"action": "cast", "characters": chars},
            {"action": "props", "items": {
                "rock": {"type": "rock", "x": 0, "y": -2.6},
                "mug": {"type": "cup", "x": 1, "y": -2.6,
                        "state": "filled"},
                "spray": {"type": "spray", "x": 0, "y": -6}}},
            *({"action": "fade_in", "who": w} for w in chars), *steps]


def _found(actions, level="error"):
    rep = validate_actions(actions)
    rows = rep.errors if level == "error" else rep.warnings
    return [(f.code, f.message) for f in rows]


def test_the_steps_validate():
    good = _scene(*STEPS,
                  {"action": "walk_to", "who": "bob", "x": 1.0,
                   "acting": {"emotion": "nervous", "attention": "alice"}},
                  {"action": "parallel", "id": "both", "do": [
                      {"action": "salute", "who": "bob"},
                      {"action": "applaud", "who": "alice", "at": 3}]})
    assert _found(good) == [] and _found(good, "warning") == []


@pytest.mark.parametrize("step, code, word", [
    ({"action": "point", "who": "rex", "target": "bob"}, "not-capable",
     "hands"),
    ({"action": "trip", "who": "rex"}, "not-capable", "walk"),
    ({"action": "point", "who": "bob"}, "bad-macro", "needs 'target'"),
    ({"action": "point", "who": "bob", "target": "nobody"},
     "missing-reference", "nobody"),
    ({"action": "point", "who": "bob", "target": "bob"}, "bad-macro",
     "its own target"),
    ({"action": "applaud", "who": "bob", "count": 0}, "bad-macro",
     "'count'"),
    ({"action": "applaud", "who": "bob", "view": "back"}, "bad-macro",
     "'view'"),
    ({"action": "salute", "who": "bob", "stay": "yes"}, "bad-macro",
     "'stay'"),
    ({"action": "beckon", "who": "bob", "prop": "rock"}, "bad-macro",
     "does not use 'prop'"),
    ({"action": "trip", "who": "bob", "then": "sideways"}, "bad-macro",
     "up or down"),
    ({"action": "spit_take", "who": "bob", "spray": "rock"}, "bad-macro",
     "not a spray"),
    ({"action": "spit_take", "who": "bob", "spray": "mist"},
     "missing-prop", "mist"),
    ({"action": "recoil", "who": "bob", "target": "alice",
      "acting": {"emotion": "smug"}}, "bad-macro", "unknown emotion"),
    ({"action": "walk_to", "who": "bob", "x": 1.0,
      "acting": {"energy": 12}}, "bad-macro", "'energy'"),
    ({"action": "cross_arms", "who": "bob", "frames_hold": 0}, "bad-macro",
     "'frames_hold'"),
])
def test_the_validator_on_gestures(step, code, word):
    got = _found(_scene(step))
    assert any(c == code and word in m for c, m in got), got


def test_the_old_actions_are_untouched():
    """point_at and fall_down keep their meaning; neither is a macro."""
    assert not M.is_macro({"action": "point_at", "who": "bob",
                           "target": "alice"})
    assert not M.is_macro({"action": "fall_down", "who": "bob"})
    old = _scene({"action": "point_at", "who": "bob", "target": "alice"},
                 {"action": "fall_down", "who": "bob", "style": "trip"},
                 {"action": "walk_to", "who": "alice", "x": 0.5})
    assert _found(old) == []


def test_the_gallery_validates():
    assert len(CLIPS) == 11
    assert {c for c in CLIPS if c.startswith("gesture_")} == {
        f"gesture_{a}" for a in G.GESTURES}
    assert {c for c in CLIPS if c.startswith("comedy_")} == {
        f"comedy_{a}" for a in G.COMEDY}
    for clip, path in CLIPS.items():
        rep = validate_file(str(path))
        assert not rep.errors and not rep.warnings, (clip, rep.errors,
                                                     rep.warnings)
        assert tt.golden_path(f"galleries/acting/{path.name}").exists()
        # each clip uses the macro it is named for
        acts = json.dumps(json.loads(path.read_text()))
        if clip != "acting_modifiers":
            assert f'"action": "{clip.split("_", 1)[1]}"' in acts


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
    return _trace_all(tmp_path_factory.mktemp("c6b"), CLIPS)


def _block(T, bid, k=0):
    return [b for b in T["blocks"] if b["id"] == bid][k]


def _hips(J):
    return (J["lhip"][0] + J["rhip"][0]) / 2


def test_traced_clips_record_only_primitives(traced):
    for clip, (T, log) in traced.items():
        assert "skipping" not in log and "Traceback" not in log, clip
        acts = {it["action"] for b in T.get("blocks") or []
                for it in b["items"]}
        assert not acts & set(G.GESTURE_MACROS), clip
        assert acts <= PRIMITIVES | {"sequence"}, (clip, acts)
        assert not T.get("constraints") or clip == "comedy_spit_take"


def test_traced_pointing_arm_aims_at_its_target(traced):
    """Small points up at large's head and large down at small's: the
    arm is straight and within 8 degrees of the line to the target."""
    T, _ = traced["gesture_point"]
    r = tr.Replay(T)
    for who, other in (("small", "large"), ("large", "small")):
        b = _block(T, f"point_{who}")
        f = b["f0"] + 5 + 6             # the reach done, in the hold
        J, K = r.joints(who, f), r.joints(other, f)
        sh, el, wr = J["rshoulder"], J["relbow"], J["rwrist"]
        arm = math.atan2(wr[1] - sh[1], wr[0] - sh[0])
        want = math.atan2(K["head"][1] - sh[1], K["head"][0] - sh[0])
        d = abs((math.degrees(arm - want) + 180) % 360 - 180)
        assert d <= 8.0, (who, d)
        straight = math.dist(sh, el) + math.dist(el, wr)
        assert math.dist(sh, wr) == pytest.approx(straight, rel=1e-3)
        # and the arm comes down again
        J = r.joints(who, b["f1"])
        assert J["rwrist"][1] < J["rshoulder"][1] - 0.3
    # facing the audience, large points with the arm on the sign's side
    # and then with the other at the rock
    b = _block(T, "point_large", 1)
    J = r.joints("large", b["f0"] + 11)
    assert J["rshoulder"][0] - J["lshoulder"][0] > 0.5      # a front view
    assert J["rwrist"][0] > J["rshoulder"][0] + 0.5
    b = _block(T, "point_large", 2)
    J = r.joints("large", b["f0"] + 11)
    assert J["lwrist"][0] < J["lshoulder"][0] - 0.3
    assert J["lwrist"][1] < J["lshoulder"][1]               # down at it
    # "stay": small's arm is still up when the block has ended
    b = _block(T, "point_small", 1)
    J = r.joints("small", b["f1"] + 6)
    assert J["rwrist"][1] > J["rshoulder"][1]


def test_traced_claps_and_beckons_are_counted(traced):
    T, _ = traced["gesture_applaud"]
    r = tr.Replay(T)
    for who, count in (("small", 4), ("large", 6)):
        b = _block(T, f"applaud_{who}")
        gap = [math.dist(r.joints(who, f)["lwrist"],
                         r.joints(who, f)["rwrist"])
               for f in range(b["f0"], b["f1"] + 1)]
        # (between the reach, 5 frames, and the return, 6)
        lows = [i for i in range(5, len(gap) - 6)
                if gap[i] < gap[i - 1] - 1e-6 and gap[i] <= gap[i + 1]]
        assert len(lows) == count, (who, lows)
    T, _ = traced["gesture_beckon"]
    r = tr.Replay(T)
    for who, count in (("large", 2), ("small", 3)):
        b = _block(T, f"beckon_{who}")
        reach = [abs(r.joints(who, f)["rwrist"][0]
                     - r.joints(who, f)["rshoulder"][0])
                 for f in range(b["f0"], b["f1"] + 1)]
        lows = [i for i in range(1, len(reach) - 1)
                if reach[i] < reach[i - 1] - 1e-6
                and reach[i] <= reach[i + 1] and reach[i] > 0.05]
        assert len(lows) >= count, (who, lows)
        # it beckons toward the other
        other = "small" if who == "large" else "large"
        J, K = r.joints(who, b["f0"] + 5), r.joints(other, b["f0"] + 5)
        assert (J["rwrist"][0] - J["rshoulder"][0]) * (
            K["head"][0] - J["head"][0]) > 0


def test_traced_arms_fold_and_hands_salute(traced):
    T, _ = traced["gesture_cross_arms"]
    r = tr.Replay(T)
    b = _block(T, "cross_arms_large")
    J = r.joints("large", b["f1"] + 10)         # "stay": still folded
    assert J["lwrist"][0] > J["rwrist"][0]      # the wrists have crossed
    for w in ("lwrist", "rwrist"):
        assert J["lhip"][1] < J[w][1] < J["lshoulder"][1]
    T, _ = traced["gesture_salute"]
    r = tr.Replay(T)
    for who in ("small", "large"):
        b = _block(T, f"salute_{who}")
        J = r.joints(who, b["f0"] + 3 + 4)
        head_r = tr.Replay(T).joints(who, b["f0"])  # (for its size)
        size = math.dist(head_r["head"], head_r["neck"])
        assert math.dist(J["rwrist"], J["head"]) < 0.8 * size, who
    b = _block(T, "both_salute")
    for who in ("small", "large"):
        J = r.joints(who, b["f0"] + 10)
        assert J["rwrist"][1] > J["neck"][1], who


def test_traced_trips_and_stumbles(traced):
    T, _ = traced["comedy_trip"]
    r = tr.Replay(T)
    b = _block(T, "trip_small")
    before, after = r.joints("small", b["f0"]), r.joints("small", b["f1"])
    assert after["head"][0] > before["head"][0] + 1.5       # over the rock
    assert after["head"][1] == pytest.approx(before["head"][1], abs=0.02)
    low = min(r.joints("small", f)["head"][1]
              for f in range(b["f0"], b["f1"] + 1))
    assert low < before["head"][1] - 0.8                    # it went down
    b = _block(T, "trip_large")
    J0, J1 = r.joints("large", b["f0"]), r.joints("large", b["f1"] + 4)
    assert J1["head"][1] < J0["head"][1] - 1.5              # and stays down
    assert J1["head"][0] < J0["head"][0] - 0.5              # facing left
    assert min(J1["lwrist"][1], J1["rwrist"][1]) < -2.3     # hands on floor
    T, _ = traced["comedy_stumble"]
    r = tr.Replay(T)
    for who, sign, far in (("small", 1, 0.6 * 0.48 * 2.3 * 0.9),
                           ("large", -1, 0.95)):
        b = _block(T, f"stumble_{who}")
        f_w = [it for it in b["items"] if it["action"] == "morph"][0]["f0"]
        a, z = r.joints(who, f_w), r.joints(who, b["f1"])
        assert (_hips(z) - _hips(a)) * sign >= far - 0.06, who
        assert z["head"][1] == pytest.approx(a["head"][1], abs=0.03)
        sway = [r.joints(who, f)["head"][0] - r.joints(who, f)["lhip"][0]
                for f in range(f_w, b["f1"] + 1)]
        assert max(sway) > 0.1 and min(sway) < -0.1, who    # both ways


def test_traced_double_take_and_recoil(traced):
    T, _ = traced["comedy_double_take"]
    r = tr.Replay(T)
    for who, sign in (("large", -1), ("small", -1)):
        b = _block(T, f"double_take_{who}")
        lean = [(r.joints(who, f)["head"][0] - r.joints(who, f)["neck"][0])
                * sign for f in range(b["f0"], b["f1"] + 1)]
        # toward, away, toward again and further
        i = max(range(len(lean)), key=lambda k: -lean[k])
        assert lean[3] > 0.02 and lean[i] < -0.02 and max(lean[i:]) > \
            lean[3] + 0.02, (who, lean)
    T, _ = traced["comedy_recoil"]
    r = tr.Replay(T)
    b = _block(T, "recoil_small")
    a, z = r.joints("small", b["f0"]), r.joints("small", b["f0"] + 2)
    assert _hips(z) < _hips(a) - 0.3                       # away from large
    assert min(z["lwrist"][1], z["rwrist"][1]) > z["lhip"][1]   # hands up
    b = _block(T, "recoil_large")
    a, z = r.joints("large", b["f0"]), r.joints("large", b["f1"] + 6)
    # (0.9 as asked, and the little by which a mirrored pose of this
    # build sets the hips to one side)
    assert _hips(z) - _hips(a) == pytest.approx(0.9, abs=0.05)
    assert z["head"][0] > _hips(z)                         # still leaning


def test_traced_spit_take_sprays_from_the_mouth(traced):
    T, _ = traced["comedy_spit_take"]
    r = tr.Replay(T)
    disp = {p["name"]: p["display"] for p in T["prop_states"]}
    assert [row[1]["level"] for row in disp["cup_s"]][-1] == 80  # a sip
    for who, spray, field, sign in (("small", "spray_s", "puff", 1),
                                    ("large", "spray_l", "puff_left", -1)):
        rows = [(f, d[field]) for f, d in disp[spray] if d[field]]
        assert [v for _, v in rows] == list(range(1, 8)), who
        other = "puff_left" if field == "puff" else "puff"
        assert all(d[other] == 0 for _, d in disp[spray])
        f = rows[0][0]
        J = r.joints(who, f)
        rec = tt.prop_object(T, spray)
        cx, cy = tt.prop_box(T, rec, f)[:2]
        # the prop's center is at the mouth, in front of the head
        assert 0 < (cx - J["head"][0]) * sign < 0.4, who
        assert abs(cy - J["head"][1]) < 0.2, who
        # the mouth is wide open as the drops leave, and shut after
        assert r.face(who, f)["mouth_open"] > 0.9
        assert r.face(who, rows[-1][0] + 4)["mouth_open"] < 0.05
        # the head has gone forward
        assert (J["head"][0] - J["lhip"][0]) * sign > 0.1


def test_traced_acting_changes_timing_and_adds_business(traced):
    T, _ = traced["acting_modifiers"]
    r = tr.Replay(T)
    walks = [b for b in T["blocks"] if b["id"] == "walk_to_large"]
    assert len(walks) == 3                      # the plain walk is no block
    n = []
    for b in walks:
        w = [it for it in b["items"] if it["action"] == "walk_to"][0]
        n.append(w["f1"] - w["f0"])
    nervous, exhausted, confident = n
    assert exhausted > confident > nervous
    # exhausted: bent over at the end of the walk; confident: chin up
    b = walks[1]
    w = [it for it in b["items"] if it["action"] == "walk_to"][0]
    J = r.joints("large", w["f1"] + 8)
    up = r.joints("large", b["f1"])
    assert J["head"][1] < up["head"][1] - 0.5
    assert {it["action"] for it in b["items"]} >= {"face", "walk_to",
                                                   "morph", "react"}
    # the face goes on and comes off
    assert r.face("large", w["f0"] + 4)["blink"] == pytest.approx(0.5)
    assert r.face("large", b["f1"] + 1)["blink"] == pytest.approx(0.0)
    # attention: the nervous walker's eyes are on small (stage left)
    w = [it for it in walks[0]["items"] if it["action"] == "walk_to"][0]
    assert r.face("large", w["f0"] + 3)["look"][0] < -0.5
    # the three points: plain, angry (quicker), sad (slower)
    pts = [b for b in T["blocks"] if b["id"] == "point_small"]
    reach = [[it for it in b["items"] if it["action"] == "morph"][0]
             for b in pts]
    fr = [m["f1"] - m["f0"] for m in reach]
    assert fr[1] < fr[0] < fr[2]
    # the two recoils: half as far and twice as far as written
    rc = [b for b in T["blocks"] if b["id"] == "recoil_small"]
    d = []
    for b in rc:
        a, z = r.joints("small", b["f0"]), r.joints("small", b["f0"] + 2)
        d.append(_hips(a) - _hips(z))
    assert d[1] == pytest.approx(4 * d[0], rel=0.05)


def test_traced_golden_traces_are_the_gallery(traced):
    """Each clip has a golden trace, compared by test_golden_traces.py;
    here only that it is this clip's (the same length)."""
    for clip, (T, _) in traced.items():
        G0 = json.loads(tt.golden_path(
            f"galleries/acting/{clip}.json").read_text())
        assert G0["duration"] == pytest.approx(T["duration"], abs=1e-6)


@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_traced_blender_parity_of_the_acting_clips(traced, tmp_path, clip):
    """Each clip built with --parity: every joint (0.002) and every
    prop (0.005: the cup, the spray's layers shown on Manim's frames)
    against the replay."""
    pytest.importorskip("test_blender_build")
    import test_blender_build as tb
    if tb._command(tt.golden_path(tt.FIXTURES[0]),
                   tmp_path / "x.blend") is None:
        pytest.skip("Blender is not available")
    from test_c4b2 import _parity
    _parity(traced[clip][0], clip, tmp_path)
