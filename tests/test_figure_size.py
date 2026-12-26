"""How big the Blender build draws a person: by their standing height,
also when the scene opens with them lying down or bent over."""
import pytest

import trace2blender as t2b
from pam import wardrobe
from pam.builds import get_build
from pam.poses import build_poses
from pam import acting_poses as ap


def trace(pose, sx=0.92, sy=0.8, scales=True):
    bp = build_poses(get_build("broad")["proportions"])["poses"]
    P = bp.get(pose)
    P = ap.resolve(pose, bp.__getitem__) if P is None else P
    T = {"initial": {"isaac": {j: [float(v[0]) * sx, float(v[1]) * sy]
                               for j, v in P.items()}},
         "cast": {"isaac": {}}}
    if scales:
        T["body_scales"] = {"isaac": [[0, sx, sy, 1.0]]}
    return T


def test_a_person_is_the_same_size_however_the_scene_opens():
    up = t2b.figure_scale(trace("standing_front"), "isaac")
    for pose in ("recline_elbows", "recline_elbows_left", "catch_breath",
                 "sit_ground"):
        assert t2b.figure_scale(trace(pose), "isaac") == pytest.approx(
            up, rel=0.06), pose


def test_a_standing_person_is_measured_as_before():
    T = trace("standing_front")
    ys = [p[1] for p in T["initial"]["isaac"].values()]
    assert t2b.figure_scale(T, "isaac") == (max(ys) - min(ys)) \
        / t2b.REF_HEIGHT


def test_a_trace_without_body_scales_is_measured_as_before():
    T = trace("recline_elbows", scales=False)
    ys = [p[1] for p in T["initial"]["isaac"].values()]
    assert t2b.figure_scale(T, "isaac") == pytest.approx(
        (max(ys) - min(ys)) / t2b.REF_HEIGHT)


@pytest.mark.parametrize("pose, thinner", [("standing_side", True),
                                           ("standing_front", False)])
def test_side_thins_a_garment_in_a_side_view_only(pose, thinner):
    import numpy as np
    bp = build_poses(get_build("broad")["proportions"])["poses"]
    J = {k: np.asarray(v, float)[:2] for k, v in bp[pose].items()}
    seps = [abs(float(bp[p]["rshoulder"][0] - bp[p]["lshoulder"][0]))
            for p in ("standing_side", "standing_front")]

    def width(shape):
        import inspect
        n = len(inspect.signature(wardrobe._frame_of).parameters)
        args = (J, "body", 1.0, 1.0, 1.0) + ((tuple(seps),) if n > 5 else ())
        x = [p[0] for p in wardrobe.outline_points(
            "shirt", J, wardrobe._frame_of(*args), shape=shape)]
        return max(x) - min(x)
    a, b = width(None), width((1.0, 1.0, 0.7))
    assert (b < 0.85 * a) if thinner else b == pytest.approx(a, rel=0.03)


def test_a_phone_in_the_hand_clears_the_cuff():
    T = trace("standing_front")
    T["prop_objects"] = [{
        "name": "isaac_sleeves.l",
        "model": {"kind": "garment_band", "garment": "sleeves",
                  "width": 0.06},
        "attachments": [[0.0, {"to": "isaac", "mode": "worn"}]]}]
    phone = {"name": "phone", "type": "phone"}
    r = t2b.BAND_OVER_LIMB * t2b.LIMB_R * t2b.figure_scale(T, "isaac")
    assert t2b.phone_clear(T, phone, "isaac", ["lwrist"]) > -t2b.ROPE_Y + r
    # not a phone, not in a hand, no sleeves
    assert t2b.phone_clear(T, {"name": "scroll", "type": "scroll"}, "isaac",
                           ["lwrist"]) is None
    assert t2b.phone_clear(T, phone, "isaac", ["lhip"]) is None
    T["prop_objects"] = []
    assert t2b.phone_clear(T, phone, "isaac", ["lwrist"]) is None


def test_a_rope_round_the_wrists_is_in_front_of_the_shirt():
    T = trace("standing_front")
    T["prop_objects"] = [{
        "name": "isaac_shirt", "model": {"kind": "garment_hull"},
        "attachments": [[0.0, {"to": "isaac", "mode": "worn"}]]}]
    rope = {"attachments": [
        [0.0, {"to": "abraham", "kind": "character", "mode": "on"}],
        [2.0, {"to": "isaac", "kind": "character", "mode": "around"}],
        [5.0, {"to": None, "kind": "world", "mode": "free"}]]}
    assert t2b.rope_front(T, rope, 1.0) == t2b.ROPE_Y
    assert -t2b.rope_front(T, rope, 3.0) > t2b.hull_front(T, "isaac")
    assert t2b.rope_front(T, rope, 6.0) == t2b.ROPE_Y
