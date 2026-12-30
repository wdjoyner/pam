"""Elbows bend the forearm forward, on both arms (December 2026)."""

import math

import numpy as np
import pytest

from pam import acting_poses
from pam.actions import _lookup_pose
from pam.figure import HumanGraph
from pam.hooks import pose_name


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


def raised_front_arms():
    for name, spec in acting_poses.ACTING_POSES.items():
        for side in "lr":
            if (spec["base"] in ("standing_front", "sitting_down")
                    and spec.get("set", {}).get(side + "wrist",
                                                (0, 0, -1))[2] > 1.0
                    and side + "elbow" not in spec["set"]
                    and side + "wrist" not in spec.get("bends", {})):
                yield name, side


@pytest.mark.parametrize("name,side", list(raised_front_arms()))
def test_a_raised_arm_has_its_elbow_out_not_by_the_head(fig, name, side):
    p = _lookup_pose(name, fig=fig)
    out = 1 if side == "r" else -1
    assert out * (p[side + "elbow"][0] - p[side + "shoulder"][0]) > -1e-9


def solved_arms():
    """(pose, side) for every side pose whose wrist is placed and whose
    elbow is left to the solver."""
    for name, spec in acting_poses.ACTING_POSES.items():
        for side in "lr":
            if (str(spec["base"]).startswith("standing_side")
                    and side + "wrist" in spec.get("set", {})
                    and side + "elbow" not in spec["set"]
                    and side + "wrist" not in spec.get("bends", {})):
                yield name, side


@pytest.mark.parametrize("name,side", list(solved_arms()))
def test_a_solved_elbow_bends_the_forearm_forward(fig, name, side):
    assert bend(_lookup_pose(name, fig=fig), side, 1) > -1.0
    assert bend(_lookup_pose(name + "_left", fig=fig), side, -1) > -1.0


@pytest.mark.parametrize("dx", [2.0, -2.0])
def test_a_runner_faces_the_way_he_runs(fig, dx):
    plan = fig._run_plan(dx)
    way = 1 if dx > 0 else -1
    for pose, _ in plan[:-1]:
        assert way * (pose["head"][0] - pose["torso"][0]) > 0
        assert pose_name(fig, pose).startswith("run_")
        for side in "lr":
            assert bend(pose, side, way) > -1.0
    last = plan[-1][0]
    assert way * (last["rshoulder"][0] - last["lshoulder"][0]) > 0
