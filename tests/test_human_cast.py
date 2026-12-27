"""Milestone 12f: the Balaam cast (library/blender/human/wear.py, and what
bodies.py and people.py do for it), without Blender."""
import json
import sys

import numpy as np
import pytest

import trace_tools as tt
sys.path.insert(0, str(tt.REPO))
from library.blender.human import (armature, bodies, heads,     # noqa: E402
                                   people, turning, wear)

BUILD = {"balaam": "medium", "balak": "narrow", "kemuel": "broad",
         "zophar": "broad", "angel": "medium", "guard": "medium",
         "peasant1": "narrow", "peasant2": "medium", "peasant3": "narrow",
         "nahor": "narrow", "milcah": "narrow"}


def made(who, girth=1.0, wide=1.0, build=None, s=.4, **kw):
    rest = turning.rest_joints(build or BUILD[who], wide)
    bones = armature.bones({k: tuple(v) for k, v in rest.items()})
    P = {k: np.array(v) for k, v in rest.items()}
    P["pelvis"] = (P["lhip"] + P["rhip"]) / 2
    axes = turning.frames_of(P, bones, np.eye(3))
    ends = {k + "hand": M for k, M in
            turning.hands_of(axes, np.eye(3)).items()}
    look = bodies.load(who)
    return rest, look, bodies.shape(rest, ends, look, .12 / s, girth, **kw)


def part(m, *colors):
    ids = sorted({i for f, c in zip(m.faces, m.colors) if c in colors
                  for i in f})
    return np.array([m.points[i] for i in ids])


def sound(m, bones):
    assert np.isfinite(np.array(m.points)).all()
    assert len(m.points) == len(m.weights) and len(m.faces) == len(m.colors)
    for w in m.weights:
        assert sum(w.values()) == pytest.approx(1.0, abs=1e-6)
        assert set(w) <= bones


@pytest.mark.parametrize("who", sorted(BUILD))
def test_everybody_has_a_sound_body(who):
    rest, look, m = made(who)
    bones = set(armature.bones({k: tuple(v) for k, v in rest.items()})) \
        | {k + e for k in "lr" for e in ("hand", "foot")}
    sound(m, bones)
    for u in (0.2, 0.6, 1.0):                   # cloth over the shoulders
        front, back = bodies.surface(rest, look, rest["rshoulder"][0] * u,
                                     rest["rshoulder"][2])
        assert front < -0.05 and back > 0.05


@pytest.mark.parametrize("who,build,wide,s,count,size,total", [
    ("isaac", "broad", 1.15, .80, 15940, [3.25027, 0.833625, 5.63],
     [12039.497, 2252.141, 16620.381]),
    ("abraham", "narrow", 1.0, .48, 18990, [2.275552, 0.778618, 5.73],
     [10799.103, 2156.005, 22686.213])])
def test_isaac_and_abraham_are_as_approved(who, build, wide, s, count, size,
                                           total):
    """Reviewed in 12e: what was added for this cast leaves them alone."""
    _, _, m = made(who, 1.0, wide, build, s)
    P = np.array(m.points)
    assert len(P) == count
    assert np.ptp(P, axis=0) == pytest.approx(size, abs=1e-5)
    assert np.abs(P).sum(0) == pytest.approx(total, abs=1e-2)


@pytest.mark.parametrize("s", [.22, .31, .45])
def test_no_gap_over_the_foot(s):
    rest, _, m = made("milcah", s=s)
    skin = part(m, "skin")
    ankle = skin[(skin[:, 0] > .3) & (skin[:, 2] < rest["rankle"][2] + .1)
                 & (np.abs(skin[:, 1]) < .1)]
    z = np.unique(np.round(ankle[:, 2], 3))
    sole = rest["rankle"][2] - .12 / s
    assert (z < sole + .20).any()
    foot_top = sole + .03 + .20
    leg = ankle[np.abs(np.hypot(ankle[:, 0] - rest["rankle"][0],
                                ankle[:, 1])) < .09]
    assert leg[:, 2].min() < foot_top


def test_a_belly_grows_forward_and_his_back_stays():
    front, back = [], []
    for g in (1.0, 1.1, 1.25, 1.5, 1.9):
        _, _, m = made("kemuel", g)
        P = part(m, "cloth")
        P = P[(np.abs(P[:, 2] - .6) < .12) & (np.abs(P[:, 0]) < .3)]
        front.append(-P[:, 1].min())
        back.append(P[:, 1].max())
    assert all(b > a + .02 for a, b in zip(front, front[1:]))
    # as far out as PAM draws his tunic at 1.9: 0.72
    assert front[-1] == pytest.approx(.75, abs=.08)
    assert np.ptp(back) < .02


def test_girths_are_the_films():
    T = {"fps": 15, "events": [
        {"frame": 0, "params": {"characters": {"kemuel": {"girth": 1.1}}}},
        {"frame": 60, "action": "reshape", "frames": 1,
         "params": {"action": "reshape", "who": "kemuel", "girth": 1.25}}]}
    g = people.girths(T, "kemuel", np.arange(1, 301), 30)
    assert g[0] == g[118] == pytest.approx(1.1)
    assert g[125] == g[-1] == pytest.approx(1.25)
    assert (people.girths(T, "balaam", np.arange(1, 9), 30) == 1).all()


@pytest.mark.parametrize("who,kind", [("balak", "crown"), ("guard", "cap")])
def test_a_hat_fits_the_head(who, kind):
    """No gap: all round, the hat's lower edge is close to the head, and
    outside it."""
    look = heads.load(who)
    m = getattr(wear, kind)(look)
    H = heads.shape(look)
    head = np.array([H.points[i] for f, c in zip(H.faces, H.colors)
                     if c in ("skin", "hair") for i in f])
    C = np.array(m.points)
    if kind == "crown":
        C = C[C[:, 2] < wear.CROWN_AT + .01]
        for a in np.radians(range(0, 360, 20)):
            d = np.array([np.sin(a), -np.cos(a)])
            at = head[np.abs(head[:, 2] - wear.CROWN_AT - .08) < .1]
            # inside of the band against the head, that way
            hat = np.sort(C[:, :2] @ d)[-1]
            assert 0 < hat - (at[:, :2] @ d).max() < .16
    else:
        # no hair is above the cap
        assert C[:, 2].max() > head[:, 2].max() + .02
        assert C[:, 1].min() < head[:, 1].min() - .1        # the peak
    assert np.isfinite(C).all()


def test_the_crown_covers_his_eyes_and_goes_back():
    look = heads.load("balak")
    P = np.array(wear.crown(look).points)
    low = wear.crown_pose(P, "over_eyes")
    assert np.allclose(wear.crown_pose(P, "worn"), P)
    assert low[:, 2].min() < heads.EYE[1] - .1
    T = {"fps": 15, "prop_states": [{"name": "balak_crown", "states": [
        [0, "worn"], [60, "crooked"], [672, "over_eyes"],
        [688, "crooked"]]}]}
    v = wear.crown_values(T, "balak_crown", np.arange(1, 1601), 30)
    assert v["crooked"][100] == 0 and v["crooked"][200] == 1
    assert v["over_eyes"][1360] == 1 and v["crooked"][1360] == 0
    assert v["over_eyes"][1500] == 0 and v["crooked"][1500] == 1
    assert (v["crooked"] + v["over_eyes"] <= 1 + 1e-9).all()


@pytest.mark.parametrize("place", ["sash", "neck", "seam"])
@pytest.mark.parametrize("girth", [1.1, 1.9])
def test_the_napkin_lies_on_him(place, girth):
    rest = turning.rest_joints("broad")
    look = bodies.load("kemuel")
    m, wrap, _ = wear.napkin(rest, look, place, girth)
    full = bodies.grown(look, girth)
    for p in np.array(m.points)[::7]:
        if p[2] > rest["neck"][2] - .3:
            continue                                # the tie at the neck
        b, e, f, q = wear.section(rest, full, p[2])
        r = (abs(p[0]) / b) ** q + (abs(p[1] + f) / e) ** q
        assert r > 0.995, p                         # outside, not in him


def test_the_cape_is_behind_him_and_blows_back():
    rest = turning.rest_joints("narrow")
    look = bodies.load("balak")
    still = part(wear.cape(rest, look), "cape")
    blown = part(wear.cape(rest, look, 1.0, 1.0), "cape")
    low = still[:, 2] < rest["torso"][2]
    assert still[low][:, 1].min() > 0
    foot = still[:, 2] < still[:, 2].min() + .1
    assert blown[foot][:, 1].mean() > still[foot][:, 1].mean() + .7
    X = np.zeros((60, 1, 2))
    X[:, 0, 0] = np.arange(60) / 30 * -1.5
    v, _ = wear.cape_values(X, ["neck"], np.full(60, .31),
                            np.full(60, -90.0), 30)
    assert v[30] == 1
    v, _ = wear.cape_values(X * 0, ["neck"], np.full(60, .31),
                            np.full(60, -90.0), 30)
    assert v.max() == 0


def test_a_sandal_can_be_taken_off():
    _, _, both = made("balak")
    _, _, one = made("balak", bare=("r",))
    assert part(both, "sandal")[:, 0].max() > .3
    assert part(one, "sandal")[:, 0].max() < 0
    assert len(part(made("angel")[2], "skin")) and \
        "sandal" not in made("angel")[2].colors
    rec = {"id": 7, "name": "balak_sandals.r", "part": "r", "attachments": [
        [1.8, {"to": "balak", "mode": "worn"}],
        [72.1, {"to": "balak", "mode": "held"}], [78.1, {"to": None}]]}
    assert people._taken_off({"prop_objects": [rec]}, "balak")["r"][1] == 72.1
    # put on again for another walk is not taken off
    rec["attachments"][1:] = [[72.1, {"to": "balak", "mode": "worn"}]]
    assert people._taken_off({"prop_objects": [rec]}, "balak") == {}


def test_where_the_napkin_is():
    rec = {"attachments": [
        [3.6, {"to": "kemuel", "mode": "worn"}],
        [4.0, {"to": "kemuel_sash", "mode": "in"}],
        [97.4, {"to": "kemuel", "mode": "held"}],
        [98.5, {"to": "kemuel_tunic", "mode": "on"}]]}
    got = people._napkin(rec)
    assert got["neck"] == [(3.6, 4.0)] and got["sash"] == [(4.0, 97.4)]
    assert got["hand"] == [(97.4, 98.5)] and got["seam"][0][0] == 98.5
    rows = people._while([(0.0, False), (2.0, True)], got["neck"])
    assert rows == [(0.0, False), (3.6, True), (4.0, False)]


def test_stand_ins_share_a_file():
    names = ("balaam", "balaam_back", "balak_front", "guard1", "guard2",
             "angel_pov", "kemuel")
    T = {"cast": {n: {"class": "HumanGraph"} for n in names}}
    assert people.names_of(T, "auto") == [
        ("balaam", "balaam"), ("balaam_back", "balaam"),
        ("balak_front", "balak"), ("guard1", "guard"), ("guard2", "guard"),
        ("angel_pov", "angel"), ("kemuel", "kemuel")]
    assert people.names_of(T, "guard2") == [("guard2", "guard")]
    assert people.seen_from_behind("balaam_back", "balaam")
    assert not people.seen_from_behind("balaam", "balaam")


def test_nobody_steps_behind_the_hills():
    """Where scenery is right behind them the smaller one comes forward;
    elsewhere the bigger one goes back."""
    class One:
        def __init__(self, name, s):
            self.name, self.S = name, np.full(90, s)
            self.rest = turning.rest_joints("medium")
            self.lane, self.belly = np.zeros(90), 0.0
            self.on = np.ones(90, bool)
            self.yaw = np.full(90, 90.0)

        track = staticmethod(lambda j: np.zeros((90, 2)))
        reach = people.Person.reach
    small, big = One("small", .3), One("big", .5)
    people.lanes({"fps": 15}, [small, big], 30)
    assert small.lane.max() == 0 and big.lane.min() > .4
    gap = big.lane[45] - small.lane[45]
    small, big = One("small", .3), One("big", .5)
    people.lanes({"fps": 15, "prop_objects": [{"name": "hills"}]},
                 [small, big], 30)
    assert np.allclose(big.lane, people.AHEAD)
    assert big.lane[45] - small.lane[45] == pytest.approx(gap, abs=1e-6)


def test_every_file_says_what_it_is():
    for p in heads.PEOPLE.glob("*.json"):
        raw = json.loads(p.read_text())
        assert "body" in raw, p.name
        bodies.load(p.stem)
        assert set(raw.get("behind", ())) <= set(raw.get("cast", ()))


def test_the_sword_is_tucked_in_point_down():
    """Scene 6: sheathed, its point is down, and the turn of sash that
    holds it is where the blade crosses the sash."""
    scene = json.loads((tt.REPO / "projects/balak-balaam/scene6.json")
                       .read_text("utf8"))
    steps = [q for s in scene if isinstance(s, dict)
             for q in s.get("do", ()) if q.get("prop") in ("sword",
                                                           "sword_pov")]
    assert len(steps) == 2
    assert all(np.sin(np.radians(q["attached"]["angle"])) < -.9
               for q in steps)

    class P:
        name = "angel"
    rec = {"attachments": [
        [13.5, {"to": "angel", "mode": "held"}],
        [15.0, {"to": "angel_sash", "mode": "in"}]]}
    z, box = np.array([0.0]), np.array([[1.0, -0.2]])
    span, x = people.tucked(P, rec, z, box, -90.0)
    assert span == [15.0, 1e9] and x[0] == pytest.approx(1.0)
    _, x = people.tucked(P, rec, z, box, -100.0)
    assert x[0] == pytest.approx(1.0 + .2 / np.tan(np.radians(80)))
    assert people.tucked(P, {"attachments": rec["attachments"][:1]}, z,
                         box, 0.0) is None


def test_what_a_rider_holds_is_not_moved_twice():
    class Opt:
        quadrupeds, quadruped_lanes, fps = "auto", None, 30
    T = {"fps": 15, "duration": 4.0,
         "cast": {"balaam": {"class": "HumanGraph"},
                  "donkey": {"class": "QuadrupedGraph",
                             "animal": {"build": "donkey"}}},
         "constraints": [{"type": "root_lock", "who": "balaam",
                          "target": "donkey", "id": "ride_balaam",
                          "f0": 0, "f1": 30, "blend": 0}]}
    frames = np.arange(1, 121)
    y = people.ride_shift(T, "balaam", Opt, frames)
    assert y[10] == y[58] == -1.0 and y[-1] == 0.0
    rec = {"holds": [{"char": "balaam", "t0": 0.5, "t1": 9.0}]}
    got = people._hung(rec, {"balaam": y}, frames, 30)
    assert got[5] == 0 and got[20] == -1.0 and got[-1] == 0
    Opt.quadrupeds = None
    assert not people.ride_shift(T, "balaam", Opt, frames).any()
