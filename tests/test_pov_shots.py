"""
Point-of-view shots (Dec 2026, The Donkey and Balaam): FRAMING=pov with
FROM and ANGLE, the frame pam/shot_targets.pov_frame works out, the
front-view climb poses, and the figure's set_scale (restored).
"""
from __future__ import annotations

import fountain2pam as f2p
from pam import shot_targets as st
from pam import acting_poses as ap


def test_pov_is_a_framing_with_from_and_angle():
    cam = f2p.parse_camera_tag(
        "FRAMING=pov | SUBJECT=Balak | FROM=Donkey | ANGLE=low | MARGIN=0.2")
    assert cam["framing"] == "pov"
    assert cam["from"] == "Donkey" and cam["angle"] == "low"
    assert "pov" in f2p.CAMERA_FRAMING


def test_a_bad_angle_is_ignored(capsys):
    cam = f2p.parse_camera_tag("FRAMING=pov | SUBJECT=X | ANGLE=sideways")
    assert "angle" not in cam
    assert "ANGLE" in capsys.readouterr().err


def test_low_looks_up_high_looks_down():
    box = st.Box(-1.0, -2.6, 0.0, 0.4)          # a standing figure
    w, c, _ = st.fit_frame(box, margin=0.05)    # as tight as the film's
    h = w / st.ASPECT
    # low: tighter, the top of the subject near the top of the frame, its
    # feet cut by the bottom edge
    wl, (xl, yl) = st.pov_frame(box, w, c, "low")
    hl = wl / st.ASPECT
    assert wl < w
    assert box.y1 < yl + hl / 2 < box.y1 + 0.2 * hl
    assert yl - hl / 2 > box.y0
    # high: the bottom of the subject near the bottom, room above
    wh, (xh, yh) = st.pov_frame(box, w, c, "high")
    assert wh == w and yh <= c[1] + 1e-9
    assert yh + h / 2 >= box.y1 - 1e-9          # the top is not cut
    # level: the fitted frame
    assert st.pov_frame(box, w, c, "level") == (w, (c[0], c[1]))
    assert xl == xh == c[0]


def test_the_climb_poses_raise_one_knee_each():
    from pam import poses
    base = lambda n: getattr(poses, n.upper())
    l = ap.resolve("climb_front_l", base)
    r = ap.resolve("climb_front_r", base)
    assert l["lankle"][1] > l["rankle"][1] + 0.5
    assert r["rankle"][1] > r["lankle"][1] + 0.5
    assert {"climb_front_l", "climb_front_r"} <= ap.names()


def test_set_scale_is_a_method_again():
    from pam.figure import HumanGraph
    assert callable(getattr(HumanGraph, "set_scale", None))
