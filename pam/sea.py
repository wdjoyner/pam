"""
PAM — Pose And Motion library.

sea.py
~~~~~~
The sea creatures (Phase C5b of pam-characters-wardrobe-props_plan.tex,
"Sea creatures"): three families by body plan, each a figure the player
registers exactly as it does a dog.

``SwimmerGraph``  a fish, a shark or a dolphin (builds ``fish``,
                  ``dogshark``, ``dolphin``): a spine of eight joints and
                  three fins, no ground joint; it floats, and its swim
                  wave runs on the frame clock
``ClamGraph``     two shells on one hinge (build ``clam``); its
                  ``mouth_open`` is its shell, so it talks by opening and
                  closing
``OctopusGraph``  a mantle, a head and eight arms of six joints (build
                  ``octopus``); an arm reaches with the many-segment
                  solver (``constrain`` on an arm's tip; FABRIK,
                  ``pam/constraints.py``)

All three are drawn as the land animals are (``pam/quadruped.py``):
their parts are worked out from their joints, their face and their body
state on every frame by ``pam/sea_shapes.py``, which ``trace_replay.py``
and ``trace2blender.py`` read too.  Their face is the shared face
(``mouth_open``, ``blink``, ``look``; ``pam/face.py``) and they talk
while their bubble shows.  Their *body state* (``wave``, ``rate``,
``squeeze``) is set by the ``body`` step and traced with the face.

Poses are named (``sea_shapes.SWIMMER_POSES``, ``CLAM_POSES``,
``OCTOPUS_POSES``) and worked out for the build; ``morph`` takes them
like any pose, and ``swim_to``, ``jet_to`` and ``crawl_to``
(``pam/sea_macros.py``) are timed blocks of ``morph`` and ``body``.

Example
-------
::

    from pam.sea import SwimmerGraph
    douglas = SwimmerGraph("dogshark", offset=[3.0, 0.2, 0],
                           facing="left", scale=0.3)
    self.add(douglas.group)
    douglas.say("Morning. Sorry I'm late.", self)
"""
from __future__ import annotations

import math

import numpy as np
from manim import VGroup, VMobject, Circle, Line

from . import sea_shapes as _sea
from .cat import CatGraph
from .figure import _DOG_DEFAULT_STYLE

SEA_TYPES = ("swimmer", "clam", "octopus")
_COLOR_KEYS = ("coat", "belly", "fin", "eye", "mouth", "teeth", "gill",
               "outline", "rib", "inside", "flesh", "white", "far",
               "bubble")


class SeaGraph(CatGraph):
    """What the three sea families share: joints and edges from
    ``sea_shapes``, hidden under the drawn parts; named poses worked out
    for the build; the face, the body state and the talking mouth.

    Parameters
    ----------
    build  : a build of ``library/builds/sea.json`` of this family
    pose   : initial pose, a name or a dict (default: the build's own)
    offset : world [x, y, 0] of the pose origin (a swimmer: the middle
             of its body; a clam, an octopus: the floor under it)
    style  : color overrides (any key of the build's ``colors``)
    facing : "right" or "left"
    size   : drawing size (stage units for one pose unit); default from
             *scale*
    scale  : life size times *scale* (as a person's scale)
    talk   : the mouth opens and closes while the bubble shows (default
             True)
    """

    family = None
    default_build = None

    def __init__(self, build=None, pose=None, offset=None, style=None,
                 facing="right", size=None, scale=None, talk=True):
        B = _sea.build(build or self.default_build)
        if B is None or B.get("family") != self.family:
            raise ValueError(
                f"'{build}' is not a {self.family} build "
                f"(library/builds/sea.json: "
                f"{', '.join(n for n in sorted(_sea.builds()) if _sea.family_of(n) == self.family)})")
        st = dict(style or {})
        for k in list(st):
            if k in _COLOR_KEYS:
                B["colors"][k] = st.pop(k)
        self.build_name = B["name"]
        self.sea_spec = B
        if size is None:
            size = _sea.size_for_scale(B, scale) if scale is not None \
                else 1.0
        self.size = float(size)
        self.talk = bool(talk)
        coat = B["colors"].get("coat", "#8090a0")
        outline = B["colors"].get("outline", "#333333")
        self.style = {**_DOG_DEFAULT_STYLE,
                      "edge_color": coat, "far_edge_color": coat,
                      "node_color": coat, "node_stroke": coat,
                      # (the speech bubble takes its colors from the head)
                      "head_color": B["colors"].get("bubble", "#1f3340"),
                      "head_stroke": coat,
                      "head_radius": float(B["head"]["radius"]) * self.size,
                      "node_radius": 0.02 * self.size,
                      "highlight_color": "#FFFFFF"}
        self.style.update(st)
        self.outline_color = outline
        self.facing = (facing or "right").lower()
        self.mouth_open = 0.0
        self.blink = 0.0
        self.look = (0.0, 0.0)
        W = B.get("wave") or {}
        self.wave = float(W.get("idle", 0.0))
        self.rate = float(W.get("rate", 0.0))
        self.phase = 0.0
        self.squeeze = 0.0
        self._talking = None
        self._standing_pose = self.facing_pose(B.get("standing"))
        self._trot_cycle = [self._standing_pose]
        self.pose = self.facing_pose(pose) if pose is not None \
            else self._standing_pose
        off = offset if offset is not None else [0, 0, 0]
        if len(off) == 2:
            off = [off[0], off[1], 0.0]
        self.offset = np.array(off, dtype=float)
        self._pam_rotation = 0.0
        self.depth = 0.0
        self.depth_rescale = False
        self.depth_scale = 1.0
        self._depth_ground_joint = _sea.JOINTS[self.family][0]
        self._depth_k = 0.08
        self._persistent_bubble = None
        self.dots = {}
        self.lines = {}
        self.harness = None
        self._build()
        self._build_decor()
        self.set_pose(self.pose)

    # ── the skeleton (hidden under the parts) ────────────────────────────────

    def _build(self):
        p = self._apply_scale(self.pose)
        s = self.style
        for name in _sea.JOINTS[self.family]:
            r = s["head_radius"] if name == "head" else s["node_radius"]
            d = Circle(radius=r, stroke_width=0, fill_color=s["node_color"],
                       fill_opacity=0.0)
            d.move_to(p[name] + self.offset)
            self.dots[name] = d
        for a, b in _sea.EDGES[self.family]:
            # no stroke at all: nothing that sets a line's opacity (a
            # contact constraint does) can make the skeleton show
            ln = Line(p[a] + self.offset, p[b] + self.offset,
                      color=s["edge_color"], stroke_width=0)
            self.lines[(a, b)] = ln

    def _style_parts(self):
        pass

    # ── poses ────────────────────────────────────────────────────────────────

    def facing_pose(self, pose):
        """A pose of this creature (by name or dict) for the way it
        faces; a dict is taken as given."""
        if isinstance(pose, str) or pose is None:
            key = (str(pose or self.sea_spec.get("standing")).lower(),
                   self.facing)
            cache = self.__dict__.setdefault("_pose_cache", {})
            if key not in cache:
                cache[key] = _sea.pose(self.sea_spec, key[0], self.facing)
            return cache[key]
        return pose

    def pose_names(self):
        return _sea.pose_names(self.family)

    def _apply_scale(self, pose):
        """Its size and 2.5D depth scale, about the pose origin."""
        k = self.size * getattr(self, "depth_scale", 1.0)
        if k == 1.0:
            return pose
        return {n: k * np.asarray(v, dtype=float) for n, v in pose.items()}

    def _trot_plan(self, x_target, stride=0.14):
        """A sea creature does not trot: ``trot_to`` glides it there in
        the pose it is in (``swim_to``, ``jet_to`` and ``crawl_to`` are
        its own ways to move)."""
        dx_total = x_target - self.offset[0]
        if abs(dx_total) < 0.01:
            return []
        steps = max(2, int(round(abs(dx_total) / max(stride, 0.05))))
        return [(self._apply_scale(self.pose), dx_total / steps)
                for _ in range(steps)]

    def trot_to(self, x_target, scene, rt_per_kf=0.18, rate=None,
                stride=0.14, depth=None):
        from manim import smooth
        dx = x_target - self.offset[0]
        if abs(dx) < 0.01:
            return
        self.morph_to(self.pose, scene,
                      rt=max(0.2, abs(dx) / 2.0), rate=rate or smooth,
                      dx=dx)

    # ── the parts ────────────────────────────────────────────────────────────

    def _parts_now(self, from_pose=False):
        if from_pose:
            t = self._apply_scale(self.pose)
            J = {n: self._to_world(t[n], self.offset)[:2] for n in t}
        else:
            J = {n: self.dots[n].get_center()[:2] for n in self.dots}
        k = self.size * getattr(self, "depth_scale", 1.0)
        R = float(self.sea_spec["head"]["radius"]) * k
        return _sea.sea_parts(J, self.sea_spec, self.sign, k, R,
                              self.face_state())

    def _build_decor(self):
        oc = self.outline_color
        parts, A = self._parts_now()
        self.parts = {}
        mobs = []
        for p in parts:
            if p["kind"] == "line":
                m = VMobject(stroke_color=p["color"],
                             stroke_width=p["width"] * 100.0)
            else:
                m = VMobject(fill_color=p["color"], fill_opacity=1,
                             stroke_color=oc, stroke_width=1.2,
                             stroke_opacity=0.8)
                if p["name"].startswith(("eye_", "mouth", "teeth_", "belly",
                                         "flesh", "blowhole", "inside")):
                    m.set_stroke(width=0)
            m.z_index = p["z"]
            self.parts[p["name"]] = m
            mobs.append(m)
        self.decor = VGroup(*mobs)
        self.face = VGroup(*(self.parts[n] for n in self.parts
                             if n.startswith(("eye_", "mouth"))))
        # what the tracer reads a sea creature's opacity from (its
        # skeleton is never drawn)
        self.pam_visibility_mob = self.parts.get(
            "body", self.parts.get("shell_lower"))
        self.pam_anchors = A
        self._place_parts(parts)
        # (a function, not a bound method: Manim deep-copies a mobject's
        # updaters with it, and a function is copied as itself)
        self.decor.add_updater(lambda m, dt: self._tick(m, dt))

    def _tick(self, m, dt):
        """The frame clock: the swim wave moves on, and the parts are
        drawn where the joints are now.  The wave is a function of the
        scene's time (in frames of 1/15 s), so it moves by the same
        amount on every frame whatever plays or waits around it."""
        sc = getattr(self, "pam_scene", None)
        now = None
        if sc is not None:
            try:
                now = float(sc.renderer.time) * 15.0
            except Exception:
                now = None
        if now is not None:
            last = self.__dict__.get("_tick_time")
            if last is not None and now > last and self.rate:
                self.phase = (self.phase + 2 * math.pi * self.rate
                              * (now - last) / 15.0) % (2 * math.pi)
            self._tick_time = now
        elif self.rate and dt:
            self.phase = (self.phase + 2 * math.pi * self.rate * float(dt)) \
                % (2 * math.pi)
        self._sync_decor()

    def fade_in(self, scene, rt_edges=0.6, rt_dots=0.4):
        self.pam_scene = scene
        return CatGraph.fade_in(self, scene, rt_edges=rt_edges,
                                rt_dots=rt_dots)

    def morph_to(self, target_pose, scene, **kw):
        self.pam_scene = scene
        return CatGraph.morph_to(self, self.facing_pose(target_pose),
                                 scene, **kw)

    def say(self, text, scene, **kw):
        self.pam_scene = scene
        return CatGraph.say(self, text, scene, **kw)

    def _place_parts(self, parts):
        for p in parts:
            m = self.parts.get(p["name"])
            if m is None:
                continue
            pts = [np.array([q[0], q[1], 0.0]) for q in p["points"]]
            if p["kind"] == "line":
                if len(pts) < 3:
                    m.set_points_as_corners(pts)
                else:
                    m.set_points_smoothly(pts)
            elif p.get("corners"):
                m.set_points_as_corners(pts + [pts[0]])
            else:
                m.set_points_smoothly(pts + [pts[0]])

    def _sync_decor(self):
        if self._talking is not None:
            self._talk_step()
        parts, A = self._parts_now()
        self.pam_anchors = A
        self._place_parts(parts)

    # ── sockets measured on the drawn parts (library/rigs/) ──────────────────

    SOCKET_ANCHORS = {}

    def pam_socket_xy(self, name, from_pose=False):
        a = self.SOCKET_ANCHORS.get(name)
        if a is None:
            return None
        A = self._parts_now(from_pose)[1]
        p = A[a]
        return float(p[0]), float(p[1])

    # ── the face and the body state ──────────────────────────────────────────

    def drawn_points(self):
        """The points the parts were drawn on, this frame (the tracer's
        frame probe)."""
        A = getattr(self, "pam_anchors", None) or self._parts_now()[1]
        return {k: [float(v[0]), float(v[1])] for k, v in A.items()
                if not k.startswith("_")}

    def face_state(self):
        """The shared face and the body state."""
        return {"mouth_open": float(self.mouth_open),
                "blink": float(self.blink),
                "look": [float(self.look[0]), float(self.look[1])],
                "wave": float(self.wave), "phase": float(self.phase),
                "squeeze": float(self.squeeze)}

    def body_state(self):
        """The body state as the trace keeps it."""
        return {"wave": float(self.wave), "rate": float(self.rate),
                "phase": float(self.phase), "squeeze": float(self.squeeze),
                "facing": self.facing}

    def face_to(self, facing):
        """Face the other way: the pose it is in, mirrored at once."""
        facing = str(facing).lower()
        if facing == self.facing:
            return
        name = self.pose_name()
        self.facing = facing
        self._standing_pose = self.facing_pose(
            self.sea_spec.get("standing"))
        if name is not None:
            self.set_pose(self.facing_pose(name))
        else:
            self.set_pose({j: np.array([-p[0], p[1], 0.0])
                           for j, p in self.pose.items()})

    def pose_name(self):
        """The name of the pose it is in (None for one given as a dict
        that no name gives)."""
        for (nm, fc), P in (self.__dict__.get("_pose_cache") or {}).items():
            if P is self.pose and fc == self.facing:
                return nm
        return None


class SwimmerGraph(SeaGraph):
    """A fish, a shark or a dolphin."""
    family = "swimmer"
    default_build = "fish"
    SOCKET_ANCHORS = {"mouth": "mouth", "nose": "snout_tip",
                      "head_top": "head_top", "fin": "fin_near_tip",
                      "back": "dorsal_base", "tail": "tail_base",
                      "eye": "eye_near"}


class ClamGraph(SeaGraph):
    """A clam: two shells on one hinge."""
    family = "clam"
    default_build = "clam"
    SOCKET_ANCHORS = {"mouth": "mouth", "inside": "inside", "top": "top",
                      "head_top": "top", "behind": "hinge"}


class OctopusGraph(SeaGraph):
    """An octopus: a mantle, a head and eight arms."""
    family = "octopus"
    default_build = "octopus"
    SOCKET_ANCHORS = {"mouth": "mouth", "head_top": "mantle_top"}


CLASSES = {"swimmer": SwimmerGraph, "clam": ClamGraph,
           "octopus": OctopusGraph}


def make_sea(figure_type, build=None, offset=None, style=None,
             facing="right", size=None, scale=None, talk=None, pose=None):
    """The figure for a cast entry of *figure_type* ``swimmer``, ``clam``
    or ``octopus`` (or of any type whose *build* is a sea build)."""
    fam = _sea.family_of(build) if build else None
    if fam is None:
        fam = figure_type if figure_type in CLASSES else None
        build = _sea.default_build(fam)
    if fam is None:
        raise ValueError(f"'{figure_type}' ({build!r}) is not a sea "
                         f"creature")
    return CLASSES[fam](build, pose=pose, offset=offset, style=style,
                        facing=facing, size=size, scale=scale,
                        talk=True if talk is None else bool(talk))


def is_sea(fig):
    return isinstance(fig, SeaGraph)
