"""Figure proportions (Dec 2026): the cast key ``shape`` (how wide a
figure's garments are at the shoulders and at the hips) and the face keys
``side_ear`` and ``hair_back_scale`` (a profile's ear and back hair).

All three are opt-in: a figure or a face without them is drawn exactly as
before, which the first test of each group pins down.
"""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pam import face_builder as fb, poses, wardrobe            # noqa: E402
from pam.validate import validate_actions                      # noqa: E402


def joints(pose):
    return {k: np.asarray(v, float)[:2] for k, v in pose.items()}


def front_frame():
    return wardrobe._frame_of(joints(poses.STANDING_FRONT), "body",
                              1.0, 1.0, 1.0)


def side_frame():
    return wardrobe._frame_of(joints(poses.STANDING_SIDE), "body",
                              1.0, 1.0, 1.0, front=(0.30, 1.60))


def widths(points):
    """(width across the top quarter, width across the bottom quarter)."""
    P = np.asarray(points, float)
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    top = P[P[:, 1] >= y1 - 0.3 * (y1 - y0)]
    bot = P[P[:, 1] <= y0 + 0.25 * (y1 - y0)]
    return np.ptp(top[:, 0]), np.ptp(bot[:, 0])


# ── shape ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("gtype", ["shirt", "dress", "jacket", "robe"])
def test_no_shape_is_the_hull_as_it_was(gtype):
    J = joints(poses.STANDING_FRONT)
    base = wardrobe.outline_points(gtype, J, front_frame())
    assert wardrobe.outline_points(gtype, J, front_frame(), shape=None) == base
    assert np.allclose(wardrobe.outline_points(gtype, J, front_frame(),
                                               shape=(1.0, 1.0)), base)


@pytest.mark.parametrize("frame, pose", [(front_frame, poses.STANDING_FRONT),
                                         (side_frame, poses.STANDING_SIDE)])
def test_shape_narrows_the_shoulders_and_widens_the_hips(frame, pose):
    J = joints(pose)
    base = widths(wardrobe.outline_points("dress", J, frame()))
    new = widths(wardrobe.outline_points("dress", J, frame(),
                                         shape=(0.8, 1.25)))
    assert new[0] < base[0] and new[1] > base[1]
    # only the hull changes: its height does not
    P = np.asarray(wardrobe.outline_points("dress", J, frame()))
    Q = np.asarray(wardrobe.outline_points("dress", J, frame(),
                                           shape=(0.8, 1.25)))
    assert np.ptp(P[:, 1]) == pytest.approx(np.ptp(Q[:, 1]))


def test_a_shaped_hull_is_still_symmetric_from_the_front():
    J = joints(poses.STANDING_FRONT)
    P = np.asarray(wardrobe.outline_points("dress", J, front_frame(),
                                           shape=(0.8, 1.25)))
    assert sorted(np.round(P[:, 0], 6)) == pytest.approx(
        sorted(np.round(-P[:, 0], 6)))


def test_shape_of_a_figure():
    class Fig:
        pass
    f = Fig()
    assert wardrobe.shape_of(f) is None
    f.pam_shape = {"shoulders": 1.0}
    assert wardrobe.shape_of(f) is None
    f.pam_shape = {"hips": 1.2}
    assert wardrobe.shape_of(f) == (1.0, 1.2)


def codes(actions):
    return [f.code for f in validate_actions(actions).findings
            if f.level == "error"]


def cast(shape):
    return [{"action": "cast", "characters": {
        "eve": {"figure_type": "human", "shape": shape}}}]


def test_the_validator_accepts_a_shape_and_reports_a_bad_one():
    assert codes(cast({"shoulders": 0.85, "hips": 1.2})) == []
    assert codes(cast({"hips": 1.2})) == []
    assert codes(cast("wide")) == ["bad-shape"]
    assert codes(cast({"waist": 1.0})) == ["bad-shape"]
    assert codes(cast({"hips": 3})) == ["bad-shape"]
    assert codes(cast({"hips": True})) == ["bad-shape"]


# ── the profile's ear and back hair ──────────────────────────────────────

FACE = {"skin": "#e0b48c", "hair": "#7a2f1c", "hair_style": "bob",
        "eye_type": "human", "eye_color": "#2f5a3a", "mouth": "neutral",
        "cloth_color": "#8c2d4f", "cloth_style": "standard", "extras": []}


def build(view, **keys):
    fb.FACE_DATA["_test_face"] = {**FACE, **keys}
    try:
        return fb.build_face("_test_face", view=view)
    finally:
        del fb.FACE_DATA["_test_face"]


def boxes(face):
    return [(round(float(m.get_center()[0]), 4), round(float(m.get_center()[1]), 4),
             round(float(m.width), 4), round(float(m.height), 4))
            for m in face.family_members_with_points()]


@pytest.mark.parametrize("view", ["front", "lside", "rside"])
def test_default_keys_draw_the_face_as_it_was(view):
    assert boxes(build(view)) == boxes(build(view, side_ear="far",
                                             hair_back_scale=1.0))


def test_the_front_view_ignores_the_profile_keys():
    assert boxes(build("front")) == boxes(build("front", side_ear="near",
                                                hair_back_scale=1.3))


@pytest.mark.parametrize("view, xs", [("rside", 1), ("lside", -1)])
def test_the_near_ear_is_on_the_side_of_the_head(view, xs):
    far = build(view)
    near = build(view, side_ear="near")
    head = near.pam_head_ref
    # the far ear's rim behind the head is gone...
    back = -xs * 0.28
    assert any(abs(b[0] - back) < 1e-3 and abs(b[2] - 0.10) < 1e-3
               for b in boxes(far))
    assert not any(abs(b[0] - back) < 1e-3 and abs(b[2] - 0.10) < 1e-3
                   for b in boxes(near))
    # ...and an ear sits inside the head's outline, behind its middle
    ear = [b for b in boxes(near) if abs(b[2] - 0.09) < 1e-3
           and abs(b[3] - 0.15) < 1e-3]
    assert len(ear) == 1
    x, y = ear[0][:2]
    assert -xs * x > 0 and abs(x) < head.width / 2 and abs(y) < head.height / 2


def test_hair_back_scale_gives_more_hair_behind_the_head():
    a, b = build("rside"), build("rside", hair_back_scale=1.3)
    assert b.get_left()[0] < a.get_left()[0] - 0.02      # further back
    assert b.get_right()[0] == pytest.approx(a.get_right()[0])  # the face: same
    # a style with no back panel is not changed
    assert boxes(build("rside", hair_style="short_male")) == boxes(
        build("rside", hair_style="short_male", hair_back_scale=1.3))


# ── bubble_lift ──────────────────────────────────────────────────────────

def test_bubble_lift_raises_a_bubble_and_nothing_else():
    from manim import Scene
    from pam.figure import HumanGraph

    def bubble(style):
        fig = HumanGraph(style=style)
        return fig.say("Wait.", Scene(), build_only=True)

    plain, zero, up = bubble({}), bubble({"bubble_lift": 0}), \
        bubble({"bubble_lift": 0.5})
    assert np.allclose(plain.get_center(), zero.get_center())
    d = up.get_center() - plain.get_center()
    assert d[0] == pytest.approx(0.0) and d[1] == pytest.approx(0.5)
    assert up.width == pytest.approx(plain.width)
