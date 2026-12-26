"""10g. Exercise timed profile walks through the actual player and recorder."""

import math

import pytest
import trace_tools
from pam.timeline import describe
from trace_replay import Replay


def test_duration_required():
    assert describe(dict(action="walk_to", who="a", x=3, gait="natural"))["problems"]


@pytest.mark.parametrize(
    "scale,anchor,direction",
    [(0.799, "lankle", 1), (0.85, "torso", 1), (0.799, "lankle", -1)],
)
def test_walk(tmp_path, scale, anchor, direction):
    steps = [
        dict(
            action="cast",
            characters={
                "a": dict(
                    pose="standing_side" if direction > 0 else "standing_side_left",
                    offset=[-3.7 * direction, 0, 0],
                    scale=dict(sx=scale, sy=scale, anchor=anchor),
                )
            },
        ),
        dict(action="fade_in", who="a", rt=0.2),
        dict(
            action="parallel",
            id="cross",
            frames=97,
            do=[
                dict(
                    action="walk_to",
                    who="a",
                    x=3.7 * direction,
                    frames=97,
                    at=0,
                    gait="natural",
                )
            ],
        ),
        dict(action="wait", frames=2),
    ]
    trace, _ = trace_tools.trace_actions(steps, tmp_path)
    block = next(b for b in trace["blocks"] if b["id"] == "cross")
    assert block["f1"] - block["f0"] == 97
    replay = Replay(trace)
    poses = [replay.joints("a", f) for f in range(block["f0"], block["f1"] + 1)]
    floor = poses[0]["rankle"][1]
    for joint, pos in poses[0].items():
        assert poses[-1][joint] == pytest.approx(
            (pos[0] + 7.4 * direction, pos[1]), abs=0.0002
        )
    support = []
    for before, after in zip(poses, poses[1:]):
        planted = []
        for side in "lr":
            a = side + "ankle"
            assert after[a][1] >= floor - 0.0002
            if (
                abs(after[a][1] - floor) < 0.0002
                and math.dist(before[a], after[a]) < 0.0002
            ):
                planted.append(side)
        assert planted
        if not support or support[-1] != planted[0]:
            support.append(planted[0])
    assert support == list("lrlrlrl")
    # At each double support, the arm on the leading side trails.
    for pose in poses[1:-1]:
        if all(abs(pose[s + "ankle"][1] - floor) < 0.0002 for s in "lr"):

            def spread(joint, pivot):
                return sum(
                    sign * (pose[s + joint][0] - pose[s + pivot][0])
                    for sign, s in [(1, "r"), (-1, "l")]
                )

            assert spread("ankle", "hip") * spread("elbow", "shoulder") < 0
    for side in "lr":
        for p, q in [
            ("hip", "knee"),
            ("knee", "ankle"),
            ("shoulder", "elbow"),
            ("elbow", "wrist"),
        ]:
            sizes = [math.dist(d[side + p], d[side + q]) for d in poses]
            assert max(sizes) - min(sizes) < 0.0004
        angles = [
            math.degrees(
                math.atan2(
                    d[side + "ankle"][0] - d[side + "hip"][0],
                    d[side + "hip"][1] - floor,
                )
            )
            for d in poses
            if abs(d[side + "ankle"][1] - floor) < 0.0002
        ]
        assert -23 < min(angles) < -16 and 16 < max(angles) < 23


def test_a_macro_passes_its_walk_the_gait():
    """mount, pick_up, place, give and sit_on ask for planted steps by
    their own "gait"; without it their walk is the ordinary one."""
    from pam import macros

    class Near(macros.Stage):
        """bob stands 2 units left of jenny's saddle."""

        def fig(self, who):
            return dict(x=0.0, ground=0.0, leg=1.0, scale=1.0, arm=0.7,
                        facing=1, joints={})

        def fig_socket(self, who, name):
            return (2.0, 1.0)

        def posed(self, who, pose, **kw):
            return dict(lhip=(0.0, 1.0), rhip=(0.0, 1.0))

    step = {"action": "mount", "who": "bob", "on": "jenny"}
    for extra, gait in (({}, None), ({"gait": "natural"}, "natural")):
        block, problems, _ = macros.expand({**step, **extra}, Near())
        assert problems == []
        walk = [s for s in block["do"] if s["action"] == "walk_to"]
        assert len(walk) == 1 and walk[0].get("gait") == gait
        assert not [s for s in block["do"]
                    if s["action"] != "walk_to" and "gait" in s]
    _, problems, _ = macros.expand({**step, "gait": "gallop"}, Near())
    assert problems == ["'gait' must be \"natural\" for 'mount', "
                        "got 'gallop'"]
    # a macro that walks to nothing still refuses the key
    _, problems, _ = macros.expand(
        {"action": "read", "who": "bob", "prop": "book", "gait": "natural"})
    assert "'read' does not use 'gait'" in problems
