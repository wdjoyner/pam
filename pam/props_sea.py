"""
pam.props_sea — the underwater set (Phase C5b of
pam-characters-wardrobe-props_plan.tex, "Underwater scenes").

Plain props::

    "water":   {"type": "water", "x": 4.6, "y": 0.0, "width": 4.4,
                "height": 7.0, "rays": 3, "depth": -6}
    "seabed":  {"type": "seabed", "x": 4.6, "y": -2.6, "width": 4.4,
                "depth": -1}
    "weed":    {"type": "seaweed", "x": 6.3, "y": -2.6, "height": 1.2}
    "wetsuit": {"type": "wetsuit", "x": 4.0, "y": 0.4}
    "lens":    {"type": "lens_bubble", "x": 4.2, "y": 0.6, "radius": 0.45}

(the ``rock`` a clam rests on is the rock PAM already had).  ``water``
is a backdrop: bands of blue, lighter toward the surface, and slanting
rays of light.  ``seabed`` is a floor of sand whose top is at *y*, with
ripples and a few pebbles.  ``wetsuit`` is a ragged chunk of black
neoprene with a ``grip`` point.  ``lens_bubble`` is a bubble stuck to
the lens: a big ring with a highlight and, magnified in it, one
enormous tooth (``"tooth": false`` for a plain bubble).

Layered props (``pam/props_layers.py``): drawn once, whole, and a
display shows or hides their layers, so nothing in them moves on its
own and ``trace2blender.py`` builds and keys the very same layers.

``school``   a school of small fish, as light instances of one swimmer
             build (the way a ``herd`` is of a quadruped build)::

                 "fish": {"type": "school", "build": "fish", "count": 9,
                          "x": 5.2, "y": 1.2, "size": 0.32,
                          "spread": [1.3, 0.7], "facing": "left",
                          "display": {"scatter": 0}}

             ``scatter`` 0: schooling; 1: darting apart; 2: far apart;
             3 or more: gone.  The school drifts when the prop is moved
             (``move_prop``, or a ``prop_transition`` to a new place).

``bubbles``  breath bubbles rising from a point (*x*, *y*: where they
             start)::

                 "breath": {"type": "bubbles", "x": 4.2, "y": 0.5,
                            "count": 9, "spread": 0.5, "rise": 1.6,
                            "display": {"puff": 0}}

             ``puff`` 0: none; then each step of ``puff`` lifts every
             bubble one place (``steps`` places in all, default 8),
             the bubbles leaving one after another; past the last
             place a bubble is gone.  ``"opacity"`` (default 0.28)
             makes the bubbles more solid, and ``"front": true``
             draws them over the figures, for a cloud that hides
             somebody.  ``breathe`` (``pam/sea_macros.py``)
             puts the prop at a swimmer's mouth and counts ``puff`` up.
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, VMobject, Circle, Polygon, Line, Rectangle

from pam import props_layers as _layers
from pam import sea_shapes as _sea
from pam.props_core import _attach_pam_attrs, _apply_attrs, PROP_DEFAULTS

SW = PROP_DEFAULTS["stroke_width"]


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


def _rand(i, salt=0):
    """A fixed pseudo-random number in [0, 1) for item *i* (no state:
    the same prop is the same on every machine)."""
    v = math.sin(i * 12.9898 + salt * 78.233 + 0.5) * 43758.5453
    return v - math.floor(v)


# ── light instances of a swimmer build ───────────────────────────────────

def swimmer_silhouette(B, x, y, size, facing="right", pose="swim",
                       phase=0.0, wave=1.0):
    """The mobjects of one light instance of swimmer build *B*, the
    middle of its body at (*x*, *y*): its parts, no skeleton, no
    updaters."""
    sign = 1.0 if facing == "right" else -1.0
    k = float(size)
    P = _sea.pose(B, pose, facing)
    J = {n: np.array([x, y]) + k * np.array([float(v[0]), float(v[1])])
         for n, v in P.items()}
    parts, _ = _sea.sea_parts(J, B, sign, k, float(B["head"]["radius"]) * k,
                              {"wave": wave, "phase": phase})
    oc = (B.get("colors") or {}).get("outline", "#333333")
    mobs = []
    for prt in sorted(parts, key=lambda q: q["z"]):
        pts = [_p(q[0], q[1]) for q in prt["points"]]
        if prt["kind"] == "line":
            m = VMobject(stroke_color=prt["color"],
                         stroke_width=max(prt["width"] * 100.0, 0.6))
            m.set_points_as_corners(pts)
        else:
            m = VMobject(fill_color=prt["color"], fill_opacity=1,
                         stroke_color=oc,
                         stroke_width=0.6 if prt["name"] == "body" else 0)
            if prt.get("corners"):
                m.set_points_as_corners(pts + [pts[0]])
            else:
                m.set_points_smoothly(pts + [pts[0]])
        mobs.append(m)
    return mobs


def build_school(name: str, x=0.0, y=0.0, build="fish", count=9,
                 size=0.3, spread=None, facing="left", label=None,
                 parent=None, attach=None, attrs=None, prop_registry=None,
                 display=None, **kwargs) -> VGroup:
    """A school of *count* fish of swimmer build *build* about (*x*,
    *y*), within *spread* (``[width, height]``); see the module
    docstring for ``scatter``."""
    B = _sea.build(build)
    if B is None or B.get("family") != "swimmer":
        raise ValueError(f"school: '{build}' is not a swimmer build "
                         f"(library/builds/sea.json)")
    n = max(1, int(count))
    sw_, sh_ = [float(v) for v in (spread or [1.4, 0.8])[:2]]
    k = float(size)
    layers, mobs = [], []
    reach = max(sw_, sh_) * 1.1
    for i in range(n):
        # in the school: rows of a loose lattice, each fish a little off
        cols = int(math.ceil(math.sqrt(n * sw_ / max(sh_, 0.1))))
        r, c = divmod(i, max(cols, 1))
        rows = int(math.ceil(n / max(cols, 1)))
        fx = ((c + 0.5 * (r % 2)) / max(cols, 1) - 0.5) * sw_ \
            + (_rand(i, 1) - 0.5) * 0.12 * sw_
        fy = ((r + 0.5) / max(rows, 1) - 0.5) * sh_ \
            + (_rand(i, 2) - 0.5) * 0.18 * sh_
        kk = k * (0.85 + 0.3 * _rand(i, 3))
        # scattering: straight out from the middle of the school
        ang = math.atan2(fy, fx if abs(fx) > 1e-6 else 1e-6) \
            + (_rand(i, 4) - 0.5) * 0.9
        ux, uy = math.cos(ang), math.sin(ang)
        for stage, dist, fcng in ((0, 0.0, facing), (1, 0.45 * reach, None),
                                  (2, 1.0 * reach, None)):
            f = fcng or ("right" if ux >= 0 else "left")
            inst = swimmer_silhouette(
                B, x + fx + ux * dist, y + fy + uy * dist * 0.75, kk, f,
                "swim" if stage == 0 else "dart",
                phase=2 * math.pi * _rand(i, 5 + stage),
                wave=1.0 if stage == 0 else 1.4)
            layers.append((f"fish{i}_{stage}", inst,
                           {"field": "scatter", "min": stage,
                            "max": stage + 1}))
            mobs += inst
    # the box the school can fill, so that the prop keeps its size
    box = _layers.reference_rect(x - sw_ / 2 - reach, y - sh_ / 2 - reach,
                                 x + sw_ / 2 + reach, y + sh_ / 2 + reach)
    group = VGroup(box, *mobs)
    _apply_attrs(group, attrs or {})
    disp = {"scatter": 0}
    disp.update(display or {})
    _layers.make_layered(group, "school", [box], layers, disp,
                         extra={"of": B["name"], "count": n})
    return _attach_pam_attrs(group, name, "school", x, y,
                             surface_y=float(y), parent=parent,
                             attach=attach, attrs=attrs)


BUBBLE_DELAYS = 4       # the bubbles leave over this many puffs
Z_FRONT = 20.0          # "front": over the figures at the same depth
                        # (a figure's parts are at most 7 above it),
                        # under every speech bubble


def bubble_layout(count, spread, rise, steps, size):
    """Where each bubble is on each of its places:
    ``[(i, s, dx, dy, r, puff), ...]``: bubble *i* at place *s* is at
    (*dx*, *dy*) from where it starts, of radius *r*, when the display's
    ``puff`` is *puff*."""
    out = []
    steps = max(2, int(steps))
    for i in range(int(count)):
        x0 = (_rand(i, 11) - 0.5) * float(spread)
        r0 = float(size) * (0.6 + 0.9 * _rand(i, 12))
        delay = int(_rand(i, 13) * BUBBLE_DELAYS)
        for s in range(steps):
            u = s / (steps - 1)
            dx = x0 * (0.35 + 0.65 * u) \
                + 0.06 * math.sin(1.7 * s + 6.0 * _rand(i, 14))
            dy = float(rise) * u * (0.8 + 0.4 * _rand(i, 15))
            out.append((i, s, dx, dy, r0 * (1.0 + 0.5 * u),
                        s + 1 + delay))
    return out


def build_bubbles(name: str, x=0.0, y=0.0, count=9, spread=0.5, rise=1.6,
                  steps=8, size=0.05, color=None, label=None, parent=None,
                  attach=None, attrs=None, prop_registry=None,
                  display=None, opacity=0.28, front=False,
                  **kwargs) -> VGroup:
    """Breath bubbles that rise from (*x*, *y*); see the module docstring
    for ``puff``.  *opacity* (Phase C6a) is how solid each bubble is:
    0.28 as always, more for a cloud that is to hide somebody; and
    with *front* the bubbles are drawn over the figures at their depth
    (they are under them otherwise, as every prop at a figure's depth
    is)."""
    c = color or "#dff3ff"
    try:
        opacity = min(1.0, max(0.0, float(opacity)))
    except (TypeError, ValueError):
        opacity = 0.28
    layers, mobs = [], []
    for i, s, dx, dy, r, puff in bubble_layout(count, spread, rise, steps,
                                               size):
        b = Circle(radius=r, stroke_color=c, stroke_width=1.4,
                   fill_color=c, fill_opacity=opacity).move_to(
            _p(x + dx, y + dy))
        layers.append((f"b{i}_{s}", [b], {"field": "puff", "min": puff,
                                          "max": puff + 1}))
        mobs.append(b)
    w = float(spread) / 2 + 0.2 + 2 * float(size)
    box = _layers.reference_rect(x - w, y, x + w,
                                 y + float(rise) * 1.2 + 4 * float(size))
    group = VGroup(box, *mobs)
    _apply_attrs(group, attrs or {})
    disp = {"puff": 0}
    disp.update(display or {})
    _layers.make_layered(group, "bubbles", [box], layers, disp,
                         extra={"count": int(count), "steps": int(steps)})
    if front:
        group.pam_z_lift = Z_FRONT
    group.pam_puffs = int(steps) + BUBBLE_DELAYS
    return _attach_pam_attrs(group, name, "bubbles", x, y,
                             surface_y=float(y), parent=parent,
                             attach=attach, attrs=attrs)


def puffs(steps=8):
    """The value of ``puff`` at which every bubble has gone."""
    return int(steps) + BUBBLE_DELAYS + 1


# ── plain props ──────────────────────────────────────────────────────────

def build_water(name: str, x=0.0, y=0.0, width=14.3, height=8.0,
                color=None, deep=None, rays=3, bands=5, label=None,
                parent=None, attach=None, attrs=None, prop_registry=None,
                **kwargs) -> VGroup:
    """Water behind an underwater set: *bands* bands of blue from
    *color* (the surface) down to *deep*, and *rays* slanting rays of
    light.  (*x*, *y*) is its middle, as a ``backdrop``'s."""
    from manim import interpolate_color, ManimColor
    top, low = ManimColor(color or "#3f8fc0"), ManimColor(deep or "#15486e")
    w, h = float(width), float(height)
    mobs = []
    n = max(1, int(bands))
    for i in range(n):
        col = interpolate_color(top, low, i / max(n - 1, 1))
        r = Rectangle(width=w, height=h / n + 0.02, stroke_width=0,
                      fill_color=col, fill_opacity=1.0)
        r.move_to(_p(x, y + h / 2 - (i + 0.5) * h / n))
        mobs.append(r)
    for i in range(int(rays)):
        cx = x - w / 2 + w * (i + 0.6) / (int(rays) + 0.4)
        rw = w * 0.07
        left = x - w / 2            # (a ray stays inside the water)
        ray = Polygon(_p(cx, y + h / 2), _p(cx + rw, y + h / 2),
                      _p(max(cx + rw - w * 0.16, left), y - h * 0.3),
                      _p(max(cx - w * 0.2, left), y - h * 0.3),
                      stroke_width=0, fill_color="#ffffff",
                      fill_opacity=0.07)
        mobs.append(ray)
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "water", x, y,
                             surface_y=y + h / 2, parent=parent,
                             attach=attach, attrs=attrs)


def build_seabed(name: str, x=0.0, y=-2.6, width=14.3, height=1.5,
                 color=None, label=None, parent=None, attach=None,
                 attrs=None, prop_registry=None, **kwargs) -> VGroup:
    """A floor of sand, its top at *y* (figures and rocks stand on
    *y*), *height* deep, with ripples and a few pebbles."""
    c = color or "#d8c79a"
    w, h = float(width), float(height)
    n = max(4, int(w / 0.9))
    top = [_p(x - w / 2, y)] + [
        _p(x - w / 2 + w * i / n,
           y + 0.035 * math.sin(1.9 * i + 0.4) - 0.03)
        for i in range(1, n)] + [_p(x + w / 2, y)]
    sand = VMobject(fill_color=c, fill_opacity=1.0, stroke_color="#b8a678",
                    stroke_width=SW - 0.5)
    sand.set_points_as_corners(top + [_p(x + w / 2, y - h),
                                      _p(x - w / 2, y - h), top[0]])
    mobs = [sand]
    for i in range(max(2, int(w / 1.3))):
        rx = x - w / 2 + w * (i + 0.3 + 0.4 * _rand(i, 21)) \
            / max(2, int(w / 1.3))
        ry = y - 0.16 - 0.2 * _rand(i, 22)
        rip = VMobject(stroke_color="#b8a678", stroke_width=1.5)
        rip.set_points_smoothly([_p(rx - 0.22, ry), _p(rx - 0.07, ry + 0.03),
                                 _p(rx + 0.08, ry - 0.02),
                                 _p(rx + 0.22, ry + 0.01)])
        mobs.append(rip)
    for i in range(max(1, int(w / 2.2))):
        px = x - w / 2 + w * (0.15 + 0.7 * _rand(i, 23))
        mobs.append(Circle(radius=0.035 + 0.02 * _rand(i, 24),
                           stroke_width=0, fill_color="#9c9684",
                           fill_opacity=1.0).move_to(_p(px, y - 0.09)))
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "seabed", x, y, surface_y=y,
                             attachments={"floor": _p(x, y)},
                             parent=parent, attach=attach, attrs=attrs)


def build_seaweed(name: str, x=0.0, y=-2.6, height=1.2, fronds=3,
                  color=None, label=None, parent=None, attach=None,
                  attrs=None, prop_registry=None, **kwargs) -> VGroup:
    """Seaweed growing from (*x*, *y*): *fronds* wavy fronds up to
    *height*."""
    c = color or "#3f8f5a"
    mobs = []
    for i in range(max(1, int(fronds))):
        fx = x + (i - (int(fronds) - 1) / 2) * 0.12
        fh = float(height) * (0.7 + 0.3 * _rand(i, 31))
        m = VMobject(stroke_color=c, stroke_width=5.0 - 0.6 * (i % 2))
        m.set_points_smoothly([
            _p(fx + 0.07 * math.sin(2.4 * j + i), y + fh * j / 5)
            for j in range(6)])
        mobs.append(m)
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "seaweed", x, y,
                             surface_y=y + float(height), parent=parent,
                             attach=attach, attrs=attrs)


def build_wetsuit(name: str, x=0.0, y=0.0, size=1.0, color=None,
                  label=None, parent=None, attach=None, attrs=None,
                  prop_registry=None, **kwargs) -> VGroup:
    """A ragged chunk of black wetsuit about (*x*, *y*), a stripe
    across it; ``grip`` is its top edge (what teeth hold it by)."""
    c = color or "#1c1f24"
    s = float(size or 1.0)
    out = [(-0.17, 0.11), (-0.05, 0.13), (0.08, 0.10), (0.17, 0.12),
           (0.19, 0.0), (0.14, -0.07), (0.16, -0.16), (0.07, -0.12),
           (0.02, -0.19), (-0.06, -0.11), (-0.13, -0.17), (-0.19, -0.06),
           (-0.15, 0.02)]
    body = Polygon(*[_p(x + a * s, y + b * s) for a, b in out],
                   color="#000000", fill_color=c, fill_opacity=1.0,
                   stroke_width=SW - 0.8)
    stripe = Line(_p(x - 0.15 * s, y + 0.03 * s), _p(x + 0.17 * s,
                                                     y + 0.04 * s),
                  color="#3fa7d6", stroke_width=3.0)
    group = VGroup(body, stripe)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "wetsuit", x, y,
                             surface_y=y + 0.13 * s,
                             attachments={"grip": _p(x, y + 0.11 * s)},
                             parent=parent, attach=attach, attrs=attrs)


def build_lens_bubble(name: str, x=0.0, y=0.0, radius=0.45, tooth=True,
                      color=None, label=None, parent=None, attach=None,
                      attrs=None, prop_registry=None, **kwargs) -> VGroup:
    """A bubble stuck to the camera lens at (*x*, *y*): a ring with a
    highlight and, magnified inside it, one enormous tooth."""
    c = color or "#dff3ff"
    r = float(radius)
    ring = Circle(radius=r, stroke_color=c, stroke_width=3.0,
                  fill_color="#7fb8d8", fill_opacity=0.55).move_to(_p(x, y))
    mobs = [ring]
    if tooth:
        mobs.append(Polygon(_p(x - 0.42 * r, y + 0.55 * r),
                            _p(x + 0.42 * r, y + 0.55 * r),
                            _p(x + 0.08 * r, y - 0.7 * r),
                            stroke_color="#c9d3da", stroke_width=1.5,
                            fill_color="#ffffff", fill_opacity=1.0))
        gum = VMobject(stroke_color="#b0606a", stroke_width=5.0)
        gum.set_points_smoothly([_p(x - 0.62 * r, y + 0.5 * r),
                                 _p(x, y + 0.62 * r),
                                 _p(x + 0.62 * r, y + 0.5 * r)])
        mobs.append(gum)
    hl = VMobject(stroke_color="#ffffff", stroke_width=3.0)
    hl.set_points_smoothly([_p(x - 0.72 * r, y + 0.2 * r),
                            _p(x - 0.58 * r, y + 0.5 * r),
                            _p(x - 0.3 * r, y + 0.74 * r)])
    mobs.append(hl)
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    return _attach_pam_attrs(group, name, "lens_bubble", x, y,
                             surface_y=y + r, parent=parent, attach=attach,
                             attrs=attrs)


BUILDERS = {
    "school": build_school,
    "bubbles": build_bubbles,
    "water": build_water,
    "seabed": build_seabed,
    "seaweed": build_seaweed,
    "wetsuit": build_wetsuit,
    "lens_bubble": build_lens_bubble,
}
