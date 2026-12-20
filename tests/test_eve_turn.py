"""Milestone 10c: the turn test of the plan (pam-milestone-10.tex,
Section 6: "a synthetic turn in both directions with a marked cuff and
a lettered mark"), on the meshes of Eve's arm study.

library/blender/eve/build_eve.py builds the study through the 10b
importer: frames 1 to 4 face right (elbow at 0, 45, 90, 120 degrees),
5 to 8 face left, 9 and 10 face right again, 11 and 12 show nothing,
13 and 14 face right at Eve's scale.  So the figure turns right to left
on frame 5 and left to right on frame 9.  tests/blender_eve_turn_probe.py
reads the saved file; this test holds it to:

  * one variant shown at a time, the one the figure faces, its
    armature and both its meshes together, the other variant's three
    objects hidden (hiding an armature does not hide its meshes; 2.6);
  * the near and far sleeves exchanged by the turn: facing right the
    sleeve is MAT_SLEEVE_NEAR and lies toward the camera, facing left
    MAT_SLEEVE_FAR and away from it;
  * the marked cuff: the MAT_CUFF faces sit on the forearm of the
    variant shown, between 0.70 and 0.875 of the way from the elbow to
    the right wrist, on the bone's axis, in both facings, at every bend
    and at Eve's scale;
  * the lettered mark: three vertices on the cuff making the corner of
    a letter L, on the side toward the camera.  In both facings each is
    the first surface the camera sees, its normal points at the camera,
    and the letter has the same handedness on the screen.  A left
    variant made by negating x alone would show it mirrored;
  * frames read out of order (direct seeks) equal to the frames read in
    order.

Needs Blender: the bpy module, or a blender program on PATH, or BLENDER.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "library" / "blender" / "eve" / "build_eve.py"
PROBE = ROOT / "tests" / "blender_eve_turn_probe.py"
MATERIALS = {"MAT_SKIN": 10, "MAT_SLEEVE_NEAR": 20, "MAT_SLEEVE_FAR": 21,
             "MAT_CUFF": 22}                    # 2.8 of the plan

RIGHT = (1, 2, 3, 4, 9, 10, 13, 14)
LEFT = (5, 6, 7, 8)
NONE = (11, 12)
SEEKS = (5, 9, 4, 13, 8)


def _run(script, *args):
    if importlib.util.find_spec("bpy") is not None:
        return [sys.executable, str(script), "--", *map(str, args)]
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        return [blender, "--background", "--factory-startup",
                "--python-exit-code", "1", "--python", str(script), "--",
                *map(str, args)]
    return None


def _call(cmd):
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    if _run(BUILD) is None:
        pytest.skip("Blender is not available (no bpy module, no blender "
                    "program on PATH, BLENDER not set)")
    tmp = tmp_path_factory.mktemp("eve_turn")
    _call(_run(BUILD, tmp, "--look", "paint"))
    blend, out = tmp / "paint" / "eve.blend", tmp / "turn.json"
    frames = [*range(1, 15), *SEEKS]
    _call(_run(PROBE, blend, out, ",".join(map(str, frames))))
    return json.loads(out.read_text())["frames"]


def _shown(row):
    return [side for side, v in row["variants"].items()
            if not v["hidden"][0]]


def test_one_variant_and_its_meshes(rows):
    for row in rows:
        f = row["frame"]
        want = ["right"] if f in RIGHT else ["left"] if f in LEFT else []
        assert _shown(row) == want, f
        for side, v in row["variants"].items():
            # the armature and its two meshes, in renders and viewports
            assert len(v["hidden"]) == 3, (f, side)
            assert len(set(v["hidden"])) == 1, (f, side, v["hidden"])
            assert v["hidden_viewport"] == v["hidden"], (f, side)
    order = [_shown(r) for r in rows[:14]]
    assert order[3] == ["right"] and order[4] == ["left"]      # right to left
    assert order[7] == ["left"] and order[8] == ["right"]      # and back


def test_near_and_far_sleeves_exchange(rows):
    for row in rows:
        for side in _shown(row):
            v = row["variants"][side]
            near = side == "right"          # her right arm, facing right
            assert v["skin_pass"] == [MATERIALS["MAT_SKIN"]]
            assert v["sleeve_pass"] == [
                MATERIALS["MAT_SLEEVE_NEAR" if near else "MAT_SLEEVE_FAR"],
                MATERIALS["MAT_CUFF"]], (row["frame"], side)
            assert (v["depth"] < 0) == near and abs(v["depth"]) > 1e-3, \
                (row["frame"], side, v["depth"])


def test_marked_cuff_stays_on_the_right_forearm(rows):
    for row in rows:
        for side in _shown(row):
            v = row["variants"][side]
            assert 0.70 < v["cuff_t"] < 0.875, (row["frame"], side, v["cuff_t"])
            assert v["cuff_off"] < 0.02, (row["frame"], side, v["cuff_off"])


def test_lettered_mark_reads_the_same_in_both_facings(rows):
    hand = {}
    for row in rows:
        for side in _shown(row):
            v = row["variants"][side]
            where = (row["frame"], side)
            assert all(v["mark_first"].values()), (where, v["mark_first"])
            assert all(n < -0.3 for n in v["mark_normal_y"].values()), \
                (where, v["mark_normal_y"])
            assert abs(v["mark_handedness"]) > 0.5, (where, v["mark_handedness"])
            hand.setdefault(side, set()).add(v["mark_handedness"] > 0)
    assert set(hand) == {"right", "left"}
    assert hand["right"] == hand["left"] and len(hand["right"]) == 1, hand


def test_direct_seeks_equal_playback(rows):
    played = {r["frame"]: r for r in rows[:14]}

    def close(a, b):
        if isinstance(a, dict):
            return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
        if isinstance(a, list):
            return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
        if isinstance(a, float):
            return abs(a - b) < 1e-6
        return a == b

    for row in rows[14:]:
        assert close(row, played[row["frame"]]), row["frame"]
