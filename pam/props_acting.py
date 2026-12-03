"""
pam.props_acting — props that exist for a piece of acting (Phase C6b of
pam-characters-wardrobe-props_plan.tex).

``spray``  drops flying out of a mouth, for a spit take
           (``pam/gesture_macros.py``)::

               "spray": {"type": "spray", "x": 0.0, "y": -6.5,
                         "count": 14, "reach": 1.5, "size": 0.035}

           Like the breath bubbles of ``pam/props_sea.py`` it is a
           layered prop (``pam/props_layers.py``): every place of every
           drop is drawn once, and the display's ``puff`` (drops flying
           to stage right) or ``puff_left`` (to stage left) shows one
           place of each, one place further for each count; at 0, and
           past the last place (``steps``), nothing shows.  So the trace
           and the Blender build need nothing new for it.  (*x*, *y*) is
           the mouth the drops leave; the ``spit_take`` macro puts the
           prop there and counts up.
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, Circle

from pam import props_layers as _layers
from pam.props_core import _attach_pam_attrs, _apply_attrs


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


def _rand(i, salt=0):
    """A fixed pseudo-random number in [0, 1) for item *i* (no state:
    the same prop is the same on every machine)."""
    v = math.sin(i * 12.9898 + salt * 78.233 + 0.5) * 43758.5453
    return v - math.floor(v)


SPRAY_FAN = 52.0        # degrees: the drops leave within this fan
SPRAY_LIFT = 12.0       # ... whose middle is this far above level


def spray_layout(count, reach, steps, size):
    """Where each drop is on each of its places, flying to stage right:
    ``[(i, s, dx, dy, r), ...]``: drop *i* at place *s* (0 ..
    *steps* - 1) is at (*dx*, *dy*) from the mouth, of radius *r*.  A
    drop leaves at its own angle and speed and falls as it goes."""
    out = []
    steps = max(2, int(steps))
    for i in range(int(count)):
        a = math.radians(SPRAY_LIFT + (_rand(i, 21) - 0.5) * SPRAY_FAN)
        far = float(reach) * (0.35 + 0.65 * _rand(i, 22))
        r0 = float(size) * (0.7 + 0.7 * _rand(i, 23))
        for s in range(steps):
            u = (s + 1) / steps
            dx = far * u * math.cos(a)
            dy = far * u * math.sin(a) - 0.55 * float(reach) * u * u
            out.append((i, s, dx, dy, r0 * (1.0 - 0.35 * u)))
    return out


def build_spray(name: str, x=0.0, y=0.0, count=14, reach=1.5, steps=6,
                size=0.035, color=None, label=None, parent=None,
                attach=None, attrs=None, prop_registry=None, display=None,
                opacity=0.85, **kwargs) -> VGroup:
    """Drops that fly out from (*x*, *y*); see the module docstring for
    ``puff`` and ``puff_left``."""
    c = color or "#d9f1ff"
    try:
        opacity = min(1.0, max(0.0, float(opacity)))
    except (TypeError, ValueError):
        opacity = 0.85
    steps = max(2, int(steps))
    layers, mobs = [], []
    for i, s, dx, dy, r in spray_layout(count, reach, steps, size):
        for side, field in ((1, "puff"), (-1, "puff_left")):
            d = Circle(radius=r, stroke_color=c, stroke_width=1.0,
                       fill_color=c, fill_opacity=opacity).move_to(
                _p(x + side * dx, y + dy))
            layers.append((f"d{i}_{s}{'' if side > 0 else 'l'}", [d],
                           {"field": field, "min": s + 1, "max": s + 2}))
            mobs.append(d)
    w = float(reach) + 4 * float(size)
    h = 0.6 * float(reach) + 4 * float(size)
    # the box is the same above and below the mouth and on both sides,
    # so that the prop's center is the mouth
    box = _layers.reference_rect(x - w, y - h, x + w, y + h)
    group = VGroup(box, *mobs)
    _apply_attrs(group, attrs or {})
    disp = {"puff": 0, "puff_left": 0}
    disp.update(display or {})
    _layers.make_layered(group, "spray", [box], layers, disp,
                         extra={"count": int(count), "steps": steps})
    group.pam_puffs = steps
    # over the figures at its depth, as a cloud of breath that is to
    # hide somebody is (pam/props_sea.py)
    group.pam_z_lift = 20.0
    return _attach_pam_attrs(group, name, "spray", x, y,
                             surface_y=float(y), parent=parent,
                             attach=attach, attrs=attrs)


BUILDERS = {
    "spray": build_spray,
}
