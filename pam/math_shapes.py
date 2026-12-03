"""
pam.math_shapes — what the mathematical props of ``pam/props_math.py``
are made of, worked out without a renderer (Phase C6b of
pam-characters-wardrobe-props_plan.tex): how many strokes a
blackboard's items have, a named graph's vertices and edges, the
display value that marks a set of them.  The builders, the macros
(``pam/teaching_macros.py``) and the validator all read these, so they
count alike.  This module imports nothing from Manim.
"""
from __future__ import annotations

import math


def mask(numbers):
    """The display value that marks the vertices (or edges) *numbers*
    of a graph: the sum of 2^k over them."""
    return sum(1 << int(k) for k in set(numbers))


BOARD = dict(width=4.2, height=2.2, lift=1.6, text=0.13)
ITEM_KINDS = ("text", "line", "polyline", "circle", "dot")


def board_strokes(content):
    """How many strokes each item of a blackboard's *content* has, by
    its id (``item<k>`` for one without): ``[(id, kind, strokes)]``.
    A text has one for each character that is not a space; this needs
    no renderer, so the validator and the macros can count."""
    out = []
    for k, item in enumerate(content or ()):
        if not isinstance(item, dict):
            continue
        iid = str(item.get("id") or f"item{k}")
        kind = next((n for n in ITEM_KINDS if n in item), None)
        if kind == "text":
            n = len([ch for ch in str(item["text"]) if not ch.isspace()])
        elif kind == "polyline":
            n = max(0, len(item["polyline"]) - 1)
        elif kind in ("line", "circle", "dot"):
            n = 1
        else:
            n = 0
        out.append((iid, kind, n))
    return out


def strokes_through(content, item=None):
    """The value of ``shown`` once *item* (an id; None: the last) and
    every item before it are written."""
    total = 0
    for iid, _, n in board_strokes(content):
        total += n
        if item is not None and iid == item:
            return total
    return total if item is None else None


LAYOUTS = ("cycle", "path", "star", "complete", "grid", "petersen")
GRAPH_MAX = 30


def graph_layout(layout, n=5, m=None):
    """``(vertices, edges)`` of a named graph: places in units (within
    -1 .. 1) and pairs of vertex numbers."""
    n = max(1, int(n or 5))
    ring = lambda k, r=1.0, turn=0.0: [  # noqa: E731
        (r * math.cos(math.pi / 2 + turn - 2 * math.pi * i / k),
         r * math.sin(math.pi / 2 + turn - 2 * math.pi * i / k))
        for i in range(k)]
    if layout == "path":
        v = [(-1 + 2 * i / max(n - 1, 1), 0.0) for i in range(n)]
        return v, [(i, i + 1) for i in range(n - 1)]
    if layout == "star":
        v = [(0.0, 0.0)] + ring(n - 1 if n > 1 else 1)
        return v[:n], [(0, i) for i in range(1, n)]
    if layout == "complete":
        return ring(n), [(i, j) for i in range(n) for j in range(i + 1, n)]
    if layout == "grid":
        m = max(1, int(m or n))
        v = [(-1 + 2 * c / max(n - 1, 1) if n > 1 else 0.0,
              1 - 2 * r / max(m - 1, 1) if m > 1 else 0.0)
             for r in range(m) for c in range(n)]
        e = [(r * n + c, r * n + c + 1) for r in range(m)
             for c in range(n - 1)]
        e += [(r * n + c, (r + 1) * n + c) for r in range(m - 1)
              for c in range(n)]
        return v, e
    if layout == "petersen":
        v = ring(5) + ring(5, 0.5)
        e = [(i, (i + 1) % 5) for i in range(5)]
        e += [(i, i + 5) for i in range(5)]
        e += [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
        return v, e
    # cycle
    return ring(n), [(i, (i + 1) % n) for i in range(n)] if n > 2 else (
        [(0, 1)] if n == 2 else [])


def graph_spec(layout=None, n=None, m=None, vertices=None, edges=None):
    """``(vertices, edges, problems)`` for a graph item, with what is
    wrong with it as strings (no renderer needed)."""
    problems = []
    if vertices is not None:
        ok = isinstance(vertices, (list, tuple)) and all(
            isinstance(q, (list, tuple)) and len(q) == 2
            and all(isinstance(c, (int, float)) and not isinstance(c, bool)
                    for c in q) for q in vertices)
        if not ok:
            problems.append("'vertices' must be a list of [x, y] places")
            vertices = [(0.0, 0.0)]
        v = [(float(a), float(b)) for a, b in vertices]
        e = edges if edges is not None else []
    else:
        if layout is not None and layout not in LAYOUTS:
            problems.append(f"unknown layout {layout!r} (they are "
                            f"{', '.join(LAYOUTS)})")
            layout = "cycle"
        v, e0 = graph_layout(layout or "cycle", n or 5, m)
        e = edges if edges is not None else e0
    good = []
    for pair in e or ():
        if (isinstance(pair, (list, tuple)) and len(pair) == 2
                and all(isinstance(c, int) and not isinstance(c, bool)
                        and 0 <= c < len(v) for c in pair)
                and pair[0] != pair[1]):
            good.append((int(pair[0]), int(pair[1])))
        else:
            problems.append(f"edge {pair!r} does not join two of the "
                            f"{len(v)} vertices")
    if len(v) > GRAPH_MAX or len(good) > GRAPH_MAX:
        problems.append(f"a graph has at most {GRAPH_MAX} vertices and "
                        f"{GRAPH_MAX} edges (this one: {len(v)} and "
                        f"{len(good)})")
        v, good = v[:GRAPH_MAX], [p for p in good[:GRAPH_MAX]
                                  if max(p) < GRAPH_MAX]
    return v, good, problems
