"""
pam.props_animals — herds and crowds: many light instances of one build
(Phase C5a of pam-characters-wardrobe-props_plan.tex).

A pen of twenty-one bulls is not twenty-one figures.  A ``herd`` draws
one quadruped build's silhouette (``library/builds/quadrupeds.json``,
drawn by ``pam.animal_shapes``) many times, standing or grazing; a
``crowd`` draws one human build many times as light stick figures in a
tunic, standing or reaching up.  Nothing in them moves on its own: both
are layered props (``pam/props_layers.py``, Phase C4b), so a display
thins a herd scene by scene (``"shown"``: the first *n* animals show) or
raises a crowd's arms one person after another (``"reach"``: the first
*n* people reach, the others stand), and ``trace2blender.py`` builds and
keys the very same layers.

::

    "bulls": {"type": "herd", "build": "bull", "count": 21,
              "x": -4.6, "y": 0.27, "size": 0.2, "rows": 2,
              "display": {"shown": 21}}
    "crowd": {"type": "crowd", "build": "narrow", "count": 8,
              "x": -2.0, "y": -2.6, "scale": 0.3, "spacing": 0.32,
              "girth": 0.72, "tunic": "#a08c6a",
              "display": {"reach": 0}}

``herd`` keys: ``build`` (a quadruped build, family ``quadruped`` or
``cat``), ``count`` or ``positions`` (``[[dx, dy], ...]`` from x, y),
``spacing`` (``[dx, dy]``, default the animal's length), ``rows`` (the
count laid out in this many rows, each a little higher and smaller, as
farther away), ``size`` (drawing size; default 0.2), ``facing``
(``right``, ``left`` or ``mixed``), ``graze`` (every *n*-th animal has its
head down; default 3; 0 for none).

``crowd`` keys: ``build`` (a human build), ``count``, ``spacing``,
``scale`` (as a person's; default 0.33), ``facing``, ``girth`` (thin
arms and legs for a starving crowd: below 1), ``color`` (the limbs),
``tunic`` (a tunic's color; none: no tunic), ``head`` (the heads' color),
``poses`` (the standing and the reaching pose; default
``standing_side`` and ``point_up``).
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, VMobject, Line, Circle, Polygon

from pam import animal_shapes as _shapes
from pam import props_layers as _layers
from pam.props_core import _attach_pam_attrs, _apply_attrs

_LEGS = (("fl_hip", "fl_knee"), ("fl_knee", "fl_paw"),
         ("fr_hip", "fr_knee"), ("fr_knee", "fr_paw"),
         ("rl_hip", "rl_knee"), ("rl_knee", "rl_paw"),
         ("rr_hip", "rr_knee"), ("rr_knee", "rr_paw"))


def _p3(q):
    return np.array([float(q[0]), float(q[1]), 0.0])


def animal_silhouette(B, x, y, size, facing="right", pose="dog_standing",
                      outline=True):
    """The mobjects of one light instance of quadruped build *B*,
    standing on *y* at *x* (the middle of its body), facing *facing*:
    legs, body, head and its parts, no skeleton, no updaters."""
    from pam.poses import POSES, _flip_dog_pose
    sign = 1.0 if facing == "right" else -1.0
    p = POSES[pose]
    if facing == "left":
        p = _flip_dog_pose(p)
    p = _shapes.build_pose(p, B)
    k = float(size)
    # the floor point under the pose's origin, (0, FLOOR), lands on (x, y)
    J = {n: np.array([x, y]) + k * (np.array([float(v[0]), float(v[1])])
                                    - np.array([0.0, _shapes.FLOOR]))
         for n, v in p.items()}
    R = float(B["head"]["radius"]) * k
    colors = B.get("colors") or {}
    coat = colors.get("coat", "#888888")
    leg = colors.get("leg", coat)
    oc = colors.get("outline", "#333333")
    lw = float(B["legs"]["width"]) * k
    mobs = []
    for a, b in _LEGS:
        far = a.startswith(("fr", "rr"))
        ln = Line(_p3(J[a]), _p3(J[b]), stroke_width=max(lw, 1.0),
                  stroke_color=_shapes._shade(leg, 0.72) if far else leg)
        ln.z_index = 1 if far else 4
        mobs.append(ln)
    parts, _ = _shapes.quad_parts(J, B, sign, k, R)
    head = Circle(radius=R, fill_color=colors.get("head", coat),
                  fill_opacity=1, stroke_color=oc,
                  stroke_width=0.8 if outline else 0).move_to(_p3(J["head"]))
    head.z_index = 5
    mobs.append(head)
    for prt in parts:
        pts = [_p3(q) for q in prt["points"]]
        if prt["kind"] == "line":
            m = VMobject(stroke_color=prt["color"],
                         stroke_width=max(prt["width"] * 100.0, 0.8))
            m.set_points_smoothly(pts)
        else:
            m = VMobject(fill_color=prt["color"], fill_opacity=1,
                         stroke_color=oc,
                         stroke_width=0.6 if outline and prt["name"] in (
                             "body", "neck", "muzzle") else 0)
            if prt["name"].startswith("hoof_"):
                m.set_points_as_corners(pts + [pts[0]])
            else:
                m.set_points_smoothly(pts + [pts[0]])
        m.z_index = prt["z"]
        mobs.append(m)
    # one instance drawn in its own order (z within it)
    mobs.sort(key=lambda m: m.z_index)
    for m in mobs:
        m.z_index = 0
    return mobs


def build_herd(name: str, x=0.0, y=-2.6, build="bull", count=None,
               positions=None, spacing=None, rows=1, size=0.2,
               facing="right", graze=3, label=None, parent=None,
               attach=None, attrs=None, prop_registry=None, display=None,
               **kwargs) -> VGroup:
    """A herd of *build*, the first ``shown`` (display) of them shown."""
    B = _shapes.build(build)
    if B is None or B.get("family") != "quadruped":
        raise ValueError(f"herd: '{build}' is not a quadruped build "
                         f"(library/builds/quadrupeds.json)")
    k = float(size)
    body_len = 1.0 * float(B["proportions"]["length"]) * k
    if positions is None:
        n = int(count or 7)
        rows = max(1, int(rows or 1))
        per = int(math.ceil(n / rows))
        sx, sy = (spacing or [body_len * 1.25, 0.0])[:2]
        positions = []
        for i in range(n):
            r, c = divmod(i, per)
            # a row behind is a little higher, and is shifted half a place
            positions.append([(c - (per - 1) / 2) * float(sx)
                              + (0.5 * float(sx) if r % 2 else 0.0),
                              float(sy) + r * 0.13 * k / 0.2, r])
    layers, mobs = [], []
    for i, pos in enumerate(positions):
        dx, dy = float(pos[0]), float(pos[1])
        row = int(pos[2]) if len(pos) > 2 else 0
        f = facing
        if facing == "mixed":
            f = "right" if (i * 7 + 3) % 5 < 3 else "left"
        pose = "dog_look_down" if graze and i % int(graze) == int(graze) - 1 \
            else "dog_standing"
        kk = k * (1.0 - 0.08 * row)
        inst = animal_silhouette(B, x + dx, y + dy, kk, f, pose)
        layers.append((f"item{i}", inst, {"field": "shown", "min": i + 1}))
        mobs.append((row, inst))
    # farther rows first (drawn behind)
    ordered = [m for row, inst in sorted(mobs, key=lambda t: -t[0])
               for m in inst]
    group = VGroup(*ordered)
    _apply_attrs(group, attrs or {})
    disp = {"shown": len(positions)}
    disp.update(display or {})
    _layers.make_layered(group, "herd", [], layers, disp,
                         extra={"of": B["name"], "count": len(positions)})
    _layers.anchor_at_origin(group, x, y)      # put by (x, y), not its center
    return _attach_pam_attrs(group, name, "herd", x, y,
                             surface_y=float(group.get_top()[1]),
                             parent=parent, attach=attach, attrs=attrs)


def _person_joints(build, scale, pose, facing):
    """World joints of a person of *build* at *scale* in *pose*, the
    ankle at the origin."""
    from pam.figure import HumanGraph
    from pam.actions import _lookup_pose
    h = HumanGraph(offset=[0, 0, 0], build=build, scale_sx=scale,
                   scale_sy=scale, scale_anchor="lankle")
    name = pose if facing == "right" or pose.endswith("_left") \
        else pose + "_left"
    try:
        P = _lookup_pose(name, fig=h)
    except ValueError:
        P = _lookup_pose(pose, fig=h)
    h.set_pose(P)
    J = {j: np.array(d.get_center()[:2]) for j, d in h.dots.items()}
    base = J["lankle"].copy()
    R = float(h.dots["head"].width) / 2
    edges = list(h.lines.keys())
    return {j: v - base for j, v in J.items()}, R, edges


def build_crowd(name: str, x=0.0, y=-2.6, build="narrow", count=6,
                spacing=0.32, scale=0.33, facing="right", girth=1.0,
                color="#b07d48", tunic="#a08c6a", head="#c69c6d",
                poses=None, label=None, parent=None, attach=None,
                attrs=None, prop_registry=None, display=None,
                **kwargs) -> VGroup:
    """A crowd of light stick figures; the first ``reach`` (display) of
    them reach up, the others stand."""
    poses = list(poses or ("standing_side", "point_up"))
    n = int(count or 6)
    looks = {}
    for which, pose in enumerate(poses[:2]):
        looks[which] = _person_joints(build, float(scale), pose, facing)
    lw = 4.0 * float(girth) * float(scale) / 0.38
    layers, mobs = [], []
    for i in range(n):
        dx = (i - (n - 1) / 2) * float(spacing)
        # a little uneven: not a chorus line
        dy = 0.04 * ((i * 5) % 3 - 1) * float(scale)
        for which in (0, 1):
            J, R, edges = looks[which]
            o = np.array([x + dx, y + dy])
            inst = []
            if tunic:
                top = (J["lshoulder"] + J["rshoulder"]) / 2 + o
                hip = (J["lhip"] + J["rhip"]) / 2 + o
                knee = (J["lknee"] + J["rknee"]) / 2 + o
                hem = hip + (knee - hip) * 0.55
                d = hem - top
                u = d / (float(np.linalg.norm(d)) or 1.0)
                pv = np.array([-u[1], u[0]])
                w = 0.2 * float(scale) / 0.38 * (0.55 + 0.45 * float(girth))
                quad = [top + pv * w * 0.5, top - pv * w * 0.5,
                        hem - pv * w * 0.62, hem + pv * w * 0.62]
                t = Polygon(*[_p3(q) for q in quad], fill_color=tunic,
                            fill_opacity=1, stroke_width=0)
                inst.append(t)
            for a, b in edges:
                if a in ("torso_left", "torso_right") or \
                        b in ("torso_left", "torso_right"):
                    continue
                inst.append(Line(_p3(J[a] + o), _p3(J[b] + o),
                                 stroke_color=color,
                                 stroke_width=max(lw, 1.0)))
            # (a person's head keeps its size as the figure is scaled
            # down to about 0.33; a far, small crowd's is smaller)
            Rh = R * min(1.0, float(scale) / 0.33)
            inst.append(Circle(radius=Rh, fill_color=head, fill_opacity=1,
                               stroke_color="#5a3b22",
                               stroke_width=1.0).move_to(_p3(J["head"] + o)))
            rule = ({"field": "reach", "max": i + 1} if which == 0
                    else {"field": "reach", "min": i + 1})
            layers.append((f"person{i}_{'reach' if which else 'stand'}",
                           inst, rule))
            mobs += inst
    group = VGroup(*mobs)
    _apply_attrs(group, attrs or {})
    disp = {"reach": 0}
    disp.update(display or {})
    _layers.make_layered(group, "crowd", [], layers, disp,
                         extra={"of": build, "count": n})
    return _attach_pam_attrs(group, name, "crowd", x, y,
                             surface_y=float(group.get_top()[1]),
                             parent=parent, attach=attach, attrs=attrs)


BUILDERS = {
    "herd": build_herd,
    "crowd": build_crowd,
}
