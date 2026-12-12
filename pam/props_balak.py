"""
PAM props_balak.py
~~~~~~~~~~~~~~~~~~
The *Balak and Balaam* props of Phase C4b
(pam-characters-wardrobe-props_plan.tex).

Layered props (``pam/props_layers.py``: drawn whole, each frame showing
the layers its display asks for, so Blender builds the same layers):

* ``taxi_meter``: the donkey's brass meter.  Machine ``meter``, states
  ``running`` (its flag up) and ``stopped`` (flag down); display fields
  ``tick`` (its needle, one of eight places: ticking is a number that
  climbs), ``fare`` (three seven-segment digits), ``flip`` (the shekel
  on its dial turns over once for every 100: a ding) and ``flag``
  (follows the state, 0 up, 100 down).
* ``receipt``: a long papyrus strip.  Machine ``printout``; display
  ``length`` (0 to 100: how much of it is out, in ten lengths).
* ``punch_card``: a loyalty card with ten icons, the tenth a star.
  Machine ``punch_card``; display ``punched`` (how many holes).
* ``prop_array``: a row of props of one type (``of``) at ``positions``,
  the first ``shown`` of them shown.  Machine ``array``; display
  ``shown``.  With ``"with": "smoke"`` each carries a plume.

Plain props: ``smoke``, ``whip``, ``ribs`` (foil-wrapped), ``sign``,
``tumbleweed``, ``steps``, ``hill``, ``bull``, ``ram`` and ``pen`` (a
livestock fence).  Phase C4b2 adds ``wall``: a stone wall with a place
to pin a notice on (``pin``) and a top to stand on (``top``): the taxi
stand's wall, where the donkey reads her scroll, and the terrace.
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, Polygon, Line, Circle, Ellipse, ArcBetweenPoints, \
    VMobject

from pam.props_core import (PROP_DEFAULTS, _attach_pam_attrs, _apply_attrs,
                            _make_label)
from pam import props_layers as _layers

SW = PROP_DEFAULTS["stroke_width"]


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


def _poly(pts, color, fill=None, opacity=1.0, sw=SW):
    return Polygon(*[_p(*q) for q in pts], color=color,
                   fill_color=fill or color, fill_opacity=opacity,
                   stroke_width=sw)


def _line(a, b, color, sw=SW):
    return Line(_p(*a), _p(*b), color=color, stroke_width=sw)


def _path(pts, color, sw=SW):
    m = VMobject(color=color, stroke_width=sw)
    m.set_points_as_corners([_p(*q) for q in pts])
    return m


# ─────────────────────────────────────────────────────────────────────────────
#  TAXI METER
# ─────────────────────────────────────────────────────────────────────────────

METER = dict(half_w=0.33, height=0.40, body_w=0.30, body_h=0.22)

# seven segments: (from, to) in a digit cell 1 wide and 2 high
SEGMENTS = {"a": ((0, 2), (1, 2)), "b": ((1, 2), (1, 1)),
            "c": ((1, 1), (1, 0)), "d": ((0, 0), (1, 0)),
            "e": ((0, 0), (0, 1)), "f": ((0, 1), (0, 2)),
            "g": ((0, 1), (1, 1))}
DIGITS = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc",
          5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}


def build_taxi_meter(name: str, x=0.0, y=0.0, color=None, label=None,
                     parent=None, attach=None, attrs=None,
                     prop_registry=None, display=None, **kwargs) -> VGroup:
    """The brass taxi meter: a box on its base at (*x*, *y*), a dial
    with a needle on the left, a window of three digits on the right, a
    shekel above the window, a slot on top (``outlet``: what it prints
    comes out there) and a flag on the right (``flag``: up while it
    runs, down when it is stopped)."""
    m = METER
    hw, H, bw, bh = m["half_w"], m["height"], m["body_w"], m["body_h"]
    brass = color or "#c9a227"
    dark = "#5c4410"
    # (wide enough for the flag when it is down, either way round)
    ref = _layers.reference_rect(x - hw, y, x + hw, y + H)
    body = _poly([(x - bw / 2, y), (x + bw / 2, y), (x + bw / 2, y + bh),
                  (x - bw / 2, y + bh)], dark, brass, 1.0)
    foot = _poly([(x - bw / 2 - 0.02, y), (x + bw / 2 + 0.02, y),
                  (x + bw / 2 + 0.02, y + 0.025),
                  (x - bw / 2 - 0.02, y + 0.025)], dark, "#8a6a18", 1.0)
    slot = _line((x - 0.12, y + bh), (x - 0.04, y + bh), "#1a1206", SW + 2)
    dc = (x - 0.075, y + 0.115)
    dial = Circle(radius=0.058, color=dark, fill_color="#f4ecd0",
                  fill_opacity=1.0, stroke_width=SW).move_to(_p(*dc))
    hub = Circle(radius=0.009, color="#1a1206", fill_color="#1a1206",
                 fill_opacity=1.0, stroke_width=0).move_to(_p(*dc))
    win_c = (x + 0.065, y + 0.075)
    win = _poly([(win_c[0] - 0.065, win_c[1] - 0.035),
                 (win_c[0] + 0.065, win_c[1] - 0.035),
                 (win_c[0] + 0.065, win_c[1] + 0.035),
                 (win_c[0] - 0.065, win_c[1] + 0.035)], dark, "#1a1206",
                1.0)
    pole = _line((x + bw / 2, y + bh - 0.02), (x + bw / 2 + 0.03,
                                               y + bh - 0.02), dark, SW + 1)
    base = [ref, foot, body, slot, dial, hub, win, pole]
    layers = []
    # the needle: eight places, one a tick
    for k in range(8):
        a = math.radians(90 - 45 * k)
        tip = (dc[0] + 0.046 * math.cos(a), dc[1] + 0.046 * math.sin(a))
        layers.append((f"needle{k}", [_line(dc, tip, "#b01818", SW)],
                       {"field": "tick", "mod": 8, "min": k, "max": k + 1}))
    # the fare: three digits, hundreds to ones
    cw, ch = 0.022, 0.022
    for pos, div in enumerate((100, 10, 1)):
        ox = win_c[0] - 0.045 + pos * 0.037 - cw / 2
        oy = win_c[1] - ch
        for dgt in range(10):
            segs = [_line((ox + SEGMENTS[s][0][0] * cw,
                           oy + SEGMENTS[s][0][1] * ch),
                          (ox + SEGMENTS[s][1][0] * cw,
                           oy + SEGMENTS[s][1][1] * ch), "#ffb020", 1.6)
                    for s in DIGITS[dgt]]
            layers.append((f"fare{pos}_{dgt}", segs,
                           {"field": "fare", "div": div, "mod": 10,
                            "min": dgt, "max": dgt + 1}))
    # the shekel above the window: six phases of a turn over, one for
    # every 100 of "flip"
    coin_c = (win_c[0], y + bh + 0.04)
    bins = (0, 17, 34, 50, 67, 84, 100)
    for b in range(6):
        u = (bins[b] + bins[b + 1]) / 200.0
        wid = max(0.012, 0.05 * abs(math.cos(2 * math.pi * u)))
        lift = 0.07 * math.sin(math.pi * u)
        coin = Ellipse(width=wid, height=0.05, color="#7d7d7d",
                       fill_color="#dcdcdc", fill_opacity=1.0,
                       stroke_width=SW - 0.5).move_to(
            _p(coin_c[0], coin_c[1] + lift))
        layers.append((f"coin{b}", [coin],
                       {"field": "flip", "mod": 100, "min": bins[b],
                        "max": bins[b + 1]}))
    # the flag: up, half way, down
    px, py = x + bw / 2 + 0.03, y + bh - 0.02
    for k, (lo, hi, ang) in enumerate(((0, 34, 90), (34, 67, 45),
                                       (67, 101, 0))):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        L, T = 0.15, 0.07
        stem = _line((px, py), (px + 0.06 * ux, py + 0.06 * uy), dark, SW)
        q0 = (px + 0.06 * ux, py + 0.06 * uy)
        plate = _poly([q0, (q0[0] + (L - 0.06) * ux, q0[1] + (L - 0.06) * uy),
                       (q0[0] + (L - 0.06) * ux + T * vx,
                        q0[1] + (L - 0.06) * uy + T * vy),
                       (q0[0] + T * vx, q0[1] + T * vy)], "#6b0d0d",
                      "#c62828", 1.0)
        layers.append((f"flag{k}", [stem, plate],
                       {"field": "flag", "min": lo, "max": hi}))
    parts = list(base) + [mob for _, mobs, _ in layers for mob in mobs]
    if label:
        parts.append(_make_label(label, x, y - 0.08))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    disp = {"tick": 0, "fare": 0, "flip": 0, "flag": 0}
    disp.update(display or {})
    _layers.make_layered(group, "taxi_meter", base, layers, disp,
                         extra={"colors": {"body": brass}})
    _layers.turning_sockets(group, "taxi_meter")
    return _attach_pam_attrs(
        group, name, "taxi_meter", x, y, surface_y=y + bh,
        attachments={"centre": _p(x, y + bh / 2),
                     "surface": _p(x, y + bh), "floor": _p(x, y)},
        parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  RECEIPT
# ─────────────────────────────────────────────────────────────────────────────

RECEIPT = dict(length=1.2, width=0.10)


def build_receipt(name: str, x=0.0, y=0.0, color=None, length=None,
                  label=None, parent=None, attach=None, attrs=None,
                  prop_registry=None, display=None, **kwargs) -> VGroup:
    """A long papyrus receipt lying along x, centered at (*x*, *y*),
    its ``end`` on the left.  Its display ``length`` (0 to 100) says how
    much of it is out, from that end, in ten lengths; 0 is none."""
    L = float(length or RECEIPT["length"])
    w = RECEIPT["width"]
    paper = color or "#efe6c8"
    ink = "#6a5a3a"
    ref = _layers.reference_rect(x - L / 2, y - w / 2, x + L / 2, y + w / 2)
    layers = []
    seg = L / 10
    for i in range(10):
        x0 = x - L / 2 + i * seg
        wob = 0.006 * (1 if i % 2 else -1)
        sheet = _poly([(x0, y - w / 2 + wob), (x0 + seg, y - w / 2 - wob),
                       (x0 + seg, y + w / 2 - wob), (x0, y + w / 2 + wob)],
                      "#b8a878", paper, 1.0, SW - 0.8)
        lines = [_line((x0 + 0.015, y + dy), (x0 + seg * (0.55 + 0.35 *
                                                          ((i + k) % 2)),
                                              y + dy), ink, 1.0)
                 for k, dy in enumerate((0.025, 0.0, -0.025))]
        layers.append((f"length{i}", [sheet] + lines,
                       {"field": "length", "min": 10 * i + 1}))
    parts = [ref] + [mob for _, mobs, _ in layers for mob in mobs]
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    disp = {"length": 100}
    disp.update(display or {})
    _layers.make_layered(group, "receipt", [ref], layers, disp,
                         extra={"colors": {"body": paper}})
    _layers.turning_sockets(group, "receipt")
    return _attach_pam_attrs(
        group, name, "receipt", x, y, surface_y=y + w / 2,
        attachments={"centre": _p(x, y)}, parent=parent, attach=attach,
        attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  PUNCH CARD
# ─────────────────────────────────────────────────────────────────────────────

CARD = dict(width=0.40, height=0.26)


def _bolt(cx, cy, s, color):
    return _path([(cx + 0.3 * s, cy + s), (cx - 0.25 * s, cy + 0.05 * s),
                  (cx + 0.2 * s, cy + 0.05 * s), (cx - 0.3 * s, cy - s)],
                 color, 1.6)


def _star(cx, cy, r, color):
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return _poly(pts, color, "#e8b820", 1.0, 1.2)


def build_punch_card(name: str, x=0.0, y=0.0, color=None, title=None,
                     label=None, parent=None, attach=None, attrs=None,
                     prop_registry=None, display=None, free=None,
                     front=None, **kwargs) -> VGroup:
    """A loyalty card centered at (*x*, *y*): ten little lightning
    bolts in two rows, the tenth a star (the free one), and a hole
    punched through each of the first ``punched`` (display, 0 to 10).
    *title* is printed across the top.

    *free* (Dec 2026; optional): the words printed under the tenth,
    ``"FREE CURSE!"``.  The card is drawn for a close insert then: a
    little taller, ten bigger bolts (the tenth ringed, and no star) and
    bigger holes, so that the bolts, the holes and the words read.
    *front* (true): the card is drawn over the figures at its depth, so
    that the hand and the robe of whoever holds it do not cover it."""
    if free:
        return _punch_card_free(name, x, y, color, title, label, parent,
                                attach, attrs, display, str(free), front)
    W, H = CARD["width"], CARD["height"]
    paper = color or "#f3e9cf"
    ink = "#7a2e8a"
    card = _poly([(x - W / 2, y - H / 2), (x + W / 2, y - H / 2),
                  (x + W / 2, y + H / 2), (x - W / 2, y + H / 2)],
                 "#8a7a5a", paper, 1.0, SW - 0.5)
    band = _poly([(x - W / 2 + 0.02, y + H / 2 - 0.065),
                  (x + W / 2 - 0.02, y + H / 2 - 0.065),
                  (x + W / 2 - 0.02, y + H / 2 - 0.02),
                  (x - W / 2 + 0.02, y + H / 2 - 0.02)], ink, ink, 0.85, 0)
    base, layers = [card, band], []
    for i in range(10):
        row, col = divmod(i, 5)
        cx = x - W / 2 + 0.06 + col * (W - 0.12) / 4
        cy = y + 0.01 - row * 0.085
        base.append(_star(cx, cy, 0.03, ink) if i == 9
                    else _bolt(cx, cy, 0.028, ink))
        hole = Circle(radius=0.016, color="#3a3020", fill_color="#2a2418",
                      fill_opacity=1.0, stroke_width=0.8).move_to(
            _p(cx, cy))
        layers.append((f"hole{i}", [hole],
                       {"field": "punched", "min": i + 1}))
    parts = list(base) + [mob for _, mobs, _ in layers for mob in mobs]
    if title:
        words = _make_label(title, x, y + H / 2 - 0.042, color="#f8f0dc",
                            font_size=12)
        words.scale_to_fit_width(W - 0.08)
        if words.height > 0.035:
            words.scale_to_fit_height(0.035)
        words.move_to(_p(x, y + H / 2 - 0.042))
        parts.append(words)
    if label:
        parts.append(_make_label(label, x, y - H / 2 - 0.08))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    disp = {"punched": 0}
    disp.update(display or {})
    _layers.make_layered(group, "punch_card", base, layers, disp,
                         extra={"colors": {"body": paper}})
    _layers.turning_sockets(group, "punch_card")
    return _attach_pam_attrs(
        group, name, "punch_card", x, y, surface_y=y + H / 2,
        attachments={"centre": _p(x, y)}, parent=parent, attach=attach,
        attrs=attrs)


# (Dec 2026) the card drawn for a close insert: ``free`` gives the words
# under the tenth bolt
CARD_FREE = dict(width=0.40, height=0.30)


def _punch_card_free(name, x, y, color, title, label, parent, attach, attrs,
                     display, free, front):
    W, H = CARD_FREE["width"], CARD_FREE["height"]
    paper = color or "#f3e9cf"
    ink = "#7a2e8a"
    card = _poly([(x - W / 2, y - H / 2), (x + W / 2, y - H / 2),
                  (x + W / 2, y + H / 2), (x - W / 2, y + H / 2)],
                 "#8a7a5a", paper, 1.0, SW - 0.5)
    top = y + H / 2
    band = _poly([(x - W / 2 + 0.02, top - 0.065),
                  (x + W / 2 - 0.02, top - 0.065),
                  (x + W / 2 - 0.02, top - 0.02),
                  (x - W / 2 + 0.02, top - 0.02)], ink, ink, 0.85, 0)
    base, layers = [card, band], []
    step = (W - 0.10) / 4
    rows = (top - 0.110, top - 0.188)
    for i in range(10):
        row, col = divmod(i, 5)
        cx = x - W / 2 + 0.05 + col * step
        cy = rows[row]
        base.append(_bolt(cx, cy, 0.030, ink))
        if i == 9:
            ring = Circle(radius=0.036, color=ink, fill_opacity=0.0,
                           stroke_width=1.0).move_to(_p(cx, cy))
            base.append(ring)
        hole = Circle(radius=0.019, color="#3a3020", fill_color="#2a2418",
                      fill_opacity=1.0, stroke_width=0.8).move_to(
            _p(cx + 0.012, cy - 0.012))
        layers.append((f"hole{i}", [hole],
                       {"field": "punched", "min": i + 1}))
    # the words under the tenth, right-aligned with the card's last bolt
    words = _make_label(free, x, y, color=ink, font_size=24)
    words.scale_to_fit_height(0.026)
    if words.width > W - 0.10:
        words.scale_to_fit_width(W - 0.10)
    right = x - W / 2 + 0.05 + 4 * step + 0.036
    words.move_to(_p(right - words.width / 2, rows[1] - 0.060))
    base.append(words)
    parts = list(base) + [mob for _, mobs, _ in layers for mob in mobs]
    if title:
        t = _make_label(title, x, top - 0.042, color="#f8f0dc",
                        font_size=12)
        t.scale_to_fit_width(W - 0.08)
        if t.height > 0.035:
            t.scale_to_fit_height(0.035)
        t.move_to(_p(x, top - 0.042))
        parts.append(t)
    if label:
        parts.append(_make_label(label, x, y - H / 2 - 0.08))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    disp = {"punched": 0}
    disp.update(display or {})
    _layers.make_layered(group, "punch_card", base, layers, disp,
                         extra={"colors": {"body": paper}})
    _layers.turning_sockets(group, "punch_card")
    if front:
        group.pam_z_lift = 20.0
    return _attach_pam_attrs(
        group, name, "punch_card", x, y, surface_y=y + H / 2,
        attachments={"centre": _p(x, y)}, parent=parent, attach=attach,
        attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  SMOKE, and a ROW OF PROPS that accumulates
# ─────────────────────────────────────────────────────────────────────────────

def _smoke_parts(x, y, s=1.0, color=None):
    c = color or "#8f8a84"
    out = []
    for k, (dx, dy, r) in enumerate(((0.0, 0.10, 0.07), (0.05, 0.24, 0.09),
                                     (0.13, 0.40, 0.11),
                                     (0.24, 0.58, 0.12))):
        out.append(Circle(radius=r * s, color=c, fill_color=c,
                          fill_opacity=0.45 - 0.07 * k, stroke_width=0)
                   .move_to(_p(x + dx * s, y + dy * s)))
    return out


def build_smoke(name: str, x=0.0, y=0.0, color=None, size=1.0,
                label=None, parent=None, attach=None, attrs=None,
                prop_registry=None, **kwargs) -> VGroup:
    """A plume of greasy smoke rising from (*x*, *y*), drifting right."""
    group = VGroup(*_smoke_parts(x, y, float(size or 1.0), color))
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "smoke", x, y, surface_y=y,
                             parent=parent, attach=attach, attrs=attrs)


def build_prop_array(name: str, x=0.0, y=0.0, of="altar", count=None,
                     positions=None, spacing=None, item=None, label=None,
                     parent=None, attach=None, attrs=None,
                     prop_registry=None, display=None, **kwargs) -> VGroup:
    """A row of props of type *of*, the first ``shown`` (display) of
    them shown: seven altars, then fourteen, then twenty-one.

    positions : ``[[dx, dy], ...]`` from (*x*, *y*), one for each
                prop; or *count* props *spacing* ``[dx, dy]`` apart
                (default ``[0.6, 0]``), the row centered on *x*.  (A
                row is a stateful prop that stands on its item's *y*:
                the bottom of the whole row is put there, its middle
                at *x*.)
    item      : keys passed to every prop's builder (``width``, ...).
    with      : ``"smoke"``: a plume rises from the top of each.
    """
    from pam.props import build_prop
    if positions is None:
        n = int(count or 7)
        sx, sy = (spacing or [0.6, 0.0])[:2]
        # (centered on x, as a stateful prop is placed)
        positions = [[(i - (n - 1) / 2) * float(sx), i * float(sy)]
                     for i in range(n)]
    smoke = kwargs.get("with") == "smoke"
    layers, mobs = [], []
    for i, (dx, dy) in enumerate(positions):
        p = build_prop(f"{name}#{i}", type=of, x=x + float(dx),
                       y=y + float(dy), **dict(item or {}))
        group_i = [p]
        if smoke:
            top = float(p.get_top()[1])
            group_i += _smoke_parts(float(p.get_center()[0]), top,
                                    float((item or {}).get("smoke", 0.7)))
        layers.append((f"item{i}", group_i, {"field": "shown",
                                             "min": i + 1}))
        mobs += group_i
    if label:
        mobs.append(_make_label(label, x, y - 0.12))
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    disp = {"shown": len(positions)}
    disp.update(display or {})
    _layers.make_layered(group, "prop_array", [], layers, disp,
                         extra={"of": of, "count": len(positions)})
    group.pam_items = [m[0] for _, m, _ in layers]
    _layers.anchor_at_origin(group, x, y)      # put by (x, y), not its center
    return _attach_pam_attrs(group, name, "prop_array", x, y,
                             surface_y=float(group.get_top()[1]),
                             parent=parent, attach=attach, attrs=attrs)


# ─────────────────────────────────────────────────────────────────────────────
#  PLAIN PROPS
# ─────────────────────────────────────────────────────────────────────────────

def build_whip(name: str, x=0.0, y=0.0, color=None, label=None,
               parent=None, attach=None, attrs=None, prop_registry=None,
               **kwargs) -> VGroup:
    """A short whip lying along x at (*x*, *y*): a handle on the left
    (``grip``) and a lash that curls to its ``tip`` on the right."""
    c = color or "#5a3a1a"
    handle = _line((x - 0.22, y), (x - 0.06, y), c, SW + 2.5)
    lash = VMobject(color="#3a2410", stroke_width=SW)
    lash.set_points_smoothly([_p(x - 0.06, y), _p(x + 0.05, y + 0.04),
                              _p(x + 0.14, y + 0.0), _p(x + 0.20, y - 0.05),
                              _p(x + 0.24, y - 0.02)])
    group = VGroup(handle, lash)
    _apply_attrs(group, attrs or {})
    _layers.turning_sockets(group, "whip")
    return _attach_pam_attrs(group, name, "whip", x, y, surface_y=y,
                             parent=parent, attach=attach, attrs=attrs)


def build_ribs(name: str, x=0.0, y=0.0, color=None, label=None,
               parent=None, attach=None, attrs=None, prop_registry=None,
               **kwargs) -> VGroup:
    """Leftover ribs wrapped in foil, carried like a football: a shiny
    lozenge with two bone ends sticking out."""
    foil = color or "#c8ccd2"
    body = _poly([(x - 0.15, y), (x - 0.09, y + 0.07), (x + 0.09, y + 0.07),
                  (x + 0.15, y), (x + 0.09, y - 0.07), (x - 0.09, y - 0.07)],
                 "#8a9098", foil, 1.0, SW - 0.5)
    crinkle = [_path([(x - 0.08, y + 0.04), (x - 0.03, y + 0.01),
                      (x + 0.02, y + 0.04), (x + 0.07, y + 0.01)],
                     "#f4f6f8", 1.2),
               _path([(x - 0.07, y - 0.03), (x - 0.02, y - 0.05),
                      (x + 0.04, y - 0.02)], "#9aa0a8", 1.2)]
    bones = [_line((x + 0.14, y + 0.03), (x + 0.21, y + 0.06), "#efe6d0",
                   SW + 1.5),
             _line((x + 0.14, y - 0.02), (x + 0.21, y - 0.03), "#efe6d0",
                   SW + 1.5)]
    group = VGroup(*bones, body, *crinkle)
    _apply_attrs(group, attrs or {})
    _layers.turning_sockets(group, "ribs")
    return _attach_pam_attrs(group, name, "ribs", x, y, surface_y=y + 0.07,
                             parent=parent, attach=attach, attrs=attrs)


def build_sign(name: str, x=0.0, y=-2.6, text=None, color=None,
               width=1.1, height=0.32, post=0.9, label=None, parent=None,
               attach=None, attrs=None, prop_registry=None,
               **kwargs) -> VGroup:
    """A sign on a post standing on *y*: a board *width* by *height*
    with *text* on it, its bottom *post* above the ground."""
    c = color or "#6e4a26"
    pole = _line((x, y), (x, y + post), c, SW + 3)
    board = _poly([(x - width / 2, y + post), (x + width / 2, y + post),
                   (x + width / 2, y + post + height),
                   (x - width / 2, y + post + height)], "#3a2614",
                  "#d8c08a", 1.0, SW)
    parts = [pole, board]
    words = text or label
    if words:
        parts.append(_make_label(str(words), x, y + post + height / 2,
                                 color="#2a1a0a", font_size=10))
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "sign", x, y,
                             surface_y=y + post + height,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def build_tumbleweed(name: str, x=0.0, y=-2.6, color=None, size=1.0,
                     label=None, parent=None, attach=None, attrs=None,
                     prop_registry=None, **kwargs) -> VGroup:
    """A tumbleweed resting on *y*: a ball of dry tangled arcs.  It
    rolls with a ``prop_transition`` that moves it and spins it."""
    r = 0.16 * float(size or 1.0)
    c = color or "#a88a4a"
    cy = y + r
    arcs = [Circle(radius=r, color=c, stroke_width=SW - 0.5)
            .move_to(_p(x, cy))]
    for k in range(7):
        a0 = k * 2 * math.pi / 7
        a1 = a0 + 2.3
        arcs.append(ArcBetweenPoints(
            _p(x + r * 0.95 * math.cos(a0), cy + r * 0.95 * math.sin(a0)),
            _p(x + r * 0.95 * math.cos(a1), cy + r * 0.95 * math.sin(a1)),
            angle=1.1, color=c, stroke_width=1.3))
    group = VGroup(*arcs)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "tumbleweed", x, y,
                             surface_y=y + 2 * r,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def build_steps(name: str, x=0.0, y=-2.6, count=5, rise=0.18, run=0.32,
                width=None, color=None, facing="right", label=None,
                parent=None, attach=None, attrs=None, prop_registry=None,
                **kwargs) -> VGroup:
    """A flight of *count* stone steps standing on *y*, centered on *x*,
    climbing toward *facing* (``"right"``: the foot on the left, the
    top on the right), each *rise* high and *run* deep.  Named places
    (``pam_point``): ``foot`` (the ground where the first step starts),
    ``step1`` ... ``step<count>`` (the middle of each tread), ``top``
    (the top tread)."""
    n = max(1, int(count))
    s = 1 if facing != "left" else -1
    total = n * run
    x0 = x - s * total / 2
    c = color or "#8a8478"
    pts = [(x0, y)]
    for k in range(n):
        pts.append((x0 + s * k * run, y + (k + 1) * rise))
        pts.append((x0 + s * (k + 1) * run, y + (k + 1) * rise))
    pts.append((x0 + s * total, y))
    stone = _poly(pts, "#5f5a52", c, 1.0, SW)
    edges = [_line((x0 + s * k * run, y + (k + 1) * rise),
                   (x0 + s * k * run, y), "#6e6960", 1.2)
             for k in range(1, n)]
    group = VGroup(stone, *edges)
    _apply_attrs(group, attrs or {})
    W = total

    def point(nm, _g=group):
        # measured on the steps as they stand now
        c0 = _g.get_center()
        sx = 1.0
        bx0 = float(c0[0]) - s * W / 2 * sx
        by0 = float(c0[1]) - n * rise / 2
        if nm == "foot":
            return (bx0, by0)
        if nm == "top":
            nm = f"step{n}"
        if isinstance(nm, str) and nm.startswith("step") \
                and nm[4:].isdigit():
            k = int(nm[4:])
            if 1 <= k <= n:
                return (bx0 + s * (k - 0.5) * run, by0 + k * rise)
        return None

    group.pam_point = point
    return _attach_pam_attrs(group, name, "steps", x, y,
                             surface_y=y + n * rise,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def build_hill(name: str, x=0.0, y=-2.6, width=3.0, height=1.2,
               color=None, label=None, parent=None, attach=None,
               attrs=None, prop_registry=None, **kwargs) -> VGroup:
    """A bare green hill standing on *y*, *width* across and *height*
    high, its top flattened a little (room for altars)."""
    c = color or "#7fa85a"
    m = VMobject(color="#4f7a34", fill_color=c, fill_opacity=1.0,
                 stroke_width=SW)
    w, h = float(width), float(height)
    m.set_points_smoothly([_p(x - w / 2, y), _p(x - w * 0.32, y + h * 0.45),
                           _p(x - w * 0.16, y + h * 0.92),
                           _p(x, y + h), _p(x + w * 0.16, y + h * 0.92),
                           _p(x + w * 0.32, y + h * 0.45), _p(x + w / 2, y)])
    m.add_line_to(_p(x - w / 2, y))
    group = VGroup(m)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "hill", x, y, surface_y=y + h,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def _beast(x, y, body, horns, color, size):
    s = float(size or 1.0)
    bw, bh = 0.30 * s, 0.14 * s
    leg = 0.10 * s
    hide = Ellipse(width=bw, height=bh, color="#3a2a1a", fill_color=color,
                   fill_opacity=1.0, stroke_width=SW - 0.8).move_to(
        _p(x, y + leg + bh / 2))
    head = Ellipse(width=0.11 * s, height=0.08 * s, color="#3a2a1a",
                   fill_color=color, fill_opacity=1.0,
                   stroke_width=SW - 0.8).move_to(
        _p(x + bw / 2 + 0.02 * s, y + leg + bh * 0.85))
    legs = [_line((x + dx * bw, y + leg + 0.01), (x + dx * bw, y),
                  "#3a2a1a", SW - 0.5) for dx in (-0.35, -0.2, 0.2, 0.35)]
    hx, hy = x + bw / 2 + 0.03 * s, y + leg + bh * 0.85 + 0.03 * s
    if horns == "bull":
        hn = [ArcBetweenPoints(_p(hx - 0.03 * s, hy), _p(hx - 0.06 * s,
                                                        hy + 0.06 * s),
                               angle=-0.9, color="#efe6d0",
                               stroke_width=SW - 0.5),
              ArcBetweenPoints(_p(hx + 0.02 * s, hy), _p(hx + 0.05 * s,
                                                        hy + 0.06 * s),
                               angle=0.9, color="#efe6d0",
                               stroke_width=SW - 0.5)]
    else:
        hn = [Circle(radius=0.03 * s, color="#8a7a5a",
                     stroke_width=SW - 0.3).move_to(_p(hx - 0.02 * s,
                                                       hy - 0.01 * s))]
    return [*legs, hide, head, *hn]


def build_bull(name: str, x=0.0, y=-2.6, color=None, size=1.0,
               label=None, parent=None, attach=None, attrs=None,
               prop_registry=None, **kwargs) -> VGroup:
    """A plump bull standing on *y*, facing right."""
    group = VGroup(*_beast(x, y, "bull", "bull", color or "#7a4a2a", size))
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "bull", x, y,
                             surface_y=float(group.get_top()[1]),
                             parent=parent, attach=attach, attrs=attrs)


def build_ram(name: str, x=0.0, y=-2.6, color=None, size=1.0,
              label=None, parent=None, attach=None, attrs=None,
              prop_registry=None, **kwargs) -> VGroup:
    """A ram standing on *y*, facing right, curled horns."""
    group = VGroup(*_beast(x, y, "ram", "ram", color or "#e8e0cc", size))
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "ram", x, y,
                             surface_y=float(group.get_top()[1]),
                             parent=parent, attach=attach, attrs=attrs)


def build_pen(name: str, x=0.0, y=-2.6, width=3.0, height=0.45,
              color=None, posts=7, label=None, parent=None, attach=None,
              attrs=None, prop_registry=None, **kwargs) -> VGroup:
    """A livestock pen seen from the side, standing on *y*: *posts*
    posts and two rails, *width* across and *height* high."""
    c = color or "#7a5630"
    n = max(2, int(posts))
    w, h = float(width), float(height)
    xs = [x - w / 2 + k * w / (n - 1) for k in range(n)]
    parts = [_line((px, y), (px, y + h), c, SW + 1.5) for px in xs]
    parts += [_line((xs[0], y + h * f), (xs[-1], y + h * f), c, SW + 0.5)
              for f in (0.45, 0.9)]
    group = VGroup(*parts)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "pen", x, y, surface_y=y + h,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def build_wall(name: str, x=0.0, y=-2.6, width=3.0, height=1.4,
               color=None, courses=None, pin=None, label=None,
               parent=None, attach=None, attrs=None, prop_registry=None,
               **kwargs) -> VGroup:
    """A stone wall standing on *y*, centered on *x*, *width* across and
    *height* high, seen from the front: dressed stone in *courses* rows
    (default: one every 0.3), each row's joints staggered, and a cap of
    flat stones along its top.  Named places (``pam_point``): ``top``
    (the middle of its top, where a figure stands on it), ``pin`` (where
    a notice is pinned on its face: *pin* ``[dx, dy]`` from its bottom
    middle, default a third of the way in from its left end and two
    thirds of the way up), ``left`` and ``right`` (the top corners) and
    ``foot`` (the middle of its bottom)."""
    w, h = float(width), float(height)
    c = color or "#b8a585"
    x0, x1 = x - w / 2, x + w / 2
    face = _poly([(x0, y), (x1, y), (x1, y + h), (x0, y + h)], "#6e6150",
                 c, 1.0, SW)
    cap_h = min(0.08, 0.12 * h)
    cap = _poly([(x0 - 0.03, y + h - cap_h), (x1 + 0.03, y + h - cap_h),
                 (x1 + 0.03, y + h), (x0 - 0.03, y + h)], "#6e6150",
                "#cdbd9c", 1.0, SW - 0.5)
    rows = int(courses) if courses else max(1, int(round((h - cap_h)
                                                         / 0.3)))
    lines = []
    joint_c = "#8e7f66"
    rh = (h - cap_h) / rows
    for k in range(1, rows):
        lines.append(_line((x0, y + k * rh), (x1, y + k * rh), joint_c,
                           1.0))
    blk = 0.55
    for k in range(rows):
        off = (blk / 2) if k % 2 else 0.0
        bx = x0 + blk - off
        while bx < x1 - 0.05:
            lines.append(_line((bx, y + k * rh), (bx, y + (k + 1) * rh),
                               joint_c, 1.0))
            bx += blk
    if pin is not None:
        pdx, pdy = float(pin[0]), float(pin[1])
    else:
        pdx, pdy = -w / 6.0, 2.0 * h / 3.0
    group = VGroup(face, *lines, cap)
    _apply_attrs(group, attrs or {})
    W, H, P = w, h, (pdx, pdy)

    def point(nm, _g=group):
        # measured on the wall as it stands now
        c0 = _g.get_center()
        bx, by = float(c0[0]), float(c0[1]) - H / 2
        return {"top": (bx, by + H), "pin": (bx + P[0], by + P[1]),
                "left": (bx - W / 2, by + H), "right": (bx + W / 2, by + H),
                "foot": (bx, by)}.get(nm)

    group.pam_point = point
    return _attach_pam_attrs(group, name, "wall", x, y, surface_y=y + h,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


BUILDERS = {
    "taxi_meter": build_taxi_meter,
    "receipt": build_receipt,
    "punch_card": build_punch_card,
    "prop_array": build_prop_array,
    "smoke": build_smoke,
    "whip": build_whip,
    "ribs": build_ribs,
    "sign": build_sign,
    "tumbleweed": build_tumbleweed,
    "steps": build_steps,
    "hill": build_hill,
    "bull": build_bull,
    "ram": build_ram,
    "pen": build_pen,
    "wall": build_wall,
}
