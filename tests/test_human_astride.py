"""Milestone 12g: riders astride (library/blender/human/astride.py),
without Blender."""
import sys

import numpy as np
import pytest

import trace_tools as tt
sys.path.insert(0, str(tt.REPO))
from library.blender.human import armature, astride, turning    # noqa: E402

FRAMES = np.arange(1, 401)
T = {"fps": 15, "duration": 13.33, "constraints": [
    {"type": "root_lock", "who": "balaam", "target": "donkey",
     "id": "ride", "f0": 40, "f1": 100, "blend": 4},
    {"type": "root_lock", "who": "balaam", "id": "ride_down",
     "point": [0, 0], "f0": 100, "f1": 110, "blend": 10}]}


class Barrel:
    """A donkey for the tests: a barrel along x."""

    def __init__(self, y, z, r):
        self.y, self.z, self.r = y, z, r

    def ray_cast(self, o, d, reach):
        c = np.array([o[1] - self.y, o[2] - self.z])
        v = np.array(d[1:])
        b = c @ v
        q = b * b - c @ c + self.r ** 2
        if q < 0 or -b - np.sqrt(q) > reach:
            return None, None, None, None
        return tuple(o), None, 0, -b - np.sqrt(q)


def test_when_he_sits():
    w = astride.weight(T, "balaam", FRAMES, 30)
    assert (w[:80] == 0).all() and (w[90:200] == 1).all()
    assert 0 < w[210] < 1 and (w[222:] == 0).all()
    assert (np.diff(w[79:90]) >= 0).all() and (np.diff(w[200:222]) <= 0).all()
    assert not astride.weight(T, "zophar", FRAMES, 30).any()


def test_a_ride_to_the_end_of_the_scene_does_not_let_go():
    S = {"fps": 15, "duration": 100 / 15, "constraints":
         T["constraints"][:1]}
    w = astride.weight(S, "balaam", np.arange(1, 201), 30)
    assert w[-1] == 1


@pytest.mark.parametrize("yaw", [90.0, -90.0])
def test_a_leg_on_either_side_and_nothing_else_moves(yaw):
    s = .38
    rest = turning.rest_joints("medium")
    bones = armature.bones({k: tuple(v) for k, v in rest.items()})
    J = {k: np.array([v[0] * .19, v[2]]) * s for k, v in rest.items()}
    for k in "lr":                                    # as PAM draws a rider
        J[k + "knee"] = J[k + "hip"] + [.33, -.33]
        J[k + "ankle"] = J[k + "knee"] + [-.2, -.37]
    knee, ankle, _ = astride.legs(T, "balaam", FRAMES, 30,
                                  np.full(400, s), .95)[120]
    P, _ = turning.solid(J, rest, bones, s, yaw, legs=(knee, ankle, 1.0))
    Q, _ = turning.solid(J, rest, bones, s, yaw)
    assert knee > astride.HALF + .04
    for j in ("knee", "ankle"):
        y = P["l" + j][1], P["r" + j][1]
        assert y[0] * y[1] < 0 and abs(y[0]) == pytest.approx(abs(y[1]))
        assert np.sign(y[0]) == np.sign(P["lhip"][1])
    assert abs(P["lknee"][1]) == pytest.approx(knee)
    for j in P:                                       # seen level: the same
        assert np.allclose(P[j][[0, 2]], Q[j][[0, 2]])
        if j[1:] not in ("knee", "ankle"):
            assert np.allclose(P[j], Q[j])
    thigh = np.linalg.norm(P["lknee"] - P["lhip"])
    assert thigh / (s * bones["lhip-lknee"]["length"]) < 1.15
    # and with no weight, as before
    N, _ = turning.solid(J, rest, bones, s, yaw, legs=(knee, ankle, 0.0))
    assert all(np.array_equal(N[j], Q[j]) for j in Q)


def test_points_are_put_outside_her_in_order():
    r = np.linspace(0, .6, 200)
    out = astride.spread(r, .29)
    assert out.min() >= .29 + astride.CLEAR - 1e-12
    assert (np.diff(out) > 0).all()
    far = r > .29 + astride.THICK
    assert np.array_equal(out[far], r[far])


def test_a_tunic_goes_over_her_back_and_hangs_at_her_sides():
    seat = np.array([0.0, -1.0, 0.0])
    her = Barrel(-1.0, -astride.AXIS, .26)
    rng = np.random.RandomState(3)
    P = np.stack([rng.uniform(-.5, .5, 600), rng.uniform(-1.45, -.55, 600),
                  rng.uniform(-.6, .1, 600)], 1)
    out = astride.around(P, seat, her, tuple)
    d = np.hypot(out[:, 1] + 1, out[:, 2] + astride.AXIS)
    assert d.min() > .26                              # nobody is in her
    side = np.abs(P[:, 1] + 1) > .26
    low = P[:, 2] < -astride.AXIS
    assert np.allclose(out[side & low][:, 2], P[side & low][:, 2])
    middle = np.abs(P[:, 1] + 1) < .03
    assert (out[middle & low][:, 2] > -astride.AXIS).all()   # rides up
    assert np.abs(out[middle][:, 0]).max() < astride.AHEAD + 1e-6


def test_the_front_is_gathered_smoothly():
    x = np.linspace(-1, 1, 401)
    g = astride.gathered(x)
    assert (np.diff(g) > 0).all() and np.abs(g).max() < astride.AHEAD
    near = np.abs(x) < astride.AHEAD / 2
    assert np.array_equal(g[near], x[near])
