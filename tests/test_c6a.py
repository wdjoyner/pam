"""Phase C6a of pam-characters-wardrobe-props_plan.tex: the video-meeting
grid (pam/panels.py, pam/grid_camera.py), the effects inside a window,
and test film 3 (projects/quarantine-dogs) staged on it.

Without a renderer: the grid's geometry (tiles, a join's pop, a new
layout's glide, speaker view, a window's own camera, where a point of
the stage falls on the frame), its states (video, muted, captions, the
banner, a word), a lens bubble, the furniture, what the steps write and
what they refuse, the validator, the timeline.  Traced with the frame
probe: the gallery clip and the film, held to the replay window by
window; a riding prop on a curved path.  In Blender: a scene per
window composited into the grid, held to the replay to 0.002 (tiles,
cameras, the lens) and 0.005 (a figure on the screen through its
window).

    python -m pytest -k c6a                    # about half an hour
    python -m pytest -k "c6a and not film"     # about five minutes
"""
import copy
import json
import math
import shutil
import subprocess
import sys

import pytest

import trace_tools as tt

pytest.importorskip("manim")

import trace_replay as tr                              # noqa: E402
import trace2blender as t2b                            # noqa: E402
from pam import panels as P                            # noqa: E402
from pam import timeline                               # noqa: E402
from pam.validate import validate_actions, ERROR, WARNING   # noqa: E402

GALLERY = tt.REPO / "galleries" / "staging" / "meeting_grid.json"
PROJECT = tt.REPO / "projects" / "quarantine-dogs"
FW, FH = P.FRAME_W, P.FRAME_H


def _grid(**extra):
    spec = {"windows": {
        "a": {"label": "Payroll", "strip": [0, 9],
              "camera": {"x": 4.5, "y": -1.0, "width": 6.0}},
        "b": {"label": "Receiving", "strip": [9, 18]},
        "c": {"label": "Security", "strip": [18, 27]},
        "d": {"label": "CEO", "name": "Mr. Mio", "strip": [27, 36],
              "video": False}}}
    spec.update(extra)
    return P.new_grid(spec, 0)


# ── without a renderer: the geometry ─────────────────────────────────────

@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 9])
def test_tiles_are_16_to_9_inside_the_frame_and_apart(n):
    tiles = P.slots(n)
    assert len(tiles) == n
    for cx, cy, w, h in tiles:
        assert w / h == pytest.approx(16 / 9)
        assert abs(cx) + w / 2 <= FW / 2 - 0.13
        assert abs(cy) + h / 2 <= FH / 2 - 0.13
    for i, a in enumerate(tiles):
        for b in tiles[i + 1:]:
            apart_x = abs(a[0] - b[0]) - (a[2] + b[2]) / 2
            apart_y = abs(a[1] - b[1]) - (a[3] + b[3]) / 2
            assert max(apart_x, apart_y) >= 0.13
    if n == 1:
        assert tiles[0][3] > 7.5              # alone: it fills the frame
    if n == 3:
        assert tiles[2][0] == pytest.approx(0.0)    # centered below


def test_nothing_shows_until_a_window_joins():
    G = _grid()
    assert not P.is_open(G, 50) and P.viewports(G, 50) == []
    assert P.chrome(G, 50) == []
    P.join(G, "a", 60)
    assert not P.is_open(G, 59) and P.is_open(G, 60)
    assert P.shown(G, 60) == ["a"]
    assert [e["event"] for e in G["events"]] == ["grid_opened",
                                                 "window_joined"]


def test_a_window_pops_in_and_the_others_glide():
    G = _grid()
    P.join(G, "a", 10, frames=0)
    alone = P.tile(G, "a", 20)
    assert alone == P.slots(1)[0]
    P.join(G, "b", 30)                        # 4 frames
    two = P.slots(2)
    # the newcomer grows about its own tile's center
    for f in (30, 31, 32, 33):
        t = P.tile(G, "b", f)
        assert t[:2] == pytest.approx(two[1][:2])
        assert P.POP_FROM * two[1][2] - 1e-9 <= t[2] < two[1][2]
    assert P.tile(G, "b", 30)[2] == pytest.approx(P.POP_FROM * two[1][2])
    assert P.tile(G, "b", 34) == pytest.approx(two[1])
    # the one that was there glides from its old tile to its new one
    assert P.tile(G, "a", 30) == pytest.approx(alone)
    mid = P.tile(G, "a", 32)
    assert two[0][2] < mid[2] < alone[2] and two[0][0] < mid[0] < 0
    assert P.tile(G, "a", 34) == pytest.approx(two[0])
    # a window that has not joined has no tile
    assert P.tile(G, "c", 40) is None


def test_a_layout_begun_before_the_last_one_settled_starts_from_there():
    G = _grid()
    P.join(G, "a", 0, frames=0)
    P.join(G, "b", 10, frames=6)
    mid = P.tile(G, "a", 13)
    P.join(G, "c", 13, frames=6)
    assert P.tile(G, "a", 13) == pytest.approx(mid)
    assert P.tile(G, "a", 19) == pytest.approx(P.slots(3)[0])


def test_speaker_view_and_back():
    G = _grid()
    for k, w in enumerate("abc"):
        P.join(G, w, k, frames=0)
    P.show(G, ["c"], 50, frames=0)            # a cut
    assert P.shown(G, 49) == ["a", "b", "c"]
    assert P.shown(G, 50) == ["c"]
    assert P.tile(G, "c", 50) == P.slots(1)[0]
    P.show(G, "all", 80)                      # 6 frames
    assert P.shown(G, 80) == ["a", "b", "c"]
    assert P.tile(G, "c", 86) == pytest.approx(P.slots(3)[2])
    # a window asked for before it joined shows as soon as it does
    G = _grid()
    P.join(G, "a", 0, frames=0)
    P.show(G, ["b"], 5, frames=0)
    assert P.shown(G, 6) == ["a"]
    P.join(G, "b", 10, frames=0)
    assert P.shown(G, 10) == ["b"]


def test_leaving_and_closing():
    G = _grid()
    P.join(G, "a", 0, frames=0)
    P.join(G, "b", 1, frames=0)
    P.leave(G, "b", 20)
    assert P.shown(G, 20) == ["a"]
    assert P.tile(G, "a", 26) == P.slots(1)[0]
    P.close(G, 40)
    assert not P.is_open(G, 40) and P.viewports(G, 41) == []
    P.reopen(G, 50)
    assert P.shown(G, 50) == ["a"]
    P.leave(G, "a", 60)
    assert not P.is_open(G, 60)               # the last one out


def test_a_window_s_own_camera_and_where_the_stage_falls():
    G = _grid()
    P.join(G, "a", 0, frames=0)
    assert P.camera(G, "a", 5) == [4.5, -1.0, 6.0]
    assert P.camera(G, "b", 5) == [13.5, 0.0, 9.0]    # its whole strip
    t = P.tile(G, "a", 5)
    m = t[2] / 6.0
    assert P.magnification(G, "a", 5) == pytest.approx(m)
    # the camera's center is the tile's center; a point half a camera
    # width to the right is on the tile's right edge
    assert P.to_screen(G, "a", 5, (4.5, -1.0)) == ([t[0], t[1]], True)
    xy, inside = P.to_screen(G, "a", 5, (7.5, -1.0))
    assert xy[0] == pytest.approx(t[0] + t[2] / 2) and inside
    assert P.to_screen(G, "a", 5, (7.6, -1.0))[1] is False
    assert P.to_screen(G, "b", 5, (10, 0)) is None    # not shown
    # a move, eased; and a cut
    P.move_camera(G, "a", 10, {"x": 5.5, "width": 3.0}, frames=8)
    assert P.camera(G, "a", 10) == [4.5, -1.0, 6.0]
    x, y, w = P.camera(G, "a", 14)
    assert (x, y, w) == pytest.approx((5.0, -1.0, 4.5))
    assert P.camera(G, "a", 18) == [5.5, -1.0, 3.0]
    P.move_camera(G, "a", 30, {"x": 4.5, "width": 6.0})
    assert P.camera(G, "a", 29.99) == [5.5, -1.0, 3.0]
    assert P.camera(G, "a", 30) == [4.5, -1.0, 6.0]
    assert P.camera_box(G, "a", 30) == pytest.approx(
        [1.5, -1.0 - 3.375 / 2, 7.5, -1.0 + 3.375 / 2])
    assert P.bubble_bounds(G, "a", 30) == pytest.approx(
        (1.5, 7.5, -1.0 + 3.375 / 2))


def test_members_are_who_stands_in_the_strip():
    G = _grid()
    assert [P.member_of(G, x) for x in (-1, 0, 8.99, 9, 20, 36)] == [
        None, "a", "a", "b", "c", None]


def test_video_muted_captions_words_and_the_banner():
    G = _grid()
    for k, w in enumerate("abcd"):
        P.join(G, w, k, frames=0)
    assert [v["video"] for v in P.viewports(G, 10)] == [True, True, True,
                                                        False]
    panel = [i for i in P.window_chrome(G, "d", 10)
             if i["part"] in ("panel", "name")]
    assert panel[0]["fill"] == G["off_color"]
    assert panel[1]["text"] == "Mr. Mio"
    P.set_video(G, "d", 20, True)
    assert not [i for i in P.window_chrome(G, "d", 20)
                if i["part"] == "panel"]
    assert P.video(G, "d", 19) is False and P.video(G, "d", 20) is True
    # the label, and the muted mark that makes room for itself in it
    lab = {i["part"]: i for i in P.window_chrome(G, "a", 20)}
    assert lab["label"]["text"] == "Payroll" and "mic" not in lab
    P.apply_step(G, {"action": "grid", "mute_all": True, "but": "d"}, 30)
    assert [P.muted(G, w, 30) for w in "abcd"] == [True, True, True, False]
    lab2 = {i["part"]: i for i in P.window_chrome(G, "a", 30)}
    assert {"mic", "mic_stand", "mic_slash"} <= set(lab2)
    assert lab2["label_box"]["box"][2] == pytest.approx(
        lab["label_box"]["box"][2] + P.MUTED_W)
    assert lab2["label"]["at"][0] > lab["label"]["at"][0]
    # the label sits in the tile's lower left corner
    box = lab["label_box"]["box"]
    assert box[0] - box[2] / 2 == pytest.approx(-P.ASPECT / 2
                                                + P.LABEL_INSET)
    assert box[1] - box[3] / 2 == pytest.approx(-0.5 + P.LABEL_INSET)
    # a caption for its frames; one at a time
    P.caption(G, "d", 40, '"Can you see me?"', 20)
    assert P.caption_of(G, "d", 39) is None
    assert P.caption_of(G, "d", 40) == '"Can you see me?"'
    assert P.caption_of(G, "d", 60) is None
    P.caption(G, "d", 50, "second", 20)
    assert P.caption_of(G, "d", 55) == "second"
    # a word on a join
    P.sound(G, "b", 70, "BOOP!")
    assert [i["text"] for i in P.window_chrome(G, "b", 72)
            if i["part"] == "sound"] == ["BOOP!"]
    assert not [i for i in P.window_chrome(G, "b", 70 + P.SOUND_FRAMES)
                if i["part"] == "sound"]
    # the banner, until it is taken down; or for a while
    P.set_banner(G, 80, "The host has muted all participants.")
    assert P.banner(G, 79) is None and P.banner(G, 500)
    b = P.banner_chrome(G, 90)
    assert b[1]["text"].startswith("The host") and b[0]["box"][1] > 3.0
    assert b[0]["box"][2] < FW
    P.set_banner(G, 100, None)
    assert P.banner(G, 100) is None
    P.set_banner(G, 110, "Recording", frames=10)
    assert P.banner(G, 119) == "Recording" and P.banner(G, 120) is None


def test_furniture_moves_with_its_tile():
    G = _grid()
    P.join(G, "a", 0, frames=0)
    t = P.tile(G, "a", 5)
    items = [i for i in P.chrome(G, 5) if i["window"] == "a"]
    border = next(i for i in items if i["part"] == "border")
    assert border["box"] == pytest.approx(t)
    it = {"kind": "rect", "box": [0.1, -0.2, 0.5, 0.25]}
    assert P.place(it, [1.0, 2.0, 8.0, 4.5])["box"] == pytest.approx(
        [1.45, 1.1, 2.25, 1.125])


def test_a_bubble_on_the_lens():
    G = _grid()
    P.join(G, "a", 0, frames=0)
    t = P.tile(G, "a", 5)
    L = P.add_lens(G, "a", 10, {"x": 0.25, "y": -0.1, "radius": 0.2,
                                "zoom": 5, "on": {"who": "x",
                                                  "point": "tooth"}})
    assert P.lenses(G, 9) == [] and P.lenses(G, 10) == [L]
    v = P.lens_view(G, L, 10, (4.0, -1.0))
    assert v["center"] == pytest.approx([t[0] + 0.25 * t[2],
                                         t[1] - 0.1 * t[3]])
    assert v["radius"] == pytest.approx(0.2 * t[3])
    assert v["scale"] == pytest.approx(5 * t[2] / 6.0)
    assert v["tile"] == t
    views = P.viewports(G, 10, lambda L: (4.0, -1.0))
    assert [x["kind"] for x in views] == ["window", "lens"]
    assert views[1]["at"] == [4.0, -1.0]
    # a lens whose point cannot be found is not drawn
    assert [x["kind"] for x in P.viewports(G, 10, lambda L: None)] == [
        "window"]
    # its rim, cut off at the window's tile
    rim = [i for i in P.chrome(G, 10, lambda L: (4.0, -1.0))
           if i.get("lens")]
    assert [i["part"] for i in rim] == ["rim", "glint"]
    assert all(i["clip"] == t for i in rim)
    # brushed away over six frames, then taken off
    P.move_lens(G, "a", 20, {"x": -1.1, "y": 0.9}, frames=6)
    assert P.lens_view(G, L, 20, (4, -1))["center"] == pytest.approx(
        v["center"])
    assert P.lens_view(G, L, 26, (4, -1))["center"] == pytest.approx(
        [t[0] - 1.1 * t[2], t[1] + 0.9 * t[3]])
    P.remove_lens(G, "a", 30)
    assert P.lenses(G, 30) == []
    # no lens while the video is off
    P.add_lens(G, "a", 40, {"at": [4, -1]})
    P.set_video(G, "a", 45, False)
    assert [x["kind"] for x in P.viewports(G, 44)] == ["window", "lens"]
    assert [x["kind"] for x in P.viewports(G, 45)] == ["window"]


# ── without a renderer: the steps ────────────────────────────────────────

def test_how_long_a_step_takes():
    f = P.step_frames
    assert f({"action": "meeting_grid"}) == 0
    assert f({"action": "window", "id": "a", "join": True}) == 4
    assert f({"action": "window", "id": "a", "join": True,
              "frames": 0}) == 0
    assert f({"action": "window", "id": "a", "leave": True}) == 6
    assert f({"action": "window", "id": "a", "caption": "x"}) == 20
    assert f({"action": "window", "id": "a", "video": "off"}) == 0
    assert f({"action": "window", "id": "a", "camera": {"x": 1},
              "frames": 8}) == 8
    assert f({"action": "grid", "show": "all"}) == 6
    assert f({"action": "grid", "banner": "x"}) == 0


def test_what_a_grid_refuses():
    assert P.problems({"action": "meeting_grid"})
    assert P.problems({"windows": {"a": {"strip": [3, 1]}}})
    assert any("overlap" in m for m in P.problems(
        {"windows": {"a": {"strip": [0, 5]}, "b": {"strip": [4, 9]}}}))
    assert any("past its strip" in m for m in P.problems(
        {"windows": {"a": {"strip": [0, 5],
                           "camera": {"x": 1, "y": 0, "width": 4}}}}))
    assert P.problems({"windows": {"a": {"strip": [0, 5]}}}) == []
    G = _grid()
    bad = P.step_problems
    assert bad(None, {"action": "window", "id": "a", "join": True})
    assert bad(G, {"action": "window", "id": "zz", "join": True})
    assert bad(G, {"action": "window", "id": "a"})
    assert bad(G, {"action": "window", "id": "a", "video": "maybe"})
    assert bad(G, {"action": "window", "id": "a", "camera": {"z": 1}})
    assert bad(G, {"action": "window", "id": "a", "lens": 3})
    assert bad(G, {"action": "window", "id": "a",
                   "lens": {"on": {"who": "x"}}})
    assert bad(G, {"action": "window", "id": "a", "join": True,
                   "frames": -1})
    assert bad(G, {"action": "grid"})
    assert bad(G, {"action": "grid", "show": ["a", "zz"]})
    for ok in ({"action": "window", "id": "a", "join": True,
                "word": "BOOP!"},
               {"action": "window", "id": "a", "lens": None},
               {"action": "grid", "show": "a"},
               {"action": "grid", "banner": None}):
        assert bad(G, ok) == [], ok


def test_the_steps_write_the_block():
    G = _grid()
    f = 0
    for step in (
            {"action": "window", "id": "a", "join": True, "frames": 6},
            {"action": "window", "id": "b", "join": True, "word": "BOOP!"},
            {"action": "window", "id": "d", "join": True},
            {"action": "window", "id": "d", "caption": "hello",
             "frames": 12},
            {"action": "window", "id": "d", "video": "on", "muted": True},
            {"action": "window", "id": "a",
             "lens": {"x": 0.1, "at": [4, -1]}},
            {"action": "window", "id": "a", "lens": {"x": 0.9},
             "frames": 4},
            {"action": "window", "id": "a", "lens": None},
            {"action": "grid", "show": ["a", "d"], "frames": 0},
            {"action": "grid", "banner": "Hi", "hold": 5},
            {"action": "grid", "show": "all"},
            {"action": "grid", "close": True}):
        assert P.step_problems(G, step) == [], step
        f += 10
        assert P.apply_step(G, step, f) == P.step_frames(step)
    assert [L["shown"] for L in G["layouts"]] == [
        ["a"], ["a", "b"], ["a", "b", "d"], ["a", "d"], ["a", "b", "d"],
        []]
    assert G["sounds"][0]["text"] == "BOOP!"
    assert P.caption_of(G, "d", 45) == "hello"
    assert P.video(G, "d", 50) and P.muted(G, "d", 50)
    assert len(G["lenses"]) == 1 and G["lenses"][0]["f1"] == 80
    assert G["lenses"][0]["pos"]["moves"][0]["to"][0] == 0.9
    assert P.banner(G, 100) == "Hi" and P.banner(G, 105) is None
    assert not P.is_open(G, 120)
    # the block is plain data: a trace holds it as it is
    assert json.loads(json.dumps(G)) == G


def test_in_a_timed_block_and_on_the_frame_clock():
    d = timeline.describe
    assert d({"action": "window", "id": "a", "join": True}) | {} == {
        "kind": "grid", "frames": 4, "rounded": [], "problems": [],
        "action": "window"}
    assert d({"action": "grid", "show": "all", "frames": 0})["frames"] == 0
    block = {"action": "parallel", "do": [
        {"action": "grid", "banner": "x"},
        {"action": "window", "id": "a", "caption": "y", "frames": 9,
         "at": 3}]}
    assert timeline.is_timed_parallel(block)
    assert d(block)["frames"] == 12
    acts = [{"action": "meeting_grid", "windows": {}},
            {"action": "window", "id": "a", "join": True, "frames": 6}]
    assert timeline.uses_timeline(acts)
    # the steps keep their own "frames"
    assert timeline.expand(acts)[1] == acts[1]


# ── without a renderer: the validator ────────────────────────────────────

def _found(actions, level=ERROR):
    rep = validate_actions(copy.deepcopy(actions))
    return [f.code for f in rep.findings if f.level == level]


GRID = {"action": "meeting_grid", "windows": {
    "a": {"label": "A", "strip": [0, 9]},
    "b": {"label": "B", "strip": [9, 18]}}}


def test_the_gallery_validates():
    actions = json.loads(GALLERY.read_text())
    rep = validate_actions(actions)
    assert [f for f in rep.findings if f.level in (ERROR, WARNING)] == []


@pytest.mark.parametrize("steps, code", [
    ([{"action": "window", "id": "a", "join": True}], "bad-window"),
    ([GRID, {"action": "window", "id": "zz", "join": True}], "bad-window"),
    ([GRID, {"action": "window", "id": "a", "video": "dim"}],
     "bad-window"),
    ([GRID, {"action": "grid", "show": ["zz"]}], "bad-grid"),
    ([{"action": "meeting_grid", "windows": {
        "a": {"strip": [0, 9]}, "b": {"strip": [8, 18]}}}], "bad-grid"),
    ([GRID, {"action": "window", "id": "a", "join": True},
      {"action": "window", "id": "a",
       "lens": {"on": {"who": "nobody", "point": "head"}}}],
     "missing-reference"),
    ([GRID, {"action": "window", "id": "a", "join": True, "frames": 1.5}],
     "invalid-frames"),
])
def test_the_validator_on_grid_steps(steps, code):
    assert code in _found(steps)


@pytest.mark.parametrize("steps, code", [
    ([GRID, {"action": "window", "id": "a", "join": True},
      {"action": "window", "id": "a", "join": True}], "window-state"),
    ([GRID, {"action": "window", "id": "a", "muted": True}],
     "window-state"),
    ([GRID, {"action": "grid", "banner": "x"}], "window-state"),
    ([GRID, {"action": "window", "id": "a", "join": True},
      {"action": "window", "id": "a", "lens": None}], "window-state"),
    ([GRID, {"action": "window", "id": "a", "join": True, "wrd": "x"}],
     "unknown-key"),
    ([{"action": "meeting_grid", "windows": {
        "a": {"strip": [0, 9], "lable": "A"}}}], "unknown-key"),
])
def test_the_validator_warns_about_grid_steps(steps, code):
    assert _found(steps) == []
    assert code in _found(steps, WARNING)


def test_a_sound_good_sequence_gets_no_finding():
    steps = [GRID,
             {"action": "window", "id": "a", "join": True, "word": "BOOP!"},
             {"action": "window", "id": "b", "join": True, "frames": 6},
             {"action": "grid", "show": "b", "frames": 0},
             {"action": "parallel", "do": [
                 {"action": "grid", "banner": "x", "hold": 20},
                 {"action": "window", "id": "b", "caption": "y",
                  "frames": 9, "at": 3}]},
             {"action": "grid", "close": True}]
    assert _found(steps) == [] and _found(steps, WARNING) == []


# ── traced: the gallery clip ─────────────────────────────────────────────

def _trace_all(tmp, items, frames=True):
    procs = {}
    for name, (src, extra) in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        for e in extra:
            shutil.copy(e, work / e.name)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / src.name)
        if frames:
            env["PAM_TRACE_FRAMES"] = str(work / "frames.json")
        procs[name] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for name, (work, p) in procs.items():
        log, _ = p.communicate(timeout=6000)
        assert p.returncode == 0, log[-3000:]
        fr = json.loads((work / "frames.json").read_text()) if frames \
            else None
        out[name] = (json.loads((work / "out.trace.json").read_text()), log,
                     fr)
    return out


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return _trace_all(tmp_path_factory.mktemp("c6a"),
                      {"grid": (GALLERY, ())})["grid"]


def _n(T):
    return int(math.floor(float(T["duration"]) * T["fps"] + 0.5))


def _events(T, name):
    return [e for e in T["events"] if e["event"] == name]


def _manim_against_replay(T, probe):
    """Every viewport Manim drew through, on every frame, against the
    replay of the trace: which windows and lenses, each tile (or
    circle) and the stage point at its center (0.002), and a member's
    joints through its window (0.005)."""
    r = tr.Replay(T)
    TOL = tr.TOLERANCES
    n = 0
    for row in probe["frames"]:
        assert "error" not in row, row
        for k in range(row.get("n", 1)):
            f = row["f"] + k
            want = r.viewports(f)
            got = (row.get("grid") or {}).get("views") or []
            assert [(v["kind"], v["id"]) for v in got] == [
                (v["kind"], v["id"]) for v in want], f
            assert (row.get("grid") or {}).get("banner") == r.banner(f), f
            for a, b in zip(got, want):
                keys = ("tile", "at") if a["kind"] == "window" else (
                    "center", "at", "tile")
                for key in keys:
                    assert max(abs(x - y) for x, y in
                               zip(a[key], b[key])) <= TOL["window"], \
                        (f, a["id"], key)
                if a["kind"] == "lens":
                    assert abs(a["radius"] - b["radius"]) <= TOL["window"]
                    assert abs(a["scale"] - b["scale"]) \
                        <= 1e-3 * b["scale"]
                    continue
                assert a["video"] == b["video"]
                assert a["muted"] == r.window(a["id"], f)["muted"]
                # the figures of this window, as Manim drew them,
                # through the tile Manim drew
                for who, d in (row.get("figures") or {}).items():
                    if r.window_of(who) != a["id"]:
                        continue
                    for j, xy in d["joints"].items():
                        mine = [a["tile"][0] + (xy[0] - a["at"][0])
                                * a["scale"],
                                a["tile"][1] + (xy[1] - a["at"][1])
                                * a["scale"]]
                        theirs = r.screen_point(a["id"], f,
                                                r.joints(who, f)[j])[0]
                        assert math.dist(mine, theirs) <= TOL["screen"], \
                            (f, who, j)
                        n += 1
    return n


def test_the_clip_is_drawn_through_the_windows_the_trace_has(clip):
    T, log, probe = clip
    assert "skipping" not in log
    assert _manim_against_replay(T, probe) > 5000


def test_the_grid_in_the_trace(clip):
    T, _, _ = clip
    r = tr.Replay(T)
    G = T["grid"]
    assert T["trace_version"] == 5 and G["grid_version"] == 1
    assert G["order"] == ["ada", "rex", "finn", "boss"]
    # who is in which window
    mem = {w: G["windows"][w]["members"] for w in G["order"]}
    assert [mem[w]["figures"] for w in G["order"]] == [
        ["ada"], ["rex"], ["finn"], []]
    names = {p["id"]: p["name"] for p in T["prop_objects"]}
    assert {names[i] for i in mem["finn"]["props"]} == {
        "water", "seabed", "weed", "cloud"}
    assert [len(mem[w]["bubbles"]) for w in G["order"]] == [1, 1, 1, 0]
    assert r.window_of("rex") == "rex" and r.window_of("nobody") is None
    # they join one by one, each with its word but the first
    joins = _events(T, "window_joined")
    assert [e["window"] for e in joins] == ["ada", "rex", "finn", "boss"]
    assert [e["frame"] for e in joins] == sorted(e["frame"] for e in joins)
    assert [e["window"] for e in _events(T, "window_sound")] == [
        "rex", "finn", "boss"]
    assert _events(T, "grid_opened")[0]["frame"] == joins[0]["frame"]
    f0 = joins[0]["frame"]
    assert not r.grid_open(f0 - 1) and r.grid_open(f0)
    # before the grid opens the main camera sees the stage; when it
    # opens it is on the full frame, and stays
    cam = r.camera(f0 + 1)
    assert cam["width"] == pytest.approx(P.FRAME_W, abs=1e-3)
    assert cam["center"] == pytest.approx((0.0, 0.0), abs=1e-3)
    assert r.camera(_n(T) - 1) == cam
    # the layouts, and the tiles when each has settled
    assert [len(L["shown"]) for L in G["layouts"]] == [1, 2, 3, 4, 3, 1, 3]
    for L in G["layouts"]:
        for k, w in enumerate(L["shown"]):
            assert r.window(w, L["f1"])["tile"] == pytest.approx(
                P.slots(len(L["shown"]))[k])
    # the fourth window: video off, a caption, and it leaves
    j4 = joins[3]["frame"]
    w = r.window("boss", j4 + 6)
    assert w["shown"] and not w["video"] and w["label"] == "CEO"
    cap = G["windows"]["boss"]["captions"][0]
    assert r.window("boss", cap["f0"])["caption"] == '"Can you see me?"'
    left = _events(T, "window_left")[0]["frame"]
    assert left == cap["f1"]
    assert r.windows_shown(left) == ["ada", "rex", "finn"]
    # a window's camera pushes in and pulls back
    mv = G["windows"]["rex"]["camera"]["moves"]
    assert [m["f1"] - m["f0"] for m in mv] == [8, 8]
    assert r.window("rex", mv[0]["f1"])["camera"][2] == pytest.approx(3.2)
    assert r.window("rex", mv[1]["f1"])["camera"] == pytest.approx(
        [9.0, -1.35, 5.3333])
    # speaker view: one window, the whole frame, on a cut
    one = next(L for L in G["layouts"] if L["shown"] == ["finn"])
    assert one["f0"] == one["f1"]
    assert r.windows_shown(one["f0"] - 1) == ["ada", "rex", "finn"]
    assert r.window("finn", one["f0"])["tile"] == P.slots(1)[0]
    # everybody muted, under the banner, which is taken down again
    m = _events(T, "muted")
    assert {e["window"] for e in m} == {"ada", "rex", "finn", "boss"}
    b = _events(T, "banner")[0]
    assert b["text"] == "The host has muted all participants."
    assert r.banner(b["frame"]) == b["text"]
    assert r.banner(_n(T) - 1) is None
    assert any(i["part"] == "mic_slash" for i in r.chrome(b["frame"] + 1))


def test_bubbles_stay_inside_their_windows(clip):
    """A line's bubble is sized for the screen (bubble_scale divided by
    the window's magnification) and kept inside what the window
    shows."""
    T, _, _ = clip
    r = tr.Replay(T)
    G = T["grid"]
    by_owner = {b["owner"]: b for b in T["bubbles"]}
    assert set(by_owner) == {"ada", "rex", "finn"}
    for who, b in by_owner.items():
        f = int(round(b["visibility"][0][0] * T["fps"]))
        x0, y0, x1, y1 = P.camera_box(G, who, f)
        x, y = r.bubble_position(b["id"], f + 2)
        assert x0 <= x - b["w"] / 2 and x + b["w"] / 2 <= x1, who
        assert y + b["h"] / 2 <= y1 and y - b["h"] / 2 >= y0, who
    # Ada speaks alone in the frame (a magnification of 2.57) at
    # bubble_scale 0.9, Rex in a two-up at 0.7: on the screen the
    # padding round the words (which is in proportion to a bubble's
    # scale, whatever the words) is 0.9 to 0.7 as deep
    def padding(who):
        b = by_owner[who]
        f = int(round(b["visibility"][0][0] * T["fps"])) + 6
        return (b["h"] - b["text_h"]) * P.magnification(G, who, f)
    assert padding("ada") / padding("rex") == pytest.approx(0.9 / 0.7,
                                                            rel=0.02)


def test_the_lens_follows_one_tooth_and_is_brushed_off(clip):
    T, _, _ = clip
    r = tr.Replay(T)
    G = T["grid"]
    (L,) = G["lenses"]
    assert L["window"] == "finn" and L["on"] == {"who": "finn",
                                                 "point": "tooth"}
    on = _events(T, "lens_on")[0]["frame"]
    off = _events(T, "lens_off")[0]["frame"]
    assert (L["f0"], L["f1"]) == (on, off)
    lens = [v for v in r.viewports(on + 4) if v["kind"] == "lens"][0]
    tooth = r.animal_points("finn", on + 4)["tooth"]
    assert lens["at"] == pytest.approx(tooth)
    win = [v for v in r.viewports(on + 4) if v["id"] == "finn"][0]
    assert lens["scale"] == pytest.approx(30 * win["scale"])
    # it magnifies: the lens is far wider than what it shows of the
    # stage, about one tooth of his open mouth
    shown = 2 * lens["radius"] / lens["scale"]
    assert 0.03 < shown < 0.12
    assert r.face("finn", on + 4)["mouth_open"] >= 0.4
    # on the glass, inside the tile, until it is brushed away past the
    # tile's edge
    t = lens["tile"]
    assert abs(lens["center"][0] - t[0]) + lens["radius"] < t[2] / 2
    mv = L["pos"]["moves"][0]
    gone = [v for v in r.viewports(mv["f1"]) if v["kind"] == "lens"][0]
    assert gone["center"][0] + gone["radius"] < t[0] - t[2] / 2
    assert not [v for v in r.viewports(off) if v["kind"] == "lens"]


def test_the_cloud_hides_him_and_stays_in_his_window(clip):
    T, _, _ = clip
    r = tr.Replay(T)
    G = T["grid"]
    cloud = tt.prop_object(T, "cloud")
    state = [s for s in T["prop_states"] if s["name"] == "cloud"][0]
    peak = max(state["display"], key=lambda row: row[1]["puff"])
    assert peak[1]["puff"] >= 9
    # in the middle of the puffs, bubbles lie over most of his points
    blk = [b for b in T["blocks"] if b["id"] == "engulfed"][0]
    best = 0.0
    for f, disp in state["display"]:
        if not blk["f0"] <= f <= blk["f1"]:
            continue
        discs = _cloud_discs(cloud, disp["puff"],
                             r.prop(cloud, f)["box"])
        pts = [p for k, p in r.animal_points("finn", f).items()
               if not k.startswith("_")]
        hid = sum(1 for p in pts if any(
            math.dist(p, c) <= rad for c, rad in discs))
        best = max(best, hid / len(pts))
    assert best >= 0.5
    # the cloud is wider than what his window shows (it fills it), is
    # his window's member, and reaches no other window's strip
    box = r.prop(cloud, blk["f1"])["box"]
    x0, _, x1, _ = P.camera_box(G, "finn", blk["f0"])
    assert box[0] - box[2] / 2 < x0 and box[0] + box[2] / 2 > x1
    st = G["windows"]["finn"]["strip"]
    assert st[0] <= box[0] - box[2] / 2 and box[0] + box[2] / 2 <= st[1]
    assert cloud["id"] in G["windows"]["finn"]["members"]["props"]
    assert r.windows_shown(blk["f0"] + 2) == ["finn"]


def _cloud_discs(rec, puff, center):
    """(center, radius) of every bubble of a ``bubbles`` prop that
    shows at *puff*, from the layers the trace has; *center* is where
    the prop is (``breathe`` brings it to the mouth)."""
    model = rec["model"]
    cx, cy = center[0], center[1]
    out = []
    for layer in model["layers"]:
        rule = layer["rule"]
        if not rule.get("min", -1e9) <= puff < rule.get("max", 1e9):
            continue
        for part in layer["parts"]:
            for path in part["paths"]:
                xs, ys = path[0::2], path[1::2]
                out.append(((cx + (min(xs) + max(xs)) / 2,
                             cy + (min(ys) + max(ys)) / 2),
                            (max(xs) - min(xs)) / 2))
    return out


def test_the_clip_matches_its_golden_trace(clip):
    """(tests/test_golden_traces.py compares it too; here against the
    very trace the other tests read.)"""
    golden = json.loads(tt.golden_path(
        "galleries/staging/meeting_grid.json").read_text())
    assert golden["grid"]["layouts"] == clip[0]["grid"]["layouts"]
    assert golden["grid"]["events"] == clip[0]["grid"]["events"]


# ── a riding prop on a curved path (the item left open in pam#42) ───────

def test_a_prop_in_a_mouth_is_traced_where_manim_draws_it(tmp_path):
    """Douglas bends his head down with the wetsuit in his teeth, in
    one top-level morph: the wetsuit follows his mouth along a curve.
    One straight move put the replay up to 0.05 from where Manim drew
    it; written frame by frame it is on it."""
    steps = [
        {"action": "set_background", "color": "#15486e"},
        {"action": "cast", "characters": {"douglas": {
            "figure_type": "swimmer", "build": "dogshark", "scale": 0.4,
            "facing": "left", "offset": [2.35, -0.75, 0]}}},
        {"action": "fade_in", "who": "douglas", "rt": 0.2},
        {"action": "props", "rt": 0.2, "items": {"wetsuit": {
            "type": "wetsuit", "size": 1.0, "x": 1.97, "y": -0.11,
            "attached": {"to": "douglas", "socket": "mouth",
                         "grip": "grip", "mode": "held"}}}},
        {"action": "wait", "frames": 4},
        {"action": "morph", "who": "douglas", "pose": "upright_look_down",
         "frames": 5},
        {"action": "wait", "frames": 3},
        {"action": "growl", "who": "douglas", "frames_growl": 12},
        {"action": "morph", "who": "douglas", "pose": "upright",
         "frames": 6},
        {"action": "wait", "frames": 3},
    ]
    work = tmp_path / "w"
    work.mkdir()
    (work / "scene.json").write_text(json.dumps(steps))
    env = tt._env()
    env["PAM_SCRIPT"] = str(work / "scene.json")
    env["PAM_TRACE_FRAMES"] = str(work / "frames.json")
    proc = subprocess.run(
        [sys.executable, str(tt.REPO / "pam_trace.py"),
         str(work / "out.trace.json")], cwd=str(work), env=env,
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-3000:]
    T = json.loads((work / "out.trace.json").read_text())
    probe = json.loads((work / "frames.json").read_text())
    r = tr.Replay(T)
    suit = tt.prop_object(T, "wetsuit")
    worst, moved = 0.0, 0.0
    first = None
    for row in probe["frames"]:
        for k in range(row.get("n", 1)):
            d = (row.get("props") or {}).get(str(suit["id"]))
            if d is None:
                continue
            first = first or d["box"][:2]
            moved = max(moved, math.dist(d["box"][:2], first))
            worst = max(worst, math.dist(
                d["box"][:2], r.prop(suit, row["f"] + k)["box"][:2]))
    assert moved > 0.15                     # it did go somewhere
    assert worst <= tr.TOLERANCES["prop"]
    # the bend is written as a run of one-frame moves
    assert sum(1 for m in suit["moves"]
               if abs((m["t1"] - m["t0"]) * 15 - 1) < 1e-3) >= 5


# ── Blender ──────────────────────────────────────────────────────────────

def _grid_probe(T, name, tmp_path, *extra):
    import test_blender_build as tb
    from test_c4b2 import _blend
    trace = tmp_path / f"{name}.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / f"{name}.blend"
    out = _blend(trace, blend, tmp_path, *extra)
    probe = tmp_path / f"{name}.grid.json"
    proc = subprocess.run(
        tb._run(tt.REPO / "tests" / "blender_grid_probe.py", blend, trace,
                probe), cwd=tmp_path, env=tt._env(), capture_output=True,
        text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    return json.loads(probe.read_text()), out


def _blender_against_replay(T, B):
    """The built grid on every keyed frame against the replay: the
    grid open or not; each window shown or not; its tile and the stage
    point at its center (0.002); each figure's joints on the screen
    through its window as Blender's camera and matte place them
    (0.005); the lens's circle and what it looks at (0.002); the
    furniture's tile."""
    r = tr.Replay(T)
    TOL = t2b.PARITY_TOLERANCES
    n = joins = lens_frames = 0
    was = set()
    for row in B["frames"]:
        f = row["f"]
        want = {(v["kind"], str(v["id"])): v for v in r.viewports(f)}
        assert row["open"] == int(r.grid_open(f)), f
        for wid, d in row["windows"].items():
            v = want.get(("window", wid))
            assert d["on"] == int(v is not None and v["video"]), (f, wid)
            if v is None:
                assert d["furniture"][2] == 0.0, (f, wid)   # folded away
                continue
            m = FW / d["ortho"]
            tile = [(d["hole"][0] - d["cam"][0]) * m,
                    (d["hole"][1] - d["cam"][1]) * m, d["hole"][2] * m]
            assert max(abs(a - b) for a, b in zip(tile, v["tile"][:3])) \
                <= TOL["window"], (f, wid)
            assert math.dist(d["hole"][:2], v["at"]) <= TOL["window"]
            assert max(abs(a - b) for a, b in zip(
                d["furniture"], [v["tile"][0], v["tile"][1],
                                 v["tile"][3]])) <= TOL["window"]
            if wid not in was:
                joins += 1
            for who in (T["grid"]["windows"][wid]["members"]["figures"]
                        if v["video"] else ()):
                if r.figure_opacity(who, f) <= 0.01:
                    continue
                for j, p in r.joints(who, f).items():
                    mine = [(p[0] - d["cam"][0]) * m,
                            (p[1] - d["cam"][1]) * m]
                    assert math.dist(mine, r.screen_point(wid, f, p)[0]) \
                        <= TOL["screen"], (f, who, j)
                    n += 1
        was = {w for w, d in row["windows"].items()
               if ("window", w) in want}
        for lid, d in row["lenses"].items():
            v = want.get(("lens", lid))
            assert d["on"] == int(v is not None), (f, lid)
            if v is None:
                continue
            s = FW / d["ortho"]
            center = [(d["hole"][0] - d["cam"][0]) * s,
                      (d["hole"][1] - d["cam"][1]) * s]
            assert math.dist(center, v["center"]) <= TOL["window"], f
            assert abs(d["hole"][2] * s - v["radius"]) <= TOL["window"]
            assert math.dist(d["hole"][:2], v["at"]) <= TOL["window"]
            assert s == pytest.approx(v["scale"], rel=1e-4)
            lens_frames += 1
    return n, joins, lens_frames


def test_blender_builds_a_scene_per_window_and_composites_them(
        clip, tmp_path):
    T = clip[0]
    B, out = _grid_probe(T, "grid", tmp_path, "--parity")
    assert "grid: {'windows': ['ada', 'rex', 'finn', 'boss']" in out
    assert {"PAM.grid", "PAM.screen", "PAM.lens.1", "PAM.win.ada",
            "PAM.win.rex", "PAM.win.finn", "PAM.win.boss"} \
        <= set(B["scenes"])
    # each window's scene has its own members, and nobody else's
    assert B["figures"] == {"ada": ["ada"], "rex": ["rex"],
                            "finn": ["finn"], "boss": []}
    assert any(o.startswith("prop.cloud.") for o in B["members"]["finn"])
    assert any(o.startswith("bubble.") for o in B["members"]["rex"])
    for w in ("ada", "rex", "boss"):
        assert not any(o.startswith(("prop.water", "prop.cloud"))
                       for o in B["members"][w])
    assert not set(B["members"]["ada"]) & set(B["members"]["rex"])
    # mattes cut the windows out; the shark's window has light and
    # water of its own
    assert all(B["holdout"].values()) and len(B["holdout"]) == 5
    assert B["sea"] == {"ada": False, "rex": False, "finn": True,
                        "boss": False}
    assert len(B["lights"]["finn"]) >= 1
    assert B["lights"]["finn"] != B["lights"]["ada"]
    # the compositor: the stage, the grid's background, each window,
    # the lens, the furniture, the screen, in that order
    for node in ("stage", "grid background", "PAM.win.finn over",
                 "PAM.lens.1 over", "PAM.grid over", "PAM.screen over"):
        assert node in B["nodes"]
    # parity
    n, joins, lens_frames = _blender_against_replay(T, B)
    assert n > 5000 and joins >= 4 and lens_frames >= 20
    # the furniture that shows: a caption only while it is said, a
    # muted mark only once muted, the banner while it is up
    r = tr.Replay(T)
    cap = T["grid"]["windows"]["boss"]["captions"][0]
    for row in B["frames"]:
        f = row["f"]
        names = " ".join(row["shown"])
        assert ("PAM.grid.boss.caption." in names) == (
            cap["f0"] <= f < cap["f1"]), f
        assert ("PAM.grid.banner.banner." in names) == bool(r.banner(f)), f
        assert ("PAM.grid.ada.mic_slash." in names) == (
            r.grid_open(f) and r.window("ada", f)["muted"]), f


def test_blender_parity_of_the_clip_s_figures_and_props(clip, tmp_path):
    """The stage itself, as every clip is held: joints, animal points,
    props, bubbles (tests/test_c4b2.py::_parity)."""
    from test_c4b2 import _parity
    _parity(clip[0], "grid", tmp_path)


def test_without_the_grid_blender_builds_one_scene(clip, tmp_path):
    import test_blender_build as tb
    from test_c4b2 import _blend
    trace = tmp_path / "g.trace.json"
    trace.write_text(json.dumps(clip[0]))
    blend = tmp_path / "g.blend"
    out = _blend(trace, blend, tmp_path, "--no-grid")
    assert "grid:" not in out
    script = tmp_path / "scenes.py"
    script.write_text(
        "import bpy, json, sys\n"
        "bpy.ops.wm.open_mainfile(filepath=sys.argv[-2])\n"
        "json.dump(sorted(s.name for s in bpy.data.scenes),"
        " open(sys.argv[-1], 'w'))\n")
    res = tmp_path / "scenes.json"
    proc = subprocess.run(tb._run(script, blend, res), cwd=tmp_path,
                          env=tt._env(), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    assert len(json.loads(res.read_text())) == 1


# ── the film ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def film(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("quarantine_dogs_grid")
    return _trace_all(tmp, {"scene1": (PROJECT / "scene1.json",
                                       (PROJECT / "pam_sidecar.json",))})


def _block(T, bid):
    return [b for b in T["blocks"] if b["id"] == bid][0]


def _talk_frames(T, who):
    out = []
    for f, row in T["faces"][who]:
        if row["mouth_open"] > 0.05:
            out.append(f)
    return out


WINDOW = {"polly": "polly", "randy": "randy", "douglas": "douglas",
          "clam": "douglas", "mr_mio": "mr_mio"}


def test_the_film_is_a_meeting(film):
    """The completion test of Phase C6 (test film 3 complete), first
    half: the meeting grid.  The four windows join one by one with a
    sound, each with its label and its own set; the CEO's is gray,
    speaks in captions, flickers and comes on; the grid shows them all
    or one of them as the script's CAMERA notes say; everybody but the
    host is muted under the banner."""
    T, log, probe = film["scene1"]
    r = tr.Replay(T)
    n = _n(T)
    G = T["grid"]
    assert "skipping" not in log
    assert G["order"] == ["polly", "randy", "douglas", "mr_mio"]
    assert [G["windows"][w]["label"] for w in G["order"]] == [
        "Payroll", "Receiving", "Security", "CEO"]
    # before the meeting: Polly's living room, seen directly
    joins = _events(T, "window_joined")
    assert [e["window"] for e in joins] == G["order"]
    f0 = joins[0]["frame"]
    assert f0 > 100 and not r.grid_open(f0 - 1)
    assert r.figure_opacity("polly", f0 - 1) > 0.9
    assert abs(r.camera(f0 - 1)["center"][0]
               - r.joints("polly", f0 - 1)["head"][0]) < 2.0
    # the card A VIRTUAL MEETING is drawn on the screen, over the grid
    cards = [o for o in T["overlays"] if o.get("screen")]
    assert cards and f0 <= cards[0]["t0"] * 15 <= f0 + 12
    # each joins with a BOOP! but the host; alone she fills the frame
    assert [(e["window"], e["text"]) for e in _events(T, "window_sound")
            ][:3] == [("randy", "BOOP!"), ("douglas", "BOOP!"),
                      ("mr_mio", "BOOP!")]
    assert r.window("polly", f0 + 8)["tile"] == P.slots(1)[0]
    # every member is in its own window, and each set too
    for who, wid in WINDOW.items():
        assert r.window_of(who) == wid, who
    names = {p["id"]: p["name"] for p in T["prop_objects"]}
    sets = {w: {names[i] for i in G["windows"][w]["members"]["props"]}
            for w in G["order"]}
    assert {"armchair", "sofa", "quarantini", "clock"} <= sets["polly"]
    assert {"window", "tree", "squirrel", "curtains", "water_bowl"} \
        <= sets["randy"]
    assert {"water", "seabed", "sea_rock", "fish", "wetsuit", "breath",
            "cloud"} <= sets["douglas"]
    assert {"mio_desk", "mouse", "mr_mio_bow_tie"} <= sets["mr_mio"]
    # the CEO's window: gray with his name, captions for his
    # voice-over, a click, a flicker, then his video
    j = joins[3]["frame"]
    w = r.window("mr_mio", j + 6)
    assert w["shown"] and not w["video"]
    assert any(i["part"] == "name" and i["text"] == "Mr. Mio"
               for i in r.chrome(j + 6))
    caps = [c["text"] for c in G["windows"]["mr_mio"]["captions"]]
    assert caps == ['"Can you see me?"', '"The one with the red line?"']
    assert ("mr_mio", "CLICK") in [(e["window"], e["text"])
                                   for e in _events(T, "window_sound")]
    video = G["windows"]["mr_mio"]["video"]
    assert [on for _, on in video] == [False, True, False, True, False,
                                       True]
    on = video[-1][0]
    assert r.figure_opacity("mr_mio", on) > 0.9
    assert min(f for f in range(n) if r.figure_opacity("mr_mio", f) > 0.5) \
        > video[-2][0]
    # the script's shots: all of them, or one of them
    shows = [L["shown"] for L in G["layouts"]]
    for one in (["randy"], ["douglas"], ["mr_mio"]):
        assert one in shows
    assert ["polly", "randy", "douglas", "mr_mio"] in shows
    assert len(shows) >= 20
    # the muted ending
    muted = _events(T, "muted")
    assert {e["window"] for e in muted} == {"polly", "randy", "douglas"}
    banner = _events(T, "banner")[0]
    assert banner["text"] == "The host has muted all participants."
    assert muted[0]["frame"] <= banner["frame"]
    assert r.banner(n - 1) == banner["text"]
    silent = _block(T, "s01_bark_silently")
    lines = [e for e in _events(T, "line")
             if silent["f0"] <= e["frame"] <= silent["f1"]]
    assert lines == []
    for who in ("polly", "randy", "douglas"):
        assert [f for f in _talk_frames(T, who)
                if silent["f0"] <= f <= silent["f1"]], who
        assert r.window(who, silent["f0"])["muted"]
    assert not r.window("mr_mio", silent["f0"])["muted"]
    # Manim drew it through the windows the trace has
    assert _manim_against_replay(T, probe) > 50000


def test_the_film_plays_every_gag(film):
    """The completion test, second half: the squirrel and curtains,
    the bubble gags, the three-count and the barking."""
    T, log, _ = film["scene1"]
    r = tr.Replay(T)
    n = _n(T)
    G = T["grid"]
    cast = T["cast"]
    assert sorted(cast) == ["clam", "douglas", "mr_mio", "polly", "randy"]
    for who in ("polly", "randy", "douglas", "mr_mio"):
        assert len(_talk_frames(T, who)) > 40, who
    # Polly laps at her bowl
    lap = _block(T, "lap_polly_quarantini")
    bowl = tt.prop_object(T, "quarantini")
    top = r.prop(bowl, lap["f0"])["box"]
    assert min(math.dist(r.animal_points("polly", f)["mouth"],
                         (top[0], top[1] + top[3] / 2))
               for f in range(lap["f0"], lap["f1"])) < 0.12
    # the squirrel runs along its branch; Randy turns round and bolts
    # out of the frame of his window, barks from there (the bubble
    # stays in the window); the curtains close; he comes back
    sq = tt.prop_object(T, "squirrel")
    run = _block(T, "s01_squirrel")
    assert abs(r.prop(sq, run["f0"])["box"][0]
               - r.prop(sq, run["f0"] + 8)["box"][0]) > 0.3
    bolt = _block(T, "s01_bolts")
    assert r.face("randy", bolt["f1"])["facing"] == "left"
    x0, y0, x1, y1 = P.camera_box(G, "randy", bolt["f1"])
    pts = list(r.joints("randy", bolt["f1"]).values()) + [
        p for k, p in r.animal_points("randy", bolt["f1"]).items()
        if not k.startswith("_")]
    assert max(p[0] for p in pts) < x0          # all of him, out of frame
    st = G["windows"]["randy"]["strip"]
    J = r.joints("randy", bolt["f1"])
    assert st[0] <= sum(p[0] for p in J.values()) / len(J)   # in his strip
    woof = [b for b in T["bubbles"] if b["owner"] == "randy"
            and "WOOF! WOOF! WOOF!" in b["text"]][0]
    bx, by = r.bubble_position(
        woof["id"], int(woof["visibility"][0][0] * 15) + 2)
    assert x0 <= bx - woof["w"] / 2 and bx + woof["w"] / 2 <= x1
    curtains = tt.prop_object(T, "curtains")
    assert curtains["visibility"][0][0] * 15 > bolt["f1"]
    back = _block(T, "s01_returns")
    assert r.face("randy", back["f1"])["facing"] == "right"
    assert x0 + 0.5 < r.joints("randy", back["f1"])["head"][0] < x1
    # he scratches: one ear flopped, then both the other way
    ears = [row.get("ears") for _, row in T["faces"]["randy"]]
    assert [95.0, 170.0] in ears and [-95.0, -95.0] in ears
    sc = _block(T, "scratch_ear_randy")
    assert min(math.dist(r.joints("randy", f)["rl_paw"],
                         r.animal_points("randy", f)["ear_near_base"])
               for f in range(sc["f0"], sc["f1"])) < 0.12
    # Douglas: the wetsuit from his teeth to his fin, behind the clam,
    # into the clam, and up past his nose at the end
    suit = tt.prop_object(T, "wetsuit")
    tos = [a.get("to") for _, a in suit["attachments"]]
    assert tos == ["douglas", "douglas", None, "clam", None]
    assert r.prop(suit, n - 1)["box"][1] > r.animal_points(
        "douglas", n - 1)["snout_tip"][1]
    # he growls twice, and the clam snaps shut each time
    for bid in ("s01_rumble", "s01_rumble_again"):
        g = _block(T, bid)
        low = [r.face("douglas", f)["mouth_open"]
               for f in range(g["f0"] + 6, g["f0"] + 17)]
        assert 0.1 < min(low) and max(low) < 0.4, bid
    shuts = [f for f in range(1, n)
             if r.face("clam", f - 1)["mouth_open"] > 0.3
             and r.face("clam", f)["mouth_open"] == 0.0]
    assert len(shuts) >= 4
    # the bubble gags.  A big breath: bubbles rise across his face
    breaths = [s for s in T["prop_states"] if s["name"] == "breath"][0]
    assert max(d["puff"] for _, d in breaths["display"]) >= 12
    # a bubble sticks to his lens and magnifies one tooth; a fin
    # brushes it off the glass
    (L,) = G["lenses"]
    assert L["window"] == "douglas" and L["on"]["point"] == "tooth"
    mid = L["f0"] + 5
    lens = [v for v in r.viewports(mid) if v["kind"] == "lens"][0]
    assert lens["at"] == pytest.approx(
        r.animal_points("douglas", mid)["tooth"])
    assert 2 * lens["radius"] / lens["scale"] < 0.15
    assert r.windows_shown(mid) == ["douglas"]      # speaker view
    assert lens["radius"] > 1.5                     # enormous
    brush = _block(T, "s01_brushes")
    assert any(it["params"].get("pose") == "upright_fin_wave"
               for it in brush["items"] if it["action"] == "morph")
    assert brush["f0"] < L["f1"] <= brush["f1"] + 4
    end = [v for v in r.viewports(L["f1"] - 1) if v["kind"] == "lens"][0]
    t = end["tile"]
    assert end["center"][0] + end["radius"] < t[0] - t[2] / 2
    # the three-count, the barks, and the cloud that engulfs his window
    count = [e for e in _events(T, "line")
             if e["text"] == "One. Two. Three."][0]
    barks = [e for e in _events(T, "line") if e["frame"] > count["frame"]
             and e["text"].replace("\n", " ") in ("WOOF!", "ARF! ARF!")]
    assert [e["who"] for e in barks] == ["randy", "polly", "douglas"]
    cloud = tt.prop_object(T, "cloud")
    state = [s for s in T["prop_states"] if s["name"] == "cloud"][0]
    eng = _block(T, "s01_engulfed")
    best = 0.0
    for f, disp in state["display"]:
        if not eng["f0"] <= f <= eng["f1"]:
            continue
        discs = _cloud_discs(cloud, disp["puff"],
                             r.prop(cloud, f)["box"])
        pts = [p for k, p in r.animal_points("douglas", f).items()
               if not k.startswith("_")]
        best = max(best, sum(1 for p in pts if any(
            math.dist(p, c) <= rad for c, rad in discs)) / len(pts))
    assert best >= 0.5                              # he is hidden
    box = r.prop(cloud, eng["f1"])["box"]
    cx0, _, cx1, _ = P.camera_box(G, "douglas", eng["f0"])
    assert box[0] - box[2] / 2 < cx0 and box[0] + box[2] / 2 > cx1
    st = G["windows"]["douglas"]["strip"]
    assert st[0] <= box[0] - box[2] / 2 and box[0] + box[2] / 2 <= st[1]
    fish = [s for s in T["prop_states"] if s["name"] == "fish"][0]
    assert [d["scatter"] for _, d in fish["display"]][-1] == 3
    # Mr. Mio comes on last, in a bow tie, and clicks his mouse
    first = {who: min(f for f in range(n) if r.figure_opacity(who, f) > 0.5)
             for who in cast}
    assert first["polly"] < first["randy"] < first["douglas"] \
        < first["mr_mio"]
    tie = tt.prop_object(T, "mr_mio_bow_tie")
    assert r.prop(tie, n - 1)["visible"]
    assert any(it["params"].get("pose") == "cat_paw_tap"
               for b in T["blocks"] for it in b["items"]
               if it["action"] == "morph") or "cat_paw_tap" in json.dumps(
                   T["actions"])


def test_the_film_keeps_its_spacing_window_by_window(film):
    """Spacing, as Phase C5b checked it room by room: on no frame on
    which a window is shown does anything drawn of one of its
    performers cross the window's edge (but for Randy while he is out
    of frame on purpose), and Douglas and his clam, who share a window,
    never touch.  Speech bubbles stay inside their windows too."""
    T, _, _ = film["scene1"]
    r = tr.Replay(T)
    n = _n(T)
    G = T["grid"]
    out0 = _block(T, "s01_bolts")["f0"]
    out1 = _block(T, "s01_returns")["f1"]

    def box(who, f):
        pts = list(r.joints(who, f).values())
        A = r.animal_points(who, f) or {}
        pts += [v for k, v in A.items() if not k.startswith("_")]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    bad = []
    for f in range(0, n + 1, 2):
        boxes = {who: box(who, f) for who in T["cast"]
                 if r.figure_opacity(who, f) > 0.5}
        for who, b in boxes.items():
            wid = WINDOW[who]
            w = r.window(wid, f) if r.grid_open(f) else None
            if w is None or not w["shown"] or not w["video"]:
                continue
            if who == "randy" and out0 <= f <= out1:
                continue
            x0, y0, x1, y1 = P.camera_box(G, wid, f)
            if b[0] < x0 + 0.02 or b[2] > x1 - 0.02 \
                    or b[1] < y0 + 0.02 or b[3] > y1 - 0.02:
                bad.append((f, who, "crosses its window's edge"))
        if "douglas" in boxes and "clam" in boxes:
            A, B = boxes["douglas"], boxes["clam"]
            if A[0] < B[2] + 0.05 and B[0] < A[2] + 0.05 \
                    and A[1] < B[3] + 0.05 and B[1] < A[3] + 0.05:
                bad.append((f, "douglas", "clam"))
    for b in T["bubbles"]:
        wid = WINDOW.get(b["owner"])
        for k, (t, on) in enumerate(b["visibility"]):
            f = int(round(t * 15))
            if not on or wid is None or not r.grid_open(f):
                continue
            x0, y0, x1, y1 = P.camera_box(G, wid, f)
            x, y = r.bubble_position(b["id"], f + 1)
            if x - b["w"] / 2 < x0 or x + b["w"] / 2 > x1 \
                    or y + b["h"] / 2 > y1 or y - b["h"] / 2 < y0:
                bad.append((f, b["owner"], "bubble", b["text"][:20]))
    assert bad == []


def test_blender_parity_of_the_film(film, tmp_path):
    """The film built with --parity: its stage against the replay as
    every scene is held (joints, animal points, props), and its grid:
    a figure inside a window, each window joining, the lens bubble."""
    from test_c4b2 import _parity
    T = film["scene1"][0]
    _parity(T, "scene1", tmp_path)
    B, _ = _grid_probe(T, "scene1_grid", tmp_path, "--parity")
    n, joins, lens_frames = _blender_against_replay(T, B)
    assert n > 50000 and joins >= 20 and lens_frames >= 10
    assert B["sea"] == {"polly": False, "randy": False, "douglas": True,
                        "mr_mio": False}
    assert B["figures"]["douglas"] == ["clam", "douglas"]
