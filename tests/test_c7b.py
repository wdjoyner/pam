"""
Phase C7b of pam-characters-wardrobe-props_plan.tex: loose garments (a
cape, a scarf, coattails): hulls whose hems lag behind their wearer by
the spring of Phase C7a (pam/follow.py), the ``cloth`` part of
``follow``, and the clip of the gallery, traced, replayed and built in
Blender.

    python -m pytest -k c7b                   # about a minute
    python -m pytest -k "c7b and not traced"  # no renderer, a second
"""
import json
import math
import sys

import numpy as np
import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))
import trace_replay as tr                              # noqa: E402
from pam import follow as F                            # noqa: E402
from pam import poses                                  # noqa: E402
from pam import prop_states as ps                      # noqa: E402
from pam import rigs                                   # noqa: E402
from pam import wardrobe as W                          # noqa: E402
from pam.validate import validate_actions, validate_file   # noqa: E402

CLIP = tt.REPO / "galleries" / "follow" / "follow_garments.json"
LOOSE = ("cape", "coattails", "scarf")


def joints(pose):
    return {k: np.asarray(v, float)[:2] for k, v in pose.items()}


def front_frame():
    return W._frame_of(joints(poses.STANDING_FRONT), "body", 1.0, 1.0, 1.0)


def side_frame(face=1.0):
    """A default figure's side pose facing right (or, mirrored, left)
    and its body frame."""
    J = joints(poses.STANDING_SIDE)
    if face < 0:
        J = {k: np.array([-v[0], v[1]]) for k, v in J.items()}
    return J, W._frame_of(J, "body", 1.0, 1.0, face, front=(0.30, 1.60))


# ── the garments ─────────────────────────────────────────────────────────

def test_the_loose_garments_are_hulls_with_a_pin_and_a_hem():
    assert sorted(t for t, g in W.GARMENTS.items() if g.get("loose")) \
        == sorted(LOOSE)
    from pam.props import PROP_TYPES
    for t in LOOSE:
        g = W.spec_of(t)
        assert W.is_hull(t) and W.is_garment(t) and W.is_loose(t)
        assert g["model"] == "hull" and g["pin"] in ("neck", "hips")
        assert not g.get("covers")              # the body shows
        lags = [c["lag"] for c in g["outline"]]
        assert all(0.0 <= w <= 1.0 for w in lags)
        assert lags.count(1.0) >= 2 and lags.count(0.0) >= 2
        assert all(c.get("fd") is not None for c in g["outline"])
        T = W.template(t)
        assert T.shape == (len(g["outline"]), 2)
        assert T[:, 1].max() == pytest.approx(0.0)
        assert t in PROP_TYPES and ps.machine_name(t) == "garment"
    assert not W.is_loose("robe") and not W.is_loose("hat")
    # a cape and coattails go behind the whole body, a scarf over it
    assert W.spec_of("cape")["slot"] == W.spec_of("coattails")["slot"] \
        == "cape_tail"
    assert W.UNDER_Z["cape"] < min(v for k, v in W.UNDER_Z.items()
                                   if k != "cape")


@pytest.mark.parametrize("face", [1.0, -1.0])
def test_a_cape_hangs_behind_the_back_in_a_side_view(face):
    J, fr = side_frame(face)
    P = np.asarray(W.outline_points("cape", J, fr))
    neck, hips = J["neck"], (J["lhip"] + J["rhip"]) / 2
    # nearly all of it is behind the spine (the way the wearer does not
    # face), and it reaches below the hips
    behind = (P[:, 0] - neck[0]) * face
    assert behind.max() < 0.1 and behind.min() < -0.7
    assert P[:, 1].min() < hips[1] - 1.0
    assert P[:, 1].max() == pytest.approx(neck[1], abs=0.1)


def test_a_left_facing_cape_is_the_mirror_image():
    Jr, fr = side_frame(1.0)
    Jl, fl = side_frame(-1.0)
    for t in LOOSE:
        R = np.asarray(W.outline_points(t, Jr, fr))
        L = np.asarray(W.outline_points(t, Jl, fl))
        pr, pl = Jr["neck"], Jl["neck"]
        assert (R[:, 0] - pr[0]) == pytest.approx(-(L[:, 0] - pl[0]),
                                                  abs=1e-9)
        assert R[:, 1] == pytest.approx(L[:, 1], abs=1e-9)


def test_a_cape_shows_on_both_sides_in_a_front_view():
    J = joints(poses.STANDING_FRONT)
    P = np.asarray(W.outline_points("cape", J, front_frame()))
    x0 = J["neck"][0]
    assert P[:, 0].max() - x0 == pytest.approx(x0 - P[:, 0].min())
    assert P[:, 0].max() - x0 > 0.6
    # coattails hang from the hips, not the neck
    C = np.asarray(W.outline_points("coattails", J, front_frame()))
    assert C[:, 1].max() < J["neck"][1] - 2.0


def test_no_recipe_of_an_older_hull_changed():
    """The corners of every hull of Phase C3 on a default figure, front
    and side, are what they were (a fingerprint recorded before Phase
    C7b touched ``outline_points``)."""
    J, fr = side_frame(1.0)
    Jf = joints(poses.STANDING_FRONT)
    total = 0.0
    for t in ("shirt", "vest", "jacket", "lab_coat", "robe", "tunic",
              "skirt", "dress"):
        total += float(np.abs(np.asarray(
            W.outline_points(t, J, fr))).sum())
        total += float(np.abs(np.asarray(
            W.outline_points(t, Jf, front_frame()))).sum())
    assert total == pytest.approx(OLD_HULLS_FINGERPRINT, abs=1e-9)


OLD_HULLS_FINGERPRINT = 305.11280274679893     # (origin/main, Phase C7a)


# ── the lag ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("gtype", LOOSE)
def test_an_offset_swings_the_hem_about_the_pin(gtype):
    J, fr = side_frame(1.0)
    pts = W.outline_points(gtype, J, fr)
    pin = J["neck"] if W.spec_of(gtype)["pin"] == "neck" \
        else (J["lhip"] + J["rhip"]) / 2
    assert W.lag_corners(gtype, pts, pin, None) is pts
    assert W.lag_corners(gtype, pts, pin, [0.0, 0.0]) is pts
    out = W.lag_corners(gtype, pts, pin, [-0.3, 0.1])
    moved = 0
    for c, p, q in zip(W.spec_of(gtype)["outline"], pts, out):
        if not c["lag"]:
            assert q == p                        # fastened
        else:
            moved += math.dist(p, q) > 0.01
            # it swings: its distance from the pin is kept
            assert math.dist(q, pin) == pytest.approx(math.dist(p, pin),
                                                      abs=1e-9)
    assert moved >= 2
    # the hem is the middle of the corners that lag in full
    hem = W.hem_point(gtype, pts)
    full = [p for c, p in zip(W.spec_of(gtype)["outline"], pts)
            if c["lag"] == 1.0]
    assert tuple(hem) == pytest.approx(tuple(np.mean(full, axis=0)))


def test_cloth_is_a_part_of_follow():
    assert "cloth" in F.PARTS
    assert F.parse({"cloth": 1.5}) == {"cloth": 1.5}
    assert F.problems({"cloth": 9}) and not F.problems({"cloth": True})
    from pam.figure import HumanGraph, DogGraph
    bob = HumanGraph()
    assert F.parts_of(bob) == ("cloth",) and F.parts_of(DogGraph()) == ()
    # off: no follower, and a garment is drawn as its rigid hull
    assert F.advance_cloth(bob, "bob_cape", (0, 0), (0, -1)) is None
    assert F.follower(bob) is None
    assert F.enable(bob, F.parse(True)) == {"cloth": 1.0}
    assert F.step_parts(bob, {"cloth": 1.6}) == {"cloth": 1.6}
    assert F.step_parts(bob, {"on": False}) == {}
    # a channel for each garment, made when it is first drawn
    f = F.follower(bob)
    assert not f.channels
    now = [0]
    bob.pam_follow_clock = lambda: now[0]
    d = None
    for k in range(6):
        now[0] = k
        d = F.advance_cloth(bob, "bob_cape", (0.2 * k, 0.0),
                            (0.2 * k - 0.5, -2.0))
    assert d is not None and d[0] < 0           # carried right: it trails
    assert set(f.channels) == {F.CLOTH + "bob_cape"}
    assert F.advance_cloth(bob, "bob_scarf", (1.0, 0.0), (0.8, -0.6)) \
        is None                                 # new: at rest
    assert set(f.channels) == {F.CLOTH + "bob_cape", F.CLOTH + "bob_scarf"}
    # turned off, the channels go
    F.enable(bob, {})
    assert not F.follower(bob).channels and not F.follower(bob).cloth


def test_a_cloth_channel_lags_and_settles_like_any_other():
    f = F.Follower()
    f.set({"cloth": 1.0}, has=("cloth",))
    key = F.CLOTH + "cape"
    f.channels[key] = F.Channel(key, 1.0)
    d = []
    for k in range(90):
        x = 0.25 * min(k, 8)
        f.advance(k, {key: ((x, 0.0), (x - 0.4, -2.2))})
        d.append(list(f.channels[key].d))
    assert all(v[0] < -0.03 for v in d[2:8])        # trails
    assert max(v[0] for v in d[8:30]) > 0.03        # swings on
    assert d[-1] == [0.0, 0.0]                      # at rest
    assert max(math.hypot(*v) for v in d) <= F.LIMIT["cloth"] * math.hypot(
        0.4, 2.2) + 1e-4


# ── the rigs and the validator ───────────────────────────────────────────

def test_people_can_follow_and_cannot_wag():
    for rig in ("human", "alien"):
        caps = rigs.capabilities(rigs.load(rig))
        assert "follow" in caps and "tail" not in caps


CAST = {"action": "cast", "characters": {
    "rosa": {"figure_type": "human", "outfit": [{"type": "cape"}],
             "follow": True},
    "sir": {"figure_type": "human",
            "outfit": [{"type": "jacket"}, {"type": "coattails"},
                       {"type": "scarf", "color": "#f0e6d2"}],
            "follow": {"cloth": 1.6}},
    "prof": {"figure_type": "quadruped", "build": "retriever",
             "behavior": "anthropomorphic", "outfit": [{"type": "scarf"}],
             "follow": True},
    "tom": {"figure_type": "cat", "follow": True}}}


def _codes(steps, cast=CAST):
    rep = validate_actions([cast] + steps)
    return [f.code for f in rep.errors], [f.code for f in rep.warnings]


@pytest.mark.parametrize("step", [
    {"action": "follow", "who": "rosa", "on": False},
    {"action": "follow", "who": "rosa", "cloth": 1.8},
    {"action": "follow", "who": "prof", "cloth": False, "tail": 1.2},
    {"action": "wag", "who": "prof"},
])
def test_the_cast_and_the_steps_validate(step):
    errors, warnings = _codes([step])
    assert not errors and not warnings, (errors, warnings)


def test_the_validator_on_cloth():
    e, _ = _codes([{"action": "wag", "who": "rosa"}])
    assert "not-capable" in e
    _, w = _codes([{"action": "follow", "who": "tom", "cloth": True}])
    assert "bad-follow" in w
    _, w = _codes([{"action": "follow", "who": "rosa", "tail": True}])
    assert "bad-follow" in w
    e, _ = _codes([{"action": "follow", "who": "rosa", "cloth": 7}])
    assert "bad-follow" in e


def test_the_gallery_validates_and_has_a_golden_trace():
    rep = validate_file(str(CLIP))
    assert not rep.errors and not rep.warnings
    assert f"galleries/follow/{CLIP.name}" in tt.FIXTURES
    assert tt.golden_path(f"galleries/follow/{CLIP.name}").exists()
    assert (CLIP.parent / "garments_contact_sheet.png").exists()


# ── traced ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    d = tmp_path_factory.mktemp("c7b")
    out, frames = d / "out.trace.json", d / "frames.json"
    tt.trace_with_frames(CLIP, out, frames, d)
    return json.loads(out.read_text()), json.loads(frames.read_text())


def _shape(r, T, name, f):
    rec = tt.prop_object(T, name)
    return np.asarray(r.prop(rec, f)["points"], float)


def _block(T, bid):
    return [b for b in T["blocks"] if b["id"] == bid][0]


def test_traced_the_garments_are_hulls(traced):
    T, _ = traced
    kinds = {r["name"]: (r.get("model") or {}) for r in T["prop_objects"]}
    for name, g in (("rosa_cape", "cape"), ("bruno_cape", "cape"),
                    ("ann_scarf", "scarf"), ("sir_coattails", "coattails"),
                    ("prof_scarf", "scarf")):
        assert kinds[name]["kind"] == "garment_hull"
        assert kinds[name]["garment"] == g
        assert kinds[name]["corners"] == len(W.spec_of(g)["outline"])
    # nothing new in the trace: a person's cloth is in no "faces" row
    for who in ("rosa", "bruno", "ann", "sir"):
        assert not any(row.get("follow")
                       for _, row in T.get("faces", {}).get(who, ()))


def test_traced_the_cape_swings_on_after_the_stop(traced):
    """Rosa and Bruno stop on the same frame.  From then on Bruno's
    cape does not move; Rosa's is still swinging half a second later,
    and at rest before she turns."""
    T, _ = traced
    r = tr.Replay(T)
    stop = _block(T, "run_in")["f1"]
    turn = [a for a in T["actions"] if a["action"] == "turn"][0]
    t0 = round(turn["t0"] * 15)

    def moves(name, a, b):
        P = [_shape(r, T, name, f) for f in range(a, b + 1)]
        return max(float(np.abs(q - P[0]).max()) for q in P)
    assert moves("bruno_cape", stop + 1, t0 - 1) < 1e-3
    assert moves("rosa_cape", stop + 1, stop + 8) > 0.05
    assert moves("rosa_cape", t0 - 4, t0 - 1) < 2e-3


def test_traced_the_cape_trails_at_a_run_and_keeps_its_length(traced):
    T, _ = traced
    r = tr.Replay(T)
    b = _block(T, "run_in")
    lag = W.spec_of("cape")["outline"]
    hem = [i for i, c in enumerate(lag) if c["lag"] == 1.0]
    rest_len = None
    trail = []
    for f in range(b["f0"], b["f1"] + 30):
        P = _shape(r, T, "rosa_cape", f)
        neck = np.asarray(r.joints("rosa", f)["neck"])
        mid = P[hem].mean(axis=0)
        trail.append((f, mid[0] - neck[0]))
        if f >= b["f1"] + 24:
            rest_len = float(np.hypot(*(P[hem[0]] - neck)))
    at_rest = trail[-1][1]
    running = [x for f, x in trail if b["f0"] + 6 <= f <= b["f1"] - 3]
    # she runs to the right: the hem is further behind her than at rest
    assert min(running) < at_rest - 0.15
    # and past its rest the other way as she pulls up
    assert max(x for f, x in trail if b["f1"] - 8 <= f <= b["f1"] + 12) \
        > at_rest + 0.05
    # an outer hem corner stays about as far from the neck throughout
    for f in range(b["f0"] + 6, b["f1"] + 30):
        P = _shape(r, T, "rosa_cape", f)
        J = r.joints("rosa", f)
        if abs(J["neck"][0] - J["lhip"][0]) > 0.25:
            continue                    # (leaning at a run: a longer reach)
        assert float(np.hypot(*(P[hem[0]] - np.asarray(J["neck"])))) \
            == pytest.approx(rest_len, rel=0.12), f


def test_traced_cloth_can_be_turned_off_by_a_step(traced):
    """After ``follow`` with ``"cloth": false`` Rosa's cape is a rigid
    hull again: on the run back it stops when she does."""
    T, _ = traced
    r = tr.Replay(T)
    act = [a for a in T["actions"] if a["action"] == "follow"][0]
    back = _block(T, "run_back")
    assert round(act["t0"] * 15) < back["f0"]
    n = round(T["duration"] * 15)
    end = min(back["f1"] + 9, n)
    P = [_shape(r, T, "rosa_cape", f) for f in range(back["f1"] + 1, end)]
    assert max(float(np.abs(q - P[0]).max()) for q in P) < 1e-3


def test_traced_every_garment_lags_on_its_wearer(traced):
    """Ann's scarf, Sir's coattails and the upright retriever's scarf
    go on moving after their wearers have stopped walking; and the
    retriever's tail and ears lag too (Phase C7a)."""
    T, _ = traced
    r = tr.Replay(T)
    for who, name in (("ann", "ann_scarf"), ("sir", "sir_coattails"),
                      ("prof", "prof_scarf")):
        walk = [a for a in T["actions"] if a["action"] == "walk_to"
                and (a.get("params") or {}).get("who") == who][0]
        f1 = round(walk["t1"] * 15)
        P = [_shape(r, T, name, f) for f in range(f1 + 1, f1 + 9)]
        assert max(float(np.abs(q - P[0]).max()) for q in P) > 0.02, who
    assert any(row.get("follow") for _, row in T["faces"]["prof"])


def test_traced_manim_drew_the_hulls_where_the_trace_puts_them(traced):
    """The replay tolerances hold for what PAM computes: every corner
    of every garment, on every frame Manim drew, is where a reader of
    the trace puts it (0.002), with no spring of its own."""
    from test_replay import drawn
    T, probe = traced
    r = tr.Replay(T)
    loose = {p["id"]: p["name"] for p in r.prop_objects()
             if (p.get("model") or {}).get("garment") in LOOSE}
    n = 0
    worst = 0.0
    for f, row in drawn(probe):
        for pid, pr in row["props"].items():
            if int(pid) not in loose or "points" not in pr:
                continue
            q = r.prop(int(pid), f)
            e = max(math.dist(a, b)
                    for a, b in zip(q["points"], pr["points"]))
            worst = max(worst, e)
            assert e <= tr.TOLERANCES["prop_points"], (f, loose[int(pid)])
            n += 1
    assert n > 800 and worst < 1e-3


def test_traced_golden_trace_is_the_gallery(traced):
    T, _ = traced
    G0 = json.loads(tt.golden_path(
        f"galleries/follow/{CLIP.name}").read_text())
    assert G0["duration"] == pytest.approx(T["duration"], abs=1e-6)


def test_traced_blender_parity_of_the_loose_garments(traced, tmp_path):
    """Built with --parity: every joint (0.002) and every garment's
    corners (0.002) and place (0.005) against the replay; a cape is a
    thin sheet behind its wearer."""
    pytest.importorskip("test_blender_build")
    import test_blender_build as tb
    if tb._command(tt.golden_path(tt.FIXTURES[0]),
                   tmp_path / "x.blend") is None:
        pytest.skip("Blender is not available")
    from test_c4b2 import _parity
    T = traced[0]
    _parity(T, "follow_garments", tmp_path)
    names = {n: tt.prop_object(T, n) for n in ("rosa_cape", "ann_scarf",
                                               "ann_dress")}
    objs = {n: f"prop.{n}.{rec['id']}.hull" for n, rec in names.items()}
    run = names["rosa_cape"]["shape"][0]
    f = run["f0"] + 30
    got = tb._probe("blender_hull_probe.py", tmp_path,
                    tmp_path / "follow_garments.blend",
                    ",".join(objs.values()), str(1 + 2 * f), tag="HULL ")
    row = got[str(1 + 2 * f)]
    cape = row[objs["rosa_cape"]]
    assert cape["shown"] and cape["fill"] == "BOTH" and cape["cyclic"]
    pts = [fr for rr in names["rosa_cape"]["shape"]
           if rr["f0"] <= f <= rr["f1"]
           for fr in [rr["frames"][f - rr["f0"]]]][0]
    assert np.asarray(cape["points"]) == pytest.approx(np.asarray(pts),
                                                       abs=2e-3)
