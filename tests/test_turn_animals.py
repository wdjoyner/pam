"""
``turn`` on an animal (Dec 2026).

``turn`` used to assume a person (``fig._bp``) and stopped the render
with an AttributeError when it named a donkey.  Now an animal is turned
round the way the ``body`` step's ``facing`` turns it (to the side its
pose names, or its ``facing``), and ``pam-validate`` reports a ``turn``
on a figure that cannot turn round as an error: one whose rig can
neither walk nor take a ``body`` step (the old side-view dog and cat,
a clam, the Governor).
A person's ``turn`` is unchanged (the golden traces check that).

    python -m pytest tests/test_turn_animals.py
"""
from __future__ import annotations

import sys

import pytest

import trace_tools as tt

sys.path.insert(0, str(tt.REPO))

from pam.actions import _turn_facing                       # noqa: E402
from pam.validate import validate_actions                  # noqa: E402


def _cast(*steps):
    chars = {"bob": {"figure_type": "human", "offset": [-3, 0, 0]},
             "jenny": {"figure_type": "quadruped", "build": "donkey",
                       "scale": 0.3, "offset": [2.0, -1.95, 0],
                       "facing": "right"},
             "rex": {"figure_type": "dog", "offset": [-0.5, -1.95, 0]},
             "clam": {"figure_type": "clam", "offset": [4.5, -2.6, 0]}}
    return [{"action": "cast", "characters": chars},
            *({"action": "fade_in", "who": w} for w in chars), *steps]


def _errors(actions):
    return [f.message for f in validate_actions(actions).findings
            if f.level == "error"]


def test_which_way_a_turn_faces_an_animal():
    assert _turn_facing({"pose": "dog_standing_left"}) == "left"
    assert _turn_facing({"pose": "lside"}) == "left"
    assert _turn_facing({"pose": "dog_standing"}) == "right"
    assert _turn_facing({"pose": "dog_standing_left",
                         "facing": "right"}) == "right"
    assert _turn_facing({}) == "right"


def test_turn_validates_for_people_and_quadrupeds_but_not_a_clam():
    ok = _cast({"action": "turn", "who": "bob", "pose": "lside"},
               {"action": "turn", "who": "jenny",
                "pose": "dog_standing_left"})
    assert not [m for m in _errors(ok) if "turn" in m]
    for who in ("clam", "rex"):
        bad = _errors(_cast({"action": "turn", "who": who,
                             "pose": "lside"}))
        assert any("turn" in m and who in m for m in bad), (who, bad)


def test_a_donkey_turns_round_and_an_old_dog_is_skipped(tmp_path):
    T, log = tt.trace_actions(_cast(
        {"action": "wait", "frames": 4},
        {"action": "turn", "who": "jenny", "pose": "dog_standing_left",
         "frames": 2},
        {"action": "wait", "frames": 4},
        {"action": "turn", "who": "rex", "pose": "lside"},
        {"action": "wait", "frames": 4}), tmp_path)
    assert "Traceback" not in log
    import trace_replay as tr
    r = tr.Replay(T)
    n = int(round(T["duration"] * 15))
    first, last = r.joints("jenny", 1), r.joints("jenny", n - 1)
    # her head goes from the right of her tail to the left of it
    assert first["head"][0] > first["tail"][0]
    assert last["head"][0] < last["tail"][0]
    # a figure that cannot turn round is skipped, not a crash
    assert "'rex' cannot turn round; skipping" in log
