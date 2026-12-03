"""
pam.acting — optional acting modifiers (Phase C6b of
pam-characters-wardrobe-props_plan.tex, "Acting styles").

The same walk, or the same gesture, can read as nervous, confident or
exhausted through timing, exaggeration and a little business before and
after.  A step may carry an ``acting`` block::

    {"action": "walk_to", "who": "bob", "x": 2.0,
     "acting": {"emotion": "nervous"}}
    {"action": "point", "who": "alice", "target": "bob",
     "acting": {"emotion": "angry", "energy": 1.5, "exaggeration": 1.4,
                "attention": "bob"}}

``emotion``       a named preset (``EMOTIONS``): ``neutral``,
                  ``nervous``, ``confident``, ``exhausted``, ``angry``,
                  ``happy``, ``sad``
``energy``        tempo, 0.25 .. 3 (1: as written): every moving phase
                  takes its frames divided by it
``exaggeration``  size, 0.25 .. 3 (1: as written): holds last that
                  much longer and distances traveled (a recoil, a
                  stumble) are that much longer
``attention``     a character, a prop or ``[x, y]``: where the eyes
                  look (the shared face's ``look``) while the step lasts

``energy`` and ``exaggeration`` multiply the preset's own.  The block is
*off by default*: a step without it is played exactly as before, and
nothing here is consulted.  A step with it resolves to primitives only
(``morph``, ``walk_to`` or ``run_to`` with ``frames``, ``face``,
``react`` with a tic fragment of ``pam/tics.py``, ``wait``), in the
four phases of ``perform`` (``pam/timeline.py``): *anticipation* (the
face, and the preset's mannerism before the move), *action* (the move,
at the tempo), *reaction* (the preset's settle pose, held, with its
mannerism) and *recovery* (back to standing, the face at rest).  So the
trace records nothing new and the Blender build needs nothing new.

It applies to the gestures and comedy routines of
``pam/gesture_macros.py`` and to ``walk_to`` and ``run_to``.  This
module imports nothing from Manim.
"""
from __future__ import annotations

import math

KEYS = ("emotion", "energy", "exaggeration", "attention")
LOW, HIGH = 0.25, 3.0

# preset -> its own energy and exaggeration, the face it sets, the tic
# before the move (fragment, frames), the pose it settles in after a
# walk and the tic played while it holds (fragment, frames a cycle)
EMOTIONS = {
    "neutral":   {},
    "nervous":   {"energy": 1.25, "exaggeration": 0.8,
                  "face": {"blink": 0.15},
                  "before": ("hand_twitch_r", 4),
                  "settle": None, "tic": ("tremble", 6)},
    "confident": {"energy": 1.0, "exaggeration": 1.2,
                  "face": {},
                  "settle": "proud"},
    "exhausted": {"energy": 0.6, "exaggeration": 0.8,
                  "face": {"blink": 0.5, "mouth_open": 0.3},
                  "settle": "catch_breath", "tic": ("pant", 6)},
    "angry":     {"energy": 1.4, "exaggeration": 1.3,
                  "face": {"blink": 0.3},
                  "before": ("foot_tap_r", 4),
                  "settle": "wag_finger"},
    "happy":     {"energy": 1.15, "exaggeration": 1.15,
                  "face": {"mouth_open": 0.25},
                  "settle": "palms_up"},
    "sad":       {"energy": 0.7, "exaggeration": 0.7,
                  "face": {"blink": 0.35},
                  "settle": "look_down"},
}
WALK_SPEED = {"walk_to": 2.2, "run_to": 4.4}    # stage units a second
ACTING_STEPS = ("walk_to", "run_to")
SETTLE_FRAMES = 4       # into the settle pose
SETTLE_HOLD = 10        # ... held (times the exaggeration)
RECOVER_FRAMES = 5      # back to standing


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check(block):
    """Problems (strings) with an ``acting`` block."""
    problems = []
    if not isinstance(block, dict):
        return ["'acting' must be an object (emotion, energy, "
                "exaggeration, attention)"]
    for k in block:
        if k not in KEYS and not str(k).startswith("_"):
            problems.append(f"'acting' does not use '{k}' (it takes "
                            f"{', '.join(KEYS)})")
    emo = block.get("emotion", "neutral")
    if emo not in EMOTIONS:
        problems.append(f"unknown emotion {emo!r} (they are "
                        f"{', '.join(EMOTIONS)})")
    for k in ("energy", "exaggeration"):
        if k in block and not (_number(block[k])
                               and LOW <= float(block[k]) <= HIGH):
            problems.append(f"'{k}' must be a number from {LOW} to {HIGH}, "
                            f"got {block[k]!r}")
    att = block.get("attention")
    if att is not None and not isinstance(att, str) and not (
            isinstance(att, (list, tuple)) and len(att) == 2
            and all(_number(v) for v in att)):
        problems.append(f"'attention' must be a character, a prop or "
                        f"[x, y], got {att!r}")
    return problems


def resolve(block):
    """What an ``acting`` block asks for, with every default filled in:
    ``{"on", "emotion", "energy", "exaggeration", "face", "before",
    "settle", "tic", "attention"}``.  ``None`` (no block) gives the
    neutral values with ``"on": False``."""
    out = {"on": False, "emotion": "neutral", "energy": 1.0,
           "exaggeration": 1.0, "face": {}, "before": None,
           "settle": None, "tic": None, "attention": None}
    if not isinstance(block, dict):
        return out
    out["on"] = True
    emo = block.get("emotion", "neutral")
    if emo not in EMOTIONS:
        emo = "neutral"
    pre = EMOTIONS[emo]
    out["emotion"] = emo
    for k in ("energy", "exaggeration"):
        v = block.get(k, 1.0)
        if not (_number(v) and LOW <= float(v) <= HIGH):
            v = 1.0
        out[k] = min(HIGH, max(LOW, float(v) * float(pre.get(k, 1.0))))
    out["face"] = dict(pre.get("face") or {})
    out["before"] = pre.get("before")
    out["settle"] = pre.get("settle")
    out["tic"] = pre.get("tic")
    out["attention"] = block.get("attention")
    return out


def tempo(frames, act):
    """*frames* of a moving phase at the tempo of *act* (a resolved
    block): divided by its energy, at least 1."""
    if frames is None or not act["on"]:
        return frames
    return max(1, int(round(int(frames) / act["energy"])))


def hold(frames, act):
    """*frames* of a hold, stretched by the exaggeration."""
    if frames is None or not act["on"]:
        return frames
    return max(1, int(round(int(frames) * act["exaggeration"])))


def reach(distance, act):
    """A *distance* traveled, stretched by the exaggeration."""
    return float(distance) * (act["exaggeration"] if act["on"] else 1.0)


def look_at(act, head, target):
    """The shared face's ``look`` (``[x, y]``, -1 .. 1) for a head at
    *head* attending to the stage point *target*; None without both."""
    if not act["on"] or head is None or target is None:
        return None
    dx, dy = target[0] - head[0], target[1] - head[1]
    d = max((dx * dx + dy * dy) ** 0.5, 1e-6)
    return [round(dx / d, 2), round(dy / d, 2)]


def face_on(act, who, look=None):
    """The ``face`` step that puts the emotion on *who* (None when it
    asks nothing of the face)."""
    f = dict(act["face"])
    if look is not None:
        f["look"] = look
    if not f:
        return None
    return {"action": "face", "who": who, "frames": 2, **f}


def face_off(act, who, look=None):
    """The ``face`` step that takes it off again."""
    f = {k: 0.0 for k in act["face"]}
    if look is not None:
        f["look"] = [0.0, 0.0]
    if not f:
        return None
    return {"action": "face", "who": who, "frames": 2, **f}


def tic_steps(act, who, start, frames):
    """``react`` steps that fill *frames* frames from *start* with the
    emotion's mannerism (whole cycles only; none when it has no tic or
    there is no room for one)."""
    if not act["on"] or not act["tic"] or frames is None:
        return []
    frag, n = act["tic"]
    out = []
    t = start
    while t + n <= start + frames:
        out.append({"action": "react", "who": who, "fragment": frag,
                    "frames": n, "at": t})
        t += n
    return out


def is_acted(step):
    """True for a ``walk_to`` or ``run_to`` that carries an ``acting``
    block: it is played as the timed block ``expand_walk`` gives."""
    return (isinstance(step, dict) and step.get("action") in ACTING_STEPS
            and "acting" in step and "_comment" not in step
            and "_hint" not in step)


def expand_walk(step, st):
    """``(block, problems, after)`` for a ``walk_to`` or ``run_to`` with
    an ``acting`` block; *st* is a ``pam.macros.Stage`` (or one without
    figures: the validator)."""
    act_name = step.get("action")
    who = step.get("who")
    problems = check(step.get("acting"))
    act = resolve(step.get("acting"))
    allowed = ("action", "who", "x", "depth", "frames", "acting", "id",
               "beat", "_comment")
    for k in step:
        if k not in allowed and not str(k).startswith("_"):
            problems.append(f"a {act_name} with 'acting' does not use "
                            f"'{k}'")
    x = step.get("x")
    if not _number(x):
        problems.append(f"'{act_name}' needs 'x'")
        x = 0.0
    me = st.fig(who) if isinstance(who, str) else None
    f = 1
    n = step.get("frames")
    if n is not None and (isinstance(n, bool) or not isinstance(n, int)
                          or n < 1):
        problems.append(f"'frames' must be a whole number of frames, 1 or "
                        f"more, got {n!r}")
        n = None
    if me is not None:
        dx = float(x) - me["x"]
        f = 1 if dx >= 0 else -1
        if n is None:
            n = max(6, int(math.ceil(
                abs(dx) / (WALK_SPEED[act_name] * me["scale"]) * 15)))
    if n is None:
        n = 15
    n = tempo(n, act)
    bid = str(step.get("id") or f"{act_name}_{who}").replace(".", "_")
    do = []

    def add(s, at):
        s = dict(s)
        if at:
            s["at"] = int(at)
        do.append(s)

    look = None
    if me is not None and act["attention"] is not None:
        from pam import gesture_macros as _g
        look = look_at(act, me["joints"].get("head"),
                       _g.target_xy(st, act["attention"]))
    t = 0
    # anticipation: the face, and the mannerism before the move
    on = face_on(act, who, look)
    if on:
        add(on, 0)
    if act["before"]:
        frag, k = act["before"]
        add({"action": "react", "who": who, "fragment": frag,
             "frames": k}, 0)
        t += k
    # action: the move, at the tempo
    go = {"action": act_name, "who": who, "x": round(float(x), 4),
          "frames": n}
    if "depth" in step:
        go["depth"] = step["depth"]
    add(go, t)
    t += n
    # reaction: the settle pose, held, with the mannerism
    side = "" if f > 0 else "_left"
    stand = "standing_side_right" if f > 0 else "standing_side_left"
    h = hold(SETTLE_HOLD, act)
    if act["settle"]:
        add({"action": "morph", "who": who, "pose": act["settle"] + side,
             "frames": SETTLE_FRAMES}, t)
        t += SETTLE_FRAMES
        for s in tic_steps(act, who, t, h):
            do.append(s)
        t += h
        # recovery: back to standing
        add({"action": "morph", "who": who, "pose": stand,
             "frames": RECOVER_FRAMES}, t)
        t += RECOVER_FRAMES
    elif act["tic"]:
        for s in tic_steps(act, who, t, h):
            do.append(s)
        t += h
    off = face_off(act, who, look)
    if off:
        add(off, max(0, t - 2))
    block = {"action": "parallel", "id": bid, "do": do,
             "_macro": act_name}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, {}
