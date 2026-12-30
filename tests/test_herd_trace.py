"""A herd that gets smaller stays in the trace (December 2026)."""

import pytest

import pam_trace
from pam.props_animals import build_herd


@pytest.mark.parametrize("shown,seen", [(21, True), (14, True), (7, True),
                                        (1, True), (0, False)])
def test_a_thinned_herd_is_still_seen(shown, seen):
    # three rows; the farthest is drawn first and is the first to go
    herd = build_herd("bulls", 0.0, 0.0, "bull", size=0.2, count=21, rows=3,
                      display={"shown": shown})
    assert (pam_trace._opacity(herd) > 0.01) is seen
