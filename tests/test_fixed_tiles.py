"""
A window of its own shape, and index cards (Dec 2026).

* A window of a meeting grid may have a fixed tile (``"tile"``): it is
  drawn there whenever it is shown, its camera is the tile's shape, and
  ``"chrome": false`` leaves off its border and label.  A ``window``
  step's ``"tile"`` moves it.  Windows without one are laid out as
  before.  This is how a film shows a room above and a strip of a
  desktop, seen from above, below it.
* ``index_card``: a card with words on its face and a mark (a dot or a
  cross) once it is sorted.  The playing card is unchanged.
"""
from __future__ import annotations

import pytest

from pam import panels as P
from pam import validate as V

ROOM = [0.0, 1.3, P.FRAME_W, 5.4]
STRIP = [0.0, -2.7, P.FRAME_W, 2.6]


def grid(**room):
    G = P.new_grid({"id": "view", "windows": {
        "room": {"strip": [-8, 20], "camera": {"x": 0, "y": -0.75,
                                               "width": 12.6},
                 "tile": ROOM, "chrome": False, **room},
        "desktop": {"strip": [22, 38], "camera": {"x": 30, "y": 0,
                                                  "width": 11.2},
                    "tile": STRIP, "chrome": False},
        "other": {"strip": [40, 50]}}})
    return G


def test_a_fixed_tile_is_where_the_window_is_drawn():
    G = grid()
    P.join(G, "room", 0, 0)
    P.join(G, "desktop", 0, 0)
    assert P.tile(G, "room", 5) == ROOM
    assert P.tile(G, "desktop", 5) == STRIP


def test_windows_without_one_are_laid_out_as_before():
    G = grid()
    P.join(G, "room", 0, 0)
    P.join(G, "other", 0, 0)
    # "other" is the only automatic window: it fills the frame, as one
    # window always did
    assert P.tile(G, "other", 5) == pytest.approx(P.slots(1, G)[0])
    assert P.tile(G, "room", 5) == ROOM


def test_the_camera_is_the_shape_of_the_tile():
    G = grid()
    P.join(G, "desktop", 0, 0)
    x0, y0, x1, y1 = P.camera_box(G, "desktop", 5)
    assert (x1 - x0) / (y1 - y0) == pytest.approx(STRIP[2] / STRIP[3])
    assert P.aspect(G, "other", 5) == pytest.approx(16 / 9)


def test_a_point_of_the_desktop_is_drawn_in_its_strip():
    G = grid()
    P.join(G, "desktop", 0, 0)
    (x, y), inside = P.to_screen(G, "desktop", 5, [30, 0])
    assert inside and (x, y) == pytest.approx((0.0, -2.7))
    # the strip's camera is 11.2 wide and 11.2 / (14.22 / 2.6) high:
    # a point just above what it sees is outside the tile
    h = 11.2 * STRIP[3] / STRIP[2]
    _, inside = P.to_screen(G, "desktop", 5, [30, h / 2 + 0.05])
    assert not inside


def test_without_chrome_there_is_no_border_or_label():
    G = grid(label="Room")
    P.join(G, "room", 0, 0)
    parts = {c["part"] for c in P.window_chrome(G, "room", 5)}
    assert "border" not in parts and "label" not in parts
    G2 = grid()
    G2["windows"]["other"]["label"] = "Other"
    P.join(G2, "other", 0, 0)
    parts = {c["part"] for c in P.window_chrome(G2, "other", 5)}
    assert {"border", "label"} <= parts


def test_a_window_step_moves_the_tile():
    G = grid()
    P.join(G, "room", 0, 0)
    full = [0.0, 0.0, P.FRAME_W, P.FRAME_H]
    step = {"action": "window", "id": "room", "tile": full, "frames": 6}
    assert P.step_problems(G, step) == []
    P.apply_step(G, step, 10)
    assert P.tile(G, "room", 10) == pytest.approx(ROOM)
    mid = P.tile(G, "room", 13)
    assert ROOM[3] < mid[3] < full[3]
    assert P.tile(G, "room", 16) == pytest.approx(full)


@pytest.mark.parametrize("bad", [[0, 0, 0, 1], [0, 0, 1], "full",
                                 [0, 0, True, 1]])
def test_a_bad_tile_is_refused(bad):
    assert any("'tile'" in m for m in P.problems(
        {"windows": {"a": {"strip": [0, 4], "tile": bad}}}))
    G = grid()
    assert P.step_problems(G, {"action": "window", "id": "room",
                               "tile": bad})


def test_chrome_must_be_true_or_false():
    assert any("'chrome'" in m for m in P.problems(
        {"windows": {"a": {"strip": [0, 4], "chrome": "no"}}}))


def test_the_validator_knows_the_new_keys():
    """Neither an error nor a warning: the declaration's windows and a
    window step may both use 'tile', and a declaration 'chrome'."""
    steps = [{"action": "meeting_grid", "id": "g", "windows": {
                  "a": {"strip": [0, 8], "tile": ROOM, "chrome": False}}},
             {"action": "window", "id": "a", "join": True},
             {"action": "window", "id": "a", "tile": STRIP, "frames": 4}]
    found = V.validate_actions(steps).findings
    assert [f.format() for f in found] == []


# ── index cards ─────────────────────────────────────────────────────────

pm = pytest.importorskip("pam.props_math")
from pam import prop_states as PS                            # noqa: E402


def test_an_index_card_has_words_and_a_mark():
    g = pm.build_index_card("c", x=0, y=0, words="A SPIDER HAS 8 LEGS",
                            size=3, display={"face": 1, "mark": 2})
    names = [n for n, _, _ in g.pam_layers]
    assert names == ["back", "face", "dot", "cross"]
    assert g.pam_model["type"] == "index_card"
    assert g.pam_model["words"] == ["A SPIDER HAS", "8 LEGS"]
    shown = {n: all(m.get_fill_opacity() > 0 or m.get_stroke_opacity() > 0
                    for m in mobs) for n, mobs, _ in g.pam_layers}
    assert shown["cross"] and not shown["dot"]


def test_the_words_fit_on_the_face():
    g = pm.build_index_card("c", words="A CHESSBOARD HAS 64 SQUARES",
                            size=2)
    face = dict((n, m) for n, m, _ in g.pam_layers)["face"]
    card, words = face[0], face[1:]
    for w in words:
        assert w.width <= card.width * 0.86 + 1e-6


def test_the_playing_card_is_unchanged():
    g = pm.build_card("c", rank="A", suit="spades", display={"face": 1})
    assert [n for n, _, _ in g.pam_layers] == ["back", "face"]
    assert g.pam_model["type"] == "card" and "words" not in g.pam_model
    assert PS.MACHINES["card"]["display"] == {"face": 0}


def test_the_mark_is_a_display_field_of_the_index_card_only():
    assert PS.MACHINES["index_card"]["display"] == {"face": 0, "mark": 0}
    assert PS.TYPE_MACHINE["index_card"] == "index_card"
