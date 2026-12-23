"""
One line's speech bubble placed by itself (Milestone 11a).

``say`` takes an optional ``"bubble_offset": [dx, dy]``, in stage units:
the bubble is drawn where it would have been, moved by that much, for
that one line.  It was added for the donkey of *Balak and Balaam* Scene
1, whose bubble sat on her head and the taxi meter (pam #110).  A scene's
``say`` block in a cue file can give it to one named line of a
character: ``"say": {"donkey": {"side": "right", "lines": {"Watch your
feet.": {"bubble_offset": [-0.92, 1.23]}}}}``.

    python -m pytest tests/test_bubble_offset.py
"""
import json

import pytest

import trace_tools as tt
from trace_replay import Replay

CAST = {"jenny": {"figure_type": "quadruped", "build": "donkey",
                  "scale": 0.3, "offset": [-3.0, -1.95, 0],
                  "facing": "right"},
        "bob": {"pose": "standing_front", "scale": 0.5,
                "offset": [3.0, 0, 0]}}


def _said(tmp_path, steps):
    trace, _ = tt.trace_actions(
        [{"action": "cast", "characters": CAST},
         {"action": "fade_in", "who": "jenny", "rt": 0.2},
         {"action": "fade_in", "who": "bob", "rt": 0.2},
         *steps, {"action": "wait", "frames": 3}], tmp_path)
    return trace, Replay(trace)


def _where(trace, r, text):
    """The bubble of a line and where its box starts: its left edge and
    its middle height.  A bubble on the speaker's right starts a fixed
    step from the head, whatever the width of its text."""
    b = next(b for b in trace["bubbles"] if b["text"] == text)
    return b, (b["initial"][0] - b["w"] / 2, b["initial"][1])


@pytest.mark.parametrize("who", ["jenny", "bob"])
def test_a_line_is_moved_by_its_offset_and_the_next_is_not(who, tmp_path):
    """The same line three times: as usual, moved, as usual again.  The
    moved bubble is [dx, dy] from the others (to the four decimals a
    trace keeps), the same height, and the key does not carry over to
    the line after it."""
    say = {"action": "say", "who": who, "side": "right", "hold": 0.3}
    trace, r = _said(tmp_path, [
        dict(say, text="One."),
        dict(say, text="Two.", bubble_offset=[-0.6, 0.9]),
        dict(say, text="Six.")])
    (b1, p1), (b2, p2), (b3, p3) = (_where(trace, r, t)
                                    for t in ("One.", "Two.", "Six."))
    assert p3 == pytest.approx(p1, abs=3e-4)
    assert p2[0] - p1[0] == pytest.approx(-0.6, abs=3e-4)
    assert p2[1] - p1[1] == pytest.approx(0.9, abs=3e-4)
    assert b2["h"] == pytest.approx(b1["h"], abs=0.03)


def test_a_timed_line_is_moved_too(tmp_path):
    """A ``say`` with ``frames`` in a timed block takes the key as well."""
    def block(text, **more):
        return {"action": "parallel", "frames": 12, "do": [
            dict({"action": "say", "who": "jenny", "text": text,
                  "side": "right", "at": 0, "frames": 12,
                  "frames_in": 2, "frames_out": 2}, **more)]}
    trace, r = _said(tmp_path, [block("One."),
                                block("Two.", bubble_offset=[0.0, 0.55])])
    (_, p1), (_, p2) = (_where(trace, r, t) for t in ("One.", "Two."))
    assert p2[0] == pytest.approx(p1[0], abs=3e-4)
    assert p2[1] - p1[1] == pytest.approx(0.55, abs=3e-4)


def test_a_moved_bubble_stays_on_the_stage(tmp_path):
    """An offset that would carry the bubble past the edge of the stage
    stops there, as an unmoved bubble does."""
    trace, r = _said(tmp_path, [
        {"action": "say", "who": "bob", "text": "Far.", "side": "right",
         "hold": 0.3, "bubble_offset": [30.0, 0.0]}])
    b, p = _where(trace, r, "Far.")
    assert p[0] + b["w"] == pytest.approx(7.1 - 0.3, abs=3e-4)


def test_a_bad_offset_is_reported_and_ignored(tmp_path, capsys):
    from pam import validate
    steps = [{"action": "cast", "characters": CAST},
             {"action": "fade_in", "who": "bob", "rt": 0.2},
             {"action": "say", "who": "bob", "text": "Hm.",
              "bubble_offset": "up a bit"}]
    report = validate.validate_actions(steps)
    assert any(i.code == "bad-key" and "bubble_offset" in i.message
               for i in report.findings)
    good = validate.validate_actions(
        steps[:2] + [dict(steps[2], bubble_offset=[0, 0.4])])
    assert not any("bubble_offset" in i.message for i in good.findings)


def test_the_donkeys_four_lines_are_placed_in_scene_1():
    """The cue file places each of her lines in Balak and Balaam Scene 1
    and the compiled scene carries it; no other line in the film has the
    key."""
    cues = json.loads((tt.REPO / "projects" / "balak-balaam" / "cues"
                       / "animation_cues.json").read_text())
    lines = cues["scenes"]["scene1"]["say"]["donkey"]["lines"]
    assert len(lines) == 4

    def says(node):
        if isinstance(node, dict):
            if node.get("action") == "say":
                yield node
            for v in node.values():
                yield from says(v)
        elif isinstance(node, list):
            for v in node:
                yield from says(v)

    for n in range(1, 7):
        scene = json.loads((tt.REPO / "projects" / "balak-balaam"
                            / f"scene{n}.json").read_text())
        placed = {s["text"]: s["bubble_offset"] for s in says(scene)
                  if "bubble_offset" in s}
        if n == 1:
            assert placed == {t: k["bubble_offset"]
                              for t, k in lines.items()}
            assert all(s["who"] == "donkey" and "lines" not in s
                       for s in says(scene) if "bubble_offset" in s)
        else:
            assert placed == {}


def test_a_line_named_in_the_cues_that_nobody_says_is_reported(tmp_path):
    """Compiling reports a ``lines`` entry that matches no uncued line
    of that character in the scene (a typo, a line since rewritten), and
    says nothing about the four that match."""
    import shutil
    import subprocess
    import sys

    def compiled(project):
        return subprocess.run(
            [sys.executable, str(tt.REPO / "fountain2pam.py"), "--project",
             str(project), "--check"], capture_output=True, text=True,
            cwd=tt.REPO)

    good = compiled(tt.REPO / "projects" / "balak-balaam")
    assert "no uncued line" not in good.stderr + good.stdout
    copy = tmp_path / "balak-balaam"
    shutil.copytree(tt.REPO / "projects" / "balak-balaam", copy)
    path = copy / "cues" / "animation_cues.json"
    cues = json.loads(path.read_text())
    lines = cues["scenes"]["scene1"]["say"]["donkey"]["lines"]
    lines["Watch your foot."] = lines.pop("Watch your feet.")
    path.write_text(json.dumps(cues, indent=1))
    bad = compiled(copy)
    assert "say.donkey.lines: no uncued line of donkey" in bad.stderr
    assert "Watch your foot." in bad.stderr
