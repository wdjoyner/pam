"""
pam.sea_macros — how a sea creature gets about, and what it does with
its breath (Phase C5b of pam-characters-wardrobe-props_plan.tex).

Like the macros of ``pam/macros.py`` and ``pam/animal_macros.py``, each
step here becomes a timed ``parallel`` block of primitives (``morph``,
``body``, ``face``, ``prop_transition``, ``say``), worked out from where
the creature is when it starts, so the trace records only primitives and
the Blender build needs nothing new.

Locomotion::

    {"action": "swim_to", "who": "douglas", "x": 2.0, "y": 0.4}
    {"action": "swim_to", "who": "dolly", "x": -3.0, "pose": "leap",
     "then": "tail_stand", "frames_go": 20}
    {"action": "jet_to", "who": "octo", "x": -2.0, "y": 0.5}
    {"action": "crawl_to", "who": "octo", "x": 1.5}

``swim_to`` (a swimmer; an octopus drifts): the creature turns to face
the way it is going (``"turn": false``: it backs there), its swim wave
rises to ``wave`` (1.0) at ``rate`` (cycles a second; the build's, half
as fast again), it glides to (``x``, ``y``; either may be left out) in
``pose`` (``swim``; an octopus: ``float``), the wave settles to what it
was, and it takes the pose ``then`` (the pose it was in).
``jet_to`` (an octopus): the mantle squeezes, the body shoots mantle
first to (``x``, ``y``) with its arms trailing (``jet``), and it settles
into ``then`` (``float``).
``crawl_to`` (an octopus): it walks on its arms along the floor to
``x``, a step every ``frames_step`` frames (4), ``stride`` apart (0.35
times its size), and stands in ``then`` (``rest``).

Frames: ``frames_go`` (the glide, the jet or the whole crawl; by
default from the distance and ``speed``, stage units a second),
``frames_turn`` (3), ``frames_settle`` (4).

Breath and voice::

    {"action": "breathe", "who": "douglas", "prop": "breath"}
    {"action": "bark", "who": "douglas", "count": 1, "text": "WOOF!"}
    {"action": "growl", "who": "douglas", "frames_growl": 20}

``breathe`` (a swimmer): it draws itself up (``pose``, default
``upright_breath`` for an upright swimmer, else the pose it is in), its
mouth opens, the ``bubbles`` prop ``prop`` is put at its mouth and its
``puff`` counts up, a place every ``frames_puff`` frames (2), until
every bubble has gone; ``"puffs"`` stops the count earlier (bubbles
left hanging), and ``"hold": true`` leaves it in the pose.
``bark`` and ``growl`` are the dog's (``pam/animal_macros.py``) done by
a swimmer: the head thrown up and the jaws wide, or the head low and
the mouth trembling.
"""
from __future__ import annotations

SEA_MACROS = ("swim_to", "jet_to", "crawl_to", "breathe")
VOICE_MACROS = ("bark", "growl")
SEA_RIGS = ("swimmer", "clam", "octopus")
FRAMES = {"frames_go": None, "frames_turn": 3, "frames_settle": 4,
          "frames_step": 4, "frames_puff": 2, "frames_bark": 6,
          "frames_growl": 20}
KEYS = {
    "swim_to": ("x", "y", "pose", "then", "wave", "rate", "speed", "turn"),
    "jet_to": ("x", "y", "then", "speed"),
    "crawl_to": ("x", "then", "stride"),
    "breathe": ("prop", "pose", "puffs", "hold", "mouth_open"),
    "bark": ("count", "text", "side", "bubble_scale"),
    "growl": ("text", "side", "bubble_scale"),
}
COMMON = ("action", "who", "id", "beat", "_comment")
SPEED = {"swim_to": 2.4, "jet_to": 6.0, "crawl_to": 1.2}
NEEDS = {"swim_to": ("swimmer", "octopus"), "jet_to": ("octopus",),
         "crawl_to": ("octopus",), "breathe": ("swimmer",),
         "bark": ("swimmer",), "growl": ("swimmer",)}


def _r(v):
    return round(float(v), 4)


def rig_of(st, who):
    """The sea rig of *who* (``swimmer``, ``clam``, ``octopus``), by its
    live figure or by the books; None for anyone else."""
    fig = st.get_fig(who) if getattr(st, "get_fig", None) \
        and isinstance(who, str) else None
    if fig is not None:
        fam = getattr(fig, "family", None)
        return fam if fam in SEA_RIGS else None
    w = st.world
    r = (getattr(w, "rigs", None) or {}).get(who)
    return r if r in SEA_RIGS else None


def handles(step, st):
    """True when this module expands *step*."""
    act = step.get("action")
    if act in SEA_MACROS:
        return True
    return act in VOICE_MACROS and rig_of(st, step.get("who")) is not None


def expand(step, st):
    """``(block, problems, after)`` for a sea creature's macro (see the
    module docstring); *st* is a ``pam.macros.Stage``."""
    from pam import macros as M
    act = step.get("action")
    who = step.get("who")
    problems = []
    allowed = set(COMMON) | set(FRAMES) | set(KEYS.get(act, ()))
    for k in step:
        if k not in allowed and not str(k).startswith("_"):
            problems.append(f"'{act}' does not use '{k}'")
    rig = rig_of(st, who) if isinstance(who, str) else None
    if not isinstance(who, str):
        problems.append(f"'{act}' needs 'who'")
    elif rig not in NEEDS[act]:
        what = {"swim_to": "a swimmer (or an octopus, which drifts)",
                "jet_to": "an octopus", "crawl_to": "an octopus",
                "breathe": "a swimmer", "bark": "a swimmer",
                "growl": "a swimmer"}[act]
        problems.append(f"'{who}' is not {what}; '{act}' is a sea "
                        f"creature's")
    fr = {}
    for k, d in FRAMES.items():
        v = step.get(k, d)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int)
                              or v < 1):
            problems.append(f"'{k}' must be a whole number of frames, 1 or "
                            f"more, got {v!r}")
            v = d
        fr[k] = v
    for k in ("x", "y", "speed", "wave", "rate", "stride"):
        v = step.get(k)
        if v is not None and (isinstance(v, bool)
                              or not isinstance(v, (int, float))):
            problems.append(f"'{k}' must be a number, got {v!r}")
    if act in ("swim_to", "jet_to") and step.get("x") is None \
            and step.get("y") is None:
        problems.append(f"'{act}' needs 'x' or 'y' (or both)")
    if act == "crawl_to" and step.get("x") is None:
        problems.append("'crawl_to' needs 'x'")
    if act == "breathe" and not isinstance(step.get("prop"), str):
        problems.append("'breathe' needs 'prop': a bubbles prop")
    for k in ("pose", "then"):
        v = step.get(k)
        if v is not None and rig is not None:
            from pam import sea_shapes as _sea
            if str(v).lower() not in _sea.POSES[rig]:
                problems.append(
                    f"'{v}' is not a pose of a {rig} (poses: "
                    f"{', '.join(_sea.pose_names(rig))})")
    bid = str(step.get("id") or f"{act}_{who}").replace(".", "_")
    P = M._Plan(bid)
    fig = st.get_fig(who) if getattr(st, "get_fig", None) \
        and isinstance(who, str) else None
    if fig is not None and getattr(fig, "family", None) not in SEA_RIGS:
        fig = None
    if rig not in NEEDS[act]:
        pass        # (nobody to move: the problems say so)
    elif act == "swim_to":
        _swim(step, P, fr, who, fig, rig)
    elif act == "jet_to":
        _jet(step, P, fr, who, fig)
    elif act == "crawl_to":
        _crawl(step, P, fr, who, fig)
    elif act == "breathe":
        _breathe(step, st, P, fr, who, fig, problems)
    elif act == "bark":
        _bark(step, P, fr, who, fig, problems)
    elif act == "growl":
        _growl(step, P, fr, who, fig)
    block = {"action": "parallel", "id": bid, "do": P.do,
             "_macro": act}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, {}


def socket_in_pose(fig, sock, pose):
    """World (x, y) of socket *sock* of sea creature *fig* when it is in
    pose *pose* (a name) where it is now; None for a socket it does not
    measure on its parts."""
    import numpy as np
    from pam import sea_shapes as _sea
    a = fig.SOCKET_ANCHORS.get(sock)
    if a is None:
        return None
    t = fig._apply_scale(fig.facing_pose(pose))
    J = {n: (np.asarray(t[n], dtype=float) + fig.offset)[:2] for n in t}
    k = fig.size * getattr(fig, "depth_scale", 1.0)
    A = _sea.sea_parts(J, fig.sea_spec, fig.sign, k,
                       float(fig.sea_spec["head"]["radius"]) * k,
                       fig.face_state())[1]
    return float(A[a][0]), float(A[a][1])


def _where(fig):
    if fig is None:
        return 0.0, 0.0
    return float(fig.offset[0]), float(fig.offset[1])


def _now(fig, default):
    """The name of the pose the creature is in (*default* when it is in
    none that has a name)."""
    nm = fig.pose_name() if fig is not None else None
    return nm or default


def _travel(step, fig):
    x0, y0 = _where(fig)
    x1 = float(step["x"]) if isinstance(step.get("x"), (int, float)) \
        and not isinstance(step.get("x"), bool) else x0
    y1 = float(step["y"]) if isinstance(step.get("y"), (int, float)) \
        and not isinstance(step.get("y"), bool) else y0
    return x1 - x0, y1 - y0


def _frames(step, fr, act, dist, fig):
    if fr["frames_go"]:
        return fr["frames_go"]
    sp = step.get("speed")
    if not isinstance(sp, (int, float)) or isinstance(sp, bool) or sp <= 0:
        sp = SPEED[act]
    return max(4, int(round(dist / float(sp) * 15)))


def _swim(step, P, fr, who, fig, rig):
    dx, dy = _travel(step, fig)
    dist = (dx * dx + dy * dy) ** 0.5
    octo = rig == "octopus"
    glide = step.get("pose") or ("float" if octo else "swim")
    then = step.get("then") or _now(fig, glide)
    n = _frames(step, fr, "swim_to", dist, fig)
    t = 0
    facing = getattr(fig, "facing", "right") if fig is not None else "right"
    if not octo and step.get("turn", True) and abs(dx) > 0.05:
        want = "right" if dx > 0 else "left"
        if want != facing:
            # round it goes: a bend, and the pose mirrored
            P.add({"action": "morph", "who": who, "pose": "turn_bend",
                   "frames": fr["frames_turn"]}, at=t)
            t += fr["frames_turn"]
            P.add({"action": "body", "who": who, "facing": want}, at=t)
    rest_wave = float(getattr(fig, "wave", 0.3)) if fig is not None else 0.3
    rest_rate = float(getattr(fig, "rate", 1.0)) if fig is not None else 1.0
    if not octo:
        wv = step.get("wave", 1.0)
        rt = step.get("rate", min(4.0, rest_rate * 1.5))
        P.add({"action": "body", "who": who, "wave": _r(wv), "rate": _r(rt),
               "frames": min(3, n)}, at=t)
    mv = {"action": "morph", "who": who, "pose": glide, "frames": n}
    if abs(dx) > 1e-6:
        mv["dx"] = _r(dx)
    if abs(dy) > 1e-6:
        mv["dy"] = _r(dy)
    P.add(mv, at=t)
    t += n
    if not octo:
        P.add({"action": "body", "who": who, "wave": _r(rest_wave),
               "rate": _r(rest_rate), "frames": fr["frames_settle"]}, at=t)
    if then != glide:
        P.add({"action": "morph", "who": who, "pose": then,
               "frames": fr["frames_settle"]}, at=t)


def _jet(step, P, fr, who, fig):
    dx, dy = _travel(step, fig)
    dist = (dx * dx + dy * dy) ** 0.5
    n = _frames(step, fr, "jet_to", dist, fig)
    f = -1.0 if (fig is not None and fig.facing == "left") else 1.0
    # the mantle leads: stored, "jet" has it behind a creature facing
    # right
    lead = "jet" if dx * f <= 0 else "jet_fwd"
    then = step.get("then") or "float"
    P.add({"action": "body", "who": who, "squeeze": 1.0, "frames": 2}, at=0)
    P.add({"action": "morph", "who": who, "pose": lead, "frames": 2}, at=0)
    mv = {"action": "morph", "who": who, "pose": lead, "frames": n}
    if abs(dx) > 1e-6:
        mv["dx"] = _r(dx)
    if abs(dy) > 1e-6:
        mv["dy"] = _r(dy)
    P.add(mv, at=2)
    P.add({"action": "body", "who": who, "squeeze": 0.0,
           "frames": fr["frames_settle"]}, at=2 + n)
    P.add({"action": "morph", "who": who, "pose": then,
           "frames": fr["frames_settle"]}, at=2 + n)


def _crawl(step, P, fr, who, fig):
    dx, _ = _travel({"x": step.get("x")}, fig)
    size = float(getattr(fig, "size", 1.0)) if fig is not None else 1.0
    stride = step.get("stride")
    if not isinstance(stride, (int, float)) or isinstance(stride, bool) \
            or stride <= 0:
        stride = 0.35 * size
    steps = max(2, int(round(abs(dx) / float(stride))))
    if fr["frames_go"]:
        from pam import timeline as _tl
        lengths = _tl.split_frames(fr["frames_go"], steps)
    else:
        lengths = [fr["frames_step"]] * steps
    then = step.get("then") or "rest"
    t = 0
    for i, n in enumerate(lengths):
        if n <= 0:
            continue
        P.add({"action": "morph", "who": who,
               "pose": "crawl_a" if i % 2 == 0 else "crawl_b",
               "dx": _r(dx / steps), "frames": int(n)}, at=t)
        t += int(n)
    P.add({"action": "morph", "who": who, "pose": then,
           "frames": fr["frames_settle"]}, at=t)


def _upright(fig):
    nm = fig.pose_name() if fig is not None else None
    return nm is None or nm.startswith("upright")


def _breathe(step, st, P, fr, who, fig, problems):
    prop = step.get("prop")
    back = _now(fig, "upright")
    pose = step.get("pose") or ("upright_breath" if _upright(fig) else back)
    total = None
    mob = st.mob(prop) if isinstance(prop, str) else None
    if mob is not None:
        if getattr(mob, "pam_type", None) != "bubbles":
            problems.append(f"'{prop}' is not a bubbles prop")
        total = getattr(mob, "pam_puffs", None)
    total = int(total or 12) + 1
    n = step.get("puffs", total)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        problems.append(f"'puffs' must be a whole number, 1 or more, got "
                        f"{n!r}")
        n = total
    n = min(n, total)
    mo = step.get("mouth_open", 0.55)
    P.add({"action": "morph", "who": who, "pose": pose, "frames": 4}, at=0)
    P.add({"action": "face", "who": who, "mouth_open": _r(mo), "frames": 3},
          at=1)
    t = 4
    if fig is not None and isinstance(prop, str):
        # where the mouth is in the pose it takes
        m = socket_in_pose(fig, "mouth", pose)
        if m is not None:
            P.add({"action": "prop_transition", "prop": prop,
                   "attached": {"to": None, "x": _r(m[0]), "y": _r(m[1]),
                                "by": "bottom"},
                   "display": {"puff": 0}}, at=t - 1)
    for i in range(1, n + 1):
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"puff": i}}, at=t)
        t += fr["frames_puff"]
    P.add({"action": "face", "who": who, "mouth_open": 0.0, "frames": 3},
          at=min(t, 4 + 6 * fr["frames_puff"]))
    if not step.get("hold") and pose != back:
        P.add({"action": "morph", "who": who, "pose": back, "frames": 4},
              at=min(t, 4 + 6 * fr["frames_puff"]))


def _bark(step, P, fr, who, fig, problems):
    count = step.get("count", 1)
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        problems.append(f"'count' must be a whole number, 1 or more, got "
                        f"{count!r}")
        count = 1
    back = _now(fig, "upright")
    up = "upright_bark" if _upright(fig) else "swim_up"
    n = fr["frames_bark"]
    t = 0
    for _ in range(count):
        P.add({"action": "morph", "who": who, "pose": up, "frames": 2},
              at=t)
        P.add({"action": "face", "who": who, "mouth_open": 1.0,
               "frames": 1}, at=t + 1)
        P.add({"action": "face", "who": who, "mouth_open": 0.2,
               "frames": n - 2}, at=t + 2)
        P.add({"action": "morph", "who": who, "pose": back,
               "frames": n - 2}, at=t + 2)
        t += n
    if isinstance(step.get("text"), str):
        sy = {"action": "say", "who": who, "text": step["text"],
              "frames": max(t, 8), "frames_in": 2, "frames_out": 2}
        for k in ("side", "bubble_scale"):
            if k in step:
                sy[k] = step[k]
        P.add(sy, at=0)
    P.add({"action": "face", "who": who, "mouth_open": 0.0, "frames": 2},
          at=t)


def _growl(step, P, fr, who, fig):
    back = _now(fig, "upright")
    low = "upright_growl" if _upright(fig) else "swim_down"
    n = fr["frames_growl"]
    P.add({"action": "morph", "who": who, "pose": low, "frames": 4}, at=0)
    P.add({"action": "face", "who": who, "blink": 0.35, "frames": 4}, at=0)
    k = 4
    while k + 2 <= n:
        P.add({"action": "face", "who": who,
               "mouth_open": 0.32 if (k // 2) % 2 else 0.16, "frames": 2},
              at=k)
        k += 2
    if isinstance(step.get("text"), str):
        sy = {"action": "say", "who": who, "text": step["text"],
              "frames": max(n, 8), "frames_in": 2, "frames_out": 2}
        for kk in ("side", "bubble_scale"):
            if kk in step:
                sy[kk] = step[kk]
        P.add(sy, at=0)
    P.add({"action": "face", "who": who, "mouth_open": 0.0, "blink": 0.0,
           "frames": 4}, at=n)
    P.add({"action": "morph", "who": who, "pose": back, "frames": 4}, at=n)
