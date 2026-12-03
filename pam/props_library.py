"""
pam.props_library — what each kind of prop *is*: prop descriptions
(Phase C4a of pam-characters-wardrobe-props_plan.tex).

A *prop description* is a JSON file in ``library/props/`` that tells the
rest of PAM what a prop type offers a character: its named places
(*sockets*), which sockets play which *roles* (where it is held, sat on,
opened, drunk from, filled), which *behavioral categories* it belongs
to, and which *affordances* (generic actions) it supports.  It does not
draw anything: the builders in ``pam/props_*.py`` still draw the props.
It is to props what ``library/rigs/`` (``pam/rigs.py``) is to figures.

This module imports nothing from Manim, so the validator and
``trace2blender.py`` can use it.

The format (``"format": 1``)
----------------------------
::

    {
      "prop": "cup",                    the file's stem
      "format": 1,
      "types": ["cup", "mug"],          prop types it describes
      "categories": ["rigid", "container"],
      "facing": "right",                optional: the way its front
                                        faces (a chair: the side you sit
                                        down from)
      "sockets": {
        "handle": {"x": 0.42, "y": 0.05},
        "rim":    {"x": -0.12, "y": 0.5},
        "inside": {"x": -0.12, "y": 0.0},
        "bottom": {"point": "bottom"}
      },
      "roles": {"grip": "handle", "lip": "rim", "opening": "rim",
                "inside": "inside"},
      "affordances": ["pick_up", "place", "give", "throw", "drink",
                      "fill", "empty", "put_in"],
      "container": {"hides_contents": false, "liquid": true},
      "open": {"open": "open", "closed": "closed"}
    }

Sockets
-------
A prop socket is a place on the prop's bounding box *as it is drawn on
that frame*: ``x`` and ``y`` are fractions of the box's width and height
from its center (``{"x": 0, "y": 0.5}`` is the middle of its top edge,
the place PAM has always called ``top``), or ``point`` names one of
``center``, ``top``, ``bottom``, ``left``, ``right``.  A socket may move with the prop's
state: ``"states": {"open": {"x": -0.42, "y": 0.45}}`` gives where it
is in that state (a box's lid edge, raised).  So a socket moves
and grows with the prop, and follows a box that changes with the prop's
state (a door swung open is narrower; its handle stays on its free
edge).  The five ``point`` names are sockets of every prop, described
or not.

Roles
-----
``grip``      where a hand takes the prop (``pick_up``, ``give``,
              ``throw``); absent: its center
``seat``      where a sitter's hips go (``sit_on``)
``surface``   where things are put on it (``place``); a list is a row
              of places, nearest first
``handle``    what is pulled or lifted to open or close it
``opening``   where things go in (``put_in``, ``take_out``, ``fill``)
``inside``    where what is in it sits
``lip``       what is put to the mouth (``drink``)
``spout``     what pours (``fill`` from it, ``empty``)
``text``      where a reader looks (``read``)
``control``   what a hand presses, pulls or slaps to change its state
              (``press``; Phase C4b: a taxi meter's flag)
``outlet``    where what it produces comes out (``produce``; Phase
              C4b: a taxi meter's slot)
``post``      where a notice is pinned or posted on the prop's face, to
              be read where it hangs (Phase C4b2: a wall's ``pin``)
``tip``       the end a pointer points with (Phase C6b)

Affordances
-----------
``AFFORDANCES`` lists them, each with the role the prop plays in it.
A macro (``pam/macros.py``) asks the description of its prop whether it
affords the action, and the validator reports one it does not
(``not-afforded``): Bob cannot sit on the cup.  A prop type with no
description affords the actions of a plain rigid prop (``RIGID``) and
nothing else.

Containers and openings
-----------------------
``container`` says that things can be put in the prop: ``hides_contents``
(a satchel, a closed box: what is put in is out of sight), ``liquid``
(it holds a drink: its ``level``, 0 to 100, is a display field of its
``vessel`` machine, ``pam/prop_states.py``).  ``open`` names the prop's
states for open and closed (a scroll: ``unrolled`` and ``rolled``).
"""
from __future__ import annotations

import copy
import json
import math
import os

FORMAT = 1
CATEGORIES = ("rigid", "articulated", "container", "text_bearing",
              "deformable", "composite", "support", "electronic",
              "vehicle")
ROLES = ("grip", "seat", "surface", "handle", "opening", "inside", "lip",
         "spout", "text",
         # Phase C4b
         "control", "outlet",
         # Phase C4b2
         "post",
         # Phase C6b
         "tip")
BOX_POINTS = {"center": (0.0, 0.0), "top": (0.0, 0.5),
              "bottom": (0.0, -0.5), "left": (-0.5, 0.0),
              "right": (0.5, 0.0)}
DESC_KEYS = ("prop", "format", "types", "categories", "facing", "sockets",
             "roles", "affordances", "container", "open", "_comment")

# affordance -> (the role the prop needs for it, or None; what it is)
AFFORDANCES = {
    "pick_up":  ("grip", "taken in hand"),
    "place":    ("grip", "put down somewhere"),
    "give":     ("grip", "handed to someone"),
    "throw":    ("grip", "thrown"),
    "place_on": ("surface", "something put on it"),
    "sit_on":   ("seat", "sat on"),
    "open":     ("handle", "opened"),
    "close":    ("handle", "closed"),
    "read":     ("text", "read"),
    "drink":    ("lip", "drunk from"),
    "put_in":   ("opening", "something put in it"),
    "take_out": ("opening", "something taken out of it"),
    "fill":     ("opening", "filled"),
    "pour":     ("spout", "poured from"),
    "empty":    ("spout", "emptied"),
    # Phase C4b
    "press":    ("control", "pressed"),
    "produce":  ("outlet", "made to produce a prop"),
    # Phase C4b2
    "climb":    ("surface", "climbed"),
    # Phase C6b
    "write":    ("text", "written on"),
}
# what a prop with no description affords: a plain rigid prop
RIGID = ("pick_up", "place", "give", "throw")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROP_DIR = os.path.join(ROOT, "library", "props")

_CACHE = {}


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _index(prop_dir=None):
    """``{prop type: description}`` for every file in the library."""
    d = prop_dir or PROP_DIR
    key = os.path.abspath(d)
    if key in _CACHE:
        return _CACHE[key]
    out = {}
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            desc = _read(os.path.join(d, fn))
            desc.setdefault("prop", fn[:-5])
            for t in desc.get("types") or [desc["prop"]]:
                out[str(t).lower()] = desc
    _CACHE[key] = out
    return out


def names(prop_dir=None):
    """The described prop types."""
    return sorted(_index(prop_dir))


def descriptions(prop_dir=None):
    """Every description, once each, by its ``prop`` name."""
    return {d["prop"]: d for d in _index(prop_dir).values()}


def describe(ptype, prop_dir=None):
    """The description of prop type *ptype* (a copy), or None."""
    d = _index(prop_dir).get(str(ptype or "").lower())
    return copy.deepcopy(d) if d is not None else None


def _desc(ptype_or_desc):
    if isinstance(ptype_or_desc, dict):
        return ptype_or_desc
    return _index().get(str(ptype_or_desc or "").lower())


def sockets(ptype_or_desc):
    """``{socket: spec}`` of a prop type: its own and the five box
    points every prop has."""
    out = {k: {"point": k} for k in BOX_POINTS}
    d = _desc(ptype_or_desc)
    if d:
        out.update(d.get("sockets") or {})
    return out


def has_socket(ptype_or_desc, name):
    return isinstance(name, str) and name in sockets(ptype_or_desc)


def role(ptype_or_desc, name):
    """The sockets that play role *name* on the prop, a list (empty
    when none does)."""
    d = _desc(ptype_or_desc)
    v = ((d or {}).get("roles") or {}).get(name)
    if v is None:
        return []
    return list(v) if isinstance(v, list) else [v]


def first_role(ptype_or_desc, name, default=None):
    r = role(ptype_or_desc, name)
    return r[0] if r else default


def affordances(ptype_or_desc):
    d = _desc(ptype_or_desc)
    if d is None:
        return list(RIGID)
    return list(d.get("affordances") or ())


def affords(ptype_or_desc, action):
    return action in affordances(ptype_or_desc)


def categories(ptype_or_desc):
    d = _desc(ptype_or_desc)
    return list((d or {}).get("categories") or (["rigid"] if d is None
                                                else []))


def container(ptype_or_desc):
    """The prop's container block, or None when it is not one."""
    d = _desc(ptype_or_desc)
    c = (d or {}).get("container")
    return dict(c) if isinstance(c, dict) else None


def open_states(ptype_or_desc):
    """``(open, closed)``: the prop's state names, or None."""
    d = _desc(ptype_or_desc)
    o = (d or {}).get("open")
    if not isinstance(o, dict):
        return None
    return o.get("open", "open"), o.get("closed", "closed")


def facing(ptype_or_desc):
    d = _desc(ptype_or_desc)
    return 1 if (d or {}).get("facing", "right") != "left" else -1


def _plain(spec):
    if "point" in spec:
        return BOX_POINTS[spec["point"]]
    return float(spec.get("x", 0.0)), float(spec.get("y", 0.0))


def fraction(ptype_or_desc, name, state=None, swing=None):
    """``(fx, fy)``: where socket *name* is on the box, as fractions of
    its width and height from its center (in *state*, for a socket that
    moves with the prop's state); None for an unknown name.  *swing*
    (0 to 1: how far an openable prop is open) puts a socket that moves
    between its closed and open places part of the way."""
    spec = sockets(ptype_or_desc).get(name)
    if spec is None:
        return None
    by_state = spec.get("states") if isinstance(spec, dict) else None
    if not isinstance(by_state, dict):
        return _plain(spec)
    oc = open_states(ptype_or_desc)
    if swing is not None and oc is not None:
        a = _plain(by_state[oc[1]]) if isinstance(by_state.get(oc[1]),
                                                  dict) else _plain(spec)
        b = _plain(by_state[oc[0]]) if isinstance(by_state.get(oc[0]),
                                                  dict) else _plain(spec)
        t = min(1.0, max(0.0, float(swing)))
        return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
    if state is not None and isinstance(by_state.get(state), dict):
        return _plain(by_state[state])
    return _plain(spec)


def box_xy(box, ptype_or_desc, name, flip=1, state=None, swing=None):
    """World ``(x, y)`` of socket *name* on a box ``(cx, cy, w, h)``;
    *flip* -1 mirrors it (a prop drawn the other way round)."""
    f = fraction(ptype_or_desc, name, state, swing)
    if f is None:
        return None
    cx, cy, w, h = box
    return cx + flip * f[0] * w, cy + f[1] * h


def socket_xy(mob, name):
    """World ``(x, y)`` of socket *name* of a prop mobject as it is
    drawn now, or None when its type has no such socket."""
    ptype = getattr(mob, "pam_type", None)
    if fraction(ptype, name) is None:
        return None
    c = mob.get_center()
    box = (float(c[0]), float(c[1]), float(mob.width), float(mob.height))
    flip = -1 if getattr(mob, "pam_mirrored", False) else 1
    rec = getattr(mob, "pam_state_record", None)
    state = rec.get("state") if isinstance(rec, dict) else None
    return box_xy(box, ptype, name, flip, state,
                  getattr(mob, "pam_swing", None))


# ── checking a description ───────────────────────────────────────────

def check(desc):
    """Problems with a description, a list of strings (empty: sound)."""
    bad = []
    for k in desc:
        if k not in DESC_KEYS:
            bad.append(f"unknown key {k!r}")
    if desc.get("format", FORMAT) != FORMAT:
        bad.append(f"format must be {FORMAT}")
    for c in desc.get("categories") or ():
        if c not in CATEGORIES:
            bad.append(f"unknown category {c!r}")
    socks = sockets(desc)
    for s, spec in (desc.get("sockets") or {}).items():
        if not isinstance(spec, dict):
            bad.append(f"socket {s!r} must be an object")
            continue
        variants = [("", spec)] + [
            (f" in state {k!r}", v) for k, v in
            (spec.get("states") or {}).items()]
        for where, sp in variants:
            if not isinstance(sp, dict):
                bad.append(f"socket {s!r}{where} must be an object")
                continue
            if "point" in sp:
                if sp["point"] not in BOX_POINTS:
                    bad.append(f"socket {s!r}{where}: unknown point "
                               f"{sp['point']!r}")
                continue
            for c in ("x", "y"):
                v = sp.get(c, 0.0)
                if not isinstance(v, (int, float)) or abs(v) > 0.5 + 1e-9:
                    bad.append(f"socket {s!r}{where}: '{c}' must be a "
                               f"fraction from -0.5 to 0.5 of the box")
    for r, v in (desc.get("roles") or {}).items():
        if r not in ROLES:
            bad.append(f"unknown role {r!r}")
        for s in (v if isinstance(v, list) else [v]):
            if s not in socks:
                bad.append(f"role {r!r} names {s!r}, which is not a socket")
    for a in desc.get("affordances") or ():
        if a not in AFFORDANCES:
            bad.append(f"unknown affordance {a!r}")
            continue
        need = AFFORDANCES[a][0]
        if need not in ("grip",) and not role(desc, need):
            bad.append(f"affordance {a!r} needs a {need!r} role")
    if "drink" in (desc.get("affordances") or ()) and not (
            container(desc) or {}).get("liquid"):
        bad.append("'drink' needs a container that holds a liquid")
    for a in ("put_in", "take_out", "fill"):
        if a in (desc.get("affordances") or ()) and container(desc) is None:
            bad.append(f"{a!r} needs a 'container' block")
    if desc.get("facing", "right") not in ("left", "right"):
        bad.append("'facing' must be left or right")
    return bad


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])
