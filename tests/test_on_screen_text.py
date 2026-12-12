"""
on_screen_text's title-and-credits keys (Dec 2026): font with a
fallback list, no backing, a plain opacity fade, a position, and lines
styled one by one.  The helpers are checked without rendering (the
Balaam title and credits are checked in test_balak_draft6.py and traced
in test_c4b2.py).
"""
from __future__ import annotations

import numpy as np
import pytest

manim = pytest.importorskip("manim")
import pam_player as pp


def test_font_falls_back_to_an_installed_face():
    import manimpango
    have = manimpango.list_fonts()
    real = have[0]
    assert pp._resolve_font("No Such Face 123", ["Also Missing", real]) == real
    assert pp._resolve_font(real) == real
    # nothing installed: the request goes through to Pango unchanged
    assert pp._resolve_font("No Such Face 123", "Nope") == "No Such Face 123"


def test_named_and_explicit_positions():
    mob = manim.Dot()
    assert pp._screen_text_point("center", mob)[1] == 0.0
    assert pp._screen_text_point("upper_center", mob)[1] > 1.5
    assert pp._screen_text_point("lower_center", mob)[1] < -1.5
    assert list(pp._screen_text_point([1, -2], mob)) == [1.0, -2.0, 0.0]
    assert pp._screen_text_point("nowhere", mob)[1] == 0.0
