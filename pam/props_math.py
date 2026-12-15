"""
pam.props_math — general-purpose mathematical props (Phase C6b of
pam-characters-wardrobe-props_plan.tex): a blackboard, a pointer,
playing cards and a graph.

Three of the four are *layered* props (``pam/props_layers.py``): drawn
once, whole, with a display that shows or hides layers.  So the trace
carries them as it carries a taxi meter, and ``trace2blender.py``
builds the very same layers and keys them from the same display rows:
they need nothing new there.  The pointer is a plain rigid prop.

``blackboard``  a board on two legs, standing on *y*; what is to be
                written on it is declared with it::

                    "board": {"type": "blackboard", "x": 0.0, "y": -2.6,
                              "content": [
                                {"id": "thm", "text": "a + b = c",
                                 "x": -0.42, "y": 0.3},
                                {"id": "tri", "polyline":
                                 [[0.1, -0.3], [0.4, -0.3], [0.4, 0.1],
                                  [0.1, -0.3]]},
                                {"id": "o", "circle": [0.25, 0.25, 0.12]},
                                {"id": "p", "dot": [0.25, 0.25]}]}

                Places on the board are fractions of its width and
                height from its center (*x* to the right, *y* up, each
                -0.5 .. 0.5), as a prop description's sockets are.
                An item is a ``text`` (its left end at *x*, *y*;
                ``size``: the height of its letters as a fraction of the
                board's, default 0.13), a ``line`` (two places), a
                ``polyline`` (several), a ``circle`` (*x*, *y* and a
                radius as a fraction of the board's height) or a
                ``dot``.  Each is made of *strokes* (a letter, a
                segment, a circle, a dot), and the display's ``shown``
                is how many strokes, in the order declared, are on the
                board: 0 is a clean board.  ``write_on``
                (``pam/teaching_macros.py``) counts it up under the
                writer's hand; setting it to 0 wipes the board.
                ``width`` (4.2), ``height`` (2.2), ``raise`` (how far
                its bottom edge is above *y*: 1.6), ``color``,
                ``chalk`` (a color), ``legs`` (false: hung on a wall).
``pointer``     a stick lying along x: a ``handle`` (its grip) on the
                left and a ``tip`` on the right; ``length`` (1.2).
                ``point`` (``pam/gesture_macros.py``) aims it.
``card``        a playing card: ``rank`` (``A``, ``2`` ... ``10``,
                ``J``, ``Q``, ``K``, or any short text) and ``suit``
                (``hearts``, ``diamonds``, ``clubs``, ``spades``, or
                none).  The display's ``face`` is 1 face up, 0 face
                down (the default).  ``size`` (1.0: 0.30 by 0.42).
``index_card``  a card with ``words`` on its face instead of a rank and
                a suit: a string (wrapped at about ``wrap`` letters a
                line, 12) or a list of lines, centered and sized to
                fit.  Its display has ``face``, as a playing card's,
                and ``mark``, a mark in its top right corner once it is
                sorted: 1 a dot (``dot_color``, green), 2 a cross
                (``cross_color``, gray), 0 none (the default); the two
                marks differ in shape as well as in color.  ``deal``
                deals it as it deals a playing card.
``deck``        a deck of cards lying on *y*: the display's ``count``
                is how many cards are left (``cards``: how many it
                starts with, 52), drawn as a thinner stack.  The cards
                it deals are ``card`` props that wait in it, hidden
                (``"attached": {"to": "deck", "mode": "in", "hidden":
                true}``); ``deal`` takes them out of its top.
``graph``       vertices and edges, for a talk on graph theory::

                    "g": {"type": "graph", "x": 2.0, "y": 0.0,
                          "layout": "cycle", "n": 5, "size": 1.2}
                    "g": {"type": "graph", "x": 2.0, "y": 0.0,
                          "vertices": [[0, 1], [-1, -1], [1, -1]],
                          "edges": [[0, 1], [1, 2], [2, 0]],
                          "labels": ["a", "b", "c"]}

                ``layout`` is ``cycle``, ``path``, ``star``,
                ``complete``, ``grid`` (``n`` by ``m``) or
                ``petersen``; or give ``vertices`` (places in units of
                ``size`` from the middle) and ``edges`` (pairs of
                vertex numbers, from 0).  The display marks them:
                ``vertices`` and ``edges`` are sets, written as the sum
                of 2^k over the marked ones (``mask([0, 2])`` is 5);
                ``cursor`` puts a ring round vertex ``cursor - 1`` (0:
                none).  At most 30 vertices and 30 edges.

Named places (``pam_point``): a blackboard's item ids, ``stroke<k>``
and ``chalk`` (the last stroke shown); a graph's ``v<k>`` and ``e<k>``
(the middle of edge *k*), and its labels; a pointer's ``handle`` and
``tip``; a deck's ``top``.
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, VMobject, Circle, Polygon, Line, Text

from pam import props_layers as _layers
from pam.math_shapes import (BOARD, GRAPH_MAX, ITEM_KINDS, LAYOUTS,  # noqa: F401
                             board_strokes, graph_layout, graph_spec, mask,
                             strokes_through)
from pam.props_core import _attach_pam_attrs, _apply_attrs, PROP_DEFAULTS

SW = PROP_DEFAULTS["stroke_width"]


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


def _poly(pts, color, fill=None, opacity=1.0, sw=SW):
    return Polygon(*[_p(*q) for q in pts], color=color,
                   fill_color=fill or color,
                   fill_opacity=opacity if fill else 0.0, stroke_width=sw)


def _line(a, b, color, sw=SW):
    return Line(_p(*a), _p(*b), color=color, stroke_width=sw)


def _text(words, size, color):
    """*words* as a Text whose capital letters are *size* high (the
    height of the whole is measured on a capital, so that every text of
    one size has letters of one size)."""
    font = PROP_DEFAULTS["label_font"]
    ref = Text("X", font=font, font_size=24)
    t = Text(str(words), font=font, font_size=24, color=color)
    k = float(size) / max(float(ref.height), 1e-6)
    t.scale(k)
    return t


def _center(mob):
    c = mob.get_center()
    return (float(c[0]), float(c[1]))


def _named_points(group, table, before=None):
    """Give *group* named places: ``table`` maps a name to a mobject of
    the group (its center, wherever the prop is now) or to a function
    of no arguments returning (x, y)."""
    prior = before if before is not None else getattr(group, "pam_point",
                                                      None)

    def point(name, _t=table):
        got = _t.get(name)
        if got is None:
            return prior(name) if callable(prior) else None
        return got() if callable(got) else _center(got)

    group.pam_point = point
    group.pam_places = sorted(table)
    return group


# ─────────────────────────────────────────────────────────────────────────────
#  BLACKBOARD
# ─────────────────────────────────────────────────────────────────────────────

def build_blackboard(name: str, x=0.0, y=-2.6, width=None, height=None,
                     content=None, color=None, chalk=None, legs=True,
                     label=None, parent=None, attach=None, attrs=None,
                     prop_registry=None, display=None, **kwargs) -> VGroup:
    """A blackboard standing on *y*; see the module docstring."""
    W = float(width or BOARD["width"])
    H = float(height or BOARD["height"])
    lift = float(kwargs.get("raise", BOARD["lift"]))
    green = color or "#2f4f3a"
    ink = chalk or "#f2f0e6"
    wood = "#8a6a3c"
    cy = y + lift + H / 2
    base = []
    if legs:
        for sx in (-1, 1):
            base.append(_line((x + sx * W * 0.38, y),
                              (x + sx * W * 0.38, y + lift), wood, SW + 2))
    board = _poly([(x - W / 2, cy - H / 2), (x + W / 2, cy - H / 2),
                   (x + W / 2, cy + H / 2), (x - W / 2, cy + H / 2)],
                  wood, green, 1.0, SW + 2)
    tray = _line((x - W / 2 + 0.1, cy - H / 2 - 0.05),
                 (x + W / 2 - 0.1, cy - H / 2 - 0.05), wood, SW + 1)
    base += [board, tray]

    def place(fx, fy):
        return (x + float(fx) * W, cy + float(fy) * H)

    layers, strokes, items = [], [], {}
    for k, item in enumerate(content or ()):
        if not isinstance(item, dict):
            continue
        iid = str(item.get("id") or f"item{k}")
        col = item.get("color") or ink
        mine = []
        if "text" in item:
            t = _text(item["text"], float(item.get("size", BOARD["text"]))
                      * H, col)
            px, py = place(item.get("x", -0.45), item.get("y", 0.0))
            t.move_to(_p(px, py)).align_to(_p(px, py), np.array([-1, 0, 0]))
            mine = [g for g in t.submobjects if len(g.points)]
        elif "line" in item:
            a, b = item["line"]
            mine = [_line(place(*a), place(*b), col, SW + 0.5)]
        elif "polyline" in item:
            pts = [place(*q) for q in item["polyline"]]
            mine = [_line(pts[i], pts[i + 1], col, SW + 0.5)
                    for i in range(len(pts) - 1)]
        elif "circle" in item:
            fx, fy, fr = item["circle"]
            mine = [Circle(radius=float(fr) * H, color=col,
                           stroke_width=SW + 0.5).move_to(_p(*place(fx, fy)))]
        elif "dot" in item:
            fx, fy = item["dot"]
            mine = [Circle(radius=0.05, color=col, fill_color=col,
                           fill_opacity=1.0, stroke_width=0).move_to(
                _p(*place(fx, fy)))]
        first = len(strokes)
        for m in mine:
            n = len(strokes)
            layers.append((f"s{n}", [m], {"field": "shown", "min": n + 1}))
            strokes.append(m)
        items[iid] = (first, len(strokes))
    parts = list(base) + strokes
    if label:
        from pam.props_core import _make_label
        parts.append(_make_label(label, x, cy + H / 2 + 0.2))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    disp = {"shown": 0}
    disp.update(display or {})
    _layers.make_layered(group, "blackboard", base, layers, disp,
                         extra={"strokes": len(strokes),
                                "items": {k: list(v)
                                          for k, v in items.items()}})
    group.pam_strokes = strokes
    group.pam_items = items

    def item_center(a, b):
        def f(_a=a, _b=b):
            pts = [_center(m) for m in strokes[_a:_b]] or [_center(board)]
            return (sum(q[0] for q in pts) / len(pts),
                    sum(q[1] for q in pts) / len(pts))
        return f

    def chalk_at():
        n = int((getattr(group, "pam_display_now", None) or {}).get(
            "shown", 0) or 0)
        if strokes and n >= 1:
            return _center(strokes[min(n, len(strokes)) - 1])
        return _center(board)

    table = {iid: item_center(a, b) for iid, (a, b) in items.items()}
    table.update({f"stroke{k}": m for k, m in enumerate(strokes)})
    table["chalk"] = chalk_at
    table["board"] = board
    _named_points(group, table)
    return _attach_pam_attrs(group, name, "blackboard", x, y,
                             surface_y=cy + H / 2,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  POINTER
# ─────────────────────────────────────────────────────────────────────────────

def build_pointer(name: str, x=0.0, y=0.0, length=1.2, color=None,
                  label=None, parent=None, attach=None, attrs=None,
                  prop_registry=None, **kwargs) -> VGroup:
    """A pointer lying along x, centered at (*x*, *y*): its ``handle``
    on the left and its ``tip`` on the right."""
    L = float(length or 1.2)
    c = color or "#b98a4a"
    grip = _line((x - L / 2, y), (x - L / 2 + 0.18, y), "#3a2a1a", SW + 2.5)
    stick = _line((x - L / 2 + 0.18, y), (x + L / 2 - 0.05, y), c, SW + 0.5)
    tip = _line((x + L / 2 - 0.05, y), (x + L / 2, y), "#c0392b", SW + 1.5)
    group = VGroup(stick, grip, tip)
    _apply_attrs(group, attrs or {})
    _layers.turning_sockets(group, "pointer")
    group.pam_length = L
    return _attach_pam_attrs(group, name, "pointer", x, y, surface_y=y,
                             parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  PLAYING CARDS
# ─────────────────────────────────────────────────────────────────────────────

CARD = dict(width=0.30, height=0.42)
SUITS = ("hearts", "diamonds", "clubs", "spades")
RED = "#c0392b"
BLACK = "#1c1c1c"


def _heart(cx, cy, s, up=True):
    """The outline of a heart about *s* across, as points."""
    pts = []
    for k in range(24):
        t = 2 * math.pi * k / 24
        hx = 16 * math.sin(t) ** 3
        hy = (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)
              - math.cos(4 * t))
        pts.append((cx + s * hx / 34.0,
                    cy + (1 if up else -1) * s * (hy + 2.5) / 34.0))
    return pts


def suit_parts(suit, cx, cy, s):
    """The drawn parts of a suit mark about *s* across at (*cx*, *cy*).
    They are shapes, not letters, so they are the same on every
    machine."""
    if suit == "hearts":
        return [_poly(_heart(cx, cy, s), RED, RED, 1.0, 0.6)]
    if suit == "diamonds":
        return [_poly([(cx, cy + 0.6 * s), (cx + 0.42 * s, cy),
                       (cx, cy - 0.6 * s), (cx - 0.42 * s, cy)],
                      RED, RED, 1.0, 0.6)]
    if suit == "spades":
        return [_poly(_heart(cx, cy + 0.08 * s, s, up=False), BLACK, BLACK,
                      1.0, 0.6),
                _poly([(cx, cy - 0.1 * s), (cx + 0.2 * s, cy - 0.58 * s),
                       (cx - 0.2 * s, cy - 0.58 * s)], BLACK, BLACK, 1.0,
                      0.6)]
    if suit == "clubs":
        r = 0.24 * s
        out = [Circle(radius=r, color=BLACK, fill_color=BLACK,
                      fill_opacity=1.0, stroke_width=0.6).move_to(_p(*q))
               for q in ((cx, cy + 0.26 * s), (cx - 0.27 * s, cy - 0.08 * s),
                         (cx + 0.27 * s, cy - 0.08 * s))]
        out.append(_poly([(cx, cy), (cx + 0.18 * s, cy - 0.58 * s),
                          (cx - 0.18 * s, cy - 0.58 * s)], BLACK, BLACK,
                         1.0, 0.6))
        return out
    return []


def _wrap(words, width):
    """*words* (a string, or a list of lines) as lines of about *width*
    letters."""
    if isinstance(words, (list, tuple)):
        return [str(w) for w in words]
    lines, cur = [], ""
    for w in str(words).split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def card_words(lines, x, y, W, H, color=BLACK):
    """The lines of an index card's words, centered on (*x*, *y*) and
    scaled to fit a face *W* by *H* (with a margin)."""
    h = 0.12 * H
    texts = [_text(t, h, color) for t in lines]
    gap = 0.45 * h
    total = sum(t.height for t in texts) + gap * (len(texts) - 1)
    widest = max(t.width for t in texts)
    k = min(1.0, 0.84 * W / max(widest, 1e-6), 0.70 * H / max(total, 1e-6))
    out, top = [], y + k * total / 2
    for t in texts:
        t.scale(k)
        t.move_to(_p(x, top - t.height / 2))
        top -= t.height + gap * k
        out.append(t)
    return out


def build_card(name: str, x=0.0, y=0.0, rank=None, suit=None, size=1.0,
               color=None, label=None, parent=None, attach=None,
               attrs=None, prop_registry=None, display=None,
               words=None, wrap=12, dot_color=None, cross_color=None,
               _kind="card", **kwargs) -> VGroup:
    """A playing card centered at (*x*, *y*); see the module docstring
    for ``face``.  (``build_index_card`` builds an index card with it.)"""
    k = float(size or 1.0)
    W, H = CARD["width"] * k, CARD["height"] * k
    box = [(x - W / 2, y - H / 2), (x + W / 2, y - H / 2),
           (x + W / 2, y + H / 2), (x - W / 2, y + H / 2)]
    ink = RED if suit in ("hearts", "diamonds") else BLACK
    face = [_poly(box, "#555555", "#fbfaf5", 1.0, 1.2)]
    if rank not in (None, ""):
        t = _text(str(rank), (0.10 if len(str(rank)) < 2 else 0.085) * k,
                  ink)
        t.move_to(_p(x - W / 2 + 0.03 * k + t.width / 2,
                     y + H / 2 - 0.04 * k - t.height / 2))
        face.append(t)
    face += suit_parts(suit, x, y - 0.06 * k, 0.17 * k)
    if words not in (None, "", []):
        face += card_words(_wrap(words, int(wrap or 12)), x, y - 0.02 * k,
                           W, H)
    r = 0.07 * W
    mx, my = x + W / 2 - 2.0 * r, y + H / 2 - 2.0 * r
    dot = [Circle(radius=r, color=dot_color or "#287d5a",
                  fill_color=dot_color or "#287d5a", fill_opacity=1.0,
                  stroke_width=0.8).move_to(_p(mx, my))]
    cc = cross_color or "#808080"
    cross = [_line((mx - r, my - r), (mx + r, my + r), cc, 4.0),
             _line((mx - r, my + r), (mx + r, my - r), cc, 4.0)]
    back_c = color or "#27408b"
    inset = 0.03 * k
    back = [_poly(box, "#555555", "#fbfaf5", 1.0, 1.2),
            _poly([(x - W / 2 + inset, y - H / 2 + inset),
                   (x + W / 2 - inset, y - H / 2 + inset),
                   (x + W / 2 - inset, y + H / 2 - inset),
                   (x - W / 2 + inset, y + H / 2 - inset)],
                  back_c, back_c, 1.0, 0.8),
            _poly([(x, y + H / 2 - 2.5 * inset), (x + W / 2 - 2.5 * inset, y),
                   (x, y - H / 2 + 2.5 * inset), (x - W / 2 + 2.5 * inset, y)],
                  "#fbfaf5", None, 1.0, 1.0)]
    frame = _layers.reference_rect(x - W / 2, y - H / 2, x + W / 2,
                                   y + H / 2)
    layers = [("back", back, {"field": "face", "max": 1}),
              ("face", face, {"field": "face", "min": 1})]
    group = VGroup(frame, *back, *face)
    # (the marks only on an index card: a playing card is drawn and
    # traced exactly as it was before index cards)
    if _kind == "index_card":
        layers += [("dot", dot, {"field": "mark", "min": 1, "max": 2}),
                   ("cross", cross, {"field": "mark", "min": 2, "max": 3})]
        group.add(*dot, *cross)
    _apply_attrs(group, attrs or {})
    disp = {"face": 0}
    disp.update(display or {})
    _layers.make_layered(group, _kind, [frame], layers, disp,
                         extra={"rank": None if rank is None else str(rank),
                                "suit": suit,
                                **({} if words in (None, "", []) else
                                   {"words": _wrap(words, int(wrap or 12))})})
    _layers.turning_sockets(group, "card")
    return _attach_pam_attrs(group, name, _kind, x, y, surface_y=y + H / 2,
                             parent=parent, attach=attach, attrs=attrs)


def build_index_card(name: str, x=0.0, y=0.0, words=None, size=1.0,
                     **kwargs) -> VGroup:
    """An index card centered at (*x*, *y*): a card with *words* on its
    face, which can be marked once it is sorted; see the module
    docstring."""
    kwargs.pop("_kind", None)
    return build_card(name, x=x, y=y, words=words, size=size,
                      _kind="index_card", **kwargs)


DECK_LAYERS = 6         # the stack is drawn in this many thicknesses


def build_deck(name: str, x=0.0, y=0.0, cards=52, size=1.0, color=None,
               label=None, parent=None, attach=None, attrs=None,
               prop_registry=None, display=None, **kwargs) -> VGroup:
    """A deck of cards lying face down on *y*, seen from the side and a
    little from above: a stack whose thickness is the display's
    ``count`` (*cards* to begin with)."""
    k = float(size or 1.0)
    W = CARD["width"] * k
    n = max(1, int(cards or 52))
    full = 0.16 * k * min(1.0, n / 52.0) + 0.02 * k
    back_c = color or "#27408b"
    step = full / DECK_LAYERS
    frame = _layers.reference_rect(x - W / 2, y, x + W / 2, y + full)
    layers, mobs = [], []
    for i in range(DECK_LAYERS):
        y0 = y + i * step
        slab = _poly([(x - W / 2, y0), (x + W / 2, y0),
                      (x + W / 2, y0 + step), (x - W / 2, y0 + step)],
                     "#555555", "#fbfaf5" if i < DECK_LAYERS - 1 else back_c,
                     1.0, 0.8)
        # layer i shows while more than i sixths of the deck are left
        need = int(math.floor(i * n / DECK_LAYERS)) + 1
        layers.append((f"slab{i}", [slab], {"field": "count", "min": need}))
        mobs.append(slab)
    group = VGroup(frame, *mobs)
    _apply_attrs(group, attrs or {})
    disp = {"count": n}
    disp.update(display or {})
    _layers.make_layered(group, "deck", [frame], layers, disp,
                         extra={"cards": n})
    group.pam_cards = n
    return _attach_pam_attrs(group, name, "deck", x, y, surface_y=y + full,
                             parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  GRAPH
# ─────────────────────────────────────────────────────────────────────────────

def build_graph(name: str, x=0.0, y=0.0, layout=None, n=None, m=None,
                vertices=None, edges=None, labels=None, size=1.0,
                radius=0.11, color=None, mark=None, label=None,
                parent=None, attach=None, attrs=None, prop_registry=None,
                display=None, **kwargs) -> VGroup:
    """A graph centered at (*x*, *y*); see the module docstring."""
    V, E, _ = graph_spec(layout, n, m, vertices, edges)
    k = float(size or 1.0)
    r = float(radius or 0.11)
    line_c = color or "#3d4a5c"
    mark_c = mark or "#e67e22"
    pos = [(x + k * a, y + k * b) for a, b in V]

    def trimmed(i, j, pad):
        (ax, ay), (bx, by) = pos[i], pos[j]
        d = max(math.hypot(bx - ax, by - ay), 1e-6)
        ux, uy = (bx - ax) / d, (by - ay) / d
        return (ax + ux * pad, ay + uy * pad), (bx - ux * pad, by - uy * pad)

    base, layers = [], []
    edge_mobs, vert_mobs = [], []
    for q, (i, j) in enumerate(E):
        a, b = trimmed(i, j, r)
        ln = _line(a, b, line_c, SW)
        base.append(ln)
        edge_mobs.append(ln)
    for q, (px, py) in enumerate(pos):
        disc = Circle(radius=r, color=line_c, fill_color="#fbfaf5",
                      fill_opacity=1.0, stroke_width=SW).move_to(_p(px, py))
        base.append(disc)
        vert_mobs.append(disc)
    for q, (i, j) in enumerate(E):
        a, b = trimmed(i, j, r)
        layers.append((f"edge{q}", [_line(a, b, mark_c, SW + 3)],
                       {"field": "edges", "div": 1 << q, "mod": 2,
                        "min": 1}))
    for q, (px, py) in enumerate(pos):
        dot = Circle(radius=r, color=mark_c, fill_color=mark_c,
                     fill_opacity=1.0, stroke_width=SW).move_to(_p(px, py))
        layers.append((f"vertex{q}", [dot],
                       {"field": "vertices", "div": 1 << q, "mod": 2,
                        "min": 1}))
    names = {}
    if labels:
        words = labels if isinstance(labels, (list, tuple)) else [
            str(q) for q in range(len(pos))]
        for q, (px, py) in enumerate(pos):
            if q >= len(words) or words[q] in (None, ""):
                continue
            t = _text(str(words[q]), 1.0 * r, "#1c1c1c")
            t.move_to(_p(px, py))
            layers.append((f"label{q}", [t], {"field": "cursor", "min": 0}))
            names[str(words[q])] = vert_mobs[q]
    for q, (px, py) in enumerate(pos):
        ring = Circle(radius=r * 1.55, color="#c0392b",
                      stroke_width=SW + 1).move_to(_p(px, py))
        layers.append((f"cursor{q}", [ring],
                       {"field": "cursor", "min": q + 1, "max": q + 2}))
    pad = r * 1.7
    xs, ys = [q[0] for q in pos], [q[1] for q in pos]
    frame = _layers.reference_rect(min(xs) - pad, min(ys) - pad,
                                   max(xs) + pad, max(ys) + pad)
    base = [frame] + base
    group = VGroup(*base, *[mob for _, mobs, _ in layers for mob in mobs])
    _apply_attrs(group, attrs or {})
    disp = {"vertices": 0, "edges": 0, "cursor": 0}
    disp.update(display or {})
    _layers.make_layered(group, "graph", base, layers, disp,
                         extra={"vertices": [list(q) for q in V],
                                "edges": [list(q) for q in E]})
    table = dict(names)
    table.update({f"v{q}": m for q, m in enumerate(vert_mobs)})
    table.update({f"e{q}": m for q, m in enumerate(edge_mobs)})
    _named_points(group, table)
    group.pam_graph = (list(V), list(E))
    return _attach_pam_attrs(group, name, "graph", x, y,
                             surface_y=max(ys) + pad, parent=parent,
                             attach=attach, attrs=attrs)


BUILDERS = {
    "blackboard": build_blackboard,
    "chalkboard": build_blackboard,
    "pointer": build_pointer,
    "card": build_card,
    "playing_card": build_card,
    "index_card": build_index_card,
    "deck": build_deck,
    "graph": build_graph,
}
