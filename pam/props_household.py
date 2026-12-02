"""
PAM props_household.py
~~~~~~~~~~~~~~~~~~~~~~
Interactive props of Phase C4a (pam-characters-wardrobe-props_plan.tex):
a cup, a jug, a box and a book.  Each has a description in
``library/props/`` (its sockets, roles and affordances; see
``pam/props_library.py``) and a state machine in ``pam/prop_states.py``:

* ``cup`` (``mug``) and ``jug`` (``pitcher``): machine ``vessel``,
  states ``empty`` and ``filled``, and a display field ``level`` (0 to
  100) that rises and falls over the frames of a step, as the phone's
  viewer count climbs;
* ``box`` and ``book``: machine ``openable``, states ``closed`` and
  ``open``.

The props draw a new state or level with ``pam_draw_display(screen,
display)``, called by ``pam/prop_states.py``.  Each keeps one reference
shape (its body) whose corners say how the prop is drawn now (where,
how big, turned how far), so a cup tipped to the lips keeps its drink
inside it.  Every change sets the points of mobjects the prop already
has, so it may happen on any frame of a play.

Each carries ``pam_model``: what ``trace2blender.py`` builds for it.

     cup           jug            box (closed / open)     book (closed / open)
    ┌───┐        _┌────┐          ┌────────┐  ┃           ┌───┐  ┌────┬────┐
    │~~~│)       \│~~~~│)         ├────────┤  ┃──────┐    │ B │  │ ≡≡ │ ≡≡ │
    │   │         │    │          │        │  │      │    │   │  │ ≡≡ │ ≡≡ │
    └───┘         └────┘          └────────┘  └──────┘    └───┘  └────┴────┘
"""

from __future__ import annotations

import math

import numpy as np
from manim import (VGroup, Polygon, Line, Rectangle, ArcBetweenPoints, PI)

from pam.props_core import (PROP_DEFAULTS, _attach_pam_attrs, _apply_attrs,
                            _make_label)

SW = PROP_DEFAULTS["stroke_width"]

# sizes, in stage units (the model trace2blender.py builds from)
CUP = dict(width=0.14, height=0.17, wall=0.012, handle=0.06)
JUG = dict(width=0.20, height=0.30, wall=0.014, handle=0.08, spout=0.05)
BOX = dict(width=0.50, height=0.30, lid=0.06)
BOOK = dict(width=0.22, height=0.30, thick=0.04)


def _frame_of(body, w0, h0):
    """(origin, ux, uy) of a rectangle *body* built *w0* by *h0* with
    its corners in Manim's order (ur, ul, dl, dr), as it is drawn now:
    the center, and the vectors of its half width and half height."""
    v = body.get_vertices()
    ur, ul, dl = v[0][:2], v[1][:2], v[2][:2]
    c = (v[0][:2] + v[2][:2]) / 2
    ux = (ur - ul) / 2
    uy = (ul - dl) / 2
    return c, ux, uy


def _to_world(frame, pts):
    c, ux, uy = frame
    return [np.array([*(c + px * ux + py * uy), 0.0]) for px, py in pts]


def _hull(group):
    """The outline of *group* as drawn now, about the center of its
    bounding box: the convex hull of its control points.  Turned by any
    angle, its bounding box is the group's (Manim measures a box on the
    control points), so trace2blender.py keeps a turned cup where Manim
    has it."""
    pts = []
    for m in group.get_family():
        P = getattr(m, "points", None)
        if P is not None and len(P):
            pts.extend((float(p[0]), float(p[1])) for p in P)
    if not pts:
        return []
    pts = sorted(set((round(x, 5), round(y, 5)) for x, y in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    c = group.get_center()
    return [[round(x - float(c[0]), 4), round(y - float(c[1]), 4)]
            for x, y in hull]


def _swing(screen, display):
    """How far an openable prop is open, 0 to 1: its display's
    ``swing`` (0 to 100), else its state."""
    v = (display or {}).get("swing")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return min(1.0, max(0.0, float(v) / 100.0))
    return 1.0 if screen == "open" else 0.0


def _ref_rect(w, h, x, y, color, fill, opacity):
    r = Rectangle(width=w, height=h, color=color, fill_color=fill,
                  fill_opacity=opacity, stroke_width=SW)
    r.move_to(np.array([x, y, 0]))
    return r


# ─────────────────────────────────────────────────────────────────────────────
#  VESSELS: CUP and JUG
# ─────────────────────────────────────────────────────────────────────────────

def _vessel(name, ptype, m, x, y, color, drink, label, attrs, parent,
            attach, spout):
    """A cup or a jug standing on *y*: a cup's handle on the right; a
    jug's on the left and its spout on the right, so that whoever holds
    it by the handle pours away from themselves."""
    hs = -1 if spout else 1          # the side the handle is on
    w, h, wall = m["width"], m["height"], m["wall"]
    c = color or "#d8d2c4"
    cy = y + h / 2
    # the body: an outline, so the drink inside it shows
    body = _ref_rect(w, h, x, cy, c, "#2a2622", 0.55)
    # the drink: a polygon inside the walls, its height the level
    drink_col = drink or "#6b3b1c"
    liquid = Polygon(*[np.array([x, cy, 0])] * 4, color=drink_col,
                     fill_color=drink_col, fill_opacity=0.0,
                     stroke_width=0)
    handle = ArcBetweenPoints(np.array([x + hs * w / 2, cy + h * 0.30, 0]),
                              np.array([x + hs * w / 2, cy - h * 0.25, 0]),
                              angle=-hs * PI * 0.95, color=c,
                              stroke_width=SW + 1.0)
    parts = [body, liquid, handle]
    if spout:
        s = m["spout"]
        lip = Polygon(np.array([x + w / 2, cy + h / 2, 0]),
                      np.array([x + w / 2 + s, cy + h / 2 + s * 0.45, 0]),
                      np.array([x + w / 2, cy + h / 2 - s * 0.6, 0]),
                      color=c, fill_color=c, fill_opacity=0.9,
                      stroke_width=SW - 0.5)
        parts.append(lip)
    if label:
        parts.append(_make_label(label, x, y - 0.08))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})

    def draw(screen, display, _g=group):
        level = max(0, min(100, int(display.get("level") or 0)))
        fr = _frame_of(body, w, h)
        top = -1.0 + 2.0 * level / 100.0 * (1 - 2 * wall / h)
        bot = -1.0 + 2 * wall / h
        side = 1.0 - 2 * wall / w
        pts = [(-side, bot), (side, bot), (side, max(bot, top)),
               (-side, max(bot, top))]
        liquid.set_points_as_corners(_to_world(fr, pts + pts[:1]))
        liquid.set_fill(opacity=0.95 if level > 0 else 0.0)
        _g.pam_level = level

    group.pam_draw_display = draw
    group.pam_level = 0
    bc = body.get_center() - group.get_center()
    group.pam_model = {"kind": ptype, "width": w, "height": h,
                       "wall": wall, "spout": bool(spout),
                       "handle_side": "left" if spout else "right",
                       "body": [round(float(bc[0]), 4),
                                round(float(bc[1]), 4)],
                       "outline": _hull(group),
                       "colors": {"body": c, "drink": drink_col}}
    return _attach_pam_attrs(
        group, name, ptype, x, y, surface_y=y + h,
        attachments={"centre": np.array([x, cy, 0]),
                     "surface": np.array([x, y + h, 0]),
                     "floor": np.array([x, y, 0])},
        parent=parent, attach=attach, attrs=attrs)


def build_cup(name: str, x=0.0, y=-2.6, color=None, drink=None,
              label=None, parent=None, attach=None, attrs=None,
              prop_registry=None, **kwargs) -> VGroup:
    """A cup (a mug) standing on *y*, its handle on the right.

    color : the cup's color.  drink : the drink's color (default coffee).
    Its ``level`` (0 to 100) is a display field of machine ``vessel``::

        "cup": {"type": "cup", "x": 1.0, "y": -1.95,
                "state": "filled", "display": {"level": 80}}
    """
    return _vessel(name, "cup", CUP, x, y, color, drink, label, attrs,
                   parent, attach, spout=False)


def build_jug(name: str, x=0.0, y=-2.6, color=None, drink=None,
              label=None, parent=None, attach=None, attrs=None,
              prop_registry=None, **kwargs) -> VGroup:
    """A jug (a pitcher) standing on *y*: a tall vessel with its handle
    on the left and its spout on the right.  Default drink: water."""
    return _vessel(name, "jug", JUG, x, y, color or "#b8c4cc",
                   drink or "#7fb2d8", label, attrs, parent, attach,
                   spout=True)


# ─────────────────────────────────────────────────────────────────────────────
#  BOX  (a lid hinged at its back, the left edge)
# ─────────────────────────────────────────────────────────────────────────────

def build_box(name: str, x=0.0, y=-2.6, color=None, label=None,
              parent=None, attach=None, attrs=None, prop_registry=None,
              width=None, height=None, **kwargs) -> VGroup:
    """A box standing on *y*, with a lid hinged at its left edge.
    Closed, the lid lies on top; open, it stands up behind the hinge.
    Machine ``openable``; a container that hides what is in it while
    it is closed."""
    W = float(width or BOX["width"])
    H = float(height or BOX["height"])
    L = BOX["lid"] * W / BOX["width"]
    c = color or "#a0783c"
    body = _ref_rect(W, H, x, y + H / 2, c, "#6e5028", 1.0)
    lid = Polygon(*[np.array([x, y + H, 0])] * 4, color=c,
                  fill_color="#8a6432", fill_opacity=1.0, stroke_width=SW)
    parts = [lid, body]
    if label:
        parts.append(_make_label(label, x, y + H / 2))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})

    def lid_corners(t):
        """The lid's corners when it is open *t* (0 to 1): it turns up
        about its hinge (the body's top left corner) by 90 degrees."""
        c, ux, uy = _frame_of(body, W, H)
        ex = ux / np.linalg.norm(ux) if np.linalg.norm(ux) > 1e-9 else ux
        ey = uy / np.linalg.norm(uy) if np.linalg.norm(uy) > 1e-9 else uy
        hinge = c - ux + uy
        a = math.radians(90.0 * t)
        along = math.cos(a) * ex + math.sin(a) * ey     # the lid's length
        up = -math.sin(a) * ex + math.cos(a) * ey       # ... thickness
        k = np.linalg.norm(ux) / (W / 2) if W > 0 else 1.0
        lw, lt = W * k, L * k
        return [hinge, hinge + lw * along, hinge + lw * along + lt * up,
                hinge + lt * up]

    def draw(screen, display, _g=group):
        t = _swing(screen, display)
        P = lid_corners(t)
        lid.set_points_as_corners([np.array([*p, 0.0]) for p in P + P[:1]])
        _g.pam_open = t >= 0.5
        _g.pam_swing = t

    def point_at(name, t):
        # the lid's free edge, when the box is open t (0 to 1)
        if name == "lid_edge":
            P = lid_corners(t)
            p = (P[1] + P[2]) / 2
            return (float(p[0]), float(p[1]))
        return None

    def point(name, _g=group):
        # ... where it is now: a socket of the box's description,
        # measured exactly on the swinging lid
        return point_at(name, float(getattr(_g, "pam_swing", 0.0) or 0.0))

    group.pam_point = point
    group.pam_point_at = point_at
    group.pam_draw_display = draw
    draw("closed", {})
    group.pam_model = {"kind": "box", "width": W, "height": H, "lid": L,
                       "colors": {"body": c, "lid": "#8a6432"}}
    return _attach_pam_attrs(
        group, name, "box", x, y, surface_y=y + H + L,
        attachments={"centre": np.array([x, y + H / 2, 0]),
                     "surface": np.array([x, y + H + L, 0]),
                     "floor": np.array([x, y, 0])},
        parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  BOOK  (seen from the front: a cover closed, two pages open)
# ─────────────────────────────────────────────────────────────────────────────

def build_book(name: str, x=0.0, y=0.0, color=None, label=None,
               parent=None, attach=None, attrs=None, prop_registry=None,
               **kwargs) -> VGroup:
    """A book, its center on (x, y), seen from the front.  Closed, its
    cover (with *label*, a title, if given); open, two pages with lines
    of text, twice as wide, opening to the right of the spine.
    Machine ``openable``."""
    W, H = BOOK["width"], BOOK["height"]
    c = color or "#2f5d8a"
    # the reference shape: the left page / the cover (it never moves
    # against the book)
    cover = _ref_rect(W, H, x, y, c, c, 1.0)
    right = Polygon(*[np.array([x, y, 0])] * 4, color="#b8ad8e",
                    fill_color="#efe6cc", fill_opacity=0.0,
                    stroke_width=0)
    lines = VGroup(*[Line(np.array([x, y, 0]), np.array([x, y, 0]),
                          color="#5a5040", stroke_width=1.2)
                     for _ in range(10)])
    parts = [cover, right, lines]
    if label:
        t = _make_label(label, x, y + H * 0.2, color="#f0e0b0")
        if t.width > W * 0.8:
            t.scale(W * 0.8 / t.width)
        parts.append(t)
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    title = parts[3] if label else None

    def draw(screen, display, _g=group):
        fr = _frame_of(cover, W, H)
        t = _swing(screen, display)
        _g.pam_swing = t
        is_open = t > 0.0
        if is_open:
            cover.set_fill(color="#efe6cc", opacity=1.0)
            cover.set_stroke(color="#b8ad8e")
            e = 1.0 + 2.0 * t       # the right page, unfolding
            pts = [(1.0, -1.0), (e, -1.0), (e, 1.0), (1.0, 1.0)]
            right.set_points_as_corners(_to_world(fr, pts + pts[:1]))
            right.set_fill(opacity=1.0)
            right.set_stroke(width=SW, opacity=1.0)
        else:
            cover.set_fill(color=c, opacity=1.0)
            cover.set_stroke(color=c)
            pts = [(0.9, -0.95), (1.0, -0.95), (1.0, 0.95), (0.9, 0.95)]
            right.set_points_as_corners(_to_world(fr, pts + pts[:1]))
            right.set_fill(opacity=0.0)
            right.set_stroke(width=0, opacity=0.0)
        for i, ln in enumerate(lines):
            page = 0 if i < 5 else 2
            yy = 0.55 - 0.25 * (i % 5)
            if t >= 1.0 or (is_open and page == 0):
                a, b = _to_world(fr, [(page - 0.75, yy), (page + 0.75, yy)])
            else:           # out of sight, inside the cover
                a, b = _to_world(fr, [(-0.5, yy), (0.5, yy)])
            ln.put_start_and_end_on(a, b)
            ln.set_stroke(opacity=1.0 if (is_open and (page == 0
                                                        or t >= 1.0))
                          else 0.0)
        if title is not None:
            title.set_opacity(0.0 if is_open else 1.0)
        _g.pam_open = t >= 0.5

    def point_at(name, t):
        # the free edge of the cover, or of the page that opens
        if name == "edge":
            fr = _frame_of(cover, W, H)
            p = _to_world(fr, [(1.0 + 2.0 * t, 0.0)])[0]
            return (float(p[0]), float(p[1]))
        return None

    def point(name, _g=group):
        return point_at(name, float(getattr(_g, "pam_swing", 0.0) or 0.0))

    group.pam_point = point
    group.pam_point_at = point_at
    group.pam_draw_display = draw
    draw("closed", {})
    group.pam_model = {"kind": "book", "width": W, "height": H,
                       "thick": BOOK["thick"],
                       "colors": {"cover": c, "page": "#efe6cc"}}
    return _attach_pam_attrs(
        group, name, "book", x, y, surface_y=y + H / 2,
        attachments={"centre": np.array([x, y, 0]),
                     "surface": np.array([x, y + H / 2, 0])},
        parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  DOOR, open and closed  (pam/props_furniture.py builds it)
# ─────────────────────────────────────────────────────────────────────────────

def door_drawer(group, panel, handle, door_w, door_h):
    """``draw(screen, display)`` for a door (``build_door``): closed,
    the panel fills the doorway; open, it has swung toward us on its
    hinge (the left edge) and shows edge-on as a narrow panel, the dark
    doorway behind it.  Used only by a door whose item has a state
    (machine ``openable``); a door that never changes state is drawn as
    it always was."""
    from manim import Rectangle as _R
    state = {"doorway": None}

    def draw(screen, display, _g=group):
        fr = _frame_of(panel, door_w, door_h) if state["doorway"] is None \
            else _frame_of(state["doorway"], door_w, door_h)
        if state["doorway"] is None:
            # the doorway: what the panel covered, dark (added in front
            # of nothing: it is the group's first part, drawn first)
            dw = _R(width=door_w, height=door_h, color=panel.get_color(),
                    fill_color="#0d1218", fill_opacity=0.0,
                    stroke_width=0)
            dw.move_to(panel.get_center())
            _g.add_to_back(dw)
            state["doorway"] = dw
        dw = state["doorway"]
        t = _swing(screen, display)
        is_open = t > 0.0
        k = 1.0 - 0.72 * t      # the panel, swung toward us, narrows
        pts = [(-1.0, -1.0), (-1.0 + 2 * k, -1.0), (-1.0 + 2 * k, 1.0),
               (-1.0, 1.0)]
        panel.set_points_as_corners(_to_world(fr, pts + pts[:1]))
        dw.set_fill(opacity=0.95 if is_open else 0.0)
        hx = -1.0 + 2 * k - 0.3 * k     # near the free edge
        hy = (0.45 * door_h - door_h / 2) / (door_h / 2)
        a, b = _to_world(fr, [(hx, hy - 0.08), (hx, hy + 0.08)])
        handle.put_start_and_end_on(a, b)
        _g.pam_open = t >= 0.5
        _g.pam_swing = t

    def point_at(name, t):
        if name != "handle":
            return None
        ref = state["doorway"] if state["doorway"] is not None else panel
        fr = _frame_of(ref, door_w, door_h)
        k = 1.0 - 0.72 * t
        hy = (0.45 * door_h - door_h / 2) / (door_h / 2)
        p = _to_world(fr, [(-1.0 + 2 * k - 0.3 * k, hy)])[0]
        return (float(p[0]), float(p[1]))

    def point(name, _g=group):
        if name == "handle" and state["doorway"] is not None:
            p = handle.get_center()
            return (float(p[0]), float(p[1]))
        return None

    group.pam_point = point
    group.pam_point_at = point_at
    return draw
