"""He lies on his back, face up (December 2026)."""

import pytest

from pam.actions import _lookup_pose
from pam.figure import HumanGraph


@pytest.fixture(scope="module")
def fig():
    return HumanGraph(offset=[0, 0, 0])


@pytest.mark.parametrize("way", ["left", "right"])
def test_lying_flat_is_on_his_back(fig, way):
    p = _lookup_pose("lying_flat_" + way, fig=fig)
    assert p["rshoulder"][1] > p["lshoulder"][1]        # r: where he faces
    p = _lookup_pose("pile_on", fig=fig)                # and this one not
    assert p["rshoulder"][1] < p["lshoulder"][1]
