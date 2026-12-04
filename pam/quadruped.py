"""
PAM — Pose And Motion library.

quadruped.py
~~~~~~~~~~~~
QuadrupedGraph: a four-legged animal of any build on the dog's 19-joint
skeleton (Phase C5a of pam-characters-wardrobe-props_plan.tex).

A *build* (``library/builds/quadrupeds.json``) is a species or a breed:
the poodle, the retriever, the donkey, the bull and the ram.  (The cat
builds, kitten, cat and Siamese, are drawn by ``pam.cat.CatGraph``.)
QuadrupedGraph is a CatGraph, and so a DogGraph: the same joints and
edges, the same morph_to, set_pose, trot_to, say, depth and rotation
bookkeeping, and every step that accepts a dog accepts it.  What it adds:

  • proportions: the build stretches every quadruped pose about the
    floor (longer legs, a longer back, a longer neck), so every dog pose
    and the trot work on every build (``animal_shapes.build_pose``);
  • its parts, drawn over the skeleton from the joints on every frame
    by ``pam.animal_shapes.quad_parts``: body, neck, muzzle, nose,
    mouth, eyes, ears (long, floppy or small), horns, tail (hanging,
    curled up, a plume, a pompom), mane and hooves;
  • the shared face: ``mouth_open``, ``blink``, ``look`` and ``ears``
    (the angle of each ear; named states in ``animal_shapes.EAR_STATES``);
  • a talking muzzle: while its speech bubble shows, the mouth opens and
    closes on the frame clock (``talk``, on by default).

Its size comes from ``scale`` (as a person's does: 1 is life size next to
a person at scale 1) or directly from ``size`` (1.0 = the dog's size).

Example
-------
::

    from pam.quadruped import QuadrupedGraph
    jenny = QuadrupedGraph("donkey", offset=[-2.9, -1.95, 0],
                           facing="left", scale=0.285)
    self.add(jenny.group)
    jenny.say("I'm parked here.", self)
"""
from __future__ import annotations

import numpy as np
from manim import (VGroup, VMobject, Circle, Line, Mobject, Animation)

from . import animal_shapes as _shapes
from . import follow as _follow
from .cat import CatGraph, _shade
from .figure import DogGraph, HumanGraph
from .poses import POSES, _flip_dog_pose


_Z = dict(far=1, tail=2, body=3, near=4, head=5, face=6)
_SHOWN_DOTS = {"fl_knee", "fl_paw", "fr_knee", "fr_paw",
               "rl_knee", "rl_paw", "rr_knee", "rr_paw"}
_FAR_EDGES = {("spine_front", "fr_hip"), ("fr_hip", "fr_knee"),
              ("fr_knee", "fr_paw"), ("spine_rear", "rr_hip"),
              ("rr_hip", "rr_knee"), ("rr_knee", "rr_paw")}
_HIDDEN_EDGES = {
    ("head", "neck"), ("neck", "spine_front"), ("spine_front", "spine_mid"),
    ("spine_mid", "spine_rear"), ("spine_rear", "tail"),
    ("spine_mid", "fl_hip"), ("spine_mid", "rl_hip"),
    ("spine_front", "fl_hip"), ("spine_front", "fr_hip"),
    ("spine_rear", "rl_hip"), ("spine_rear", "rr_hip"),
}


def quadruped_pose(name, facing="right"):
    """A quadruped pose by name, facing *facing*: a dog pose (``dog_*``)
    or a cat pose (``cat_*``); a ``_left`` name is taken as it is."""
    key = str(name).lower()
    if key not in POSES:
        raise KeyError(f"unknown quadruped pose '{name}'")
    p = POSES[key]
    if "spine_mid" not in p:
        raise KeyError(f"'{name}' is not a quadruped pose")
    if facing == "left" and not key.endswith("_left"):
        left = POSES.get(key + "_left")
        return left if left is not None else _flip_dog_pose(p)
    return p


class QuadrupedGraph(CatGraph):
    """A quadruped of build *build* (a name in
    ``library/builds/quadrupeds.json`` whose family is ``quadruped``).

    Parameters
    ----------
    build  : the build's name
    pose   : initial pose (default: the build's standing pose)
    offset : world [x, y, 0] of the pose origin
    style  : color overrides: ``coat``, ``muzzle``, ``ear``, ``mane``,
             ``hoof``, ``horn``, ``nose``, ``eye``, ``outline``, ``leg``
             (any key of the build's ``colors``)
    facing : "right" or "left"
    size   : drawing size (1.0 = the dog's size); default from *scale*
    scale  : life size times *scale* (as a person's scale); default 1.0
             when neither is given is size 1.0
    talk   : the mouth opens and closes while the bubble shows (default
             True)
    """

    def __init__(self, build="donkey", pose=None, offset=None, style=None,
                 facing="right", size=None, scale=None, talk=True):
        B = _shapes.build(build)
        if B is None or B.get("family") != "quadruped":
            raise ValueError(f"'{build}' is not a quadruped build "
                             f"(library/builds/quadrupeds.json)")
        st = dict(style or {})
        for k in list(st):
            if k in ("coat", "muzzle", "ear", "inner_ear", "mane", "hoof",
                     "horn", "nose", "eye", "outline", "leg", "head",
                     "tail"):
                B["colors"][k] = st.pop(k)
        self.build_name = B["name"]
        self.build_spec = B
        if size is None:
            size = _shapes.size_for_scale(B, scale) if scale is not None \
                else 1.0
        self.size = float(size)
        self.talk = bool(talk)
        coat = B["colors"].get("coat", "#8a8f98")
        leg = B["colors"].get("leg", coat)
        outline = B["colors"].get("outline", "#333333")
        self.cat_style = dict(
            coat=coat, far_shade=0.72, outline_color=outline,
            outline_opacity=0.8, outline_width=1.6,
            head_radius=float(B["head"]["radius"]),
            leg_width=float(B["legs"]["width"]), far_leg_opacity=0.95,
            markings=None)
        far = _shade(leg, 0.72)
        dog_style = dict(
            edge_color=leg, far_edge_color=far, far_edge_opacity=0.95,
            node_color=leg, node_stroke=leg, far_node_opacity=0.95,
            head_color=B["colors"].get("head", coat), head_stroke=outline,
            head_radius=float(B["head"]["radius"]) * self.size,
            node_radius=0.035 * self.size,
            edge_width=float(B["legs"]["width"]) * self.size,
            far_edge_width=float(B["legs"]["width"]) * self.size * 0.9,
            highlight_color="#FFFFFF",
        )
        dog_style.update(st)
        facing = (facing or "right").lower()
        self.mouth_open = 0.0
        self.blink = 0.0
        self.look = (0.0, 0.0)
        self.ears = [None, None]
        self._talking = None
        self.facing = facing
        if pose is None:
            pose = quadruped_pose(B["standing"], facing)
        DogGraph.__init__(self, pose=pose, offset=offset, style=dog_style,
                          facing=facing)
        self._standing_pose = quadruped_pose(B["standing"], facing)
        self._depth_ground_joint = "fl_paw"
        self._style_parts()
        self._build_decor()
        self.set_pose(self.pose)

    # ── poses ────────────────────────────────────────────────────────────────

    def facing_pose(self, pose):
        """A quadruped pose (by name or dict) for the way this animal
        faces; a name without ``_left`` is mirrored for a left-facing
        animal, a dict is taken as given."""
        if isinstance(pose, str):
            return quadruped_pose(pose, self.facing)
        return pose

    def _apply_scale(self, pose):
        """The build's proportions, then its size and 2.5D depth scale,
        about the floor under the origin."""
        p = _shapes.build_pose(pose, self.build_spec)
        k = self.size * getattr(self, "depth_scale", 1.0)
        if k == 1.0:
            return p
        a = np.array([0.0, _shapes.FLOOR, 0.0])
        out = {}
        for n, v in p.items():
            v = np.asarray(v, dtype=float)
            aa = a[:len(v)]
            out[n] = aa + k * (v - aa)
        return out

    # ── dressing ─────────────────────────────────────────────────────────────

    def _style_parts(self):
        cs = self.cat_style
        hooves = bool(self.build_spec.get("hooves"))
        for key, ln in self.lines.items():
            far = key in _FAR_EDGES
            if key in _HIDDEN_EDGES:
                ln.set_stroke(opacity=0)
            rear = key[0].startswith("rl_") or key[1].startswith("rl_")
            ln.z_index = _Z["far"] if far else (_Z["body"] - 0.6 if rear
                                                else _Z["near"])
        for name, d in self.dots.items():
            far = name.startswith(("fr_", "rr_"))
            if name == "head":
                d.set_stroke(cs["outline_color"], width=cs["outline_width"],
                             opacity=cs["outline_opacity"])
                d.z_index = _Z["head"]
            elif name in _SHOWN_DOTS and not (hooves and
                                              name.endswith("paw")):
                r = (0.05 if name.endswith("paw") else 0.03) * self.size
                d.become(Circle(radius=r, stroke_width=0,
                                fill_color=self.style["far_edge_color" if far
                                                      else "edge_color"],
                                fill_opacity=1).move_to(d.get_center()))
                if far:
                    d.set_opacity(cs["far_leg_opacity"])
                d.z_index = _Z["far"] if far else _Z["near"]
            else:
                d.set_opacity(0)
                d.z_index = _Z["body"]

    def _parts_now(self, from_pose=False):
        """``(parts, anchors)`` for the animal as drawn now (or, with
        *from_pose*, as its logical pose puts it)."""
        if from_pose:
            t = self._apply_scale(self.pose)
            J = {n: self._to_world(t[n], self.offset)[:2] for n in t}
        else:
            J = {n: self.dots[n].get_center()[:2] for n in self.dots}
        k = self.size * getattr(self, "depth_scale", 1.0)
        R = self.dots["head"].width / 2
        face = self.face_state()
        if from_pose or not _follow.follower(self):
            return _shapes.quad_parts(J, self.build_spec, self.sign, k, R,
                                      face)
        # (Phase C7) follow-through: the springs are stepped from the
        # parts as the joints alone put them, then the parts are drawn
        # with the offsets
        rest = _shapes.quad_parts(J, self.build_spec, self.sign, k, R, face)
        fo = _follow.advance(self, rest[1], self.sign)
        if not fo:
            return rest
        return _shapes.quad_parts(J, self.build_spec, self.sign, k, R,
                                  {**face, "follow": fo})

    def pam_follow_parts(self):
        """The loose parts follow-through can move (pam/follow.py): the
        tail, and ears that are long or floppy."""
        return ("tail", "ears") if self.ear_style() in ("long", "floppy") \
            else ("tail",)

    # sockets measured on the drawn parts (see library/rigs/quadruped.json)
    def pam_socket_xy(self, name, from_pose=False):
        """World (x, y) of socket *name* when it is one measured on the
        build's parts (``mouth``, ``nose``, ``ear``, ``head_top``,
        ``saddle``, ``back``, ``withers``, ``chest``); None for the
        others, which the rig description places."""
        if name not in ("mouth", "nose", "ear", "head_top", "saddle",
                        "back", "withers", "chest"):
            return None
        parts, A = self._parts_now(from_pose)
        S = A["_sizes"]
        k = self.size * getattr(self, "depth_scale", 1.0)
        if name == "mouth":
            p = A["mouth"]
        elif name == "nose":
            p = A["nose"]
        elif name == "ear":
            p = 0.6 * A["ear_near_base"] + 0.4 * A["ear_near_tip"]
        elif name == "head_top":
            # between the ears, on the top of the head
            h = A["head"]
            b = 0.5 * (A["ear_near_base"] + A["ear_far_base"])
            d = b - h
            p = h + d / (float(np.linalg.norm(d)) or 1.0) * (S["head"] + 0.02)
        elif name in ("saddle", "back"):
            p = A["back"]
        elif name == "withers":
            p = A["withers"]
        else:   # chest
            p = A["body_front"] + np.array([self.sign * 0.05 * k,
                                            -0.05 * k])
        return float(p[0]), float(p[1])

    def _build_decor(self):
        cs = self.cat_style
        oc, ow, oo = cs["outline_color"], cs["outline_width"], \
            cs["outline_opacity"]
        self.leg_outlines = {}
        for key, ln in self.lines.items():
            if key in _HIDDEN_EDGES:
                continue
            u = Line(ln.get_start(), ln.get_end(), stroke_color=oc,
                     stroke_width=ln.get_stroke_width() + 2 * ow,
                     stroke_opacity=oo * 0.7)
            u.z_index = ln.z_index - 0.5
            self.leg_outlines[key] = u
        parts, _ = self._parts_now()
        self.parts = {}
        mobs = list(self.leg_outlines.values())
        for p in parts:
            if p["kind"] == "line":
                m = VMobject(stroke_color=p["color"],
                             stroke_width=p["width"] * 100.0)
            else:
                m = VMobject(fill_color=p["color"], fill_opacity=1,
                             stroke_color=oc, stroke_width=ow * 0.8,
                             stroke_opacity=oo * 0.8)
                if p["name"] in ("mouth", "nose") or \
                        p["name"].startswith(("eye_", "hoof_", "ear_inner")):
                    m.set_stroke(width=0)
            m.z_index = p["z"]
            self.parts[p["name"]] = m
            mobs.append(m)
        self.decor = VGroup(*mobs)
        self.face = VGroup(*(self.parts[n] for n in ("eye_near", "eye_far",
                                                     "nose", "mouth")
                             if n in self.parts))
        self._place_parts(parts)
        self.decor.add_updater(lambda m: self._sync_decor())

    def _place_parts(self, parts):
        for p in parts:
            m = self.parts.get(p["name"])
            if m is None:
                continue
            pts = [np.array([q[0], q[1], 0.0]) for q in p["points"]]
            if p["kind"] == "line":
                m.set_points_smoothly(pts)
            elif p["name"].startswith("hoof_"):
                m.set_points_as_corners(pts + [pts[0]])
            else:
                m.set_points_smoothly(pts + [pts[0]])

    def _sync_decor(self):
        if self._talking is not None:
            self._talk_step()      # (CatGraph's talking muzzle)
        for key, u in self.leg_outlines.items():
            a, b = self.lines[key].get_start(), self.lines[key].get_end()
            if np.linalg.norm(a - b) > 1e-4:
                u.put_start_and_end_on(a, b)
        parts, A = self._parts_now()
        self.pam_anchors = A
        self._place_parts(parts)

    # ── the face ─────────────────────────────────────────────────────────────

    def drawn_points(self):
        """The points the parts were drawn on, this frame (the tracer's
        frame probe)."""
        A = getattr(self, "pam_anchors", None) or self._parts_now()[1]
        return {k: [float(v[0]), float(v[1])] for k, v in A.items()
                if not k.startswith("_")}

    def face_state(self):
        """The shared face: mouth_open, blink, look, ears."""
        return {"mouth_open": float(self.mouth_open),
                "blink": float(self.blink),
                "look": [float(self.look[0]), float(self.look[1])],
                "ears": list(self.ears)}

    def ear_style(self):
        return (self.build_spec.get("ears") or {}).get("style", "floppy")

    def face_to(self, facing):
        """Turn round (Phase C5b; the ``body`` step's ``facing``): the
        pose it is in, mirrored at once, and from here on its trot and
        its poses face the new way."""
        from .poses import DOG_TROT_CYCLE, DOG_TROT_CYCLE_LEFT
        facing = str(facing).lower()
        if facing not in ("left", "right") or facing == self.facing:
            return
        self.facing = facing
        self._turned = True
        self._trot_cycle = (DOG_TROT_CYCLE_LEFT if facing == "left"
                            else DOG_TROT_CYCLE)
        self._standing_pose = quadruped_pose(self.build_spec["standing"],
                                             facing)
        self.set_pose(_flip_dog_pose(self.pose))


class FaceAnimation(Animation):
    """Takes a figure's face (mouth_open, blink, look, ears) to new
    values over the animation, redrawing its parts on every frame.  Its
    mobject is an empty helper, so it can share a timed block with any
    move of the figure."""

    def __init__(self, fig, target, **kw):
        helper = Mobject()
        helper.pam_internal = "face"
        self.fig = fig
        self.target = target
        self.start = None
        super().__init__(helper, suspend_mobject_updating=False, **kw)

    def begin(self):
        from pam import face as _face
        self.start = _face.get_face(self.fig)
        super().begin()

    def interpolate_mobject(self, alpha):
        from pam import face as _face
        a = self.rate_func(alpha)
        _face.set_face(self.fig, _face.blend(self.fig, self.start,
                                             self.target, a))


class WagAnimation(Animation):
    """A wag of the tail (Phase C7, pam/follow.py): the tail swings
    *cycles* times over the animation and ends where it began.  It moves
    no joint; its mobject is an empty helper, as FaceAnimation's is."""

    def __init__(self, fig, cycles=_follow.WAG_CYCLES, amount=1.0, **kw):
        helper = Mobject()
        helper.pam_internal = "wag"
        self.fig = fig
        self.cycles, self.amount = float(cycles), float(amount)
        kw.setdefault("rate_func", lambda t: t)
        super().__init__(helper, suspend_mobject_updating=False, **kw)

    def begin(self):
        _follow.follower(self.fig, make=True).need_tail()
        super().begin()

    def interpolate_mobject(self, alpha):
        f = _follow.follower(self.fig, make=True)
        f.need_tail()
        f.wag = _follow.wag_value(alpha, self.cycles, self.amount)
        self.fig._sync_decor()


class FollowSwitch(Animation):
    """Turns a figure's follow-through on or off (the ``follow`` step)
    on the first frame of the animation: the form the step takes in a
    timed block."""

    def __init__(self, fig, parts, scene, **kw):
        helper = Mobject()
        helper.pam_internal = "follow"
        self.fig, self.parts, self.scene_ = fig, parts, scene
        self.done = False
        super().__init__(helper, suspend_mobject_updating=False, **kw)

    def interpolate_mobject(self, alpha):
        if not self.done:
            self.done = True
            _follow.enable(self.fig, self.parts, self.scene_)


ANIMAL_TYPES = ("dog", "cat", "quadruped")


def scale_number(scale):
    """A cast ``scale`` as one number (a person's ``{"sx", "sy"}`` gives
    its ``sy``); None when there is none."""
    if scale is None:
        return None
    if isinstance(scale, dict):
        v = scale.get("sy", scale.get("sx"))
        return float(v) if v is not None else None
    try:
        return float(scale)
    except (TypeError, ValueError):
        return None


def make_animal(figure_type, build=None, offset=None, style=None,
                facing="right", size=None, scale=None, talk=None,
                behavior=None, gender=None):
    """The figure for a cast entry of *figure_type* ``dog``, ``cat`` or
    ``quadruped`` (Phase C5a).

    With ``behavior`` ``anthropomorphic`` it is an UprightAnimalGraph:
    a person's skeleton with the build's head and tail.

    A quadruped build (``library/builds/quadrupeds.json``) of family
    ``quadruped`` is a QuadrupedGraph; one of family ``cat`` is a
    CatGraph with the build's coat and markings (the cast's ``style``
    over them) and a size from *size* or *scale*.  A cat with no build is
    CatGraph as before, a dog (or a quadruped) with no build, or with a
    build that is not a quadruped build, the DogGraph as before."""
    from .cat import CatGraph
    from .figure import DogGraph
    style = dict(style or {})
    sc = scale_number(scale)
    B = _shapes.build(build) if build else None
    if str(behavior or "natural").lower() == "anthropomorphic":
        # an upright animal on the biped rig, the build's head and tail
        s_ = 0.38 if sc is None else sc
        fig = upright_animal(build, offset=offset, style=style,
                             scale_sx=s_, scale_sy=s_,
                             scale_anchor="lankle", gender=gender)
        if facing in ("left", "right"):
            fig.facing = facing
        return fig
    if B is not None and B.get("family") == "quadruped":
        return QuadrupedGraph(B["name"], offset=offset, style=style,
                              facing=facing, size=size, scale=sc,
                              talk=True if talk is None else bool(talk))
    if B is not None and B.get("family") == "cat":
        st = {**(B.get("style") or {}), **style}
        if size is None:
            size = (sc if sc is not None else 1.0) * float(
                B.get("withers", 0.85)) / CAT_WITHERS
        return CatGraph(offset=offset, style=st, facing=facing,
                        size=float(size), talk=bool(talk))
    if figure_type == "cat":
        if talk:
            return CatGraph(offset=offset, style=style, facing=facing,
                            size=1.0 if size is None else size, talk=True)
        return CatGraph(offset=offset, style=style, facing=facing,
                        size=1.0 if size is None else size)
    return DogGraph(offset=offset, style=style, facing=facing)


# the height of a standing cat's back above the floor, in pose units
# (CAT_STANDING: the spine at 0.02, the floor at -0.65)
CAT_WITHERS = 0.67


# ── an anthropomorphic animal (Phase C5a) ────────────────────────────────

class UprightAnimalGraph(HumanGraph):
    """An anthropomorphic animal: a person's skeleton (the biped rig:
    it walks on two legs, holds things in its hands, sits on chairs)
    with the head and the tail of a quadruped build (Section
    "Natural and anthropomorphic animals" of the plan): a retriever
    in a jacket, a donkey who lectures.  Its face is the shared face
    (mouth_open, blink, look, ears)."""

    def __init__(self, build="retriever", style=None, **kw):
        B = _shapes.build(build)
        if B is None or B.get("family") != "quadruped":
            raise ValueError(f"'{build}' is not a quadruped build for "
                             f"an upright animal")
        self.animal_spec = B
        coat = B["colors"].get("coat", "#8a8f98")
        st = {"head_color": B["colors"].get("head", coat),
              "head_stroke": B["colors"].get("outline", "#333333"),
              "head_label": "", "edge_color": coat, "node_color": coat,
              "node_stroke": B["colors"].get("outline", "#333333")}
        st.update(style or {})
        self.mouth_open = 0.0
        self.blink = 0.0
        self.look = (0.0, 0.0)
        self.ears = [None, None]
        super().__init__(style=st, **kw)
        self.dots["head"].z_index = 5
        self.size = float(getattr(self, "_scale_sy", 1.0) or 1.0)
        self.parts = {}
        mobs = []
        for p in self._parts_now()[0]:
            if p["kind"] == "line":
                m = VMobject(stroke_color=p["color"],
                             stroke_width=p["width"] * 100.0)
            else:
                m = VMobject(fill_color=p["color"], fill_opacity=1,
                             stroke_width=0)
            m.z_index = p["z"]
            self.parts[p["name"]] = m
            mobs.append(m)
        self.decor = VGroup(*mobs)
        self._sync_decor()
        self.decor.add_updater(lambda m: self._sync_decor())

    def ear_style(self):
        return (self.animal_spec.get("ears") or {}).get("style",
                                                        "floppy")

    def drawn_points(self):
        A = getattr(self, "pam_anchors", None) or self._parts_now()[1]
        return {k: [float(v[0]), float(v[1])] for k, v in A.items()
                if not k.startswith("_")}

    def face_state(self):
        return {"mouth_open": float(self.mouth_open),
                "blink": float(self.blink),
                "look": [float(self.look[0]), float(self.look[1])],
                "ears": list(self.ears)}

    @property
    def sign(self):
        return 1.0 if getattr(self, "facing", "right") == "right" \
            else -1.0

    # The head and tail follow the way it faces at once: the player sets
    # the cast's facing after the figure is made, and the decor's updater
    # does not run while a FadeIn holds it or the scene waits.
    @property
    def facing(self):
        return self.__dict__.get("_pam_facing", "right")

    @facing.setter
    def facing(self, value):
        self.__dict__["_pam_facing"] = value
        if getattr(self, "parts", None):
            self._sync_decor()

    def _parts_now(self):
        J = {n: d.get_center()[:2] for n, d in self.dots.items()}
        R = float(self.dots["head"].width) / 2
        k = float(getattr(self, "_scale_sy", 1.0) or 1.0) * float(
            getattr(self, "depth_scale", 1.0) or 1.0)
        face = self.face_state()
        rest = _shapes.upright_parts(J, self.animal_spec, self.sign, k,
                                     R, face)
        if not _follow.follower(self):
            return rest
        # (Phase C7) follow-through, as QuadrupedGraph._parts_now
        fo = _follow.advance(self, rest[1], self.sign)
        if not fo:
            return rest
        return _shapes.upright_parts(J, self.animal_spec, self.sign, k,
                                     R, {**face, "follow": fo})

    def pam_follow_parts(self):
        return ("tail", "ears") if self.ear_style() in ("long", "floppy") \
            else ("tail",)

    def _sync_decor(self):
        parts, A = self._parts_now()
        self.pam_anchors = A
        for p in parts:
            m = self.parts.get(p["name"])
            if m is None:
                continue
            pts = [np.array([q[0], q[1], 0.0]) for q in p["points"]]
            if p["kind"] == "line":
                m.set_points_smoothly(pts)
            else:
                m.set_points_smoothly(pts + [pts[0]])

    @property
    def group(self):
        return VGroup(self.edge_group, self.dot_group, self.decor)

    def fade_in(self, scene, rt_edges=1.4, rt_dots=1.0):
        HumanGraph.fade_in(self, scene, rt_edges=rt_edges,
                           rt_dots=rt_dots)
        scene.add(self.decor)

    def fade_out(self, scene, rt=1.0):
        from manim import FadeOut
        from pam import hooks as _hooks
        if _hooks.active():
            _hooks.emit("fade", fig=self, scene=scene, direction="out",
                        rt=rt)
        scene.play(FadeOut(self.edge_group), FadeOut(self.dot_group),
                   FadeOut(self.decor), run_time=rt)



def upright_animal(build, **kw):
    """An UprightAnimalGraph of *build* (HumanGraph keywords in *kw*)."""
    return UprightAnimalGraph(build=build, **kw)
