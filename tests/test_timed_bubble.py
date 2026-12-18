"""
A line spoken in a timed block by a speaker who walks during it
(Dec 2026): the speech bubble goes with the speaker, as a persistent
bubble always has.  Before, the bubble of a timed ``say`` stayed where
the line began while the speaker walked away from it.

And the rule that keeps one figure wholly in front of another when they
cross: the one with the greater ``depth`` is, every layer of it.

    python -m pytest -k timed_bubble      # two short traces, under a minute
"""
from types import SimpleNamespace

import pytest
from manim import Dot, Line, VGroup

import trace_tools as tt
from pam import wardrobe as W

CAST = {"action": "cast", "characters": {
    "eve": {"figure_type": "human", "pose": "standing_side",
            "offset": [-4, 0, 0]}}}
LINE = {"action": "say", "who": "eve", "text": "A piece at a time.",
        "frames": 40, "at": 0}


def _trace(tmp_path, *steps):
    trace, _ = tt.trace_actions(
        [CAST, {"action": "fade_in", "who": "eve", "rt": 0.2},
         {"action": "parallel", "id": "t", "do": [LINE, *steps]},
         {"action": "wait", "frames": 4}], tmp_path)
    return trace


def _bubble_x(trace):
    (bubble,) = trace["bubbles"]
    xs = [bubble["initial"][0]] + [m["to"][0] for m in bubble["moves"]]
    return bubble, xs


def test_the_bubble_goes_with_a_speaker_who_walks(tmp_path):
    trace = _trace(tmp_path, {"action": "walk_to", "who": "eve", "x": 2.0,
                              "frames": 20, "at": 10})
    bubble, xs = _bubble_x(trace)
    assert xs[-1] - xs[0] == pytest.approx(6.0, abs=1e-3)   # -4 to 2
    # it moves on the frames of the walk, keyframe by keyframe, and on
    # no others
    walk = [m for m in trace["tracks"]["eve"]]
    moved = [m for m in bubble["moves"] if m["to"][0] != m["from"][0]]
    assert moved[0]["t0"] == pytest.approx(walk[0]["t0"])
    for m in moved:
        step = next(w for w in walk if w["t0"] == pytest.approx(m["t0"]))
        assert m["to"][0] - m["from"][0] == pytest.approx(
            step["to"]["torso"][0] - step["from"]["torso"][0], abs=1e-3)
    # and it keeps its height
    assert all(m["to"][1] == pytest.approx(3.75, abs=0.03)
               for m in bubble["moves"])


def test_the_bubble_of_a_speaker_who_stands_still_does_not_move(tmp_path):
    bubble, xs = _bubble_x(_trace(tmp_path))
    assert max(xs) - min(xs) == pytest.approx(0.0, abs=1e-6)


# ── one figure wholly in front of another ────────────────────────────────

def _figure(depth):
    joints = ("lshoulder", "lelbow", "lwrist", "rshoulder", "relbow",
              "rwrist", "torso", "neck", "lhip", "rhip", "lknee", "rknee",
              "lankle", "rankle")
    dots = {j: Dot() for j in joints}
    lines = {("lshoulder", "lelbow"): Line(), ("lelbow", "lwrist"): Line(),
             ("rshoulder", "relbow"): Line(), ("relbow", "rwrist"): Line(),
             ("lhip", "lknee"): Line(), ("neck", "torso"): Line()}
    return SimpleNamespace(dots=dots, lines=lines, group=VGroup(),
                           depth=depth, facing=1)


def _layers(fig, worn):
    W.layer_figure(fig, worn)
    return [m.z_index for m in list(fig.lines.values())
            + list(fig.dots.values()) + [w[2] for w in worn]]


def _dressed(depth):
    fig = _figure(depth)
    worn = [("sleeves", "l", W.band_mob("s.l", "sleeves", part="l"), 0),
            ("sleeves", "r", W.band_mob("s.r", "sleeves", part="r"), 0)]
    return _layers(fig, worn)


def test_a_figure_at_a_greater_depth_is_wholly_in_front():
    """A dressed figure's layers spread a little either side of its
    depth (far arm under, near sleeve over).  Two dressed figures at the
    SAME depth therefore interleave where they overlap: an arm of one
    over the other's body, the rest of it under.  A figure that crosses
    another is given a depth of its own (``fade_in``'s or the cast's
    ``depth``; a positive one puts it in front), and then every layer of
    it is on one side."""
    back, front = _dressed(0.0), _dressed(0.5)
    assert max(back) < min(front)
    # the spread that makes equal depths interleave
    assert min(back) < 0.0 < max(back)
    assert max(back) - min(back) < 0.5


def test_a_characters_positive_depth_is_stacking_order_and_not_clamped():
    import pam_player
    cfg = pam_player._DepthConfig()
    # a character fading in (foreground=True)
    assert cfg.resolve(0.5, False, "eve", foreground=True) == (0.5, False, 1.0)
    assert cfg.resolve(-2, False, "eve", foreground=True) == (-2.0, False, 1.0)
    # with rescale it is still not supported, and is clamped
    assert cfg.resolve(0.5, True, "eve", foreground=True)[0] == 0.0
    # and a prop's is clamped as it always was (projects/balak-balaam's
    # near walls ask for depth 1 and are drawn at 0)
    assert cfg.resolve(1, False, "near_wall_1")[0] == 0.0


def test_the_bubble_stops_at_the_edge_of_the_frame(tmp_path):
    """She walks to the right edge of the stage; the bubble follows as
    far as it fits, and no farther."""
    trace = _trace(tmp_path, {"action": "walk_to", "who": "eve", "x": 6.0,
                              "frames": 20, "at": 10})
    bubble, xs = _bubble_x(trace)
    right = trace["camera_initial"]["center"][0] \
        + trace["camera_initial"]["width"] / 2
    assert xs[-1] + bubble["w"] / 2 <= right - 0.05
    assert xs[-1] - xs[0] < 10.0 - 1.0          # less than she walked
    assert xs[-1] > xs[0] + 3.0                 # but it did follow


def test_a_face_goes_with_its_figures_depth():
    from pam.actions import face_z
    assert face_z(SimpleNamespace(depth=0.0)) is None      # as before
    assert 0.5 < face_z(SimpleNamespace(depth=0.5)) < 0.5 + 0.0091
    assert -2.0 < face_z(SimpleNamespace(depth=-2.0)) < -2.0 + 0.0091
