"""
pam.follow — follow-through (Phase C7 of
pam-characters-wardrobe-props_plan.tex, "Loose follow-through").

A tail, a long ear (and, from Phase C7b, the hem of a cape) does not
move with the skeleton at once: it lags behind it, streams back at a
run, swings on when the body stops, and settles.  This file is that
lag, and nothing else: it needs neither Manim nor Blender, and
``trace2blender.py`` never runs it.

How it is computed
------------------
Each loose part is one *channel*.  The skeleton says where the part's
tip would be with no lag (its *rest* tip) on every frame; the channel
keeps a point that is pulled toward the rest tip by a damped spring and
is stepped once for every frame of the 15 fps clock, whatever plays or
waits around it.  The channel's value is the *offset* ``[dx, dy]`` of
that point from the rest tip, in stage units.  The shapes
(``pam/animal_shapes.py``) aim the part at the rest tip plus the offset
and keep its length, so a tail swings and does not stretch.

The step is the exact solution of the spring over one frame (the rest
tip held still for the frame), so it cannot blow up however loose the
part or fast the move.  It is deterministic: the same joints on the
same frames give the same offsets.  The offsets are rounded to four
decimals where they are worked out, drawn from the rounded numbers, and
written to the trace as they are ("follow" in a figure's "faces" rows),
so a replay and the Blender build reproduce them without a spring of
their own.

A part that jumps (a cut, a turn round, a figure put somewhere else) is
not whipped across the stage: its channel starts again at rest.

Follow-through is off unless a screenplay asks for it::

    "polly": {"figure_type": "quadruped", "build": "poodle",
              "follow": true}                       # in the cast
    "donkey": {..., "follow": {"tail": 1.5, "ears": 0.7}}
    {"action": "follow", "who": "randy", "on": true}
    {"action": "follow", "who": "randy", "ears": 1.4, "tail": false}
    {"action": "wag", "who": "polly", "cycles": 4, "frames": 24}

``follow`` is ``true`` (every loose part the figure has, at looseness
1), ``false``, or an object naming parts (``tail``, ``ears``, and
``cloth``: the loose garments a figure wears, Phase C7b) with ``true``,
``false`` or a looseness from 0.25 (stiff) to 2 (very loose).

``wag`` swings the tail *cycles* times over *frames* (default: six
frames a cycle) by *amount* (1: about half the tail's length each
way).  It moves no joint, so it can share a timed block with a walk or
a line of dialogue.  On a figure with follow-through the tail's spring
follows the wag (the tip whips a little and swings on at the end); on
one without, the tail is put where the wag says and ends at rest.
"""
from __future__ import annotations

import math

FPS = 15
PARTS = ("tail", "ears", "cloth")
# a channel for each part: the tail, an ear on each side, and (Phase
# C7b) one for every loose garment the figure wears, made when the
# garment is first drawn ("cloth:<the garment's name>")
CHANNELS = {"tail": ("tail",), "ears": ("ear_near", "ear_far"),
            "cloth": ()}
CLOTH = "cloth:"

# The spring of each channel at looseness 1: its natural frequency (Hz)
# and its damping ratio.  A tail swings on for about half a second and a
# long ear a little less; neither rings.
SPRING = {
    "tail":     {"hz": 1.6, "damping": 0.34},
    "ear_near": {"hz": 1.9, "damping": 0.42},
    "ear_far":  {"hz": 1.8, "damping": 0.42},
    # the hem of a cape, the end of a scarf, coattails: heavier, slower
    "cloth":    {"hz": 1.25, "damping": 0.40},
}
# How strongly a channel answers a move of its rest tip.  A real tail
# would answer 1 for 1 and barely show at the speed of a trot; as an
# animator draws it, a loose part trails further than that.
DRAG = {"tail": 3.0, "ear_near": 2.4, "ear_far": 2.4, "cloth": 2.6}
# how far a tip may be from its rest tip, in lengths of the part
LIMIT = {"tail": 0.75, "ear_near": 0.6, "ear_far": 0.6, "cloth": 0.5}
# a rest tip that moves more than this in one frame has jumped (a cut,
# a figure put somewhere else): stage units
JUMP = 2.5
# offsets smaller than this, moving slower than this, are at rest
REST_D, REST_V = 1.5e-3, 3e-2
LOOSE_MIN, LOOSE_MAX = 0.25, 2.0

# a wag: the tip goes this far each way at amount 1, in tail lengths,
# and its swing comes up and dies away over this part of the wag
WAG_REACH = 0.5
WAG_EASE = 0.15
WAG_FRAMES_PER_CYCLE = 6
WAG_CYCLES = 3


def _r4(x):
    x = round(float(x), 4)
    return 0.0 if x == 0 else x


def spring_step(hz, damping, h=1.0 / FPS):
    """The exact step of a damped spring over *h* seconds, as four
    numbers ``(a, b, c, d)``: an offset x and a velocity v become
    ``a x + b v`` and ``c x + d v``."""
    w = 2.0 * math.pi * float(hz)
    z = min(max(float(damping), 0.0), 0.99)
    wd = w * math.sqrt(1.0 - z * z)
    e = math.exp(-z * w * h)
    cs, sn = math.cos(wd * h), math.sin(wd * h)
    return (e * (cs + z * w / wd * sn), e * sn / wd,
            -e * w * w / wd * sn, e * (cs - z * w / wd * sn))


def wag_frames(step):
    """How many frames a ``wag`` step lasts."""
    n = step.get("_frames", step.get("frames"))
    if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0:
        return int(n)
    rt = step.get("rt")
    if isinstance(rt, (int, float)) and not isinstance(rt, bool) and rt > 0:
        return max(1, int(math.floor(float(rt) * FPS + 0.5)))
    c = step.get("cycles", WAG_CYCLES)
    c = float(c) if isinstance(c, (int, float)) \
        and not isinstance(c, bool) and c > 0 else WAG_CYCLES
    return max(2, int(math.floor(c * WAG_FRAMES_PER_CYCLE + 0.5)))


def wag_value(u, cycles=WAG_CYCLES, amount=1.0):
    """Where a wag is, *u* of the way through it (0 .. 1): -amount ..
    amount, starting and ending at 0."""
    u = min(max(float(u), 0.0), 1.0)
    env = min(1.0, u / WAG_EASE, (1.0 - u) / WAG_EASE)
    env = env * env * (3.0 - 2.0 * env)
    return float(amount) * env * math.sin(2.0 * math.pi * float(cycles) * u)


def parse(value):
    """A cast's or a step's ``follow`` as ``{part: looseness}`` (parts
    that are off are left out).  Raises ValueError for anything else."""
    if value is None or value is False:
        return {}
    if value is True:
        return {p: 1.0 for p in PARTS}
    if not isinstance(value, dict):
        raise ValueError(f"'follow' must be true, false, or an object "
                         f"naming parts ({', '.join(PARTS)}), got "
                         f"{value!r}")
    out = {}
    for k, v in value.items():
        if k not in PARTS:
            raise ValueError(f"'follow' has no part {k!r} (parts: "
                             f"{', '.join(PARTS)})")
        s = looseness(v, k)
        if s:
            out[k] = s
    return out


def looseness(v, part="follow"):
    """One part's setting as a number (0: off).  Raises ValueError."""
    if v is None or v is False:
        return 0.0
    if v is True:
        return 1.0
    if isinstance(v, (int, float)) and LOOSE_MIN <= float(v) <= LOOSE_MAX:
        return float(v)
    raise ValueError(f"'{part}' must be true, false, or a looseness from "
                     f"{LOOSE_MIN:g} to {LOOSE_MAX:g}, got {v!r}")


def problems(value):
    """What is wrong with a ``follow`` value (strings)."""
    try:
        parse(value)
    except ValueError as e:
        return [str(e)]
    return []


class Channel:
    """One loose part's spring: its offset from the rest tip and its
    velocity, in stage units (and units a second)."""

    def __init__(self, name, loose=1.0, lag=True):
        self.name = name
        self.loose = float(loose)
        self.lag = bool(lag)
        kind = "cloth" if name.startswith(CLOTH) else name
        s = SPRING[kind]
        # a looser part is slower and swings longer
        self.m = spring_step(s["hz"] / math.sqrt(self.loose),
                             s["damping"] / math.sqrt(self.loose))
        self.limit = LIMIT[kind] * min(self.loose, 1.25)
        self.drag = DRAG[kind] * self.loose
        self.d = [0.0, 0.0]
        self.v = [0.0, 0.0]
        self.rest = None        # the rest tip where it was last drawn

    def reset(self, rest=None):
        self.d, self.v = [0.0, 0.0], [0.0, 0.0]
        self.rest = None if rest is None else [float(rest[0]),
                                               float(rest[1])]

    def step(self, rest, length, push=(0.0, 0.0)):
        """One frame on: the rest tip is now at *rest*, the part is
        *length* long, and *push* is where a wag wants the tip, from
        the rest tip."""
        rest = [float(rest[0]), float(rest[1])]
        if not self.lag:
            self.d = [_r4(push[0]), _r4(push[1])]
            self.v = [0.0, 0.0]
            self.rest = rest
            return
        if self.rest is None:
            self.rest = rest
        moved = (rest[0] - self.rest[0], rest[1] - self.rest[1])
        if math.hypot(*moved) > JUMP:
            self.reset(rest)
            moved = (0.0, 0.0)
        a, b, c, d_ = self.m
        for i in (0, 1):
            # from the spring's pull point (the rest tip and the wag)
            x = self.d[i] - self.drag * moved[i] - push[i]
            v = self.v[i]
            self.d[i] = a * x + b * v + push[i]
            self.v[i] = c * x + d_ * v
        r = math.hypot(*self.d)
        cap = self.limit * max(float(length), 1e-6)
        if r > cap:
            self.d = [self.d[0] * cap / r, self.d[1] * cap / r]
            # it has reached the end of its swing: no faster outward
            ux, uy = self.d[0] / cap, self.d[1] / cap
            out = self.v[0] * ux + self.v[1] * uy
            if out > 0:
                self.v = [self.v[0] - out * ux, self.v[1] - out * uy]
        if not (push[0] or push[1]) and math.hypot(*self.d) < REST_D \
                and math.hypot(*self.v) < REST_V:
            self.d, self.v = [0.0, 0.0], [0.0, 0.0]
        self.d = [_r4(self.d[0]), _r4(self.d[1])]
        self.rest = rest


class Follower:
    """The follow-through of one figure: a channel for each loose part
    that is on, the frame they were last stepped on, and its wag."""

    def __init__(self):
        self.channels = {}
        self.frame = None
        self.sign = None
        self.wag = 0.0          # where a wag has the tail: -1 .. 1
        self.cloth = 0.0        # the looseness of loose garments (0: off)
        self._steps, self._before, self._sign_before = 1, {}, None

    def set(self, parts, has=PARTS):
        """Turn follow-through on for *parts* (``{part: looseness}``;
        a part left out is turned off), of the parts the figure *has*."""
        self.cloth = float(parts.get("cloth") or 0.0) \
            if "cloth" in has else 0.0
        for name in [n for n in self.channels if n.startswith(CLOTH)]:
            if not self.cloth:
                del self.channels[name]
            elif self.channels[name].loose != self.cloth:
                old = self.channels[name]
                new = self.channels[name] = Channel(name, self.cloth)
                new.d, new.v, new.rest = old.d, old.v, old.rest
        for part in PARTS:
            s = float(parts.get(part) or 0.0) if part in has else 0.0
            for name in CHANNELS[part]:
                ch = self.channels.get(name)
                if s:
                    if ch is None or not ch.lag or ch.loose != s:
                        new = Channel(name, s)
                        if ch is not None:
                            new.d, new.v, new.rest = ch.d, ch.v, ch.rest
                        self.channels[name] = new
                elif ch is not None:
                    del self.channels[name]

    def on(self):
        """``{part: looseness}`` of the parts that lag."""
        out = {}
        for part in ("tail", "ears"):
            ch = self.channels.get(CHANNELS[part][0])
            if ch is not None and ch.lag:
                out[part] = ch.loose
        if self.cloth:
            out["cloth"] = self.cloth
        return out

    def need_tail(self):
        """A tail channel for a wag (one that does not lag, when the
        tail's follow-through is off)."""
        if "tail" not in self.channels:
            self.channels["tail"] = Channel("tail", 1.0, lag=False)
        return self.channels["tail"]

    def advance(self, frame, rest, sign=1.0):
        """Bring every channel to *frame* (stepping once for each frame
        since the last), with the rest shape *rest*: ``{channel: (base,
        tip)}`` in stage coordinates.

        A frame's step is worked out from the state the frame before
        left, every time this is called on the frame, so the last call
        on a frame (when every joint is where it is drawn) is the one
        that counts, however many came before it."""
        frame = int(frame)
        if self.frame is None or frame < self.frame:
            self._steps, self._before = 1, {}
            self._sign_before = sign
            self.frame = frame
        elif frame > self.frame:
            self._steps = frame - self.frame
            self._before = {n: (list(ch.d), list(ch.v),
                                None if ch.rest is None else list(ch.rest))
                            for n, ch in self.channels.items()}
            self._sign_before = self.sign
            self.frame = frame
        self.sign = sign
        turned = sign != self._sign_before
        for name, ch in self.channels.items():
            if name not in rest:
                continue
            base, tip = rest[name]
            length = math.hypot(tip[0] - base[0], tip[1] - base[1])
            was = self._before.get(name)
            if was is None or turned:
                ch.reset(tip)
            else:
                ch.d, ch.v = list(was[0]), list(was[1])
                ch.rest = None if was[2] is None else list(was[2])
            push = (0.0, 0.0)
            if name == "tail" and self.wag:
                # across the tail
                k = self.wag * WAG_REACH
                push = (-(tip[1] - base[1]) * k * sign,
                        (tip[0] - base[0]) * k * sign)
            for _ in range(min(self._steps, 4 * FPS)):
                ch.step(tip, length, push)

    def offsets(self):
        """``{channel: [dx, dy]}`` of the channels that are not at
        rest; None when all are."""
        out = {name: [ch.d[0], ch.d[1]]
               for name, ch in self.channels.items()
               if ch.d[0] or ch.d[1]}
        return out or None


# ── a figure's follower ──────────────────────────────────────────────────

def parts_of(fig):
    """The loose parts figure *fig* has: a tuple of ``tail``, ``ears``
    and ``cloth`` (empty for a figure that has none).  A figure on two
    legs can wear a loose garment (a cape, a scarf, coattails), so it
    has ``cloth`` whether or not it wears one now."""
    has = getattr(fig, "pam_follow_parts", None)
    out = tuple(has()) if callable(has) else ()
    dots = getattr(fig, "dots", None) or {}
    if "lshoulder" in dots and "lhip" in dots:
        out += ("cloth",)
    return out


def follower(fig, make=False):
    f = getattr(fig, "pam_follow", None)
    if f is None and make:
        f = fig.pam_follow = Follower()
    return f


def set_clock(fig, scene):
    """Give *fig* the frame clock of *scene*.  (A function, not the
    scene: Manim deep-copies a figure for some animations, a function
    is copied as itself, and a scene cannot be copied at all.)"""
    if scene is None:
        return

    def clock(_s=scene):
        return int(math.floor(float(_s.renderer.time) * FPS + 0.5))
    fig.pam_follow_clock = clock


def frame_now(fig):
    """The frame of the 15 fps clock the figure's scene is on; None
    when the figure has no scene yet."""
    clock = getattr(fig, "pam_follow_clock", None)
    if callable(clock):
        try:
            return clock()
        except Exception:
            return None
    sc = getattr(fig, "pam_scene", None)
    if sc is None:
        return None
    try:
        return int(math.floor(float(sc.renderer.time) * FPS + 0.5))
    except Exception:
        return None


def current(fig):
    """The offsets the figure is drawn with now (``{channel: [dx,
    dy]}``), or None."""
    f = follower(fig)
    return f.offsets() if f is not None else None


def advance(fig, anchors, sign=1.0):
    """Step the figure's follow-through to its scene's frame from the
    rest shape in *anchors* (the anchors of its parts drawn with no
    lag) and return its offsets (or None)."""
    f = follower(fig)
    if f is None or not f.channels:
        return None
    rest = {}
    if "tail_0" in anchors and "tail_3" in anchors:
        rest["tail"] = (anchors["tail_0"], anchors["tail_3"])
    for nm in ("near", "far"):
        if f"ear_{nm}_tip" in anchors:
            rest[f"ear_{nm}"] = (anchors[f"ear_{nm}_base"],
                                 anchors[f"ear_{nm}_tip"])
    frame = frame_now(fig)
    if frame is None:
        frame = f.frame if f.frame is not None else 0
    f.advance(frame, rest, sign)
    return f.offsets()


def advance_cloth(fig, name, pin, hem, sign=1.0, scene=None):
    """Step the follow-through of the loose garment *name* worn by
    *fig* to its scene's frame, from where it is fastened (*pin*) and
    where the middle of its hem hangs with no lag (*hem*), and return
    the hem's offset ``[dx, dy]`` (None: at rest, or the wearer's
    cloth is off)."""
    f = follower(fig)
    if f is None or not f.cloth:
        return None
    if getattr(fig, "pam_follow_clock", None) is None:
        set_clock(fig, scene)
    key = CLOTH + str(name)
    if key not in f.channels:
        f.channels[key] = Channel(key, f.cloth)
    frame = frame_now(fig)
    if frame is None:
        frame = f.frame if f.frame is not None else 0
    f.advance(frame, {key: ((float(pin[0]), float(pin[1])),
                            (float(hem[0]), float(hem[1])))}, sign)
    d = f.channels[key].d
    return [d[0], d[1]] if (d[0] or d[1]) else None


def ticker(m, dt):
    """A time-based updater that does nothing: it marks a figure with
    follow-through as one Manim must redraw on every frame, so its tail
    goes on settling while the scene waits (a hold is otherwise drawn
    once and repeated)."""


def enable(fig, parts, scene=None):
    """Turn the figure's follow-through on for *parts* (``{part:
    looseness}``, as ``parse`` gives; empty: off).  Returns the parts
    that are now on."""
    has = parts_of(fig)
    set_clock(fig, scene)
    f = follower(fig, make=bool(parts))
    if f is None:
        return {}
    f.set(parts, has)
    watch(fig)
    sync = getattr(fig, "_sync_decor", None)
    if callable(sync) and hasattr(fig, "decor"):
        sync()
    return f.on()


def watch(fig):
    """Keep the figure redrawn on every frame while any of its channels
    lags (and no longer once none does)."""
    decor = getattr(fig, "decor", None)
    f = follower(fig)
    if decor is None or f is None:
        return
    want = any(ch.lag for ch in f.channels.values())
    has = ticker in decor.get_updaters()
    if want and not has:
        decor.add_updater(ticker)
    elif has and not want:
        decor.remove_updater(ticker)


# ── the follow and wag steps ─────────────────────────────────────────────

FOLLOW_KEYS = ("on",) + PARTS
WAG_KEYS = ("cycles", "amount")


def step_parts(fig, step):
    """What a ``follow`` step leaves on for *fig*: ``{part:
    looseness}``.  ``on`` sets every part the figure has; a part named
    by the step is set by itself and the others stay as they are.
    Raises ValueError for a bad value."""
    f = follower(fig)
    now = f.on() if f is not None else {}
    if "on" in step:
        if not isinstance(step["on"], bool):
            raise ValueError(f"'on' must be true or false, got "
                             f"{step['on']!r}")
        now = {p: 1.0 for p in parts_of(fig)} if step["on"] else {}
    for part in PARTS:
        if part in step:
            s = looseness(step[part], part)
            if s:
                now[part] = s
            else:
                now.pop(part, None)
    return now


def follow_problems(step):
    """Problems with a ``follow`` step's keys, before a figure is known
    (strings)."""
    out = []
    if not any(k in step for k in FOLLOW_KEYS):
        out.append("'follow' needs 'on' (true or false) or a part "
                   "(tail, ears, cloth)")
    if "on" in step and not isinstance(step["on"], bool):
        out.append(f"'on' must be true or false, got {step['on']!r}")
    for part in PARTS:
        if part in step:
            try:
                looseness(step[part], part)
            except ValueError as e:
                out.append(str(e))
    return out


def wag_problems(step):
    """Problems with a ``wag`` step's keys (strings)."""
    out = []
    c = step.get("cycles", WAG_CYCLES)
    if isinstance(c, bool) or not isinstance(c, (int, float)) \
            or not 0 < float(c) <= 30:
        out.append(f"'cycles' must be a number from 1 to 30, got {c!r}")
    a = step.get("amount", 1.0)
    if isinstance(a, bool) or not isinstance(a, (int, float)) \
            or not 0 < float(a) <= 2:
        out.append(f"'amount' must be a number above 0 and at most 2, "
                   f"got {a!r}")
    n = step.get("frames")
    if n is not None and not isinstance(c, bool) \
            and isinstance(c, (int, float)) and isinstance(n, int) \
            and not isinstance(n, bool) and n > 0 and float(c) * 3 > n:
        out.append(f"{c:g} cycles in {n} frames is more than one swing "
                   f"every three frames, too fast to draw at 15 frames a "
                   f"second")
    return out
