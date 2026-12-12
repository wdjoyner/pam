"""
pam.props_layers — props drawn in layers that a display shows or hides
(Phase C4b of pam-characters-wardrobe-props_plan.tex).

A *layered* prop is drawn once, whole, and then each frame shows the
layers its display asks for and hides the others: the needle of the
taxi meter at one of eight ticks, the digit in each window of its fare,
the shekel that flips up on its dial, a length of receipt out of the
meter, the holes punched in a loyalty card, the first *n* altars of a
row.  Nothing is moved or reshaped, so the prop's bounding box never
changes, and ``trace2blender.py`` builds the very same layers from the
model (``pam_model``, kind ``"layers"``) and keys them from the same
display rows with the same rules: Blender shows exactly what Manim
shows.

A *rule* says when a layer shows, from one display field::

    {"field": "tick", "mod": 8, "min": 3, "max": 4}

The field's value (0 when it is not set) is divided by ``div`` (whole
division, default 1), taken modulo ``mod`` (if given), and the layer
shows when ``min <= value < max`` (each bound optional).
"""
from __future__ import annotations

import numpy as np

GEOM_DIGITS = 3


def value_of(rule, display):
    v = (display or {}).get(rule.get("field"), 0)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        v = 0
    v = int(v)
    d = int(rule.get("div", 1) or 1)
    if d != 1:
        v = v // d
    m = rule.get("mod")
    if m:
        v = v % int(m)
    return v


def rule_on(rule, display):
    """True when a layer with *rule* shows for *display*."""
    v = value_of(rule, display)
    if "min" in rule and v < rule["min"]:
        return False
    if "max" in rule and v >= rule["max"]:
        return False
    return True


def _members(mobs):
    out = []
    for m in mobs:
        for s in m.get_family():
            if len(getattr(s, "points", ())) and s not in out:
                out.append(s)
    return out


def _hex(c):
    try:
        return c.to_hex() if hasattr(c, "to_hex") else str(c)
    except Exception:
        return "#ffffff"


def outline_parts(mobs, origin):
    """The drawn parts of *mobs* as the tracer records a prop's outline
    (``pam_trace.capture_outline``): fill and stroke style and the cubic
    Bezier control points of each subpath, relative to *origin*.  Parts
    are recorded at their full opacity whether shown now or not."""
    parts = []
    for m in _members(mobs):
        full = getattr(m, "pam_full_opacity", None)
        fo, so = full if full else (float(m.get_fill_opacity()),
                                    float(m.get_stroke_opacity()))
        sw = float(m.get_stroke_width())
        if fo < 0.02 and (sw <= 0.0 or so < 0.02):
            continue
        paths = []
        for sp in m.get_subpaths():
            if len(sp) < 4:
                continue
            flat = []
            for pt in sp:
                flat.append(round(float(pt[0]) - origin[0], GEOM_DIGITS))
                flat.append(round(float(pt[1]) - origin[1], GEOM_DIGITS))
            paths.append(flat)
        if paths:
            parts.append({"fill": _hex(m.get_fill_color()),
                          "fill_opacity": round(fo, 4),
                          "stroke": _hex(m.get_stroke_color()),
                          "stroke_opacity": round(so, 4),
                          "stroke_width": round(sw, 4), "paths": paths})
    return parts


def _remember(mobs):
    for m in _members(mobs):
        if getattr(m, "pam_full_opacity", None) is None:
            m.pam_full_opacity = (float(m.get_fill_opacity()),
                                  float(m.get_stroke_opacity()))


def _show(mobs, on):
    for m in _members(mobs):
        fo, so = m.pam_full_opacity
        m.set_fill(opacity=fo if on else 0.0, family=False)
        m.set_stroke(opacity=so if on else 0.0, family=False)


def make_layered(group, kind, base, layers, display, extra=None):
    """Make *group* a layered prop of type *kind*: *base* (mobjects
    always shown) and *layers* (``[(name, mobjects, rule), ...]``),
    drawn for *display* now.  Sets ``pam_draw_display`` and
    ``pam_model``; returns the group."""
    _remember(base)
    for _, mobs, _ in layers:
        _remember(mobs)
    c = group.get_center()
    origin = (float(c[0]), float(c[1]))
    model = {"kind": "layers", "type": kind,
             "base": outline_parts(base, origin),
             "layers": [{"name": n, "rule": dict(r),
                         "parts": outline_parts(m, origin)}
                        for n, m, r in layers]}
    if extra:
        model.update(extra)
    group.pam_model = model
    group.pam_layers = layers

    def draw(screen, disp, _g=group):
        for _, mobs, rule in _g.pam_layers:
            _show(mobs, rule_on(rule, disp))
        _g.pam_display_now = dict(disp or {})

    group.pam_draw_display = draw
    draw(None, display)
    return group


def reference_rect(x0, y0, x1, y1):
    """An invisible rectangle that holds a layered prop's bounding box
    still while its layers come and go."""
    from manim import Polygon
    r = Polygon(np.array([x0, y0, 0]), np.array([x1, y0, 0]),
                np.array([x1, y1, 0]), np.array([x0, y1, 0]),
                stroke_width=0, fill_opacity=0.0)
    # (no stroke either: a tracer takes the largest opacity of a
    # prop's parts for whether it shows)
    r.set_stroke(opacity=0.0)
    r.pam_full_opacity = (0.0, 0.0)
    return r


def turning_sockets(group, ptype):
    """Give *group* its description's sockets measured on the prop as it
    is drawn now, turned and mirrored with it (``pam_point``): a socket
    of a description is a place on the prop's bounding box, which a
    turned prop does not turn with (a receipt coming out of a slot end
    first, a whip held by its handle at an angle).  An invisible frame
    the size of the prop's box as built is added to it, and turns with
    it."""
    from pam import props_library as _plib
    c = group.get_center()
    w, h = float(group.width), float(group.height)
    frame = reference_rect(float(c[0]) - w / 2, float(c[1]) - h / 2,
                           float(c[0]) + w / 2, float(c[1]) + h / 2)
    group.add(frame)
    before = getattr(group, "pam_point", None)

    def point(name, _g=group):
        if callable(before):
            xy = before(name)
            if xy is not None:
                return xy
        rec = getattr(_g, "pam_state_record", None)
        state = rec.get("state") if isinstance(rec, dict) else None
        fr = _plib.fraction(ptype, name, state)
        if fr is None or name in _plib.BOX_POINTS:
            return None
        v = frame.get_vertices()
        ll, lr, ul = v[0][:2], v[1][:2], v[3][:2]
        p = ll + (fr[0] + 0.5) * (lr - ll) + (fr[1] + 0.5) * (ul - ll)
        return (float(p[0]), float(p[1]))

    group.pam_point = point
    return group


def anchor_at_origin(group, x, y):
    """Give *group* (a prop laid out from its own origin, such as a
    prop_array or a herd) an anchor at that origin, (*x*, *y*) as built,
    that moves with it.

    A prop placed by a world attachment with ``x`` and ``y`` (as the
    continuity ledger records one at rest) is put by its anchor, or by
    the center of its bounding box if it has none; for a group whose
    origin is not its center (21 altars on three hilltops, origin at the
    foot of the hills) the center put it in the wrong place.  The anchor
    follows the group's first drawn piece, which does not change shape
    (a smoke plume can)."""
    import numpy as np
    leaves = group.family_members_with_points() if len(group) else []
    ref = leaves[0] if leaves else group
    off = np.array([float(x), float(y)]) - np.array(ref.get_center()[:2],
                                                    float)

    def anchor():
        return np.array(ref.get_center()[:2], float) + off

    group.pam_anchor = anchor
    return group
