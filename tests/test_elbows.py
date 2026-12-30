"""Elbows bend the forearm forward, on both arms (December 2026)."""

import math

import numpy as np
import pytest

from pam import acting_poses
from pam.figure import HumanGraph


def bend(pose, side, facing):
    """Degrees the forearm turns forward at the elbow (negative: back)."""
    s, e, w = (np.asarray(pose[side + j], dtype=float)[:2]
               for j in ("shoulder", "elbow", "wrist"))
    a, b = e - s, w - e
    return facing * math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0],
                                            a @ b))


@pytest.fixture(scope="module")
def fig():
    return HumanGraph(offset=[0, 0, 0])


def solved_arms():
    """(pose, side) for every side pose whose wrist is placed and whose
    elbow is left to the solver."""
    front = acting_poses.ACTING_POSES
    for name, spec in front.items():
        for side in "lr":
            if (str(spec["base"]).startswith("standing_side")
                    and side + "wrist" in spec.get("set", {})
                    and side + "elbow" not in spec["set"]
                    and side + "wrist" not in spec.get("bends", {})):
                yield name, side


@pytest.mark.parametrize("name,side", list(solved_arms()))
def test_a_solved_elbow_bends_the_forearm_forward(fig, name, side):
    poses = fig._bp["poses"]
    assert bend(poses[name], side, 1) > -1.0
    if name + "_left" in poses:
        assert bend(poses[name + "_left"], side, -1) > -1.0


@pytest.mark.parametrize("dx", [2.0, -2.0])
def test_the_arm_that_swings_forward_in_a_run_is_not_bent_back(fig, dx):
    way = 1 if dx > 0 else -1
    for pose, _ in fig._run_plan(dx)[:-1]:
        for side in "lr":
            if way * (pose[side + "wrist"][0] - pose[side + "shoulder"][0]) > 0.05:
                assert bend(pose, side, way) > -1.0
