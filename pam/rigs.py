"""
pam.rigs — what each kind of figure is: rig descriptions (Phase C1).

A *rig description* is a JSON file in ``library/rigs/`` that tells the
rest of PAM what a figure is: its joints, its limb chains, its named
attachment points (*sockets*), the *roles* its body parts play, and the
*capabilities* (the kinds of action) it has.  It does not draw anything:
``HumanGraph``, ``DogGraph`` and the others still draw themselves.  The
validator, the constraint solver, the prop attachments and the Blender
exporter read it.

This module imports nothing from Manim, so the validator and
``trace2blender.py`` can use it.

The format (``"format": 1``)
----------------------------
::

    {
      "rig": "dog",                     the file's stem
      "format": 1,
      "family": "quadruped",            biped, quadruped, avian, swimmer,
                                        cephalopod, bivalve, artificial
      "extends": "dog",                 optional: start from another rig
                                        and change only what is given
      "classes": ["DogGraph"],          figure classes it describes
      "figure_types": ["dog"],          cast "figure_type" values
      "joints": [...],                  every joint name
      "ground_joint": "fl_paw",         the joint that stands on the
                                        floor, or null for a figure that
                                        floats (the Governor; fish)
      "scale": "depth",                 how socket offsets scale: "body"
                                        (a human's sx, sy), "size" (a
                                        cat), "depth" (depth scale only),
                                        "none"
      "chains": {                       limbs, named by their end joint
        "fl_paw": {"joints": ["fl_hip", "fl_knee", "fl_paw"],
                   "straight_bend": "forward"},
        "arm_1":  {"joints": ["a0", "a1", "a2", "a3", "a4"],
                   "solver": "fabrik"}
      },
      "hinges": {                       optional: one joint about which
        "shell": {"joint": "hinge",     two parts turn (a clam)
                  "parts": ["upper", "lower"],
                  "range": [0, 60]}
      },
      "sockets": {...},                 see below
      "roles": {...},                   role -> socket name(s)
      "capabilities": [...]
    }

A chain lists its joints from the body outward, two or more of them.
``solver`` says what can move it: ``"two_bone"`` (the default for three
joints; the solver of ``pam/constraints.py``), ``"fabrik"`` (many
segments: an octopus arm; reserved for Phase C5), or ``"none"`` (a tail
that only follows poses).  ``straight_bend`` says which way a two-bone
limb bends when it starts out straight: ``"back"`` like an elbow, or
``"forward"`` like a knee (see rule 1 in ``pam/constraints.py``).

Sockets
-------
A socket is a named place on a figure: a joint, with an optional
offset.  ::

    "hand_r":   {"joint": "rwrist"}
    "head_top": {"joint": "head", "rim": [0, 1], "gap": 0.03}
    "mouth":    {"joint": "head", "rim": [0.87, -0.5]}
    "back":     {"joint": "spine_mid", "offset": [0.0, 0.1]}
    "chest":    {"joints": ["lshoulder", "lhip"], "x": "origin"}
    "center":   {"point": "center"}

``joint`` or ``joints``  the joint, or several (their middle)
``x: "origin"``          take x from the figure's origin instead
``rim``                  a direction; the socket is that far out from
                         the joint's center on the edge of its circle
                         (a head), whatever the figure's size
``gap``                  a further distance along ``rim``, in stage units
``offset``               ``[dx, dy]`` in the figure's frame: scaled with
                         the figure, and mirrored when it faces left
``point``                (a figure without joints) a place on its
                         bounding box: center, top, bottom, left, right

Roles
-----
``manipulator`` (what it holds things with), ``support`` (what it
stands on), ``speech_origin``, ``attention``, ``head_top``, ``gesture``.
A role names sockets.  An action asks for a role, and each rig says
which of its sockets plays it: a dog picks things up with its mouth.

Capabilities
------------
``library/rigs/actions.json`` says which capability each action needs;
an action a figure's rig lacks is a validation error.
"""
from __future__ import annotations

import copy
import json
import math
import os

FORMAT = 1
FAMILIES = ("biped", "quadruped", "avian", "swimmer", "cephalopod",
            "bivalve", "artificial")
SCALES = ("body", "size", "depth", "none")
SOLVERS = ("two_bone", "fabrik", "none")
BENDS = ("back", "forward")
ROLES = ("manipulator", "support", "speech_origin", "attention",
         "head_top", "gesture")
SOCKET_KEYS = ("joint", "joints", "x", "rim", "gap", "offset", "point")
BOX_POINTS = {"center": (0.0, 0.0), "top": (0.0, 0.5),
              "bottom": (0.0, -0.5), "left": (-0.5, 0.0),
              "right": (0.5, 0.0)}
RIG_KEYS = ("rig", "format", "family", "extends", "classes",
            "figure_types", "joints", "ground_joint", "scale", "chains",
            "hinges", "sockets", "roles", "capabilities", "_comment")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIG_DIR = os.path.join(ROOT, "library", "rigs")
DEFAULT_RIG = "human"

_cache: dict = {}


# ── loading ─────────────────────────────────────────────────────────────

def _read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k in ("extends",):
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict) \
                and k in ("sockets", "chains", "hinges"):
            out[k] = {**out[k], **copy.deepcopy(v)}
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_file(path, rig_dir=None):
    """Read one rig description, following ``extends``."""
    data = _read(path)
    parent = data.get("extends")
    if parent:
        base = load(parent, rig_dir=rig_dir or os.path.dirname(path))
        data = _merge(base, data)
    return data


def load(name, rig_dir=None):
    """The rig description called *name* (cached)."""
    rig_dir = rig_dir or RIG_DIR
    key = (rig_dir, name)
    if key not in _cache:
        path = os.path.join(rig_dir, f"{name}.json")
        if not os.path.exists(path):
            raise KeyError(f"no rig description '{name}' in {rig_dir}")
        _cache[key] = load_file(path, rig_dir)
    return _cache[key]


def names(rig_dir=None):
    """Every rig description in the library."""
    rig_dir = rig_dir or RIG_DIR
    return sorted(f[:-5] for f in os.listdir(rig_dir)
                  if f.endswith(".json") and f != "actions.json")


def all_rigs(rig_dir=None):
    return {n: load(n, rig_dir) for n in names(rig_dir)}


def action_needs(rig_dir=None):
    """``{action: {"capability", "keys"}}`` from ``actions.json``."""
    rig_dir = rig_dir or RIG_DIR
    key = (rig_dir, "@actions")
    if key not in _cache:
        path = os.path.join(rig_dir, "actions.json")
        data = _read(path) if os.path.exists(path) else {}
        _cache[key] = {a: v for a, v in (data.get("actions") or {}).items()}
    return _cache[key]


# ── which rig a figure has ──────────────────────────────────────────────

def rig_name_for_type(figure_type, build=None, behavior=None):
    """The rig of a cast entry's ``figure_type`` (None: a human).

    Phase C5a: a quadruped build names its rig (a cat build the cat's,
    any other build the quadruped's); an anthropomorphic animal stands
    on the biped rig."""
    ft = (figure_type or "human").lower()
    if ft == "human" and str(build or "").lower().startswith("alien"):
        ft = "alien"
    # (Phase C5b) a sea build names its rig, whatever the figure type
    from pam import sea_shapes as _sea
    if _sea.family_of(build):
        return _sea.family_of(build)
    if ft in ("dog", "cat", "quadruped"):
        if str(behavior or "").lower() == "anthropomorphic":
            return DEFAULT_RIG
        from pam import animal_shapes as _shapes
        fam = _shapes.family_of(build)
        if fam == "cat":
            return "cat"
        if fam == "quadruped":
            return "quadruped"
        if ft == "quadruped":
            # (a quadruped with no build of its own, the placeholder
            # dog of Phase C4b)
            return "dog"
    for n, r in all_rigs().items():
        if ft in (r.get("figure_types") or ()):
            return n
    return DEFAULT_RIG


def rig_name_for(fig):
    """The rig of a live figure, by its class (most specific first)."""
    cls0 = type(fig)
    key = (RIG_DIR, "@class", cls0)
    if key not in _cache:
        found = DEFAULT_RIG
        for cls in cls0.__mro__:
            hit = [n for n, r in all_rigs().items()
                   if cls.__name__ in (r.get("classes") or ())]
            if hit:
                found = hit[0]
                break
        _cache[key] = found
    return _cache[key]


def rig_for(fig):
    return load(rig_name_for(fig))


# ── chains ──────────────────────────────────────────────────────────────

def chain_spec(rig, end):
    """The chain ending at *end* in *rig* (a dict), or None."""
    c = (rig.get("chains") or {}).get(end)
    if c is None:
        return None
    if isinstance(c, list):
        c = {"joints": c}
    return c


def solver_of(spec):
    s = spec.get("solver")
    if s:
        return s
    return "two_bone" if len(spec.get("joints") or ()) == 3 else "fabrik"


def two_bone_chains(rig):
    """``{end: (root, middle, end)}`` of the chains the two-bone solver
    can move."""
    out = {}
    for end in (rig.get("chains") or {}):
        spec = chain_spec(rig, end)
        if solver_of(spec) == "two_bone":
            out[end] = tuple(spec["joints"])
    return out


def fabrik_chains(rig):
    """``{end: (root, ..., end)}`` of the chains of many segments, which
    the FABRIK solver moves (Phase C5b: an octopus's arms)."""
    out = {}
    for end in (rig.get("chains") or {}):
        spec = chain_spec(rig, end)
        if solver_of(spec) == "fabrik":
            out[end] = tuple(spec["joints"])
    return out


def straight_bend(rig, end):
    spec = chain_spec(rig, end) or {}
    return spec.get("straight_bend",
                    "forward" if end.endswith("ankle") else "back")


# ── sockets ─────────────────────────────────────────────────────────────

def sockets(rig):
    return rig.get("sockets") or {}


def socket_joint(rig, name):
    """The joint a socket rides on (its first joint), or None."""
    s = sockets(rig).get(name)
    if s is None:
        return None
    if "joint" in s:
        return s["joint"]
    if s.get("joints"):
        return s["joints"][0]
    return None


def socket_joints(rig, name):
    s = sockets(rig).get(name) or {}
    if "joint" in s:
        return [s["joint"]]
    return list(s.get("joints") or [])


def role(rig, name):
    """The socket names that play role *name* (a list)."""
    v = (rig.get("roles") or {}).get(name)
    if v is None:
        return []
    return list(v) if isinstance(v, list) else [v]


def capabilities(rig):
    return set(rig.get("capabilities") or ())


def _scale_of(fig, rig, from_pose=False):
    """(sx, sy) by which a socket's offset grows with the figure."""
    kind = rig.get("scale", "body")
    depth = float(getattr(fig, "depth_scale", 1.0) or 1.0)
    if kind == "none":
        return 1.0, 1.0
    if kind == "size":
        k = float(getattr(fig, "size", 1.0) or 1.0) * depth
        return k, k
    if kind == "depth":
        return depth, depth
    sx = float(getattr(fig, "_scale_sx", 1.0) or 1.0)
    sy = float(getattr(fig, "_scale_sy", 1.0) or 1.0)
    return sx * depth, sy * depth


def _facing_sign(fig):
    return -1.0 if str(getattr(fig, "facing", "right")).lower() == "left" \
        else 1.0


def _joint_xy(fig, joint, from_pose):
    if from_pose:
        sp = fig._apply_scale(fig.pose)
        p = sp[joint] + fig.offset
    else:
        p = fig.dots[joint].get_center()
    return float(p[0]), float(p[1])


def _rim_radius(fig, joint, from_pose):
    if from_pose:
        # the head circle as the figure is built (HumanGraph: style
        # head_radius times its vertical body scale)
        r = float(getattr(fig, "style", {}).get("head_radius", 0.28))
        return r * float(getattr(fig, "_scale_sy", 1.0) or 1.0)
    return float(fig.dots[joint].width) / 2.0


def socket_xy(fig, name, rig=None, from_pose=False):
    """World ``(x, y)`` of socket *name* on live figure *fig*.

    *from_pose*: measure on the figure's logical pose (``fig.pose``
    scaled, plus ``fig.offset``) instead of where its dots are drawn;
    the spawn placement of ``on_head_of`` and ``on_torso_of`` uses this.
    Raises KeyError for a socket the figure's rig does not have."""
    rig = rig or rig_for(fig)
    spec = sockets(rig).get(name)
    if spec is None:
        raise KeyError(f"{rig.get('rig')} has no socket '{name}'")
    own = getattr(fig, "pam_socket_xy", None)
    if callable(own):
        # a figure that measures some of its sockets on its own drawn
        # parts (Phase C5a: a quadruped build's muzzle, ears and back)
        xy = own(name, from_pose)
        if xy is not None:
            return float(xy[0]), float(xy[1])
    if "point" in spec:
        box = getattr(fig, "group", None)
        if box is None or not hasattr(box, "get_center"):
            box = fig
        c = box.get_center()
        fx, fy = BOX_POINTS[spec["point"]]
        return (float(c[0]) + fx * float(box.width),
                float(c[1]) + fy * float(box.height))
    js = socket_joints(rig, name)
    pts = [_joint_xy(fig, j, from_pose) for j in js]
    x = sum(p[0] for p in pts) / len(pts)
    y = sum(p[1] for p in pts) / len(pts)
    if spec.get("x") == "origin":
        x = float(fig.offset[0])
    sign = _facing_sign(fig)
    rim = spec.get("rim")
    if rim is not None:
        n = math.hypot(float(rim[0]), float(rim[1])) or 1.0
        ux, uy = sign * float(rim[0]) / n, float(rim[1]) / n
        d = _rim_radius(fig, js[0], from_pose) + float(spec.get("gap", 0.0))
        x, y = x + ux * d, y + uy * d
    off = spec.get("offset")
    if off is not None:
        sx, sy = _scale_of(fig, rig, from_pose)
        x += sign * float(off[0]) * sx
        y += float(off[1]) * sy
    return x, y


# ── checking a rig description ──────────────────────────────────────────

def check(rig):
    """Problems with a rig description (a list of strings; empty when
    it is well formed)."""
    bad = []
    name = rig.get("rig", "?")

    def say(msg):
        bad.append(f"rig '{name}': {msg}")

    for k in rig:
        if k not in RIG_KEYS:
            say(f"unknown key '{k}'")
    if rig.get("format") != FORMAT:
        say(f"'format' must be {FORMAT}")
    if rig.get("family") not in FAMILIES:
        say(f"'family' must be one of {', '.join(FAMILIES)}")
    if rig.get("scale", "body") not in SCALES:
        say(f"'scale' must be one of {', '.join(SCALES)}")
    joints = rig.get("joints")
    if not isinstance(joints, list) or len(set(joints)) != len(joints):
        say("'joints' must be a list of distinct names")
        joints = []
    js = set(joints)
    g = rig.get("ground_joint", None)
    if g is not None and g not in js:
        say(f"ground_joint '{g}' is not one of its joints")
    for end, spec in (rig.get("chains") or {}).items():
        spec = spec if isinstance(spec, dict) else {"joints": spec}
        cj = spec.get("joints") or []
        if len(cj) < 2:
            say(f"chain '{end}' needs two or more joints")
        if cj and cj[-1] != end:
            say(f"chain '{end}' must end at joint '{end}'")
        for j in cj:
            if j not in js:
                say(f"chain '{end}': '{j}' is not one of its joints")
        solver = solver_of(spec)
        if solver not in SOLVERS:
            say(f"chain '{end}': solver must be one of "
                f"{', '.join(SOLVERS)}")
        if solver == "two_bone" and len(cj) != 3:
            say(f"chain '{end}': the two-bone solver needs three joints")
        b = spec.get("straight_bend")
        if b is not None and b not in BENDS:
            say(f"chain '{end}': straight_bend must be back or forward")
    for hname, h in (rig.get("hinges") or {}).items():
        if not isinstance(h, dict) or h.get("joint") not in js:
            say(f"hinge '{hname}' needs a 'joint' of the rig")
        elif len(h.get("parts") or ()) != 2:
            say(f"hinge '{hname}' needs two 'parts'")
    socks = rig.get("sockets") or {}
    for sname, s in socks.items():
        if not isinstance(s, dict):
            say(f"socket '{sname}' must be an object")
            continue
        for k in s:
            if k not in SOCKET_KEYS:
                say(f"socket '{sname}': unknown key '{k}'")
        if "point" in s:
            if s["point"] not in BOX_POINTS:
                say(f"socket '{sname}': point must be one of "
                    f"{', '.join(BOX_POINTS)}")
            continue
        sj = [s["joint"]] if "joint" in s else list(s.get("joints") or [])
        if not sj:
            say(f"socket '{sname}' needs 'joint', 'joints' or 'point'")
        for j in sj:
            if j not in js:
                say(f"socket '{sname}': '{j}' is not one of its joints")
        for k in ("rim", "offset"):
            v = s.get(k)
            if v is not None and not (isinstance(v, list) and len(v) == 2
                                      and all(isinstance(c, (int, float))
                                              for c in v)):
                say(f"socket '{sname}': '{k}' must be [x, y]")
        if s.get("x", "origin") != "origin":
            say(f"socket '{sname}': 'x' can only be \"origin\"")
    for rname, v in (rig.get("roles") or {}).items():
        if rname not in ROLES:
            say(f"unknown role '{rname}' (roles: {', '.join(ROLES)})")
        for sname in (v if isinstance(v, list) else [v]):
            if sname not in socks:
                say(f"role '{rname}': '{sname}' is not one of its sockets")
    caps = rig.get("capabilities")
    if not isinstance(caps, list):
        say("'capabilities' must be a list")
    return bad
