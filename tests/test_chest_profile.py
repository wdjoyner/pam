"""The chest slab of the full-figure Blender look does not twist when the
body is in profile (both hips on one point, or crossed)."""
import numpy as np
import pytest

from trace2blender import CHEST_CORNERS, chest_corner_values


def corners(ls, rs, rh, lh):
    at = dict(lshoulder=(ls, 1.0), rshoulder=(rs, 1.0),
              rhip=(rh, 0.0), lhip=(lh, 0.0))
    V = np.array([[c for j in CHEST_CORNERS for c in at[j]]])
    return chest_corner_values(V, list(CHEST_CORNERS), False, 1.0)[0]


@pytest.mark.parametrize("ls, rs, rh, lh", [
    (0.16, -0.16, 0.0, 0.0),        # in profile, hips together
    (-0.16, 0.16, 0.0, 0.0),
    (0.12, -0.12, 0.02, -0.02),     # hips a little crossed
    (-0.87, 0.87, 0.44, -0.44),     # facing the camera
])
def test_the_hem_runs_the_way_the_shoulders_do(ls, rs, rh, lh):
    x = corners(ls, rs, rh, lh)[::2]
    top, hem = x[1] - x[0], x[2] - x[3]
    assert top * hem > 0
    assert abs(hem) >= 0.24         # the padding keeps a body in profile


def test_a_front_view_is_unchanged():
    out = corners(-0.87, 0.87, 0.44, -0.44)
    assert np.allclose(out[:4], [-0.99, 1.0, 0.99, 1.0])
    assert out[4] == -out[6] > 0.5
