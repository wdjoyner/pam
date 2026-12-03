"""
pam.face — the face every figure shares (Phase C5a of
pam-characters-wardrobe-props_plan.tex, "Faces and speech").

Every family exposes the same face, mapped onto what it has:

``mouth_open``  0 (shut) .. 1 (wide): a cat's or a dog's mouth, a
                donkey's muzzle, a person's mouth (in the Blender export;
                Manim draws no mouth on a person's head)
``blink``       0 (open) .. 1 (shut)
``look``        where the eyes look, ``[x, y]`` in head radii (-1 .. 1)
``ears``        for an animal whose build has ears that move: the angle
                of the near and the far ear, or a named state
                (``animal_shapes.EAR_STATES``: ``up``, ``down``,
                ``back``, ``flop_fwd``, ``flop_back``; ``rest`` is the
                build's own)

The ``face`` step sets them, at once or over ``frames``, also as a step
of a timed block::

    {"action": "face", "who": "randy", "ears": "flop_back", "frames": 4}
    {"action": "face", "who": "randy", "ear": "near", "ears": "flop_fwd"}
    {"action": "face", "who": "donkey", "mouth_open": 0.4, "blink": 1,
     "look": [0.5, -0.4], "frames": 3}

A sea creature (``pam/sea.py``, Phase C5b) has the same face (a clam's
``mouth_open`` is its shell) and, beside it, a *body state* that the
``body`` step sets the same way, at once or over ``frames``::

    {"action": "body", "who": "douglas", "wave": 1.0, "rate": 1.6,
     "frames": 4}
    {"action": "body", "who": "octo", "squeeze": 1.0, "frames": 2}
    {"action": "body", "who": "douglas", "facing": "left"}

``wave``     a swimmer's swim wave, 0 (still) .. 1.5 (1: a full stroke)
``rate``     how fast the wave travels, in cycles a second (0 .. 4)
``squeeze``  an octopus's mantle, 0 (round) .. 1 (squeezed)
``facing``   ``left`` or ``right``: the creature turns round at once,
             in the pose it is in (a quadruped build, a poodle or a
             donkey, takes this key too, and trots the new way after)

A talking animal (``QuadrupedGraph``) opens and closes its mouth by
itself while its bubble shows; the tracer records every figure's face
whenever it is not the default (``"faces"`` in the trace), and the
Blender build reads it from there.
"""
from __future__ import annotations

FACE_KEYS = ("mouth_open", "blink", "look", "ears", "ear")
# the body state of a sea creature (Phase C5b): key -> (low, high)
BODY_KEYS = {"wave": (0.0, 1.5), "rate": (0.0, 4.0), "squeeze": (0.0, 1.0)}
FACINGS = ("left", "right")


def can_turn(fig):
    """True for a figure the ``body`` step can turn round (a sea
    creature, a quadruped build)."""
    return callable(getattr(fig, "face_to", None))


def has_body(fig):
    """True for a figure with a body state (a sea creature)."""
    return callable(getattr(fig, "body_state", None))
EAR_WHICH = ("near", "far", "both")


def has_ears(fig):
    """True for a figure whose ears can be set (a QuadrupedGraph)."""
    return callable(getattr(fig, "ear_style", None))


def get_face(fig):
    """The figure's face now (defaults for a figure that has never had
    one set)."""
    look = getattr(fig, "look", (0.0, 0.0)) or (0.0, 0.0)
    out = {"mouth_open": float(getattr(fig, "mouth_open", 0.0) or 0.0),
           "blink": float(getattr(fig, "blink", 0.0) or 0.0),
           "look": [float(look[0]), float(look[1])]}
    if has_ears(fig):
        out["ears"] = list(getattr(fig, "ears", [None, None]))
    if has_body(fig):
        for k in BODY_KEYS:
            out[k] = float(getattr(fig, k, 0.0) or 0.0)
    return out


def ear_degrees(fig, ears):
    """``[near, far]`` in degrees for *ears* (a list of angles, names or
    None) on *fig*."""
    from pam import animal_shapes as _s
    style = fig.ear_style()
    return [_s.ear_angle(style, (ears or [None, None])[i], i)
            for i in (0, 1)]


def set_face(fig, face):
    """Set the figure's face to *face* (any of its keys) and redraw what
    shows it."""
    if "mouth_open" in face:
        fig.mouth_open = float(face["mouth_open"])
    if "blink" in face:
        fig.blink = float(face["blink"])
    if "look" in face:
        fig.look = (float(face["look"][0]), float(face["look"][1]))
    if "ears" in face and has_ears(fig):
        fig.ears = list(face["ears"])
    if has_body(fig):
        for k in BODY_KEYS:
            if k in face:
                setattr(fig, k, float(face[k]))
    if face.get("facing") in FACINGS and can_turn(fig):
        fig.face_to(face["facing"])
    sync = getattr(fig, "_sync_decor", None)
    if callable(sync) and hasattr(fig, "decor"):
        sync()


def target(fig, step):
    """The face a ``face`` step asks of *fig*: the keys it sets, with
    ear states turned into angles.  Raises ValueError for a bad value."""
    from pam import animal_shapes as _s
    out = {}
    for k in ("mouth_open", "blink"):
        if k in step:
            v = step[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not 0.0 <= float(v) <= 1.0:
                raise ValueError(f"'{k}' must be a number from 0 to 1, "
                                 f"got {v!r}")
            out[k] = float(v)
    if "look" in step:
        v = step["look"]
        if not (isinstance(v, (list, tuple)) and len(v) == 2
                and all(isinstance(x, (int, float))
                        and not isinstance(x, bool) for x in v)):
            raise ValueError(f"'look' must be [x, y], got {v!r}")
        out["look"] = [float(v[0]), float(v[1])]
    if "ears" in step:
        if not has_ears(fig):
            raise ValueError("this figure has no ears that move (a "
                             "quadruped build has them)")
        which = step.get("ear", "both")
        if which not in EAR_WHICH:
            raise ValueError(f"'ear' must be near, far or both, got "
                             f"{which!r}")
        st = step["ears"]
        if isinstance(st, (list, tuple)):
            pair = list(st) + [None, None]
            pair = pair[:2]
        else:
            pair = [st, st]
        style = fig.ear_style()
        try:
            want = [_s.ear_angle(style, pair[i], i) for i in (0, 1)]
        except KeyError as e:
            raise ValueError(f"unknown ear state {e.args[0]!r} (states: "
                             f"rest, {', '.join(_s.EAR_STATES)}, or "
                             f"degrees)") from None
        now = ear_degrees(fig, getattr(fig, "ears", [None, None]))
        if which == "near":
            want[1] = now[1]
        elif which == "far":
            want[0] = now[0]
        out["ears"] = want
    return out


def blend(fig, a, b, t):
    """The face *t* of the way (0 .. 1) from face *a* to the keys of
    *b*."""
    out = {}
    for k, v in b.items():
        if k == "facing":
            # a turn is not a move: it happens on the first frame
            if a.get("_turned") is None:
                out[k] = v
                a["_turned"] = True
            continue
        if k == "look":
            x0, y0 = a.get("look", [0.0, 0.0])
            out[k] = [x0 + (v[0] - x0) * t, y0 + (v[1] - y0) * t]
        elif k == "ears":
            e0 = ear_degrees(fig, a.get("ears"))
            out[k] = [e0[i] + (v[i] - e0[i]) * t for i in (0, 1)]
        else:
            v0 = float(a.get(k, 0.0))
            out[k] = v0 + (float(v) - v0) * t
    return out


def check(step):
    """Problems with a ``face`` step's keys, before a figure is known
    (strings)."""
    problems = []
    if not any(k in step for k in ("mouth_open", "blink", "look", "ears")):
        problems.append("'face' needs at least one of mouth_open, blink, "
                        "look, ears")
    for k in ("mouth_open", "blink"):
        if k in step:
            v = step[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not 0.0 <= float(v) <= 1.0:
                problems.append(f"'{k}' must be a number from 0 to 1, got "
                                f"{v!r}")
    if "look" in step:
        v = step["look"]
        if not (isinstance(v, (list, tuple)) and len(v) == 2
                and all(isinstance(x, (int, float))
                        and not isinstance(x, bool) for x in v)):
            problems.append(f"'look' must be [x, y], got {v!r}")
    if "ear" in step and step["ear"] not in EAR_WHICH:
        problems.append(f"'ear' must be near, far or both, got "
                        f"{step['ear']!r}")
    if "ear" in step and "ears" not in step:
        problems.append("'ear' says which ear 'ears' sets; 'ears' is "
                        "missing")
    if "ears" in step:
        from pam import animal_shapes as _s
        st = step["ears"]
        vals = st if isinstance(st, (list, tuple)) else [st]
        for v in vals:
            if v is None or v == "rest" or (isinstance(v, (int, float))
                                             and not isinstance(v, bool)):
                continue
            if v not in _s.EAR_STATES:
                problems.append(f"unknown ear state {v!r} (states: rest, "
                                f"{', '.join(_s.EAR_STATES)}, or degrees)")
    return problems


# ── the body state (Phase C5b) ───────────────────────────────────────────

def body_problems(step):
    """Problems with a ``body`` step's keys, before a figure is known
    (strings)."""
    problems = []
    if not any(k in step for k in tuple(BODY_KEYS) + ("facing",)):
        problems.append("'body' needs at least one of wave, rate, "
                        "squeeze, facing")
    for k, (lo, hi) in BODY_KEYS.items():
        if k in step:
            v = step[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not lo <= float(v) <= hi:
                problems.append(f"'{k}' must be a number from {lo:g} to "
                                f"{hi:g}, got {v!r}")
    if "facing" in step and step["facing"] not in FACINGS:
        problems.append(f"'facing' must be left or right, got "
                        f"{step['facing']!r}")
    return problems


def body_target(fig, step):
    """The body state a ``body`` step asks of *fig*.  Raises ValueError
    for a figure with no body state, or a bad value."""
    if not has_body(fig) and not (can_turn(fig) and not any(
            k in step for k in BODY_KEYS)):
        raise ValueError("this figure has no body state ('body' is for "
                         "a sea creature: a swimmer, an octopus, a clam; "
                         "a quadruped build takes its 'facing')")
    bad = body_problems(step)
    if bad:
        raise ValueError(bad[0])
    out = {k: float(step[k]) for k in BODY_KEYS if k in step}
    if "facing" in step:
        out["facing"] = step["facing"]
    return out
