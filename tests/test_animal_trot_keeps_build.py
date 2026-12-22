"""
An animal keeps its own build while it trots (Dec 2026, issue #92).

A quadruped of a build (a donkey, a sheepdog) is the plain dog's
skeleton drawn through ``_apply_scale``: the build's proportions, its
size, its 2.5D depth scale.  ``trot_to`` as a step of its own drew its
keyframes that way.  A ``trot_to`` inside a ``parallel`` block, timed
or not, placed the raw trot pose instead, so the animal was drawn as
the plain dog, full size, from its first such trot until it was next
posed: Shepard in Abraham and Isaac Scenes 3 and 6 was half as long
again as himself for most of Scene 3.

Here a sheepdog and a donkey each trot three ways (a step of its own,
a timed block, an untimed ``parallel`` block), and the length of the
body (``spine_front`` to ``spine_rear``) must be the same on every
frame they are on stage.

    python -m pytest tests/test_animal_trot_keeps_build.py
"""
import math

import pytest

import trace_tools as tt
from trace_replay import Replay

ANIMALS = {"shepard": {"figure_type": "quadruped", "build": "sheepdog",
                       "scale": 0.55, "offset": [4.0, -1.95, 0],
                       "facing": "left"},
           "jenny": {"figure_type": "quadruped", "build": "donkey",
                     "scale": 0.3, "offset": [-4.0, -1.95, 0],
                     "facing": "right"}}
WAYS = {
    "a step of its own": lambda who, x: [
        {"action": "trot_to", "who": who, "x": x}],
    "a timed block": lambda who, x: [
        {"action": "parallel", "frames": 18, "do": [
            {"action": "trot_to", "who": who, "x": x, "at": 0,
             "frames": 18}]}],
    "an untimed parallel block": lambda who, x: [
        {"action": "parallel", "do": [
            {"action": "trot_to", "who": who, "x": x}]}],
}


def _body(joints):
    return math.dist(joints["spine_front"], joints["spine_rear"])


@pytest.mark.parametrize("way", WAYS)
def test_a_trot_keeps_the_animals_build(way, tmp_path):
    steps = [{"action": "cast", "characters": ANIMALS},
             *({"action": "fade_in", "who": w, "rt": 0.2} for w in ANIMALS),
             {"action": "wait", "frames": 3},
             *WAYS[way]("shepard", 2.5), *WAYS[way]("jenny", -2.5),
             {"action": "wait", "frames": 3}]
    trace, _ = tt.trace_actions(steps, tmp_path)
    r = Replay(trace)
    for who in ANIMALS:
        seen = [(f, r.joints(who, f)) for f in range(r.frames)
                if r.figure_opacity(who, f) > 0.01]
        assert len(seen) > 20
        first = _body(seen[0][1])
        # it did trot: it ends well away from where it began
        assert abs(seen[-1][1]["spine_mid"][0]
                   - seen[0][1]["spine_mid"][0]) > 1.0, (way, who)
        for f, joints in seen:
            assert _body(joints) == pytest.approx(first, rel=0.01), \
                (way, who, f)
    # and the two builds are not the same animal
    assert _body(Replay(trace).joints("jenny", r.frames - 1)) != \
        pytest.approx(_body(r.joints("shepard", r.frames - 1)), rel=0.05)
