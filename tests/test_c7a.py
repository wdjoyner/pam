"""
Phase C7a of pam-characters-wardrobe-props_plan.tex: follow-through
(pam/follow.py): tails and long ears that lag behind the skeleton, the
``follow`` cast key and step, the ``wag`` step, their record in the
trace, and the clip of the follow-through gallery, traced, replayed and
built in Blender.

    python -m pytest -k c7a                   # about two minutes
    python -m pytest -k "c7a and not traced"  # no renderer, a second
"""
import json
import math
import subprocess
import sys

import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))
import trace_replay as tr                              # noqa: E402
import trace2blender as t2b                            # noqa: E402
from pam import animal_shapes as S                     # noqa: E402
from pam import follow as F                            # noqa: E402
from pam import rigs                                   # noqa: E402
from pam.validate import validate_actions, validate_file   # noqa: E402

GALLERY = tt.REPO / "galleries" / "follow"
CLIP = GALLERY / "follow_tails_ears.json"
FOLLOWERS = {"rex", "jenny", "prof", "tom"}     # (max has none)


# ── the spring (no renderer) ─────────────────────────────────────────────

def _run(follower, frames, tip_at, base=(0.0, 0.0)):
    out = []
    for f in range(frames):
        tip = tip_at(f)
        b = (tip[0] + base[0], tip[1] + base[1])
        follower.advance(f, {"tail": (b, tip)})
        out.append(dict(follower.offsets() or {}).get("tail", [0.0, 0.0]))
    return out


def test_the_spring_step_is_the_exact_solution():
    """One frame of the spring against a fine integration of the same
    equation."""
    hz, z = 1.6, 0.34
    a, b, c, d = F.spring_step(hz, z)
    w = 2 * math.pi * hz
    for x0, v0 in ((1.0, 0.0), (0.0, 1.0), (-0.3, 2.0)):
        x, v, n = x0, v0, 20000
        h = 1.0 / F.FPS / n
        for _ in range(n):
            acc = -w * w * x - 2 * z * w * v
            v += acc * h
            x += v * h
        assert a * x0 + b * v0 == pytest.approx(x, abs=2e-4)
        assert c * x0 + d * v0 == pytest.approx(v, abs=2e-3)


def test_a_part_lags_swings_on_and_settles():
    """A tail carried right for ten frames trails behind, swings past
    its rest when the body stops, and comes to rest exactly."""
    f = F.Follower()
    f.set({"tail": 1.0})
    d = _run(f, 70, lambda k: (0.12 * min(k, 10), 0.0), base=(0.5, 0.1))
    assert all(v[0] < -0.02 for v in d[2:10])           # trails
    assert max(v[0] for v in d[10:25]) > 0.03           # swings on
    assert d[-1] == [0.0, 0.0] and f.offsets() is None  # at rest
    assert all(abs(v[1]) < 1e-9 for v in d)             # in line


def test_the_same_frames_give_the_same_offsets():
    """Deterministic, and a frame's step does not depend on how often
    the figure was drawn on it: every call on a frame is worked out from
    what the frame before left."""
    def path(k):
        return (0.2 * math.sin(k / 3.0), 0.05 * math.cos(k / 2.0))
    a = F.Follower()
    a.set({"tail": 1.3})
    one = _run(a, 40, path, base=(0.4, 0.0))
    b = F.Follower()
    b.set({"tail": 1.3})
    twice = []
    for k in range(40):
        for wrong in ((9.0, 9.0), (0.01, 0.0), (0.0, 0.0)):
            tip = (path(k)[0] + wrong[0], path(k)[1] + wrong[1])
            b.advance(k, {"tail": ((tip[0] + 0.4, tip[1]), tip)})
        twice.append(dict(b.offsets() or {}).get("tail", [0.0, 0.0]))
    assert one == twice
    # four decimals, as the trace writes them
    assert all(v == [round(v[0], 4), round(v[1], 4)] for v in one)


def test_a_jump_or_a_turn_starts_the_part_at_rest():
    f = F.Follower()
    f.set({"tail": 1.0})
    _run(f, 5, lambda k: (0.1 * k, 0.0), base=(0.5, 0.0))
    assert f.offsets()
    f.advance(5, {"tail": ((9.5, 0.0), (9.0, 0.0))})     # put elsewhere
    assert f.offsets() is None
    _run_from = [(9.0 + 0.1 * k, 0.0) for k in range(1, 4)]
    for i, tip in enumerate(_run_from):
        f.advance(6 + i, {"tail": ((tip[0] + 0.5, 0.0), tip)})
    assert f.offsets()
    f.advance(9, {"tail": ((9.9, 0.0), (9.4, 0.0))}, sign=-1.0)  # turned
    assert f.offsets() is None


def test_a_part_never_goes_further_than_its_limit():
    f = F.Follower()
    f.set({"tail": 2.0})
    d = _run(f, 30, lambda k: (2.0 * k, 0.0), base=(0.5, 0.0))
    cap = F.LIMIT["tail"] * 1.25 * 0.5
    assert max(math.hypot(*v) for v in d) <= cap + 1e-4


def test_a_looser_part_swings_further_and_longer():
    out = {}
    for s in (0.5, 1.0, 2.0):
        f = F.Follower()
        f.set({"tail": s})
        d = _run(f, 90, lambda k: (0.05 * min(k, 6), 0.0), base=(2.0, 0.0))
        out[s] = (max(abs(v[0]) for v in d),
                  max(k for k, v in enumerate(d) if v[0]))
    assert out[0.5][0] < out[1.0][0] < out[2.0][0]
    assert out[0.5][1] < out[1.0][1] < out[2.0][1]


def test_a_wag_starts_and_ends_at_rest():
    n = 24
    vals = [F.wag_value(k / n, 4, 1.0) for k in range(n + 1)]
    assert vals[0] == 0.0 and vals[-1] == pytest.approx(0.0, abs=1e-12)
    assert max(vals) > 0.8 and min(vals) < -0.8
    # four swings each way
    assert sum(1 for a, b in zip(vals, vals[1:]) if a < 0 <= b
               or a >= 0 > b) >= 7
    assert F.wag_frames({"cycles": 4}) == 24
    assert F.wag_frames({"cycles": 2, "frames": 10}) == 10
    assert F.wag_frames({}) == F.WAG_CYCLES * F.WAG_FRAMES_PER_CYCLE


def test_a_wag_without_follow_through_is_exact_and_leaves_nothing():
    """On a figure whose tail does not lag, the tail is where the wag
    says on every frame, and at rest the moment the wag ends."""
    f = F.Follower()
    f.need_tail()
    rest = {"tail": ((0.0, 0.0), (-0.4, 0.0))}
    seen = []
    for k in range(13):
        f.wag = F.wag_value(k / 12, 2, 1.0)
        f.advance(k, rest)
        seen.append(dict(f.offsets() or {}).get("tail", [0.0, 0.0]))
        # across the tail, by the wag's reach
        assert seen[-1][0] == 0.0
        assert seen[-1][1] == pytest.approx(
            -0.4 * F.WAG_REACH * f.wag, abs=1e-4)
    assert seen[-1] == [0.0, 0.0] and max(abs(v[1]) for v in seen) > 0.15


def test_follow_values():
    assert F.parse(True) == {"tail": 1.0, "ears": 1.0, "cloth": 1.0}
    assert F.parse(False) == {} and F.parse(None) == {}
    assert F.parse({"tail": 1.5, "ears": False}) == {"tail": 1.5}
    for bad in ("yes", 1, {"nose": True}, {"tail": 3}, {"ears": 0.1},
                {"tail": "loose"}):
        assert F.problems(bad), bad
    assert not F.problems({"tail": 0.25, "ears": 2})


# ── the shapes ───────────────────────────────────────────────────────────

def test_aim_keeps_the_length():
    base, tip = (1.0, 2.0), (0.4, 2.3)
    L = math.dist(base, tip)
    for d in ([0.3, 0.1], [-0.5, 0.4], [0.0, -2.0]):
        q = S.aim(base, tip, d)
        assert math.dist(base, q) == pytest.approx(L, abs=1e-12)
        # toward where the offset points
        want = (tip[0] + d[0] - base[0], tip[1] + d[1] - base[1])
        got = (q[0] - base[0], q[1] - base[1])
        assert got[0] * want[1] - got[1] * want[0] == pytest.approx(0, abs=1e-9)
    assert S.aim(base, tip, None) is tip and S.aim(base, tip, [0, 0]) is tip


def _quad(build, face=None):
    from pam.poses import POSES
    B = S.build(build)
    J = {j: p[:2] for j, p in S.build_pose(POSES["dog_standing"], B).items()}
    return S.quad_parts(J, B, 1.0, 1.0, B["head"]["radius"], face)[1]


@pytest.mark.parametrize("build", ["poodle", "retriever", "donkey", "bull",
                                   "ram"])
def test_the_parts_without_offsets_are_the_parts_as_before(build):
    """No "follow" in the face, an empty one, or offsets of zero: every
    anchor is exactly where it was."""
    A = _quad(build)
    for face in ({"follow": {}}, {"follow": None},
                 {"follow": {"tail": [0.0, 0.0], "ear_near": [0, 0]}}):
        B = _quad(build, face)
        assert set(A) == set(B)
        for k in A:
            if k != "_sizes":
                assert tuple(A[k]) == tuple(B[k]), (build, k)


@pytest.mark.parametrize("build", ["poodle", "retriever", "donkey", "bull"])
def test_an_offset_swings_the_tail_and_the_ears_from_their_roots(build):
    A = _quad(build)
    fo = {"tail": [0.08, 0.05], "ear_near": [0.05, -0.04],
          "ear_far": [-0.03, 0.02]}
    B = _quad(build, {"follow": fo})
    # the roots stay, the tips move
    for root in ("tail_0", "ear_near_base", "ear_far_base"):
        assert tuple(A[root]) == tuple(B[root]), root
    for tip in ("tail_3", "ear_near_tip", "ear_far_tip"):
        assert math.dist(A[tip], B[tip]) > 0.01, tip
    # an ear keeps its length
    for nm in ("near", "far"):
        assert math.dist(B[f"ear_{nm}_base"], B[f"ear_{nm}_tip"]) == \
            pytest.approx(math.dist(A[f"ear_{nm}_base"],
                                    A[f"ear_{nm}_tip"]), abs=1e-9)
    # nothing else moves
    for k in A:
        if k != "_sizes" and not k.startswith(("tail", "ear_", "tuft")):
            assert tuple(A[k]) == tuple(B[k]), k


def test_a_cat_and_an_upright_animal_take_the_offsets_too():
    from pam.poses import POSES, CAT_POSES
    J = {j: p[:2] for j, p in CAT_POSES["cat_standing"].items()}
    A = S.cat_anchors(J, 1.0, 1.0, 0.25)
    B = S.cat_anchors(J, 1.0, 1.0, 0.25, {"follow": {"tail": [0.1, 0.1]}})
    assert tuple(A["tail_0"]) == tuple(B["tail_0"])
    assert math.dist(A["tail_3"], B["tail_3"]) > 0.05
    assert math.dist(B["tail_0"], B["tail_3"]) == pytest.approx(
        math.dist(A["tail_0"], A["tail_3"]), abs=1e-9)
    Bd = S.build("retriever")
    J = {j: p[:2] for j, p in POSES["standing_side"].items()}
    A = S.upright_parts(J, Bd, 1.0, 1.0, 0.3)[1]
    B = S.upright_parts(J, Bd, 1.0, 1.0, 0.3,
                        {"follow": {"tail": [0.2, 0.2],
                                    "ear_near": [0.05, 0.0]}})[1]
    assert math.dist(A["tail_3"], B["tail_3"]) > 0.05
    assert math.dist(A["ear_near_tip"], B["ear_near_tip"]) > 0.01
    assert tuple(A["mouth"]) == tuple(B["mouth"])


# ── the figures ──────────────────────────────────────────────────────────

def test_which_figures_have_what():
    from pam.cat import CatGraph
    from pam.figure import DogGraph, HumanGraph
    from pam.quadruped import QuadrupedGraph, make_animal
    assert F.parts_of(QuadrupedGraph("donkey")) == ("tail", "ears")
    assert F.parts_of(QuadrupedGraph("retriever")) == ("tail", "ears")
    assert F.parts_of(QuadrupedGraph("ram")) == ("tail",)     # small ears
    assert F.parts_of(CatGraph()) == ("tail",)
    up = make_animal("quadruped", build="retriever",
                     behavior="anthropomorphic")
    # (Phase C7b: a figure on two legs can wear a loose garment)
    assert F.parts_of(up) == ("tail", "ears", "cloth")
    assert F.parts_of(DogGraph()) == ()
    assert F.parts_of(HumanGraph()) == ("cloth",)


def test_a_figure_that_never_asks_is_untouched():
    """No follower, no ticker, the parts as before: follow-through is
    opt-in."""
    from pam.quadruped import QuadrupedGraph
    g = QuadrupedGraph("donkey", offset=[1.0, -1.95, 0])
    assert F.follower(g) is None and F.current(g) is None
    assert F.ticker not in g.decor.get_updaters()
    A = g._parts_now()[1]
    assert F.enable(g, F.parse(True)) == {"tail": 1.0, "ears": 1.0}
    assert F.ticker in g.decor.get_updaters()
    B = g._parts_now()[1]                 # at rest: drawn the same
    for k in A:
        if k != "_sizes":
            assert tuple(A[k]) == tuple(B[k]), k
    assert F.enable(g, {}) == {}
    assert F.ticker not in g.decor.get_updaters()


def test_the_rigs_and_the_matrix():
    for rig in ("cat", "quadruped"):
        assert {"follow", "tail"} <= rigs.capabilities(rigs.load(rig)), rig
    for rig in ("dog", "swimmer"):
        assert "follow" not in rigs.capabilities(rigs.load(rig)), rig
    # (Phase C7b) a person's loose garments lag; a person has no tail
    for rig in ("human", "alien"):
        caps = rigs.capabilities(rigs.load(rig))
        assert "follow" in caps and "tail" not in caps, rig
    need = rigs.action_needs()
    assert need["follow"]["capability"] == "follow"
    assert need["wag"]["capability"] == "tail"


# ── the validator ────────────────────────────────────────────────────────

CAST = {"action": "cast", "characters": {
    "polly": {"figure_type": "quadruped", "build": "poodle"},
    "aries": {"figure_type": "quadruped", "build": "ram"},
    "tom": {"figure_type": "cat"},
    "prof": {"figure_type": "quadruped", "build": "retriever",
             "behavior": "anthropomorphic"},
    "rex": {"figure_type": "dog"},
    "bob": {"figure_type": "human"}}}


def _codes(steps, cast=CAST):
    rep = validate_actions([cast] + steps)
    return [f.code for f in rep.errors], [f.code for f in rep.warnings]


@pytest.mark.parametrize("step", [
    {"action": "follow", "who": "polly", "on": True},
    {"action": "follow", "who": "polly", "on": False},
    {"action": "follow", "who": "polly", "tail": 1.5, "ears": False},
    {"action": "follow", "who": "tom", "tail": True},
    {"action": "follow", "who": "prof", "on": True},
    {"action": "wag", "who": "polly"},
    {"action": "wag", "who": "tom", "cycles": 2, "frames": 14},
    {"action": "wag", "who": "prof", "cycles": 5, "amount": 1.5},
    {"action": "wag", "who": "aries", "rt": 1.0},
    {"action": "parallel", "frames": 30, "do": [
        {"action": "trot_to", "who": "polly", "x": 2.0, "at": 0},
        {"action": "wag", "who": "polly", "at": 0, "frames": 24},
        {"action": "say", "who": "polly", "text": "Hello!", "at": 0,
         "frames": 24},
        {"action": "follow", "who": "tom", "on": True, "at": 3}]},
])
def test_the_steps_validate(step):
    errors, warnings = _codes([step])
    assert not errors and not warnings, (errors, warnings)


@pytest.mark.parametrize("step, code", [
    ({"action": "follow", "who": "polly"}, "bad-follow"),
    ({"action": "follow", "who": "polly", "on": 1}, "bad-follow"),
    ({"action": "follow", "who": "polly", "tail": 5}, "bad-follow"),
    ({"action": "follow", "who": "rex", "on": True}, "not-capable"),
    ({"action": "wag", "who": "rex"}, "not-capable"),
    ({"action": "wag", "who": "bob"}, "not-capable"),
    ({"action": "wag", "who": "polly", "cycles": 0}, "bad-follow"),
    ({"action": "wag", "who": "polly", "amount": 3}, "bad-follow"),
    ({"action": "wag", "who": "polly", "cycles": 9, "frames": 10},
     "bad-follow"),
    ({"action": "wag", "who": "nobody"}, "missing-reference"),
])
def test_the_validator_on_bad_steps(step, code):
    errors, _ = _codes([step])
    assert code in errors, errors


def test_the_validator_warns():
    _, w = _codes([{"action": "follow", "who": "aries", "ears": True}])
    assert "bad-follow" in w
    _, w = _codes([{"action": "wag", "who": "polly", "speed": 2}])
    assert "unknown-key" in w


@pytest.mark.parametrize("spec, code", [
    ({"figure_type": "dog", "follow": True}, "bad-follow"),
    ({"figure_type": "cat", "follow": {"nose": 1}}, "bad-follow"),
    ({"figure_type": "quadruped", "build": "donkey",
      "follow": {"tail": 9}}, "bad-follow"),
    ({"figure_type": "quadruped", "build": "donkey", "follow": "yes"},
     "bad-follow"),
])
def test_the_validator_on_bad_casts(spec, code):
    errors, _ = _codes([], {"action": "cast", "characters": {"x": spec}})
    assert code in errors, errors


@pytest.mark.parametrize("spec", [
    {"figure_type": "cat", "follow": True},
    {"figure_type": "quadruped", "build": "donkey",
     "follow": {"tail": 1.4, "ears": 1.3}},
    {"figure_type": "quadruped", "build": "retriever",
     "behavior": "anthropomorphic", "follow": True},
    {"figure_type": "quadruped", "build": "poodle", "follow": False},
    {"figure_type": "dog", "follow": False},
    {"figure_type": "human", "follow": True},
    {"figure_type": "human", "follow": {"cloth": 1.5}},
])
def test_the_validator_on_good_casts(spec):
    errors, warnings = _codes([], {"action": "cast",
                                   "characters": {"x": spec}})
    assert not errors and not warnings


def test_neither_step_writes_a_pose():
    """A wag or a follow shares frames with a move of the same figure
    (two pose-setting steps would be an error)."""
    from pam import action_specs as specs
    assert {"follow", "wag"} <= specs.TIMELINE_ANIMATED
    assert not {"follow", "wag"} & specs.TIMELINE_POSE_WRITERS


def test_the_gallery_validates_and_has_a_golden_trace():
    rep = validate_file(str(CLIP))
    assert not rep.errors and not rep.warnings
    assert f"galleries/follow/{CLIP.name}" in tt.FIXTURES
    assert tt.golden_path(f"galleries/follow/{CLIP.name}").exists()
    assert (GALLERY / "contact_sheet.png").exists()


# ── traced ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    d = tmp_path_factory.mktemp("c7a")
    out, frames = d / "out.trace.json", d / "frames.json"
    tt.trace_with_frames(CLIP, out, frames, d)
    return json.loads(out.read_text()), json.loads(frames.read_text())


def _follow_rows(T, who):
    return [(f, row["follow"]) for f, row in T["faces"].get(who, ())
            if row.get("follow")]


def _item(T, block, action, who):
    b = [b for b in T["blocks"] if b["id"] == block][0]
    return [it for it in b["items"]
            if it["action"] == action and it.get("who") == who][0]


def test_traced_only_who_asked_has_follow_through(traced):
    T, _ = traced
    assert T["trace_version"] == 5
    for who in FOLLOWERS:
        assert _follow_rows(T, who), who
    # max never asked: his only offsets are his wag's, while he wags
    w = _item(T, "wags", "wag", "max")
    rows = _follow_rows(T, "max")
    assert rows and all(w["f0"] <= f <= w["f1"] for f, _ in rows)
    assert all(set(fo) == {"tail"} for _, fo in rows)
    # four decimals, and never a part at rest
    for who in FOLLOWERS | {"max"}:
        for f, fo in _follow_rows(T, who):
            for k, v in fo.items():
                assert k in ("tail", "ear_near", "ear_far")
                assert v == [round(v[0], 4), round(v[1], 4)] and any(v)


def test_traced_the_tail_swings_on_after_the_stop(traced):
    """Rex stops with Max.  Max's parts stop with him; Rex's tail and
    ears are still moving half a second later and at rest in the end."""
    T, _ = traced
    b = [b for b in T["blocks"] if b["id"] == "trot_in"][0]
    stop = b["f1"]
    after = [f for f, _ in _follow_rows(T, "rex") if stop < f <= stop + 18]
    assert len(after) >= 6 and max(after) >= stop + 7
    assert not [f for f, _ in _follow_rows(T, "max") if f <= stop + 18]
    w = _item(T, "wags", "wag", "rex")
    assert not [f for f, _ in _follow_rows(T, "rex")
                if stop + 17 <= f < w["f0"]]            # settled
    # while he trotted his ears trailed behind him (he faces right)
    r = tr.Replay(T)
    trail = [fo["ear_near"][0] for f, fo in _follow_rows(T, "rex")
             if b["f0"] + 4 <= f < stop and "ear_near" in fo]
    assert trail and sum(trail) / len(trail) < -0.005
    assert r.face("rex", w["f0"] - 1).get("follow") is None


def test_traced_a_wag_with_and_without_follow_through(traced):
    """Both retrievers wag on the same frames.  Max's tail is at rest
    on the last frame of his wag; Rex's swings on."""
    T, _ = traced
    wr, wm = _item(T, "wags", "wag", "rex"), _item(T, "wags", "wag", "max")
    assert (wr["f0"], wr["f1"]) == (wm["f0"], wm["f1"])
    assert wr["f1"] - wr["f0"] == 24
    rex, mx = dict(_follow_rows(T, "rex")), dict(_follow_rows(T, "max"))
    assert max(mx) < wm["f1"] and max(
        f for f in rex if f < wr["f1"] + 14) > wr["f1"] + 2
    # the tail goes both ways, four times
    ys = [mx.get(f, {}).get("tail", [0, 0])[1]
          for f in range(wm["f0"], wm["f1"] + 1)]
    assert sum(1 for a, c in zip(ys, ys[1:]) if (a < 0) != (c < 0)
               and (a or c)) >= 6
    # and on the upright retriever and the cat
    for who in ("prof", "tom"):
        w = _item(T, "wags_2", "wag", who)
        assert any(w["f0"] <= f <= w["f1"] and "tail" in fo
                   for f, fo in _follow_rows(T, who)), who


def test_traced_the_ears_overshoot_a_flop(traced):
    """The donkey's ears are flopped back over three frames: with
    follow-through they go past where the face step puts them, and come
    back."""
    T, _ = traced
    act = [a for a in T["actions"] if a["action"] == "face"
           and (a.get("params") or {}).get("ears") == "flop_back"][0]
    f0, f1 = round(act["t0"] * 15), round(act["t1"] * 15)
    rows = dict(_follow_rows(T, "jenny"))
    seen = [rows[f]["ear_near"] for f in range(f0, f1 + 12)
            if "ear_near" in rows.get(f, {})]
    assert len(seen) >= 8
    # lagging at first, then past the target the other way
    first, later = seen[0], seen[4:]
    assert any(v[0] * first[0] + v[1] * first[1] < 0 for v in later)


def test_traced_follow_can_be_turned_off_by_a_step(traced):
    T, _ = traced
    act = [a for a in T["actions"] if a["action"] == "follow"][0]
    f = round(act["t0"] * 15)
    wag = [a for a in T["actions"] if a["action"] == "wag"
           and round(a["t0"] * 15) >= f][-1]
    end = round(wag["t1"] * 15)
    rows = [g for g, _ in _follow_rows(T, "tom") if g >= f]
    assert rows and max(rows) < end       # exact: nothing swings on


def test_traced_manim_drew_the_parts_where_the_trace_puts_them(traced):
    """The replay tolerances hold for what PAM computes: the points
    every animal's parts were drawn on, frame by frame (the frame
    probe), are the points a reader works out from the joints and the
    traced face with its follow-through offsets, with no spring of its
    own, within the prop tolerance; and from the replay alone wherever
    the replayed joints are Manim's."""
    T, probe = traced
    r = tr.Replay(T)
    n = n_replay = n_lag = 0
    worst = 0.0
    for row in probe["frames"]:
        for k in range(row.get("n", 1)):
            f = row["f"] + k
            for who, d in (row.get("figures") or {}).items():
                if "animal" not in d:
                    continue
                J = {j: tuple(v) for j, v in d["joints"].items()}
                A = r.animal_points(who, f, joints=J)
                lag = bool(r.face(who, f).get("follow"))
                for p, xy in d["animal"].items():
                    e = math.dist(xy, A[p])
                    worst = max(worst, e)
                    assert e <= tr.TOLERANCES["prop"], (f, who, p)
                    n += 1
                    n_lag += lag
                q = r.joints(who, f)
                if max(math.dist(J[j], q[j]) for j in J) \
                        > tr.TOLERANCES["joint"]:
                    continue
                A = r.animal_points(who, f)
                for p, xy in d["animal"].items():
                    assert math.dist(xy, A[p]) <= tr.TOLERANCES["prop"], \
                        (f, who, p)
                    n_replay += 1
    assert n > 5000 and n_replay > 0.9 * n and n_lag > 2000
    # in fact far inside it: the offsets are drawn from the numbers the
    # trace holds
    assert worst < 0.001


def test_traced_the_lag_is_really_drawn(traced):
    """With the offsets taken out of the trace, the replay no longer
    puts the tails and ears where Manim drew them: the comparison above
    is not passing by default."""
    T, probe = traced
    bare = json.loads(json.dumps(T))
    for rows in bare["faces"].values():
        for _, row in rows:
            row.pop("follow", None)
    r = tr.Replay(bare)
    off = 0.0
    for row in probe["frames"]:
        for who, d in (row.get("figures") or {}).items():
            if "animal" not in d or who not in FOLLOWERS:
                continue
            J = {j: tuple(v) for j, v in d["joints"].items()}
            A = r.animal_points(who, row["f"], joints=J)
            off = max(off, math.dist(d["animal"]["tail_3"], A["tail_3"]))
    assert off > 0.1


def test_traced_golden_trace_is_the_gallery(traced):
    T, _ = traced
    G0 = json.loads(tt.golden_path(
        f"galleries/follow/{CLIP.name}").read_text())
    assert G0["duration"] == pytest.approx(T["duration"], abs=1e-6)
    assert G0["faces"] == T["faces"]


def test_traced_blender_parity_of_the_follow_through(traced, tmp_path):
    """Built with --parity: every joint (0.002) and every point an
    animal's tail, ears, body and face hang on (0.005) against the
    replay, on every keyed frame.  Blender steps no spring: it reads
    the offsets."""
    import test_blender_build as tb
    T = traced[0]
    trace = tmp_path / "follow.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / "follow.blend"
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
    n = n_lag = 0
    seen = set()
    for row in P["frames"]:
        f = row["f"]
        for who, d in row["figures"].items():
            if not d["vis"]:
                continue
            q = r.joints(who, f)
            for j, xy in d["joints"].items():
                assert math.dist(xy, q[j]) <= TOL["joint"], (f, who, j)
            A = r.animal_points(who, f)
            assert d.get("animal"), who
            lag = bool(r.face(who, f).get("follow"))
            for p, xy in d["animal"].items():
                assert math.dist(xy, A[p]) <= TOL["prop"], (f, who, p)
                n += 1
                n_lag += lag
            seen.add(who)
    assert n > 5000 and n_lag > 2000 and seen == FOLLOWERS | {"max"}
