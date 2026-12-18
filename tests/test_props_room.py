"""The room furnishings of pam/props_room.py: each builds, is registered,
and gives its places; the chessboard reads a FEN."""
import pytest

pytest.importorskip("manim")

from pam import props as P
from pam import props_room as R

TYPES = ["bed", "bookshelf", "side_table", "chessboard", "poster",
         "framed_picture", "baseball_cap", "school_backpack"]


@pytest.mark.parametrize("ptype", TYPES)
def test_each_builds_and_is_registered(ptype):
    assert P.PROP_TYPES[ptype] is R.BUILDERS[ptype]
    g = P.build_prop(f"t_{ptype}", type=ptype, x=1.0, y=-2.6)
    assert g.pam_type == ptype
    assert "floor" in g.pam_attachments and "surface" in g.pam_attachments
    assert len(g.submobjects) > 2


def test_the_default_game_is_a_real_position():
    pieces = R.parse_fen(R.DEFAULT_FEN)
    assert len(pieces) == 30                      # one pawn each traded
    assert pieces[(4, 0)] == "K" and pieces[(4, 7)] == "k"
    assert pieces[(1, 3)] == "b" and pieces[(3, 3)] == "P"   # 6...Bb4+


@pytest.mark.parametrize("fen", ["8/8/8", "9/8/8/8/8/8/8/8",
                                 "x7/8/8/8/8/8/8/8"])
def test_a_bad_fen_is_refused(fen):
    with pytest.raises(ValueError):
        R.parse_fen(fen)


def test_the_board_draws_one_shape_per_piece():
    g = R.build_chessboard("cb", fen="4k3/8/8/8/8/8/8/4K3")
    empty = R.build_chessboard("cb0", fen="8/8/8/8/8/8/8/8")
    assert len(g.submobjects) == len(empty.submobjects) + 2


def test_the_picture_draws_the_petersen_graph():
    g = R.build_framed_picture("pg", layout="petersen")
    plain = R.build_framed_picture("p0", subject=None)
    assert len(g.submobjects) - len(plain.submobjects) == 10 + 15


def test_a_bed_turned_round_keeps_its_place():
    a = R.build_bed("a", x=-6.0, head="left")
    b = R.build_bed("b", x=-6.0, head="right")
    # the mirror image about its own x
    assert abs((a.get_left()[0] + 6.0) + (b.get_right()[0] + 6.0)) < 1e-6
    assert a.pam_attachments["head"][0] < -6.0 < b.pam_attachments["head"][0]
