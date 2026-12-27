"""Milestone 12e: the finished people (library/blender/human/bodies.py and
people.py), without Blender, and the --people option."""
import sys

import numpy as np
import pytest

import trace_tools as tt
sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                                     # noqa: E402
from library.blender.human import (armature, bodies, people,    # noqa: E402
                                   turning)

WHO = {"isaac": ("broad", 0.92 / 0.80, 0.80),
       "abraham": ("narrow", 1.0, 0.48)}


@pytest.fixture(scope="module", params=sorted(WHO))
def made(request):
    """(name, rest joints, look, Shape) of a person."""
    build, wide, s = WHO[request.param]
    rest = turning.rest_joints(build, wide)
    bones = armature.bones({k: tuple(v) for k, v in rest.items()})
    P = {k: np.array(v) for k, v in rest.items()}
    P["pelvis"] = (P["lhip"] + P["rhip"]) / 2
    axes = turning.frames_of(P, bones, np.eye(3))
    ends = {k + "hand": M for k, M in
            turning.hands_of(axes, np.eye(3)).items()}
    look = bodies.load(request.param)
    return request.param, rest, look, bodies.shape(rest, ends, look, .12 / s)


def points(m, color):
    ids = sorted({i for f, c in zip(m.faces, m.colors) if c == color
                  for i in f})
    return np.array([m.points[i] for i in ids])


def test_a_body_is_sound(made):
    name, rest, look, m = made
    P = np.array(m.points)
    assert np.isfinite(P).all()
    assert len(m.faces) == len(m.colors) and len(m.points) == len(m.weights)
    assert max(max(f) for f in m.faces) < len(P)
    for w in m.weights:
        assert sum(w.values()) == pytest.approx(1.0, abs=1e-6)
        assert min(w.values()) >= -1e-9
    known = set(armature.bones({k: tuple(v) for k, v in rest.items()})) \
        | {k + e for k in "lr" for e in ("hand", "foot")}
    assert {b for w in m.weights for b in w} <= known
    # the same on both sides, but for the way round of a ring's points
    assert P[:, 0].max() == pytest.approx(-P[:, 0].min(), abs=1e-6)


def test_the_soles_are_on_the_floor(made):
    name, rest, look, m = made
    s = WHO[name][2]
    assert points(m, "sandal")[:, 2].min() == pytest.approx(
        rest["lankle"][2] - .12 / s, abs=1e-6)


def test_cloth_covers_the_shoulders(made):
    """Between the neck and the shoulder joint, seen from in front, from
    behind and from above, the cloth is outside the joints."""
    name, rest, look, _ = made
    sh = rest["rshoulder"]
    for u in (0.2, 0.5, 0.8, 1.0):
        front, back = bodies.surface(rest, look, sh[0] * u, sh[2])
        assert front < -0.05 and back > 0.05, u


def test_isaac_is_sleeveless_and_abraham_is_not():
    a, i = bodies.load("abraham"), bodies.load("isaac")
    assert a["sleeve"] > 1.5 and a["collar"] and a["strap"]
    assert i["sleeve"] is None and i["collar"] is None and i["belt_big"]
    r, g, b = (int(i["cloth"][k:k + 2], 16) for k in (1, 3, 5))
    assert r > 3 * g and r > 3 * b                              # red


def test_there_is_no_skin_where_cloth_always_covers_it(made):
    name, rest, look, m = made
    skin = points(m, "skin")
    legs = skin[(np.abs(skin[:, 0]) > .1) & (np.abs(skin[:, 0])
                                             < rest["rshoulder"][0] - .1)
                & (skin[:, 2] < rest["rhip"][2])]
    assert legs[:, 2].max() < look["hem"] + 0.45


def test_an_unknown_word_is_an_error(monkeypatch, tmp_path):
    from library.blender.human import heads
    (tmp_path / "x.json").write_text('{"head": {}, "body": {"wings": 1}}')
    monkeypatch.setattr(heads, "PEOPLE", tmp_path)
    with pytest.raises(ValueError, match="wings"):
        bodies.load("x")


def test_names():
    T = {"cast": {"isaac": {"class": "HumanGraph"},
                  "abraham": {"class": "HumanGraph"},
                  "shepard": {"class": "QuadrupedGraph"}}}
    assert people.names_of(T, "auto") == [("isaac", "isaac"),
                                          ("abraham", "abraham")]
    assert people.names_of(T, "isaac=abraham") == [("isaac", "abraham")]
    with pytest.raises(ValueError, match="cast"):
        people.names_of(T, "eve")
    with pytest.raises(ValueError, match="no finished person"):
        people.names_of(T, "isaac=goliath")


def test_the_option_is_off_unless_asked_for():
    assert t2b.Options().people is None
    _, _, opt = t2b.parse_args(["t2b", "a.json", "b.blend"])
    assert opt.people is None
    _, _, opt = t2b.parse_args(["t2b", "a.json", "b.blend", "--people",
                                "auto"])
    assert opt.people == "auto"
    with pytest.raises(SystemExit, match="people"):
        t2b.parse_args(["t2b", "a.json", "b.blend", "--people", "auto",
                        "--parity"])


@pytest.fixture(scope="module")
def scene2(tmp_path_factory):
    """Isaac and Abraham in Scene 2, solved without Blender."""
    import json
    from trace_replay import Replay
    root = tt.copy_project(tmp_path_factory.mktemp("m12e") / "abe-isaac")
    path = root / "scene2.trace.json"
    tt.trace_script(root / "scene2.json", path, root)
    T = t2b.load_trace(str(path))
    rates, opt = t2b.load_rates(T), t2b.Options()
    R = Replay(json.loads(path.read_text()))
    frames = np.arange(1, int(T["duration"] * 30) + 1)
    pp = [people.Person(T, R, n, n, frames, 30, lambda a, f:
                        t2b.sample_character(a, T, rates, opt, f))
          for n in ("isaac", "abraham")]
    people.lanes(T, pp, 30)
    people._RATES = rates
    loads = people.barbell_depths(T, pp[0], T["prop_objects"], rates, t2b,
                                  opt, frames)
    people.hands_together(T, pp, loads, frames, 30)
    return T, pp, loads


def test_isaac_goes_behind_his_father_and_not_through_him(scene2):
    _, (isaac, abraham), _ = scene2
    assert abraham.lane.max() == 0
    # he walks out past him at the end of the scene
    dx = np.abs(isaac.track("neck")[:, 0] - abraham.track("neck")[:, 0])
    met = np.flatnonzero((dx < 0.1) & (np.arange(len(dx)) > 3280)
                         & (np.arange(len(dx)) < 3350))
    assert len(met)
    for i in met:
        a, b = abraham.solve(i), isaac.solve(i)
        assert min(v[1] for v in b.values()) \
            > max(a[k][1] for k in ("lshoulder", "rshoulder", "neck")) - .15
    # and nobody jumps there
    assert np.abs(np.diff(isaac.lane)).max() < 0.15


def test_the_barbell_turns_with_him_and_his_hands_are_on_it(scene2):
    T, (isaac, _), loads = scene2
    recs = {r["part"]: r for r in T["prop_objects"]
            if r.get("part_of") == "barbell"}
    ly, on = loads[recs["left"]["id"]]
    ry, _ = loads[recs["right"]["id"]]
    walk = np.flatnonzero(on & (isaac.yaw < -89))
    face = np.flatnonzero(on & (np.abs(isaac.yaw) < 1))
    assert len(walk) > 40 and len(face) > 3
    assert np.allclose((ly - ry)[walk], 1.544, atol=0.05)   # end-on to us
    assert np.allclose((ly - ry)[face], 0, atol=0.05)
    i = walk[len(walk) // 2]
    P = isaac.solve(i)
    assert abs(P["rwrist"][1] - ry[i]) < 0.15               # the near hand
    assert abs(P["lwrist"][1] - ly[i]) < 0.15


def test_ropes_and_bags_know_whose_they_are(scene2):
    T, _, _ = scene2
    frames = np.arange(1, 3400)
    rec = next(r for r in T["prop_objects"] if r["name"] == "scroll")
    got = people._attached(rec, frames, 30, T)
    # the scroll is in his belt, and so on him
    assert got[1000][0] == "abraham" and "hip" in got[1000][1][0]
