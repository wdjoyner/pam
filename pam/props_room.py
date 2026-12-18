"""
pam.props_room — the furnishings of a lived-in room: a bed, a bookshelf,
a chessboard with a game on it, a poster, a framed picture and a
baseball cap.

They are background props, drawn flat in PAM's illustrated style
(filled shapes with a dark outline, as the desk, chair and monitor are).
None of them has a state; each gives the usual places (``surface``,
``floor``, ``centre``) and a few of its own.

``bed``            a bed seen from the side, its head at the left (or
                   at the right, ``head: "right"``): a
                   headboard, a mattress, a pillow and a blanket that
                   hangs over the near side.  *x* is the center of the
                   mattress, *y* the floor.  ``blanket``, ``stripe``:
                   colors.  A bed wider than the stage is cut off by the
                   frame, so ``width`` is how much of it is wanted.
``bookshelf``      a standing bookcase on *y* (the floor), ``shelves``
                   shelves, filled with ``books``: a list of shelves,
                   each a list of books ``{"w": .., "h": .., "color": ..,
                   "label": .., "lying": true}`` (widths and heights in
                   stage units).  With no ``books`` it is filled with
                   schoolbooks and graphic novels.  ``top`` is its top,
                   for a cap or a trophy.
``chessboard``     a board on a table top at *y*, seen from in front and
                   a little above, with the pieces of ``fen`` (the
                   piece-placement field of a FEN) standing on it; white
                   plays up the board, away from the camera, unless
                   ``flip``.  Default: a game in progress, after 1.e4 e5
                   2.Nf3 Nc6 3.Bc4 Bc5 4.c3 Nf6 5.d4 exd4 6.cxd4 Bb4+.
                   ``size`` is the board's width.
``poster``         a poster pinned to a wall: ``title`` and ``lines`` of
                   text, an optional ``emblem`` (``"knight"``, or
                   none), a ``color`` band.  *x*, *y* its center.
``framed_picture`` a small framed picture: ``subject`` ``"graph"`` draws
                   a named graph (``layout``, default ``"petersen"``,
                   or any layout of ``pam.math_shapes``), with an
                   optional ``caption`` under it.  *x*, *y* its center.
``baseball_cap``   a cap seen from the side, its bill to the right
                   (``facing: "left"`` turns it round), sitting on *y*;
                   an optional ``letter`` on its crown.
``school_backpack`` a schoolbag standing on the floor at *y*, its
                   straps toward the camera: a body, a front pocket, a
                   handle, zips.  ``color``, ``pocket``: colors.
``side_table``     a small table on the floor at *y*; ``top`` is its
                   top, where a chessboard can stand.
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, Polygon, Line, Circle, Arc, Text, Rectangle

from pam.math_shapes import graph_layout
from pam.props_core import _attach_pam_attrs, _apply_attrs, PROP_DEFAULTS

INK = "#2b2f36"       # the outline of every room prop
SW = PROP_DEFAULTS["stroke_width"]


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


def _poly(pts, fill, stroke=INK, sw=SW, opacity=1.0):
    return Polygon(*[_p(*q) for q in pts], color=stroke, fill_color=fill,
                   fill_opacity=opacity, stroke_width=sw)


def _box(x0, y0, x1, y1, fill, stroke=INK, sw=SW):
    return _poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, stroke, sw)


def _text(words, height, color=INK, bold=False):
    font = PROP_DEFAULTS["label_font"] if not bold else "DejaVu Sans"
    ref = Text("X", font=font, font_size=24,
               weight="BOLD" if bold else "NORMAL")
    t = Text(str(words), font=font, font_size=24, color=color,
             weight="BOLD" if bold else "NORMAL")
    return t.scale(float(height) / max(float(ref.height), 1e-6))


def _fit(mob, width):
    if mob.width > width:
        mob.scale(width / mob.width)
    return mob


def _finish(group, name, ptype, x, y, surface_y, places, parent, attach,
            attrs):
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, ptype, x, y, surface_y=surface_y,
                             attachments=places, parent=parent,
                             attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────
#  bed
# ─────────────────────────────────────────────────────────────────────────

def build_bed(name, x=0.0, y=-2.6, width=2.8, height=1.05, color=None,
              blanket=None, stripe=None, pillow=None, head="left",
              parent=None,
              attach=None, attrs=None, prop_registry=None, **kwargs):
    """A bed seen from the side; see the module docstring."""
    wood = color or "#9a7552"
    blan = blanket or "#4f7cac"
    strp = stripe or "#f2c14e"
    pill = pillow or "#f7f4ec"
    w, h = float(width), float(height)
    x0, x1 = x - w / 2, x + w / 2
    top = y + h                      # top of the mattress
    parts = []
    # headboard at the left, footboard at the right
    parts.append(_box(x0 - 0.16, y, x0, top + 0.75, wood))
    parts.append(_box(x1, y, x1 + 0.12, top + 0.25, wood))
    # frame rail and legs
    parts.append(_box(x0, y + 0.18, x1, y + 0.42, wood))
    for lx in (x0 + 0.05, x1 - 0.17):
        parts.append(_box(lx, y, lx + 0.12, y + 0.18, wood))
    # mattress
    parts.append(_box(x0, y + 0.42, x1, top, "#f4efe4"))
    # pillow at the head
    parts.append(_poly([(x0 + 0.06, top), (x0 + 0.08, top + 0.26),
                        (x0 + 0.62, top + 0.30), (x0 + 0.72, top + 0.02)],
                       pill))
    # blanket: over the top from a third of the way, hanging down the
    # near side, its top edge folded back
    bx = x0 + w * 0.30
    parts.append(_box(bx, y + 0.30, x1 + 0.02, top + 0.05, blan))
    sy = y + 0.62
    parts.append(_box(bx, sy, x1 + 0.02, sy + 0.12, strp, sw=SW * 0.6))
    parts.append(_box(bx - 0.02, top - 0.14, bx + 0.32, top + 0.07,
                      "#dfe8f2"))
    group = VGroup(*parts)
    hx, fx = x0 + 0.4, x1 - 0.3
    if str(head) == "right":       # the same bed, its head at the right
        group.stretch(-1, 0, about_point=_p(x, y))
        hx, fx = 2 * x - hx, 2 * x - fx
    places = {"floor": _p(x, y), "surface": _p(x, top),
              "head": _p(hx, top + 0.2), "foot": _p(fx, top)}
    return _finish(group, name, "bed", x, y, top, places, parent, attach,
                   attrs)


# ─────────────────────────────────────────────────────────────────────────
#  bookshelf
# ─────────────────────────────────────────────────────────────────────────

# Schoolbooks (thick, labeled) and graphic novels (thin, bright, with a
# little emblem), shelf by shelf from the top.
DEFAULT_BOOKS = [
    [{"w": 0.10, "h": 0.42, "color": "#e4572e"},
     {"w": 0.09, "h": 0.46, "color": "#29a19c"},
     {"w": 0.10, "h": 0.44, "color": "#f3a712"},
     {"w": 0.09, "h": 0.47, "color": "#7a4ea3"},
     {"w": 0.10, "h": 0.43, "color": "#2e86de"},
     {"w": 0.09, "h": 0.45, "color": "#e84393"},
     {"gap": 0.08},
     {"w": 0.32, "h": 0.08, "color": "#d63031", "lying": True},
     {"w": 0.30, "h": 0.08, "color": "#00a8a8", "lying": True,
      "on": True}],
    [{"w": 0.20, "h": 0.55, "color": "#355c7d", "label": "ALGEBRA"},
     {"w": 0.18, "h": 0.52, "color": "#6c8e3e", "label": "BIOLOGY"},
     {"w": 0.19, "h": 0.54, "color": "#a0522d", "label": "HISTORY"},
     {"w": 0.16, "h": 0.50, "color": "#8e44ad", "label": "SPANISH"},
     {"lean": True, "w": 0.15, "h": 0.48, "color": "#2c3e50"}],
    [{"w": 0.09, "h": 0.44, "color": "#ff6b6b"},
     {"w": 0.10, "h": 0.46, "color": "#feca57"},
     {"w": 0.09, "h": 0.43, "color": "#48dbfb"},
     {"w": 0.10, "h": 0.45, "color": "#1dd1a1"},
     {"w": 0.21, "h": 0.58, "color": "#34495e", "label": "CHEMISTRY"},
     {"w": 0.13, "h": 0.40, "color": "#c0392b", "label": "CHESS"}],
]


def _book(x, y, b, shelf_top):
    """One book standing on (x, y); returns (mobjects, its width)."""
    w, h, c = float(b.get("w", 0.1)), float(b.get("h", 0.45)), b.get(
        "color", "#888")
    h = min(h, shelf_top - y - 0.04)
    mobs = []
    if b.get("lying"):
        return [_box(x, y, x + w, y + h, c, sw=SW * 0.7)], w
    if b.get("lean"):
        a = math.radians(14)
        pts = [(x, y), (x + w * math.cos(a), y - w * math.sin(a) + 0.0),
               (x + w * math.cos(a) + h * math.sin(a), y + h * math.cos(a)),
               (x + h * math.sin(a), y + h * math.cos(a))]
        lo = min(q[1] for q in pts)
        pts = [(px, py - lo + y) for px, py in pts]
        return [_poly(pts, c, sw=SW * 0.7)], w + h * math.sin(a)
    mobs.append(_box(x, y, x + w, y + h, c, sw=SW * 0.7))
    if b.get("label"):
        t = _text(b["label"], w * 0.42, "#f8f4e8").rotate(math.pi / 2)
        _fit(t, w * 0.6)
        if t.height > h * 0.8:
            t.scale(h * 0.8 / t.height)
        mobs.append(t.move_to(_p(x + w / 2, y + h / 2)))
    else:                         # a graphic novel: a band and a dot
        mobs.append(_box(x, y + h * 0.70, x + w, y + h * 0.80, "#fbf7ee",
                         sw=0))
        mobs.append(Circle(radius=w * 0.22, color=INK, fill_color="#fbf7ee",
                           fill_opacity=1, stroke_width=0.8).move_to(
                               _p(x + w / 2, y + h * 0.40)))
    return mobs, w


def build_bookshelf(name, x=0.0, y=-2.6, width=1.3, height=2.7, shelves=3,
                    color=None, books=None, parent=None, attach=None,
                    attrs=None, prop_registry=None, **kwargs):
    """A standing bookcase; see the module docstring."""
    wood = color or "#a47c55"
    back = "#7d5c3e"
    w, h = float(width), float(height)
    x0, x1, top = x - w / 2, x + w / 2, y + h
    side, board = 0.08, 0.06
    parts = [_box(x0, y, x1, top, back),
             _box(x0, y, x0 + side, top, wood),
             _box(x1 - side, y, x1, top, wood),
             _box(x0 - 0.04, top - board, x1 + 0.04, top + 0.02, wood),
             _box(x0, y, x1, y + 0.16, wood)]
    n = max(1, int(shelves))
    base = y + 0.16
    inner = (top - board) - base
    pitch = inner / n
    rows = books if books is not None else DEFAULT_BOOKS
    for k in range(n):
        sy = base + k * pitch            # the floor of this compartment
        if k:
            parts.append(_box(x0 + side, sy - board, x1 - side, sy, wood))
        row = rows[n - 1 - k] if n - 1 - k < len(rows) else []
        bx = x0 + side + 0.04
        last = None
        for b in row:
            if "gap" in b:
                bx += float(b["gap"])
                continue
            if b.get("on") and last is not None:
                mobs, _ = _book(last[0], last[1], b, sy + pitch - board)
                parts.extend(mobs)
                continue
            if bx + float(b.get("w", 0.1)) > x1 - side - 0.02:
                break
            mobs, bw = _book(bx, sy, b, sy + pitch - board)
            parts.extend(mobs)
            if b.get("lying"):
                last = (bx, sy + float(b.get("h", 0.08)))
            bx += bw + 0.005
    group = VGroup(*parts)
    places = {"floor": _p(x, y), "surface": _p(x, top + 0.02),
              "top": _p(x, top + 0.02)}
    for k in range(n):
        places[f"shelf{k + 1}"] = _p(x, base + (n - 1 - k) * pitch)
    return _finish(group, name, "bookshelf", x, y, top + 0.02, places,
                   parent, attach, attrs)


# ─────────────────────────────────────────────────────────────────────────
#  side table and chessboard
# ─────────────────────────────────────────────────────────────────────────

def build_side_table(name, x=0.0, y=-2.6, width=1.5, height=1.0,
                     color=None, parent=None, attach=None, attrs=None,
                     prop_registry=None, **kwargs):
    """A small table; its ``top`` is where a chessboard stands."""
    wood = color or "#8f6b48"
    w, h = float(width), float(height)
    x0, x1, top = x - w / 2, x + w / 2, y + h
    parts = [_box(x0 + 0.08, y, x0 + 0.20, top - 0.1, wood),
             _box(x1 - 0.20, y, x1 - 0.08, top - 0.1, wood),
             _box(x0 + 0.08, top - 0.34, x1 - 0.08, top - 0.12, wood),
             _box(x0, top - 0.12, x1, top, wood)]
    group = VGroup(*parts)
    places = {"floor": _p(x, y), "surface": _p(x, top), "top": _p(x, top)}
    return _finish(group, name, "side_table", x, y, top, places, parent,
                   attach, attrs)


# 1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5 4.c3 Nf6 5.d4 exd4 6.cxd4 Bb4+
DEFAULT_FEN = "r1bqk2r/pppp1ppp/2n2n2/8/1bBPP3/5N2/PP3PPP/RNBQK2R"

# the outline of each piece, in units of the piece's height (x across,
# y up from its base), drawn on the square's center
_PIECE = {
    "p": [(-0.30, 0), (0.30, 0), (0.22, 0.12), (0.10, 0.20), (0.12, 0.42),
          (0.20, 0.55), (0.12, 0.70), (-0.12, 0.70), (-0.20, 0.55),
          (-0.12, 0.42), (-0.10, 0.20), (-0.22, 0.12)],
    "r": [(-0.32, 0), (0.32, 0), (0.26, 0.12), (0.20, 0.15), (0.20, 0.62),
          (0.28, 0.66), (0.28, 0.86), (0.16, 0.86), (0.16, 0.76),
          (0.06, 0.76), (0.06, 0.86), (-0.06, 0.86), (-0.06, 0.76),
          (-0.16, 0.76), (-0.16, 0.86), (-0.28, 0.86), (-0.28, 0.66),
          (-0.20, 0.62), (-0.20, 0.15), (-0.26, 0.12)],
    "n": [(-0.32, 0), (0.32, 0), (0.24, 0.14), (0.16, 0.20), (0.22, 0.48),
          (0.20, 0.72), (0.08, 0.90), (-0.06, 0.94), (-0.12, 0.84),
          (-0.34, 0.66), (-0.30, 0.56), (-0.12, 0.60), (-0.18, 0.20),
          (-0.24, 0.14)],
    "b": [(-0.32, 0), (0.32, 0), (0.24, 0.12), (0.12, 0.18), (0.20, 0.52),
          (0.16, 0.70), (0.04, 0.86), (0.0, 0.96), (-0.04, 0.86),
          (-0.16, 0.70), (-0.20, 0.52), (-0.12, 0.18), (-0.24, 0.12)],
    "q": [(-0.34, 0), (0.34, 0), (0.26, 0.12), (0.14, 0.20), (0.20, 0.70),
          (0.32, 0.92), (0.16, 0.80), (0.08, 0.96), (0.0, 0.82),
          (-0.08, 0.96), (-0.16, 0.80), (-0.32, 0.92), (-0.20, 0.70),
          (-0.14, 0.20), (-0.26, 0.12)],
    "k": [(-0.34, 0), (0.34, 0), (0.26, 0.12), (0.14, 0.20), (0.22, 0.72),
          (0.06, 0.80), (0.06, 0.88), (0.14, 0.88), (0.14, 0.94),
          (0.06, 0.94), (0.06, 1.02), (-0.06, 1.02), (-0.06, 0.94),
          (-0.14, 0.94), (-0.14, 0.88), (-0.06, 0.88), (-0.06, 0.80),
          (-0.22, 0.72), (-0.14, 0.20), (-0.26, 0.12)],
}
_PIECE_H = {"p": 0.62, "r": 0.74, "n": 0.82, "b": 0.86, "q": 0.96,
            "k": 1.0}


def parse_fen(fen):
    """``{(file, rank): letter}`` of a FEN's placement field (files and
    ranks 0..7, rank 0 the first rank); letters as in the FEN."""
    out = {}
    rows = str(fen).split()[0].split("/")
    if len(rows) != 8:
        raise ValueError(f"chessboard: a FEN has 8 ranks, not {len(rows)}")
    for i, row in enumerate(rows):
        f = 0
        for ch in row:
            if ch.isdigit():
                f += int(ch)
            else:
                if ch.lower() not in _PIECE:
                    raise ValueError(f"chessboard: no piece {ch!r}")
                out[(f, 7 - i)] = ch
                f += 1
        if f != 8:
            raise ValueError(f"chessboard: rank {8 - i} has {f} files")
    return out


def build_chessboard(name, x=0.0, y=0.0, size=1.2, fen=None, flip=False,
                     tilt=0.55, light=None, dark=None, parent=None,
                     attach=None, attrs=None, prop_registry=None, **kwargs):
    """A board with a game on it; see the module docstring."""
    lc, dc = light or "#f0d9b5", dark or "#b58863"
    s = float(size)
    depth = s * float(tilt)          # how deep the board looks on screen
    near, far = s, s * 0.82          # its width at the near and far edges
    rim = 0.05

    def at(u, v):
        """(u across, v up the board), each 0..1 → stage."""
        wv = near + (far - near) * v
        return (x + (u - 0.5) * wv, y + 0.06 + v * depth)

    parts = []
    # the board's thickness and rim
    edge = [at(-rim / s, -rim / s), at(1 + rim / s, -rim / s),
            at(1 + rim / s, 1 + rim / s), at(-rim / s, 1 + rim / s)]
    parts.append(_poly([(edge[0][0], y), (edge[1][0], y), edge[1], edge[0]],
                       "#5b3a24"))
    parts.append(_poly(edge, "#6e4a2f"))
    for r in range(8):
        for f in range(8):
            q = [at(f / 8, r / 8), at((f + 1) / 8, r / 8),
                 at((f + 1) / 8, (r + 1) / 8), at(f / 8, (r + 1) / 8)]
            parts.append(_poly(q, dc if (f + r) % 2 == 0 else lc,
                               stroke=dc, sw=0.3))
    pieces = parse_fen(fen or DEFAULT_FEN)
    cell = s / 8
    # far ranks first, so nearer pieces stand in front
    order = sorted(pieces.items(),
                   key=lambda kv: -(7 - kv[0][1] if flip else kv[0][1]))
    for (f, r), ch in order:
        u = (7 - f if flip else f) + 0.5
        v = (7 - r if flip else r) + 0.45
        cx, cy = at(u / 8, v / 8)
        k = (near + (far - near) * v / 8) / near
        ph = cell * 1.12 * _PIECE_H[ch.lower()] * k
        white = ch.isupper()
        pts = [(cx + a * ph, cy + b * ph) for a, b in _PIECE[ch.lower()]]
        parts.append(_poly(pts, "#f8f5ec" if white else "#2d2a2a",
                           stroke="#2d2a2a" if white else "#111",
                           sw=SW * 0.55))
        if ch.lower() == "n":        # the knight's eye
            ex, ey = cx - 0.02 * ph, cy + 0.74 * ph
            parts.append(Circle(radius=0.035 * ph, stroke_width=0,
                                fill_color="#2d2a2a" if white else "#f8f5ec",
                                fill_opacity=1).move_to(_p(ex, ey)))
    group = VGroup(*parts)
    top = y + 0.06 + depth
    places = {"floor": _p(x, y), "surface": _p(x, top),
              "centre": _p(x, y + depth / 2)}
    group.pam_chess = dict(pieces)
    return _finish(group, name, "chessboard", x, y, top, places, parent,
                   attach, attrs)


# ─────────────────────────────────────────────────────────────────────────
#  poster and framed picture
# ─────────────────────────────────────────────────────────────────────────

def _knight_emblem(cx, cy, h, fill, stroke):
    pts = [(cx + a * h, cy + (b - 0.5) * h) for a, b in _PIECE["n"]]
    eye = Circle(radius=0.035 * h, stroke_width=0, fill_color=stroke,
                 fill_opacity=1).move_to(_p(cx - 0.02 * h,
                                            cy + 0.24 * h))
    return [_poly(pts, fill, stroke=stroke, sw=SW), eye]


def build_poster(name, x=0.0, y=0.0, width=1.5, height=2.0, title=None,
                 lines=None, emblem="knight", color=None, paper=None,
                 parent=None, attach=None, attrs=None, prop_registry=None,
                 **kwargs):
    """A poster on a wall; see the module docstring."""
    band = color or "#c0392b"
    pap = paper or "#fbf7ee"
    w, h = float(width), float(height)
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
    parts = [_box(x0, y0, x1, y1, pap),
             _box(x0, y1 - h * 0.30, x1, y1, band, sw=0)]
    words = title if title is not None else "CITY CHESS OPEN"
    tl = str(words).split("\n") if "\n" in str(words) else (
        str(words).rsplit(" ", 1) if len(str(words)) > 10 else [str(words)])
    th = h * 0.085
    for i, line in enumerate(tl):
        t = _fit(_text(line, th, "#fbf7ee", bold=True), w * 0.86)
        parts.append(t.move_to(_p(x, y1 - h * 0.10 - i * th * 1.5)))
    if emblem == "knight":
        parts += _knight_emblem(x, y + h * 0.02, h * 0.34, "#2d2a2a",
                                "#fbf7ee")
    body = lines if lines is not None else ["SAT  MARCH 14", "RATED · ALL AGES",
                                            "SCHOOL GYM"]
    for i, line in enumerate(body):
        t = _fit(_text(line, h * 0.048, INK), w * 0.84)
        parts.append(t.move_to(_p(x, y0 + h * 0.25 - i * h * 0.075)))
    # a pin at each top corner
    for px in (x0 + 0.08, x1 - 0.08):
        parts.append(Circle(radius=0.035, color=INK, stroke_width=1,
                            fill_color="#e74c3c", fill_opacity=1).move_to(
                                _p(px, y1 - 0.08)))
    group = VGroup(*parts)
    places = {"centre": _p(x, y), "surface": _p(x, y1),
              "floor": _p(x, y0)}
    return _finish(group, name, "poster", x, y, y1, places, parent,
                   attach, attrs)


def build_framed_picture(name, x=0.0, y=0.0, width=0.9, height=0.9,
                         subject="graph", layout="petersen", n=None,
                         caption=None, frame=None, mat=None, ink=None,
                         parent=None, attach=None, attrs=None,
                         prop_registry=None, **kwargs):
    """A small framed picture; see the module docstring."""
    fr = frame or "#3b2a1e"
    mt = mat or "#fbf8f0"
    ln = ink or "#2d3a4a"
    w, h = float(width), float(height)
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
    b = min(w, h) * 0.09
    parts = [_box(x0, y0, x1, y1, fr),
             _box(x0 + b, y0 + b, x1 - b, y1 - b, mt, sw=SW * 0.6)]
    # a nail and a wire
    parts.append(Line(_p(x0 + w * 0.25, y1 - b * 0.3), _p(x, y1 + h * 0.16),
                      color="#6b6b6b", stroke_width=1.2))
    parts.append(Line(_p(x1 - w * 0.25, y1 - b * 0.3), _p(x, y1 + h * 0.16),
                      color="#6b6b6b", stroke_width=1.2))
    parts.append(Circle(radius=0.03, color=INK, fill_color="#9a9a9a",
                        fill_opacity=1, stroke_width=1).move_to(
                            _p(x, y1 + h * 0.16)))
    if subject == "graph":
        V, E = graph_layout(layout, n or 10)
        cap = 0.16 if caption else 0.0
        rad = (min(w, h) - 2 * b) * 0.36
        gy = y + h * cap / 2
        pos = [(x + rad * a, gy + rad * c) for a, c in V]
        r = rad * 0.11
        for i, j in E:
            parts.append(Line(_p(*pos[i]), _p(*pos[j]), color=ln,
                              stroke_width=1.6))
        for px, py in pos:
            parts.append(Circle(radius=r, color=ln, stroke_width=1.2,
                                fill_color="#e67e22",
                                fill_opacity=1).move_to(_p(px, py)))
        if caption:
            t = _fit(_text(caption, h * 0.07, ln), w - 2.6 * b)
            parts.append(t.move_to(_p(x, y0 + b + h * 0.09)))
    group = VGroup(*parts)
    places = {"centre": _p(x, y), "surface": _p(x, y1), "floor": _p(x, y0)}
    return _finish(group, name, "framed_picture", x, y, y1, places, parent,
                   attach, attrs)


# ─────────────────────────────────────────────────────────────────────────
#  baseball cap
# ─────────────────────────────────────────────────────────────────────────

def build_baseball_cap(name, x=0.0, y=0.0, size=0.5, color=None,
                       bill=None, letter=None, facing="right",
                       parent=None, attach=None, attrs=None,
                       prop_registry=None, **kwargs):
    """A cap seen from the side, sitting on *y*; see the module docstring."""
    c = color or "#1f4e8c"
    bc = bill or c
    s = float(size)
    sg = -1.0 if str(facing) == "left" else 1.0
    # crown: half a dome over the band
    dome = Arc(radius=s * 0.5, start_angle=0, angle=math.pi,
               arc_center=_p(x, y + s * 0.06))
    pts = [tuple(q[:2]) for q in dome.get_points()[::3]]
    crown = _poly([(x - s * 0.5, y)] + pts + [(x + s * 0.5, y)], c)
    band = _box(x - s * 0.5, y, x + s * 0.5, y + s * 0.08, c, sw=SW * 0.6)
    brim = _poly([(x + sg * s * 0.42, y + s * 0.06),
                  (x + sg * s * 0.98, y + s * 0.02),
                  (x + sg * s * 0.96, y - s * 0.04),
                  (x + sg * s * 0.42, y)], bc)
    button = Circle(radius=s * 0.045, color=INK, fill_color=c,
                    fill_opacity=1, stroke_width=1).move_to(
                        _p(x, y + s * 0.58))
    seam = Line(_p(x - sg * s * 0.05, y + s * 0.54),
                _p(x + sg * s * 0.18, y + s * 0.08), color=INK,
                stroke_width=1.0)
    parts = [brim, crown, band, button, seam]
    if letter:
        t = _text(letter, s * 0.24, "#fbf7ee", bold=True)
        parts.append(t.move_to(_p(x + sg * s * 0.20, y + s * 0.30)))
    group = VGroup(*parts)
    places = {"floor": _p(x, y), "surface": _p(x, y + s * 0.6),
              "brim": _p(x + sg * s * 0.9, y)}
    return _finish(group, name, "baseball_cap", x, y, y + s * 0.6, places,
                   parent, attach, attrs)


# ─────────────────────────────────────────────────────────────────────────
#  school backpack
# ─────────────────────────────────────────────────────────────────────────

def build_school_backpack(name, x=0.0, y=-2.6, size=0.9, color=None,
                          pocket=None, parent=None, attach=None, attrs=None,
                          prop_registry=None, **kwargs):
    """A schoolbag on the floor; see the module docstring."""
    c = color or "#d35400"
    pc = pocket or "#2c3e50"
    s = float(size)
    w, h = s * 0.74, s
    x0, x1, top = x - w / 2, x + w / 2, y + h
    r = w * 0.32

    def rounded(ax, ay, bx, by, rad, n=6):
        pts = [(ax, ay), (bx, ay)]
        for k in range(n + 1):
            a = k * (math.pi / 2) / n
            pts.append((bx - rad + rad * math.cos(a), by - rad + rad * math.sin(a)))
        for k in range(n + 1):
            a = math.pi / 2 + k * (math.pi / 2) / n
            pts.append((ax + rad + rad * math.cos(a), by - rad + rad * math.sin(a)))
        return pts

    handle = Arc(radius=w * 0.16, start_angle=0, angle=math.pi,
                 arc_center=_p(x, top - 0.01), color=INK, stroke_width=SW * 1.6)
    body = _poly(rounded(x0, y, x1, top, r), c)
    flap = _poly([(x0 + 0.04, top - h * 0.36), (x1 - 0.04, top - h * 0.36)]
                 + [(x1 - 0.04 - r * 0.8 + r * 0.8 * math.cos(a),
                     top - h * 0.02 - r * 0.8 + r * 0.8 * math.sin(a))
                    for a in np.linspace(0, math.pi / 2, 5)]
                 + [(x0 + 0.04 + r * 0.8 + r * 0.8 * math.cos(a),
                     top - h * 0.02 - r * 0.8 + r * 0.8 * math.sin(a))
                    for a in np.linspace(math.pi / 2, math.pi, 5)], c)
    zip_top = Line(_p(x0 + w * 0.12, top - h * 0.14),
                   _p(x1 - w * 0.12, top - h * 0.14), color=INK,
                   stroke_width=1.2)
    front = _poly(rounded(x0 + w * 0.14, y + h * 0.08, x1 - w * 0.14,
                          y + h * 0.50, w * 0.12), pc)
    zip_front = Line(_p(x0 + w * 0.2, y + h * 0.40),
                     _p(x1 - w * 0.2, y + h * 0.40), color="#ecf0f1",
                     stroke_width=1.2)
    pull = _box(x1 - w * 0.26, y + h * 0.31, x1 - w * 0.21, y + h * 0.40,
                "#ecf0f1", sw=0.8)
    group = VGroup(handle, body, flap, zip_top, front, zip_front, pull)
    places = {"floor": _p(x, y), "surface": _p(x, top),
              "handle": _p(x, top + w * 0.16)}
    return _finish(group, name, "school_backpack", x, y, top, places,
                   parent, attach, attrs)


BUILDERS = {
    "school_backpack": build_school_backpack,
    "schoolbag": build_school_backpack,
    "bed": build_bed,
    "bookshelf": build_bookshelf,
    "bookcase": build_bookshelf,
    "side_table": build_side_table,
    "chessboard": build_chessboard,
    "chess_board": build_chessboard,
    "poster": build_poster,
    "framed_picture": build_framed_picture,
    "picture_frame": build_framed_picture,
    "baseball_cap": build_baseball_cap,
}
