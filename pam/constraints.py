"""
pam.constraints — contact constraints between figures.

The four constraint types of *PAM: The Road to Blender* (Milestone 3):

``joint_to_joint``
    Keep one figure's hand (or foot) on another figure's joint.
``joint_to_prop``
    Keep a hand (or foot) on a prop, wherever the prop goes.
``joint_to_point``
    Keep a hand (or foot) on a fixed point of the stage.
``root_lock``
    Keep a figure where it stands, whatever else tries to move it.

The three ``joint_to_...`` types differ only in where the target is;
the limb is solved the same way, with the analytic two-bone method
below and its four rules.

A constraint is a temporary relation between skeletons, with an exact
first and last frame on the 15 fps clock of ``pam/timeline.py``.  Nothing
here runs unless a screenplay uses the ``constrain`` action.

JSON
----
::

    {"action": "constrain", "id": "grip", "type": "joint_to_joint",
     "who": "abraham", "joint": "rwrist",
     "target": "isaac", "target_joint": "lwrist",
     "blend": 6}
    ...
    {"action": "release", "id": "grip"}

    {"action": "constrain", "id": "isaac_root", "type": "root_lock",
     "who": "isaac"}

    {"action": "constrain", "id": "on_knife", "type": "joint_to_prop",
     "who": "isaac", "joint": "rwrist", "prop": "knife", "point": "top"}

    {"action": "constrain", "id": "on_rock", "type": "joint_to_point",
     "who": "abraham", "joint": "lwrist", "point": [-2.0, -1.4]}

Keys of ``constrain``:

``id``            name used by ``release`` and in reports (required)
``type``          ``joint_to_joint``, ``joint_to_prop``,
                  ``joint_to_point`` or ``root_lock``
``who``           the figure that yields (the *follower*)
``joint``         follower's end joint: the end of one of its limbs, as
                  its rig description lists them (a human's wrist or
                  ankle, a dog's or cat's paw: ``fl_paw``, ...)
                  (root_lock: the joint that stays put, default lankle)
``target``        joint_to_joint: the other figure (the *driver*)
``target_joint``  joint_to_joint: the driver's joint the hand stays on
``prop``          joint_to_prop: the prop (or scene object) the hand
                  stays on.  The prop is the driver: the hand follows
                  it when it is moved, carried or handed over.
``point``         joint_to_point: the stage position ``[x, y]``.
                  joint_to_prop: where on the prop, measured on the
                  prop as it is drawn on that frame: ``"center"``
                  (default), ``"top"``, ``"bottom"``, ``"left"``,
                  ``"right"``, or ``[dx, dy]`` from its center.
``blend``         frames over which the hand travels from where it is
                  to the target (default 0: it is there at once)
``frames``        release automatically after this many frames; without
                  it the constraint lasts until ``release`` or the end
                  of the enclosing sequence
``bend``          ``"keep"`` (default), ``"up"`` or ``"down"``: which of
                  the two elbow (or knee) solutions to use
``blend_in``      (Phase C4a) ``"limb"`` (default) or ``"world"``: the
                  target blends in from where the end joint is against
                  its root, or from where it is on stage (a planted foot)
``target``,       (Phase C4b) root_lock: keep the joint on a socket of
``socket``        another figure (a rider's hip on a donkey's
                  ``saddle``), or with ``point`` ``[x, y]`` on a point of
                  the stage, plus ``offset`` ``[dx, dy]``; ``blend``
                  frames to get there, along an arc ``arc`` high (a
                  vault).  When it ends the figure stays where it is.

The four rules of the solver (from the roadmap)
-----------------------------------------------
1. **Bend direction.**  Of the two elbow solutions, use the one on the
   side the elbow is on when the constraint starts, and keep to it for
   the life of the constraint, so an elbow or knee never flips mid-move.
   A limb that is bent keeps the way it is bent; a limb that is
   straight (within 2% of its length) bends to the side of the line to
   the target that its middle joint is on.  ``bend`` overrides this.
2. **Out of reach.**  If the target is farther than the limb is long,
   the limb straightens toward the target and stops short.  The
   shortfall is recorded (``Constraint.shortfall``) and reported; it is
   not an error.
3. **Driver and follower.**  ``who`` yields; ``target`` does not.  The
   driver's joint goes where its own pose puts it.  A prop and a point
   of the stage are always drivers.
4. **Order of evaluation.**  On every frame, after Manim has advanced
   all key-pose interpolation: root locks first, then followers, in the
   order they were declared.  (So a hand may hold a wrist that is
   itself held on a point, if the point's constraint is declared
   first.)

Bone lengths are measured from the follower's limb, in world
coordinates (so after body scale and rotation), on the frame the
constraint starts, and held for its life.

How it runs
-----------
The manager keeps one invisible mobject in the scene with a time-based
updater.  Manim calls it on every frame, after the animations have set
the figures' joints, and once more when a play finishes, so the
corrected limb is what gets drawn and what the next action starts from.
Only the solved joints and the edges touching them are rewritten; the
figure's logical pose (``fig.pose``, ``fig.offset``) is left alone.

Hooks
-----
``"constraint"``         phase "begin" / "end": id, type, who, joints,
                         frame, t, and by type target and target_joint,
                         prop and point, or point (and on "end" the
                         largest shortfall).
``"constraint_sample"``  on every whole frame while active: id, who,
                         fig, frame, t, joints {name: (x, y)}.  The
                         tracer turns these into a ``sampled`` piece.
"""
from __future__ import annotations

import math

import numpy as np
from manim import Mobject

from pam import hooks as _hooks
from pam import timeline as _tl

from pam import rigs as _rigs

# joint -> (root, middle, end) of the two-bone chain it ends, for a
# human.  Since Phase C1 the chains are read from the figure's rig
# description (library/rigs/); ``chains_of(fig)`` gives any figure's,
# so a dog's or a cat's paw can be held on a prop too.
CHAINS = _rigs.two_bone_chains(_rigs.load("human"))


def chains_of(fig):
    """``{end joint: (root, middle, end)}`` of the limbs of *fig* the
    two-bone solver can move, from its rig description."""
    return _rigs.two_bone_chains(_rigs.rig_for(fig))

TYPES = ("joint_to_joint", "joint_to_prop", "joint_to_point", "root_lock")

# rule 1: a limb whose middle joint is farther than this fraction of
# the limb's length from the line root-end counts as bent
BENT = 0.02

# joint_to_prop: named places on a prop, as fractions of its bounding
# box from its center (x to the right, y up)
PROP_POINTS = {"center": (0.0, 0.0),
               "top": (0.0, 0.5), "bottom": (0.0, -0.5),
               "left": (-0.5, 0.0), "right": (0.5, 0.0)}


# ── the solver ───────────────────────────────────────────────────────────

def solve_two_bone(root, target, l1, l2, bend_sign):
    """Place the middle and end joints of a two-bone limb.

    *root* and *target* are (x, y); *l1* and *l2* are the bone lengths
    (root-middle and middle-end); *bend_sign* is +1 or -1 and selects
    the solution with the middle joint to the left (+1) or right (-1)
    of the line from root to target.

    Returns ``(middle, end, shortfall)``.  *shortfall* is how far the
    end joint stops short of the target: zero when the target is within
    reach, positive when the limb is fully straightened toward it.  A
    target closer than ``|l1 - l2|`` cannot be reached either; the limb
    folds as far as it can and the (negative) overshoot is returned.
    """
    rx, ry = float(root[0]), float(root[1])
    tx, ty = float(target[0]), float(target[1])
    dx, dy = tx - rx, ty - ry
    d = math.hypot(dx, dy)
    if d < 1e-9:
        ux, uy = 1.0, 0.0           # degenerate: pick a direction
    else:
        ux, uy = dx / d, dy / d

    reach = l1 + l2
    if d >= reach:                  # rule 2: straighten and stop short
        mid = (rx + ux * l1, ry + uy * l1)
        end = (rx + ux * reach, ry + uy * reach)
        return mid, end, d - reach

    fold = abs(l1 - l2)
    short = 0.0
    if d < fold:                    # too close: fold as far as possible
        short = d - fold
        d = fold
        tx, ty = rx + ux * d, ry + uy * d

    # middle joint: intersection of the circle of radius l1 about the
    # root with the circle of radius l2 about the target
    a = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d) if d > 1e-9 else 0.0
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    px, py = -uy, ux                # left normal of root -> target
    s = 1.0 if bend_sign >= 0 else -1.0
    mid = (rx + ux * a + s * px * h, ry + uy * a + s * py * h)
    return mid, (tx, ty), short


def solve_fabrik(points, target, lengths=None, iterations=16, tol=1e-4):
    """Place the joints of a limb of many segments (Phase C5b: an
    octopus's arm; later a tail or a neck) by forward and backward
    reaching (FABRIK).

    *points* are the joints now, root first, each (x, y); the root stays
    where it is and the tip reaches for *target*.  *lengths* are the
    bone lengths (default: as the points have them).

    Returns ``(points, shortfall)``: the new joints, and how far the tip
    stops short of the target: zero when it is within reach; when it is
    not, the limb is straightened toward it, as the two-bone solver
    does.  The passes start from the joints given and their number is
    fixed, so the same input always gives the same limb, and a limb that
    is already on its target is returned as it is."""
    P = [np.array([float(p[0]), float(p[1])]) for p in points]
    T = np.array([float(target[0]), float(target[1])])
    n = len(P)
    if lengths is None:
        lengths = [float(np.linalg.norm(P[i + 1] - P[i]))
                   for i in range(n - 1)]
    lengths = [float(x) for x in lengths]

    def unit(v, fallback):
        d = float(np.linalg.norm(v))
        return v / d if d > 1e-9 else np.array(fallback, dtype=float)

    root = P[0].copy()
    reach = sum(lengths)
    d = float(np.linalg.norm(T - root))
    if d >= reach:                  # out of reach: straighten, stop short
        u = unit(T - root, (1.0, 0.0))
        out = [root]
        for L in lengths:
            out.append(out[-1] + u * L)
        return [(float(p[0]), float(p[1])) for p in out], d - reach
    for _ in range(int(iterations)):
        if float(np.linalg.norm(P[-1] - T)) < tol:
            break
        # backward: the tip on the target, each joint its bone's length
        # from the one after it
        P[-1] = T.copy()
        for i in range(n - 2, -1, -1):
            P[i] = P[i + 1] + unit(P[i] - P[i + 1], (0.0, 1.0)) * lengths[i]
        # forward: the root back in its place
        P[0] = root.copy()
        for i in range(n - 1):
            P[i + 1] = P[i] + unit(P[i + 1] - P[i], (0.0, -1.0)) * lengths[i]
    short = float(np.linalg.norm(P[-1] - T))
    return [(float(p[0]), float(p[1])) for p in P], \
        (short if short >= tol else 0.0)


def side_of(root, target, point) -> int:
    """+1 if *point* is to the left of the line root -> target, -1 if to
    the right, 0 if on it."""
    c = ((float(target[0]) - float(root[0]))
         * (float(point[1]) - float(root[1]))
         - (float(target[1]) - float(root[1]))
         * (float(point[0]) - float(root[0])))
    if abs(c) < 1e-9:
        return 0
    return 1 if c > 0 else -1


# ── figure access ────────────────────────────────────────────────────────

def _xy(fig, joint):
    c = fig.dots[joint].get_center()
    return np.array([float(c[0]), float(c[1])])


def _place(fig, joints: dict):
    """Move the dots of *joints* ({name: (x, y)}) and redraw every edge
    that touches one of them."""
    for name, p in joints.items():
        fig.dots[name].move_to(np.array([p[0], p[1], 0.0]))
    band_specs = getattr(fig, "_band_specs", {})
    for (a, b), line in fig.lines.items():
        if a not in joints and b not in joints:
            continue
        pa, pb = fig.dots[a].get_center(), fig.dots[b].get_center()
        if np.linalg.norm(pa - pb) <= 0.01:
            line.set_opacity(0)
        elif (a, b) in band_specs:
            from pam.figure import _build_band
            spec = band_specs[(a, b)]
            line.become(_build_band(pa, pb, spec["w_a"], spec["w_b"],
                                    fill=spec["fill"], stroke=spec["stroke"],
                                    stroke_w=spec["stroke_w"]))
        else:
            line.put_start_and_end_on(pa, pb)
            line.set_opacity(1)


def _followers(fig):
    """Mobjects PAM keeps on a joint with an updater (gloves, shoes,
    face, torso icon, name tag; a cat's fur, face and tail; a dog's
    harness)."""
    out = []
    for attr in ("head_face", "torso_icon", "_name_tag", "decor",
                 "harness"):
        m = getattr(fig, attr, None)
        if m is not None:
            out.append(m)
    for attr in ("gloves", "shoes"):
        for m in (getattr(fig, attr, None) or {}).values():
            if m is not None:
                out.append(m)
    return out


# ── constraints ──────────────────────────────────────────────────────────

class Constraint:
    type = None

    def __init__(self, cid, who, fig):
        self.id = cid
        self.who = who
        self.fig = fig
        self.f0 = None              # first frame it is in force
        self.f1 = None              # release frame (None: open)
        self.shortfall = 0.0        # latest
        self.max_shortfall = 0.0
        self.joints = ()            # joints it may rewrite

    def start(self, frame):
        self.f0 = frame

    def apply(self, frame):
        """Enforce the constraint.  Returns {joint: (x, y)} for every
        joint it placed (empty when nothing had to move)."""
        return {}

    def describe(self):
        return {"id": self.id, "type": self.type, "who": self.who,
                "joints": list(self.joints)}


class _Limb(Constraint):
    """A wrist or an ankle held on a target: the shared part of
    joint_to_joint, joint_to_prop and joint_to_point.  A subclass says
    where the target is on the current frame (``target_xy``)."""

    def __init__(self, cid, who, fig, joint, blend=0, bend="keep",
                 blend_in="limb"):
        super().__init__(cid, who, fig)
        chains = chains_of(fig)
        # (Phase C5b) a limb of many segments, placed by FABRIK: an
        # octopus's arm
        many = _rigs.fabrik_chains(_rigs.rig_for(fig))
        if joint not in chains and joint not in many:
            raise ValueError(
                f"{self.type}: '{joint}' does not end a two-bone limb; "
                f"use one of {sorted(chains) + sorted(many)}")
        self.joint = joint
        self.chain = None
        if joint in many:
            self.chain = tuple(many[joint])
            self.root, self.mid, self.end = (self.chain[0], self.chain[1],
                                             self.chain[-1])
            self._bend_forward = False
            self.joints = self.chain
        else:
            self.root, self.mid, self.end = chains[joint]
            self._bend_forward = _rigs.straight_bend(
                _rigs.rig_for(fig), joint) == "forward"
            self.joints = (self.root, self.mid, self.end)
        self.blend = max(0, int(blend or 0))
        self.bend = bend
        # how the target blends in: from where the end joint is against
        # its root ("limb", the default: a hand reaching from the
        # shoulder), or from where it is on stage ("world", Phase C4a:
        # a planted foot that stays on the floor as the hips go down)
        self.blend_in = blend_in if blend_in in ("limb", "world") \
            else "limb"

    def target_xy(self):
        """World (x, y) of the target on this frame."""
        raise NotImplementedError

    def start(self, frame):
        super().start(frame)
        if self.chain is not None:
            pts = [_xy(self.fig, j) for j in self.chain]
            self.lengths = [float(np.linalg.norm(pts[i + 1] - pts[i]))
                            for i in range(len(pts) - 1)]
            self._end0 = pts[-1] - pts[0]
            self._end_world0 = pts[-1]
            self.sign = 0
            return
        r, m, e = (_xy(self.fig, j) for j in self.joints)
        self.l1 = float(np.linalg.norm(m - r))
        self.l2 = float(np.linalg.norm(e - m))
        # where the hand is, relative to the shoulder, when the reach
        # begins: the blend starts from here
        self._end0 = e - r
        self._end_world0 = e
        tgt = self.target_xy()
        if self.bend == "up" or self.bend == "down":
            # "up": the middle joint above the root-target line
            want_up = self.bend == "up"
            left_is_up = (tgt[0] - r[0]) >= 0
            self.sign = 1 if (want_up == left_is_up) else -1
        else:                       # rule 1: keep the present side
            # A limb that is visibly bent keeps the way it is bent (the
            # side of its own root-end line its middle joint is on), so
            # it does not flip on the first frame of a reach.  A limb
            # that is straight has no bend to keep: it bends to the
            # side of the line to the target its middle joint is on.
            off = ((e[0] - r[0]) * (m[1] - r[1])
                   - (e[1] - r[1]) * (m[0] - r[0]))
            span = float(np.linalg.norm(e - r))
            bent = span > 1e-9 and abs(off) / span > BENT * (self.l1
                                                             + self.l2)
            s = side_of(r, e, m) if bent else side_of(r, tgt, m)
            if s == 0:
                s = side_of(r, e, m)
            if s == 0:              # limb straight: elbows bend back and
                s = -1 if tgt[0] >= r[0] else 1     # down, knees forward
                if self._bend_forward:  # (the rig's "straight_bend")
                    s = -s
            self.sign = s

    def weight(self, frame):
        if self.blend <= 0:
            return 1.0
        return min(1.0, max(0.0, (frame - self.f0) / self.blend))

    def apply(self, frame):
        r = _xy(self.fig, self.root)
        tgt = self.target_xy()
        w = self.weight(frame)
        if w < 1.0:
            start = self._end_world0 if self.blend_in == "world" \
                else r + self._end0
            tgt = start + (tgt - start) * w
        if self.chain is not None:
            # from where the limb is drawn now: the pose puts it there
            # on every frame of a move, and a limb left on its target
            # is already solved
            pts, short = solve_fabrik(
                [_xy(self.fig, j) for j in self.chain], tgt, self.lengths)
            self.shortfall = short if w >= 1.0 else 0.0
            if abs(self.shortfall) > abs(self.max_shortfall):
                self.max_shortfall = self.shortfall
            placed = {j: pts[i] for i, j in enumerate(self.chain) if i}
            _place(self.fig, placed)
            placed[self.root] = (float(r[0]), float(r[1]))
            return placed
        mid, end, short = solve_two_bone(r, tgt, self.l1, self.l2, self.sign)
        self.shortfall = short if w >= 1.0 else 0.0
        if abs(self.shortfall) > abs(self.max_shortfall):
            self.max_shortfall = self.shortfall
        placed = {self.mid: mid, self.end: end}
        _place(self.fig, placed)
        placed[self.root] = (float(r[0]), float(r[1]))
        return placed

    def describe(self):
        d = super().describe()
        d.update(joint=self.joint, blend=self.blend)
        return d


class JointToJoint(_Limb):
    type = "joint_to_joint"

    def __init__(self, cid, who, fig, joint, target, target_fig,
                 target_joint, blend=0, bend="keep"):
        super().__init__(cid, who, fig, joint, blend=blend, bend=bend)
        self.target = target
        self.target_fig = target_fig
        self.target_joint = target_joint

    def target_xy(self):
        return _xy(self.target_fig, self.target_joint)

    def describe(self):
        d = super().describe()
        d.update(target=self.target, target_joint=self.target_joint)
        return d


class JointToPoint(_Limb):
    """A hand or foot held on a point of the stage.

    *point* is ``(x, y)`` in world coordinates.  From Python it may
    also be a function of no arguments that returns the point for the
    current frame (the choreography routines use this for a target
    that is measured on another figure, such as the far side of a
    torso); the trace then records the point as it was on the first
    frame.
    """
    type = "joint_to_point"

    def __init__(self, cid, who, fig, joint, point, blend=0, bend="keep",
                 blend_in="limb"):
        super().__init__(cid, who, fig, joint, blend=blend, bend=bend,
                         blend_in=blend_in)
        self._point = point

    def target_xy(self):
        p = self._point() if callable(self._point) else self._point
        return np.array([float(p[0]), float(p[1])])

    def start(self, frame):
        p = self.target_xy()
        self.point = [float(p[0]), float(p[1])]
        super().start(frame)

    def describe(self):
        d = super().describe()
        d["point"] = [round(float(v), 4) for v in self.target_xy()]
        if callable(self._point):
            d["moving"] = True      # the point is measured every frame
        return d


def _garment_places(mob):
    from pam import wardrobe as _wardrobe
    info = getattr(mob, "pam_garment", None) or {}
    return _wardrobe.places(info.get("type"))


def prop_point(mob, point="center"):
    """World (x, y) of a place on a prop as it is drawn now: a name
    from ``PROP_POINTS`` or ``[dx, dy]`` from the prop's center."""
    c = mob.get_center()
    if isinstance(point, str) and point not in PROP_POINTS:
        # a worn garment's place, worked out from its wearer (Phase C3b:
        # a collar's "grab"), or a named place of the prop itself (a
        # region hull's collar, Phase C3a)
        from pam import wardrobe as _wardrobe
        place = _wardrobe.place_xy(mob, point)
        if place is not None:
            return np.array(place[0], float)
        named = getattr(mob, "pam_point", None)
        xy = named(point) if callable(named) else None
        if xy is not None:
            return np.array([float(xy[0]), float(xy[1])])
        # a socket of the prop's description (Phase C4a, library/props/)
        from pam import props_library as _plib
        xy = _plib.socket_xy(mob, point)
        if xy is not None:
            return np.array([float(xy[0]), float(xy[1])])
        point = "center"
    if isinstance(point, str):
        fx, fy = PROP_POINTS[point]
        return np.array([float(c[0]) + fx * float(mob.width),
                         float(c[1]) + fy * float(mob.height)])
    return np.array([float(c[0]) + float(point[0]),
                     float(c[1]) + float(point[1])])


class JointToProp(_Limb):
    """A hand or foot held on a prop.  The prop is measured on every
    frame, as it is drawn, so the hand follows a prop that is moved,
    scaled, carried or handed over."""
    type = "joint_to_prop"

    def __init__(self, cid, who, fig, joint, prop, mob, point="center",
                 blend=0, bend="keep", blend_in="limb"):
        super().__init__(cid, who, fig, joint, blend=blend, bend=bend,
                         blend_in=blend_in)
        self.prop = prop
        self.mob = mob
        self.point = point

    def target_xy(self):
        return prop_point(self.mob, self.point)

    def describe(self):
        d = super().describe()
        d.update(prop=self.prop, point=self.point)
        return d


class RootLock(Constraint):
    """A figure kept where it stands: the whole figure is moved so that
    its *joint* stays put.

    Phase C4b: with a *target* figure and its *socket* (a rider on a
    donkey's ``saddle``), the joint is kept on that socket instead, as
    the target moves, plus *offset*; with a *point*, on that point of
    the stage.  It gets there from where it is over *blend* frames,
    along an arc *arc* high (a vault).  When such a lock ends, the
    figure stays where the lock left it (its root offset takes up the
    move), so the next pose starts from there."""
    type = "root_lock"

    def __init__(self, cid, who, fig, joint="lankle", target=None,
                 target_fig=None, socket=None, offset=(0.0, 0.0), blend=0,
                 arc=0.0, point=None):
        super().__init__(cid, who, fig)
        self.joint = joint if joint in fig.dots else next(iter(fig.dots))
        self.joints = tuple(fig.dots)
        self.target, self.target_fig, self.socket = target, target_fig, socket
        self.point = None if point is None else np.array(
            [float(point[0]), float(point[1])])
        self.offset = np.array([float(offset[0]), float(offset[1])])
        self.blend = max(0, int(blend or 0))
        self.arc = float(arc or 0.0)

    def start(self, frame):
        super().start(frame)
        self._home = _xy(self.fig, self.joint)

    def goal(self, frame):
        """Where the joint is kept on this frame."""
        if self.point is not None:
            tgt = self.point + self.offset
        elif self.target_fig is not None:
            x, y = _rigs.socket_xy(self.target_fig, self.socket)
            tgt = np.array([float(x), float(y)]) + self.offset
        else:
            return self._home
        if self.blend > 0:
            w = min(1.0, max(0.0, (frame - self.f0) / self.blend))
            if w < 1.0:
                tgt = self._home + (tgt - self._home) * w + np.array(
                    [0.0, 4.0 * self.arc * w * (1.0 - w)])
        return tgt

    def apply(self, frame):
        delta = self.goal(frame) - _xy(self.fig, self.joint)
        if float(np.hypot(*delta)) < 1e-6:
            return {}
        shift = np.array([delta[0], delta[1], 0.0])
        for d in self.fig.dots.values():
            d.shift(shift)
        for ln in self.fig.lines.values():
            ln.shift(shift)
        return {j: tuple(_xy(self.fig, j)) for j in self.fig.dots}

    def finish(self):
        """A lock on a target or a point ends: the figure stays where
        it is."""
        if self.target_fig is None and self.point is None:
            return
        drawn = _xy(self.fig, self.joint)
        posed = np.array(self.fig._to_world(
            self.fig._apply_scale(self.fig.pose)[self.joint],
            self.fig.offset), dtype=float)[:2]
        d = drawn - posed
        self.fig.offset = self.fig.offset + np.array([d[0], d[1], 0.0])

    def describe(self):
        d = super().describe()
        d["joint"] = self.joint
        if self.target is not None:
            d.update(target=self.target, socket=self.socket)
        if self.point is not None:
            d["point"] = [float(v) for v in self.point]
        if self.target is not None or self.point is not None:
            d.update(offset=[float(v) for v in self.offset],
                     blend=self.blend, arc=self.arc)
        return d


# ── the manager ──────────────────────────────────────────────────────────

class ConstraintManager:
    """All constraints in force in one scene."""

    def __init__(self, scene):
        self.scene = scene
        self.active = []            # in declaration order
        self.history = []           # released constraints
        self._driver = None

    # the per-frame driver
    def _ensure_driver(self):
        if self._driver is None:
            drv = Mobject()
            drv.pam_internal = "constraint_driver"
            drv.add_updater(lambda m, dt: self.step())
            self._driver = drv
        if self._driver not in self.scene.mobjects:
            self.scene.add(self._driver)

    def _drop_driver(self):
        if self._driver is not None and not self.active:
            self.scene.remove(self._driver)

    def frame(self):
        return _tl.frame_of(self.scene.renderer.time)

    # declaring and releasing
    def add(self, c: Constraint):
        self.release(c.id)          # an id names one constraint at a time
        f = self.frame()
        c.t0 = float(self.scene.renderer.time)
        c.start(f)
        if getattr(c, "frames", None):
            c.until = f + c.frames
        self.active.append(c)
        self._ensure_driver()
        print(f"PAMPlayer: constraint '{c.id}' ({c.type}, {c.who}) "
              f"starts on frame {f}.")
        if _hooks.active():
            _hooks.emit("constraint", scene=self.scene, phase="begin",
                        frame=f, t=float(self.scene.renderer.time),
                        fig=c.fig, **c.describe())
        self.step()
        return c

    def release(self, cid, frame=None):
        for c in list(self.active):
            if c.id == cid:
                self._finish(c, self.frame() if frame is None else frame)
                return c
        return None

    def release_all(self):
        for c in list(self.active):
            self._finish(c, self.frame())

    def _finish(self, c, frame):
        c.f1 = frame
        self.active.remove(c)
        if hasattr(c, "finish"):
            c.finish()
        self.history.append(c)
        note = ""
        if c.max_shortfall > 1e-4:
            note = f"; out of reach by up to {c.max_shortfall:.3f}"
        print(f"PAMPlayer: constraint '{c.id}' released on frame {frame} "
              f"(held {frame - c.f0} frames{note}).")
        if _hooks.active():
            _hooks.emit("constraint", scene=self.scene, phase="end",
                        frame=frame, t=float(self.scene.renderer.time),
                        fig=c.fig, max_shortfall=float(c.max_shortfall),
                        f0=c.f0, **c.describe())
        self._drop_driver()

    # every frame
    def step(self):
        """Enforce every active constraint (rule 4: root locks, then
        followers)."""
        if not self.active:
            return
        t = float(self.scene.renderer.time)
        ordered = ([c for c in self.active if c.type == "root_lock"]
                   + [c for c in self.active if c.type != "root_lock"])
        touched = []
        # Each constraint counts frames from the moment it started.  At
        # 15 fps that is the scene's own frame count.  At 30 or 60 fps
        # a constraint can start between two frames of the 15 fps
        # clock; counted from its own start it still lasts exactly its
        # frames and is sampled once per frame.
        clock = {}
        for c in ordered:
            t0 = getattr(c, "t0", None)
            if t0 is None:
                clock[c.id] = (_tl.frame_of(t), _tl.on_frame(t))
            else:
                el = (t - t0) * _tl.FPS
                clock[c.id] = (c.f0 + int(math.floor(el + 1e-6)),
                               abs(el - round(el)) < 1e-6)
        late = []
        for c in ordered:
            frame, whole = clock[c.id]
            placed = c.apply(frame)
            moving_lock = isinstance(c, RootLock) and (
                c.target_fig is not None or c.point is not None)
            if whole and _hooks.active() and not placed and moving_lock:
                # (Phase C4b) sampled on every frame, moved or not
                late.append((c, frame))
            if placed:
                if c.fig not in touched:
                    touched.append(c.fig)
                if whole and _hooks.active():
                    if moving_lock:
                        # (Phase C4b) a figure kept on its mount moves
                        # whole: its sample is taken once every
                        # constraint has had its turn, so a hand held on
                        # a prop is recorded where it is drawn
                        late.append((c, frame))
                        continue
                    _hooks.emit("constraint_sample", scene=self.scene,
                                id=c.id, who=c.who, fig=c.fig, frame=frame,
                                t=t, joints=placed)
        for c, frame in late:
            _hooks.emit("constraint_sample", scene=self.scene, id=c.id,
                        who=c.who, fig=c.fig, frame=frame, t=t,
                        joints={j: tuple(_xy(c.fig, j)) for j in c.fig.dots})
        for fig in touched:
            for m in _followers(fig):
                m.update(0)
        # a constraint with "frames" is in force through its last frame
        # and ends there, even in the middle of a step
        for c in list(self.active):
            until = getattr(c, "until", None)
            if until is not None and clock[c.id][0] >= until:
                self._finish(c, until)


def get(scene) -> ConstraintManager:
    """The scene's ConstraintManager (created on first use)."""
    mgr = getattr(scene, "_pam_constraints", None)
    if mgr is None:
        mgr = ConstraintManager(scene)
        scene._pam_constraints = mgr
    return mgr


def _is_xy(v) -> bool:
    return (isinstance(v, (list, tuple)) and len(v) >= 2
            and all(isinstance(c, (int, float)) and not isinstance(c, bool)
                    and math.isfinite(c) for c in v[:2]))


def build(step: dict, get_fig, get_prop=None) -> Constraint | None:
    """Make a constraint from a ``constrain`` step.  *get_fig(name)*
    returns the live figure or None; *get_prop(name)* returns the live
    prop mobject or None (needed for joint_to_prop only).  Problems are
    reported and None is returned; a bad constraint never stops the
    render."""
    cid = step.get("id")
    ctype = step.get("type")
    who = step.get("who")
    if not cid:
        print("PAMPlayer: constrain needs an 'id', skipping.")
        return None
    if ctype not in TYPES:
        print(f"PAMPlayer: constrain '{cid}' has unknown type {ctype!r} "
              f"(known: {', '.join(TYPES)}), skipping.")
        return None
    fig = get_fig(who) if who else None
    if fig is None or not hasattr(fig, "dots"):
        print(f"PAMPlayer: constrain '{cid}' — '{who}' has no live "
              f"figure, skipping.")
        return None

    if ctype == "root_lock":
        target = step.get("target")
        tfig, sock = None, None
        if target is not None:
            # (Phase C4b) kept on a socket of another figure: a rider on
            # its mount
            tfig = get_fig(target)
            sock = step.get("socket")
            if tfig is None or not hasattr(tfig, "dots"):
                print(f"PAMPlayer: constrain '{cid}' — target '{target}' "
                      f"has no live figure, skipping.")
                return None
            try:
                _rigs.socket_xy(tfig, sock)
            except (KeyError, TypeError):
                print(f"PAMPlayer: constrain '{cid}' — '{target}' has no "
                      f"socket {sock!r}, skipping.")
                return None
        off = step.get("offset", (0.0, 0.0))
        pt = step.get("point")
        if pt is not None and not _is_xy(pt):
            print(f"PAMPlayer: constrain '{cid}' — root_lock 'point' must "
                  f"be [x, y], got {pt!r}; skipping.")
            return None
        c = RootLock(cid, who, fig, joint=step.get("joint", "lankle"),
                     target=target, target_fig=tfig, socket=sock,
                     offset=off if _is_xy(off) else (0.0, 0.0),
                     blend=step.get("blend", 0), arc=step.get("arc", 0.0),
                     point=pt if target is None else None)
    elif ctype in ("joint_to_prop", "joint_to_point"):
        joint = step.get("joint")
        chains = {**chains_of(fig),
                  **_rigs.fabrik_chains(_rigs.rig_for(fig))}
        if joint not in chains or joint not in fig.dots:
            print(f"PAMPlayer: constrain '{cid}' — 'joint' must be one "
                  f"of {sorted(chains)}, got {joint!r}; skipping.")
            return None
        point = step.get("point")
        kw = dict(blend=step.get("blend", 0), bend=step.get("bend", "keep"),
                  blend_in=step.get("blend_in", "limb"))
        if ctype == "joint_to_point":
            if not _is_xy(point):
                print(f"PAMPlayer: constrain '{cid}' — joint_to_point "
                      f"needs 'point': [x, y], got {point!r}; skipping.")
                return None
            c = JointToPoint(cid, who, fig, joint,
                             (float(point[0]), float(point[1])), **kw)
        else:
            pname = step.get("prop")
            mob = get_prop(pname) if (get_prop and pname) else None
            if mob is None or not hasattr(mob, "get_center"):
                print(f"PAMPlayer: constrain '{cid}' — no live prop "
                      f"'{pname}', skipping.")
                return None
            if point is None:
                point = "center"
            from pam import props_library as _plib
            named = getattr(mob, "pam_point", None)
            if not (_is_xy(point) or (isinstance(point, str)
                                      and point in PROP_POINTS)
                    or (point == "collar" and callable(named)
                        and named(point) is not None)
                    or point in _garment_places(mob)
                    or _plib.socket_xy(mob, point) is not None):
                print(f"PAMPlayer: constrain '{cid}' — 'point' must be "
                      f"one of {sorted(PROP_POINTS)} "
                      f"or [dx, dy], got {point!r}; skipping.")
                return None
            if not isinstance(point, str):
                point = [float(point[0]), float(point[1])]
            c = JointToProp(cid, who, fig, joint, pname, mob, point, **kw)
    else:
        target = step.get("target")
        tfig = get_fig(target) if target else None
        tj = step.get("target_joint")
        joint = step.get("joint")
        if tfig is None or not hasattr(tfig, "dots"):
            print(f"PAMPlayer: constrain '{cid}' — target '{target}' has "
                  f"no live figure, skipping.")
            return None
        if tj not in tfig.dots:
            print(f"PAMPlayer: constrain '{cid}' — '{target}' has no "
                  f"joint '{tj}', skipping.")
            return None
        chains = chains_of(fig)
        if joint not in chains or joint not in fig.dots:
            print(f"PAMPlayer: constrain '{cid}' — 'joint' must be one "
                  f"of {sorted(chains)}, got {joint!r}; skipping.")
            return None
        c = JointToJoint(cid, who, fig, joint, target, tfig, tj,
                         blend=step.get("blend", 0),
                         bend=step.get("bend", "keep"))
    c.until = None
    n = step.get("frames")
    try:
        c.frames = None if n is None else max(1, int(n))
    except (TypeError, ValueError):
        print(f"PAMPlayer: constrain '{cid}' has frames={n!r}, which is "
              f"not a whole number; ignoring it.")
        c.frames = None
    return c
