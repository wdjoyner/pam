"""
PAM — Pose And Motion library.

panels.py
~~~~~~~~~
The video-meeting grid (Phase C6a of pam-characters-wardrobe-props_plan.tex,
"Multi-panel staging"): the frame divided into windows, each a camera on
its own small stage.

This file needs neither Manim nor Blender.  It holds the *grid block*, a
plain dict of frame-numbered rows that says everything about a grid: its
windows, who has joined, whose video is off, who is muted, where each
window's camera is, which windows are shown, the banner, the captions
and the lens bubbles.  The player (``pam_player.py``) writes the rows as
the steps ``meeting_grid``, ``window`` and ``grid`` are played;
``pam_trace.py`` puts the same dict in the trace (its ``"grid"`` key);
and the player's camera (``pam/grid_camera.py``), ``trace_replay.py``
and ``trace2blender.py`` all read it through the functions below, so the
three draw the same rectangles on the same frames.

The idea
--------
A *window* is a camera on a strip of the stage, shown in a tile of the
frame.

``strip``   ``[x0, x1]``: the part of the stage that is this window's
            own small stage.  Strips do not overlap.  Whatever stands in
            a strip (a figure, a prop, a speech bubble) is a *member* of
            the window.
``camera``  ``{"x", "y", "width"}``: the rectangle of the stage the
            window shows, 16 wide to 9 high.  It can move.
``tile``    ``[cx, cy, w, h]``: where the window is on the frame, in
            the frame's own units (the frame is 128/9 wide and 8 high,
            centered on the origin).  Tiles are laid out from the
            windows that are shown (``slots``): one fills the frame, two
            stand side by side, three or four make a 2 x 2, and so on.
            When the set of shown windows changes, a window that was
            showing glides to its new tile and a new one pops in.

A window may instead have a **fixed tile** of its own (``"tile"`` in
``meeting_grid``; a ``window`` step's ``"tile"`` moves it): it is drawn
there whenever it is shown, whatever else is shown, and its camera is
the shape of its tile (a strip along the foot of the frame sees a strip
of the stage).  Windows without one share the automatic layout.  A
window with ``"chrome": false`` has no border and no label: a picture in
the picture, not a call.

A point *p* of the stage is drawn at ``to_screen``: the tile's center
plus (p minus the camera's center) times the tile's width over the
camera's width, and only inside the tile.

A *lens* is a round window on the glass of a window: a bubble stuck on
the lens.  It has a place on the glass (fractions of the tile), a
radius, and a camera of its own that looks at one point of the stage
(a point of a figure, followed frame by frame) ``zoom`` times closer
than the window does.

The furniture (``chrome``) is worked out here too: the border, the
lower-third label with its muted mark, the gray panel of a window whose
video is off, a caption, the banner.  A window's furniture is given in
*tile units* (the tile's height is 1 and its center the origin), so a
renderer builds it once and moves it with the tile.

Frames are frames of the 15 fps clock; every function takes a frame that
may be a fraction.
"""
from __future__ import annotations

import math

FRAME_W = 128.0 / 9.0       # Manim's frame: 14.22 wide,
FRAME_H = 8.0               # 8 high, centered on the origin
ASPECT = 16.0 / 9.0         # every automatic tile and its camera

GRID_VERSION = 1

DEFAULTS = {
    "background": "#1d2026",    # the meeting application behind the tiles
    "gap": 0.14,                # between tiles
    "margin": 0.14,             # between the tiles and the frame's edge
    "border": "#3b4252",
    "off_color": "#878a8f",     # a window whose video is off
    "label_fill": "#0e1014",
    "label_color": "#f2f2f2",
    "banner_fill": "#0e1014",
    "banner_color": "#f2f2f2",
    "muted_color": "#e5484d",
}

JOIN_FRAMES = 4             # a window pops in
LAYOUT_FRAMES = 6           # the others glide to their new tiles
POP_FROM = 0.6              # a joining tile grows from this size
SOUND_FRAMES = 8            # a join's word (BOOP!) shows this long
CAPTION_FRAMES = 20
LENS_ZOOM = 3.0
LENS_RADIUS = 0.22          # of the tile's height

# The furniture of a window, in tile units (the tile's height is 1).
LABEL_H = 0.085             # the lower-third label's height
LABEL_INSET = 0.035         # from the tile's left and bottom edges
LABEL_PAD = 0.03            # left and right of its text
LABEL_TEXT_H = 0.05         # the height of its letters
CHAR_W = 0.6                # a letter's width, of its height (the width
                            # the label is given; a renderer fits the
                            # text into it)
MUTED_W = 0.07              # room for the muted mark in the label
BORDER_W = 0.006            # the border's thickness
SOUND_TEXT_H = 0.13         # a join's word
SOUND_COLOR = "#ffdd55"
NAME_TEXT_H = 0.11          # the name on a gray panel
CAPTION_TEXT_H = 0.062
CAPTION_Y = -0.22           # a caption's center, below the tile's
# The banner, in frame units.
BANNER_TEXT_H = 0.26
BANNER_H = 0.5
BANNER_Y = FRAME_H / 2 - 0.55


# ── small things ─────────────────────────────────────────────────────────

def ease(u):
    """The easing of every move of the grid: smooth, 3u^2 - 2u^3."""
    u = min(1.0, max(0.0, float(u)))
    return u * u * (3.0 - 2.0 * u)


def _lerp(a, b, u):
    return [float(x) + (float(y) - float(x)) * u for x, y in zip(a, b)]


def _row(rows, f, default=None):
    """The value of the last row [frame, value] at or before *f*."""
    out = default
    for row in rows or ():
        if row[0] <= f + 1e-9:
            out = row[1]
        else:
            break
    return out


def _moved(initial, moves, f):
    """A value that moves: *initial*, then each move {"f0", "f1",
    "from", "to"} in turn, eased."""
    cur = list(initial)
    for mv in moves or ():
        if f < mv["f0"]:
            break
        if f >= mv["f1"]:           # (f0 == f1: a cut on that frame)
            cur = list(mv["to"])
        else:
            u = (f - mv["f0"]) / float(mv["f1"] - mv["f0"])
            cur = _lerp(mv["from"], mv["to"], ease(u))
    return cur


def _r(v, n=5):
    return round(float(v), n)


# ── the block ────────────────────────────────────────────────────────────

def _is_tile(t):
    return (isinstance(t, (list, tuple)) and len(t) == 4
            and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    for v in t)
            and t[2] > 0 and t[3] > 0)


def problems(spec):
    """What is wrong with a ``meeting_grid`` step, as a list of
    messages (empty: nothing)."""
    out = []
    wins = spec.get("windows")
    if not isinstance(wins, dict) or not wins:
        return ["it needs 'windows', a dict of at least one window"]
    strips = []
    for wid, w in wins.items():
        if not isinstance(w, dict):
            out.append(f"window '{wid}' must be a dict")
            continue
        st = w.get("strip")
        if (not isinstance(st, (list, tuple)) or len(st) != 2
                or not all(isinstance(v, (int, float)) for v in st)
                or not st[0] < st[1]):
            out.append(f"window '{wid}' needs 'strip': [x0, x1] with "
                       f"x0 < x1")
            continue
        strips.append((float(st[0]), float(st[1]), wid))
        t = w.get("tile")
        if t is not None and not _is_tile(t):
            out.append(f"window '{wid}': 'tile' must be [cx, cy, w, h] in "
                       f"frame units, with w and h above 0")
        if "chrome" in w and not isinstance(w["chrome"], bool):
            out.append(f"window '{wid}': 'chrome' must be true or false")
        cam = w.get("camera")
        if cam is not None:
            if (not isinstance(cam, dict)
                    or not all(isinstance(cam.get(k), (int, float))
                               for k in ("x", "y", "width"))
                    or cam["width"] <= 0):
                out.append(f"window '{wid}': 'camera' must be "
                           f"{{'x', 'y', 'width'}} with a positive width")
            elif (cam["x"] - cam["width"] / 2 < st[0] - 1e-6
                  or cam["x"] + cam["width"] / 2 > st[1] + 1e-6):
                out.append(f"window '{wid}': its camera sees past its "
                           f"strip")
    strips.sort()
    for (a0, a1, a), (b0, b1, b) in zip(strips, strips[1:]):
        if b0 < a1 - 1e-6:
            out.append(f"the strips of windows '{a}' and '{b}' overlap")
    return out


def new_grid(spec, frame=0):
    """The grid block of a ``meeting_grid`` step, declared on *frame*.
    Nothing is shown yet: the grid opens when its first window joins."""
    G = {"grid_version": GRID_VERSION,
         "id": spec.get("id") or "meeting",
         "f0": int(frame),
         "order": [],
         "windows": {},
         "open": [],                # [[frame, bool]]
         "layouts": [],             # [{"f0", "f1", "shown": [ids]}]
         "show": [[int(frame), "all"]],   # what a shot asks for
         "banner": [],              # [[frame, text or None]]
         "lenses": [],
         "sounds": [],              # [{"f0", "f1", "window", "text"}]
         "events": []}
    for k, v in DEFAULTS.items():
        G[k] = spec.get(k, v)
    for wid, w in (spec.get("windows") or {}).items():
        st = [float(w["strip"][0]), float(w["strip"][1])]
        cam = w.get("camera") or {}
        width = float(cam.get("width", st[1] - st[0]))
        c = [float(cam.get("x", (st[0] + st[1]) / 2)),
             float(cam.get("y", 0.0)), width]
        G["order"].append(wid)
        G["windows"][wid] = {
            "id": wid,
            "label": w.get("label"),
            "name": w.get("name") or w.get("label") or wid,
            "strip": st,
            "camera": {"initial": c, "moves": []},
            "joined": [],           # [[frame, bool]]
            "video": [[int(frame), bool(w.get("video", True))]],
            "muted": [[int(frame), bool(w.get("muted", False))]],
            "captions": [],         # [{"f0", "f1", "text"}]
        }
        # (Dec 2026) a fixed tile and its moves, and no chrome: written
        # only for a window that has them, so a grid without them is the
        # block it always was
        if w.get("tile") is not None:
            G["windows"][wid]["tile"] = {
                "initial": [float(v) for v in w["tile"]], "moves": []}
        if w.get("chrome") is False:
            G["windows"][wid]["chrome"] = False
    return G


def window(G, wid):
    return G["windows"][wid]


def member_of(G, x):
    """The window whose strip holds stage x, or None."""
    for wid in G["order"]:
        st = G["windows"][wid]["strip"]
        if st[0] <= x < st[1]:
            return wid
    return None


def _event(G, f, event, **kw):
    G["events"].append({"f": int(f), "event": event, **kw})


# ── what the steps write ─────────────────────────────────────────────────

def joined(G, f):
    """The windows that have joined by *f*, in the grid's order."""
    return [w for w in G["order"]
            if _row(G["windows"][w]["joined"], f, False)]


def is_open(G, f):
    return bool(_row(G["open"], f, False))


def _wanted(G, f):
    want = _row(G["show"], f, "all")
    on = joined(G, f)
    if want == "all" or not want:
        return on
    return [w for w in on if w in want] or on


def _relayout(G, f, frames):
    """Note the tiles' new layout if the shown windows changed."""
    shown = _wanted(G, f) if is_open(G, f) else []
    last = G["layouts"][-1]["shown"] if G["layouts"] else []
    if shown == last:
        return False
    # a layout begun on this very frame is replaced, not added to
    if G["layouts"] and G["layouts"][-1]["f0"] == int(f):
        G["layouts"].pop()
        last = G["layouts"][-1]["shown"] if G["layouts"] else []
        if shown == last:
            return False
    G["layouts"].append({"f0": int(f), "f1": int(f) + max(0, int(frames)),
                         "shown": list(shown)})
    return True


def join(G, wid, f, frames=None):
    """Window *wid* joins on frame *f*; the grid opens with the first."""
    frames = JOIN_FRAMES if frames is None else int(frames)
    W = G["windows"][wid]
    if _row(W["joined"], f, False):
        return False
    W["joined"].append([int(f), True])
    if not is_open(G, f):
        G["open"].append([int(f), True])
        _event(G, f, "grid_opened")
    _event(G, f, "window_joined", window=wid)
    _relayout(G, f, frames)
    return True


def leave(G, wid, f, frames=None):
    frames = LAYOUT_FRAMES if frames is None else int(frames)
    W = G["windows"][wid]
    if not _row(W["joined"], f, False):
        return False
    W["joined"].append([int(f), False])
    _event(G, f, "window_left", window=wid)
    if not joined(G, f):
        G["open"].append([int(f), False])
        _event(G, f, "grid_closed")
    _relayout(G, f, frames)
    return True


def close(G, f):
    """The grid closes: the frame is the main camera's again."""
    if not is_open(G, f):
        return False
    G["open"].append([int(f), False])
    _event(G, f, "grid_closed")
    _relayout(G, f, 0)
    return True


def reopen(G, f, frames=0):
    if is_open(G, f) or not joined(G, f):
        return False
    G["open"].append([int(f), True])
    _event(G, f, "grid_opened")
    _relayout(G, f, frames)
    return True


def show(G, ids, f, frames=None):
    """Show only windows *ids* (a list), or every joined window
    (``"all"``).  Windows that have not joined are left out."""
    frames = LAYOUT_FRAMES if frames is None else int(frames)
    want = "all" if ids in ("all", None) else [w for w in G["order"]
                                               if w in ids]
    if _row(G["show"], f, "all") != want:
        if G["show"] and G["show"][-1][0] == int(f):
            G["show"].pop()
        G["show"].append([int(f), want])
    if _relayout(G, f, frames):
        _event(G, f, "grid_shows", windows=list(G["layouts"][-1]["shown"]))
        return True
    return False


def set_video(G, wid, f, on):
    W = G["windows"][wid]
    if bool(_row(W["video"], f, True)) == bool(on):
        return False
    W["video"].append([int(f), bool(on)])
    _event(G, f, "video_on" if on else "video_off", window=wid)
    return True


def set_muted(G, wid, f, on):
    W = G["windows"][wid]
    if bool(_row(W["muted"], f, False)) == bool(on):
        return False
    W["muted"].append([int(f), bool(on)])
    _event(G, f, "muted" if on else "unmuted", window=wid)
    return True


def move_camera(G, wid, f, to, frames=0):
    """Window *wid*'s camera goes to *to* ({"x", "y", "width"}, any of
    them) over *frames* (0: a cut)."""
    W = G["windows"][wid]
    cur = camera(G, wid, f)
    new = [float(to.get("x", cur[0])), float(to.get("y", cur[1])),
           float(to.get("width", cur[2]))]
    frames = max(0, int(frames))
    W["camera"]["moves"].append(
        {"f0": int(f), "f1": int(f) + frames,
         "from": [_r(v) for v in cur], "to": [_r(v) for v in new]})
    return new


def fixed_tile(G, wid, f):
    """Window *wid*'s own tile on frame *f* ([cx, cy, w, h]), or None
    when it is laid out automatically."""
    T = G["windows"][wid].get("tile")
    if not T:
        return None
    return _moved(T["initial"], T["moves"], f)


def move_tile(G, wid, f, to, frames=0):
    """Window *wid*'s fixed tile goes to *to* ([cx, cy, w, h]) over
    *frames* (0: a cut).  A window laid out automatically gets a fixed
    tile from now on."""
    W = G["windows"][wid]
    cur = tile(G, wid, f) or fixed_tile(G, wid, f) or list(to)
    if not W.get("tile"):
        W["tile"] = {"initial": [_r(v) for v in cur], "moves": []}
    frames = max(0, int(frames))
    W["tile"]["moves"].append(
        {"f0": int(f), "f1": int(f) + frames,
         "from": [_r(v) for v in cur], "to": [_r(float(v)) for v in to]})
    return list(to)


def caption(G, wid, f, text, frames):
    W = G["windows"][wid]
    for c in W["captions"]:
        if c["f1"] > f:
            c["f1"] = int(f)            # one caption at a time
    if text:
        W["captions"].append({"f0": int(f), "f1": int(f) + int(frames),
                              "text": str(text)})


def sound(G, wid, f, text, frames=None):
    """A word (BOOP!) flashed in the middle of window *wid*'s tile."""
    frames = SOUND_FRAMES if frames is None else int(frames)
    G["sounds"].append({"f0": int(f), "f1": int(f) + frames,
                        "window": wid, "text": str(text)})
    _event(G, f, "window_sound", window=wid, text=str(text))


def sounds(G, f):
    return [s for s in G["sounds"] if s["f0"] <= f < s["f1"]]


def set_banner(G, f, text, frames=None):
    """The grid's banner from frame *f* (None: no banner); with
    *frames*, it goes again after that many."""
    G["banner"] = [r for r in G["banner"] if r[0] < f]
    G["banner"].append([int(f), text or None])
    if text and frames:
        G["banner"].append([int(f) + int(frames), None])
    if text:
        _event(G, f, "banner", text=text)


def add_lens(G, wid, f, spec):
    """A bubble on the lens of window *wid* from frame *f*: at ``"x"``,
    ``"y"`` on the glass (fractions of the tile from its center: the
    tile's edges are at -0.5 and 0.5), of ``"radius"`` (of the tile's
    height), showing the stage around ``"on"`` ({"who", "point"}: a
    point of a figure, followed) or ``"at"`` ([x, y]), ``"zoom"`` times
    closer than the window does."""
    for L in G["lenses"]:
        if L["window"] == wid and L["f1"] is None:
            L["f1"] = int(f)
    L = {"id": len(G["lenses"]) + 1, "window": wid, "f0": int(f),
         "f1": None,
         "pos": {"initial": [float(spec.get("x", 0.0)),
                             float(spec.get("y", 0.0))], "moves": []},
         "radius": float(spec.get("radius", LENS_RADIUS)),
         "zoom": float(spec.get("zoom", LENS_ZOOM))}
    if isinstance(spec.get("on"), dict):
        L["on"] = {"who": spec["on"].get("who"),
                   "point": spec["on"].get("point")}
    else:
        at = spec.get("at") or [0.0, 0.0]
        L["at"] = [float(at[0]), float(at[1])]
    G["lenses"].append(L)
    _event(G, f, "lens_on", window=wid, lens=L["id"])
    return L


def lens_of(G, wid, f):
    for L in reversed(G["lenses"]):
        if L["window"] == wid and L["f0"] <= f and (
                L["f1"] is None or f < L["f1"]):
            return L
    return None


def move_lens(G, wid, f, to, frames=0):
    L = lens_of(G, wid, f)
    if L is None:
        return None
    cur = _moved(L["pos"]["initial"], L["pos"]["moves"], f)
    new = [float(to.get("x", cur[0])), float(to.get("y", cur[1]))]
    frames = max(0, int(frames))
    L["pos"]["moves"].append(
        {"f0": int(f), "f1": int(f) + frames,
         "from": [_r(v) for v in cur], "to": [_r(v) for v in new]})
    return L


def remove_lens(G, wid, f):
    L = lens_of(G, wid, f)
    if L is None:
        return None
    L["f1"] = int(f)
    _event(G, f, "lens_off", window=wid, lens=L["id"])
    return L


# ── a step ───────────────────────────────────────────────────────────────

WINDOW_KEYS = ("join", "leave", "video", "muted", "camera", "caption",
               "lens", "word", "tile")
GRID_KEYS = ("show", "banner", "mute_all", "close", "open")
GRID_ACTIONS = ("meeting_grid", "window", "grid")


def step_frames(step):
    """How many frames a ``window`` or ``grid`` step takes (a
    ``meeting_grid`` step takes none): its ``frames`` when it gives
    them; else a join's pop, a new layout's glide, a caption's stay;
    else none (a cut)."""
    act = step.get("action")
    n = step.get("frames")
    if isinstance(n, int) and not isinstance(n, bool) and n >= 0:
        return n
    if act == "window":
        if step.get("join"):
            return JOIN_FRAMES
        if step.get("leave"):
            return LAYOUT_FRAMES
        if step.get("caption"):
            return CAPTION_FRAMES
    if act == "grid" and "show" in step:
        return LAYOUT_FRAMES
    return 0


def step_problems(G, step):
    """What is wrong with a ``window`` or ``grid`` step for grid *G*
    (None: no grid has been declared)."""
    act = step.get("action")
    out = []
    if G is None:
        return [f"there is no meeting_grid before this {act} step"]
    n = step.get("frames")
    if n is not None and (isinstance(n, bool) or not isinstance(n, int)
                          or n < 0):
        out.append(f"'frames' must be a whole number of frames, got {n!r}")
    if act == "window":
        wid = step.get("id")
        if wid not in G["windows"]:
            return [f"the grid has no window {wid!r} (it has: "
                    f"{', '.join(G['order'])})"]
        if not any(k in step for k in WINDOW_KEYS):
            out.append("it changes nothing (give one of: "
                       + ", ".join(WINDOW_KEYS) + ")")
        if "video" in step and step["video"] not in ("on", "off", True,
                                                     False):
            out.append("'video' must be \"on\" or \"off\"")
        cam = step.get("camera")
        if cam is not None and (
                not isinstance(cam, dict) or not cam
                or any(k not in ("x", "y", "width") or isinstance(v, bool)
                       or not isinstance(v, (int, float))
                       for k, v in cam.items())
                or cam.get("width", 1) <= 0):
            out.append("'camera' must give numbers for any of 'x', 'y', "
                       "'width' (a positive width)")
        if "tile" in step and not _is_tile(step["tile"]):
            out.append("'tile' must be [cx, cy, w, h] in frame units, "
                       "with w and h above 0")
        lens = step.get("lens")
        if lens not in (None, False) and not isinstance(lens, dict):
            out.append("'lens' must be a dict, or null to take the "
                       "bubble off the lens")
        elif isinstance(lens, dict):
            on = lens.get("on")
            if on is not None and (not isinstance(on, dict)
                                   or not on.get("who")
                                   or not on.get("point")):
                out.append("a lens's 'on' must be {'who', 'point'}")
            for k in ("x", "y", "radius", "zoom"):
                if k in lens and (isinstance(lens[k], bool) or not
                                  isinstance(lens[k], (int, float))):
                    out.append(f"a lens's '{k}' must be a number")
            if lens.get("radius", 1) <= 0 or lens.get("zoom", 1) <= 0:
                out.append("a lens's 'radius' and 'zoom' must be above 0")
    elif act == "grid":
        if not any(k in step for k in GRID_KEYS):
            out.append("it changes nothing (give one of: "
                       + ", ".join(GRID_KEYS) + ")")
        sh = step.get("show")
        if sh is not None and sh != "all":
            ids = [sh] if isinstance(sh, str) else sh
            if not isinstance(ids, list) or not ids:
                out.append("'show' must be \"all\", a window or a list "
                           "of windows")
            else:
                for w in ids:
                    if w not in G["windows"]:
                        out.append(f"'show' names {w!r}, which is not a "
                                   f"window of the grid")
    return out


def apply_step(G, step, f):
    """Write what a ``window`` or ``grid`` step does on frame *f* into
    the block.  Returns the frames it takes (``step_frames``).  The
    step is taken to be sound (``step_problems``)."""
    act = step.get("action")
    n = step_frames(step)
    given = step.get("frames")
    if act == "window":
        wid = step["id"]
        if "video" in step:
            set_video(G, wid, f, step["video"] in ("on", True))
        if "muted" in step:
            set_muted(G, wid, f, bool(step["muted"]))
        if step.get("join"):
            join(G, wid, f, n)
        if step.get("leave"):
            leave(G, wid, f, n)
        if step.get("word"):
            sound(G, wid, f, step["word"])
        if isinstance(step.get("camera"), dict):
            move_camera(G, wid, f, step["camera"], given or 0)
        if step.get("tile") is not None:
            move_tile(G, wid, f, step["tile"], given or 0)
        if "caption" in step:
            caption(G, wid, f, step["caption"], n)
        if "lens" in step:
            lens = step["lens"]
            if not lens:
                remove_lens(G, wid, f)
            elif lens_of(G, wid, f) is not None and not (
                    "on" in lens or "at" in lens):
                move_lens(G, wid, f, lens, given or 0)
            else:
                add_lens(G, wid, f, lens)
    elif act == "grid":
        if step.get("open"):
            reopen(G, f, n)
        if "mute_all" in step:
            keep = step.get("but")
            keep = [keep] if isinstance(keep, str) else list(keep or [])
            for wid in G["order"]:
                if wid not in keep:
                    set_muted(G, wid, f, bool(step["mute_all"]))
        if "show" in step:
            sh = step["show"]
            show(G, "all" if sh == "all" else
                 ([sh] if isinstance(sh, str) else list(sh)), f, n)
        if "banner" in step:
            set_banner(G, f, step["banner"], step.get("hold"))
        if step.get("close"):
            close(G, f)
    return n


# ── what a reader asks ───────────────────────────────────────────────────

def slots(n, G=None):
    """The tiles of *n* shown windows, in order: [[cx, cy, w, h], ...]
    in frame units."""
    if n <= 0:
        return []
    gap = float((G or DEFAULTS)["gap"])
    margin = float((G or DEFAULTS)["margin"])
    cols = 1 if n == 1 else 2 if n <= 4 else int(math.ceil(math.sqrt(n)))
    rows = int(math.ceil(n / float(cols)))
    w = (FRAME_W - 2 * margin - (cols - 1) * gap) / cols
    h = (FRAME_H - 2 * margin - (rows - 1) * gap) / rows
    if w / h > ASPECT:
        w = h * ASPECT
    else:
        h = w / ASPECT
    out = []
    total_h = rows * h + (rows - 1) * gap
    for k in range(n):
        r, c = divmod(k, cols)
        in_row = cols if r < rows - 1 else n - cols * (rows - 1)
        row_w = in_row * w + (in_row - 1) * gap
        cx = -row_w / 2 + w / 2 + c * (w + gap)
        cy = total_h / 2 - h / 2 - r * (h + gap)
        out.append([cx, cy, w, h])
    return out


def _is_fixed(G, wid):
    return bool(G["windows"][wid].get("tile"))


def _target(G, k, wid, f=None):
    """Window *wid*'s tile under layout *k* once it has settled: its
    fixed tile (on frame *f*), or its place among the windows laid out
    automatically."""
    L = G["layouts"][k]
    if wid not in L["shown"]:
        return None
    if _is_fixed(G, wid):
        return fixed_tile(G, wid, L["f1"] if f is None else max(f, L["f1"]))
    auto = [w for w in L["shown"] if not _is_fixed(G, w)]
    return slots(len(auto), G)[auto.index(wid)]


def _tile(G, wid, f, k):
    """The tile under layouts 0..k (k = -1: none yet)."""
    while k >= 0 and G["layouts"][k]["f0"] > f:
        k -= 1
    if k < 0:
        return None
    L = G["layouts"][k]
    tgt = _target(G, k, wid, f)
    if tgt is None:
        return None
    if f >= L["f1"]:
        return tgt
    u = ease((f - L["f0"]) / float(L["f1"] - L["f0"]))
    prev = _tile(G, wid, L["f0"], k - 1) if k > 0 else None
    if prev is None:                        # it pops in
        s = POP_FROM + (1.0 - POP_FROM) * u
        return [tgt[0], tgt[1], tgt[2] * s, tgt[3] * s]
    if _is_fixed(G, wid):                   # (it stays where it is put)
        return fixed_tile(G, wid, f)
    return _lerp(prev, tgt, u)


def tile(G, wid, f):
    """Window *wid*'s tile on frame *f*: [cx, cy, w, h] in frame units,
    or None when it is not shown."""
    if not G["layouts"]:
        return None
    return _tile(G, wid, f, len(G["layouts"]) - 1)


def tile_target(G, wid, f):
    """The tile the window is on its way to (its tile once the layout
    of frame *f* has settled), or None."""
    k = len(G["layouts"]) - 1
    while k >= 0 and G["layouts"][k]["f0"] > f:
        k -= 1
    return _target(G, k, wid, f) if k >= 0 else None


def shown(G, f):
    """The windows shown on frame *f*, in order."""
    return [w for w in G["order"] if tile(G, w, f) is not None]


def camera(G, wid, f):
    """Window *wid*'s camera on frame *f*: [x, y, width] on the stage."""
    c = G["windows"][wid]["camera"]
    return _moved(c["initial"], c["moves"], f)


def aspect(G, wid, f):
    """The shape of window *wid*: width over height (16/9 unless it has
    a fixed tile of another shape)."""
    t = fixed_tile(G, wid, f)
    return t[2] / t[3] if t else ASPECT


def camera_box(G, wid, f):
    """The rectangle of the stage the window shows: [x0, y0, x1, y1]."""
    x, y, w = camera(G, wid, f)
    h = w / aspect(G, wid, f)
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def magnification(G, wid, f, settled=False):
    """How many times larger the window draws its stage than a full
    frame does (the tile's width over its camera's)."""
    t = tile_target(G, wid, f) if settled else tile(G, wid, f)
    if t is None:
        return 1.0
    return t[2] / camera(G, wid, f)[2]


def video(G, wid, f):
    return bool(_row(G["windows"][wid]["video"], f, True))


def muted(G, wid, f):
    return bool(_row(G["windows"][wid]["muted"], f, False))


def caption_of(G, wid, f):
    for c in G["windows"][wid]["captions"]:
        if c["f0"] <= f < c["f1"]:
            return c["text"]
    return None


def banner(G, f):
    return _row(G["banner"], f, None)


def to_screen(G, wid, f, p):
    """Where the window draws stage point *p* on frame *f*: ([x, y] in
    frame units, inside): inside is False when the point is outside the
    tile (not drawn), and the result None when the window is not
    shown."""
    t = tile(G, wid, f)
    if t is None:
        return None
    c = camera(G, wid, f)
    m = t[2] / c[2]
    x = t[0] + (float(p[0]) - c[0]) * m
    y = t[1] + (float(p[1]) - c[1]) * m
    inside = (abs(x - t[0]) <= t[2] / 2 + 1e-9
              and abs(y - t[1]) <= t[3] / 2 + 1e-9)
    return [x, y], inside


def lens_view(G, L, f, target):
    """A lens on frame *f*, looking at stage point *target*: {"center":
    [x, y] and "radius" on the frame, "at": the stage point at its
    center, "scale": frame units per stage unit, "tile": its window's
    tile, which cuts off what of the bubble is past the window's edge},
    or None when its window is not shown or its video is off."""
    wid = L["window"]
    t = tile(G, wid, f)
    if t is None or not video(G, wid, f):
        return None
    u, v = _moved(L["pos"]["initial"], L["pos"]["moves"], f)
    m = t[2] / camera(G, wid, f)[2]
    return {"tile": t,
            "center": [t[0] + u * t[2], t[1] + v * t[3]],
            "radius": L["radius"] * t[3],
            "at": [float(target[0]), float(target[1])],
            "scale": m * L["zoom"]}


def lenses(G, f):
    return [L for L in G["lenses"]
            if L["f0"] <= f and (L["f1"] is None or f < L["f1"])]


def viewports(G, f, target_of=None):
    """Everything a renderer draws the stage through on frame *f*, back
    to front.  A window: {"kind": "window", "id", "tile": [cx, cy, w,
    h], "at": [x, y] (the stage point at the tile's center), "scale"
    (frame units per stage unit), "video"}.  A lens: {"kind": "lens",
    "id", "window", "center", "radius", "at", "scale", "tile"} (it is
    drawn inside its window's tile only).
    *target_of(lens)* gives the stage point a lens with ``"on"`` looks
    at; a lens whose point cannot be found is left out."""
    out = []
    if not is_open(G, f):
        return out
    for wid in G["order"]:
        t = tile(G, wid, f)
        if t is None:
            continue
        c = camera(G, wid, f)
        out.append({"kind": "window", "id": wid, "tile": t,
                    "at": [c[0], c[1]], "scale": t[2] / c[2],
                    "video": video(G, wid, f)})
    for L in lenses(G, f):
        if "at" in L:
            tgt = L["at"]
        else:
            tgt = target_of(L) if target_of is not None else None
        if tgt is None:
            continue
        v = lens_view(G, L, f, tgt)
        if v is not None:
            out.append({"kind": "lens", "id": L["id"],
                        "window": L["window"], **v})
    return out


# ── the furniture ────────────────────────────────────────────────────────

def text_width(text, height):
    """The width a text of *height* is given (a renderer fits its
    letters into it)."""
    return len(text or "") * CHAR_W * height


def label_box(text, is_muted=False, shape=ASPECT):
    """The lower-third label of a window, in tile units: [cx, cy, w, h]
    and where its text starts ([x, y] of the text's left end, middle).
    *shape*: the window's width over its height."""
    w = 2 * LABEL_PAD + text_width(text, LABEL_TEXT_H) \
        + (MUTED_W if is_muted else 0.0)
    x0 = -shape / 2 + LABEL_INSET
    y0 = -0.5 + LABEL_INSET
    box = [x0 + w / 2, y0 + LABEL_H / 2, w, LABEL_H]
    tx = x0 + LABEL_PAD + (MUTED_W if is_muted else 0.0)
    return box, [tx, y0 + LABEL_H / 2]


def window_chrome(G, wid, f):
    """The furniture of window *wid* on frame *f*, in tile units (the
    tile's height is 1, its center the origin), back to front.  Items:
    {"kind": "rect", "box": [cx, cy, w, h], "fill"?, "fill_opacity"?,
    "stroke"?, "stroke_width"?} ({"kind": "circle", "center", "radius",
    ...} for a lens; "clip": a tile outside which it is not drawn),
    {"kind": "text", "text", "at": [x, y],
    "height", "width", "color", "anchor": "left" | "center"},
    {"kind": "line", "from", "to", "color", "width"}; each with a
    "part" name."""
    W = G["windows"][wid]
    shape = aspect(G, wid, f)
    out = []
    if not video(G, wid, f):
        out.append({"kind": "rect", "part": "panel",
                    "box": [0.0, 0.0, shape, 1.0],
                    "fill": G["off_color"], "fill_opacity": 1.0})
        name = W.get("name") or wid
        out.append({"kind": "text", "part": "name", "text": name,
                    "at": [0.0, 0.06], "height": NAME_TEXT_H,
                    "width": text_width(name, NAME_TEXT_H),
                    "color": G["label_color"], "anchor": "center"})
    cap = caption_of(G, wid, f)
    if cap:
        w = text_width(cap, CAPTION_TEXT_H)
        k = min(1.0, (shape - 0.12) / (w + 0.08))
        out.append({"kind": "rect", "part": "caption_box",
                    "box": [0.0, CAPTION_Y, (w + 0.08) * k,
                            (CAPTION_TEXT_H + 0.05) * k],
                    "fill": G["label_fill"], "fill_opacity": 0.85})
        out.append({"kind": "text", "part": "caption", "text": cap,
                    "at": [0.0, CAPTION_Y], "height": CAPTION_TEXT_H * k,
                    "width": w * k, "color": G["label_color"],
                    "anchor": "center"})
    for snd in sounds(G, f):
        if snd["window"] == wid:
            out.append({"kind": "text", "part": "sound",
                        "text": snd["text"], "at": [0.0, 0.22],
                        "height": SOUND_TEXT_H,
                        "width": text_width(snd["text"], SOUND_TEXT_H),
                        "color": SOUND_COLOR, "anchor": "center"})
    if not W.get("chrome", True):          # a picture in the picture
        return out
    out.append({"kind": "rect", "part": "border",
                "box": [0.0, 0.0, shape, 1.0],
                "stroke": G["border"], "stroke_width": BORDER_W})
    label = W.get("label")
    if label:
        m = muted(G, wid, f)
        box, at = label_box(label, m, shape)
        out.append({"kind": "rect", "part": "label_box", "box": box,
                    "fill": G["label_fill"], "fill_opacity": 0.85})
        if m:
            # a microphone with a line through it
            cx = box[0] - box[2] / 2 + LABEL_PAD + MUTED_W * 0.32
            cy = box[1]
            out.append({"kind": "rect", "part": "mic",
                        "box": [cx, cy + 0.008, 0.016, 0.034],
                        "fill": G["muted_color"], "fill_opacity": 1.0})
            out.append({"kind": "line", "part": "mic_stand",
                        "from": [cx, cy - 0.012], "to": [cx, cy - 0.026],
                        "color": G["muted_color"], "width": 0.006})
            out.append({"kind": "line", "part": "mic_slash",
                        "from": [cx - 0.022, cy - 0.024],
                        "to": [cx + 0.022, cy + 0.028],
                        "color": G["muted_color"], "width": 0.007})
        out.append({"kind": "text", "part": "label", "text": label,
                    "at": at, "height": LABEL_TEXT_H,
                    "width": text_width(label, LABEL_TEXT_H),
                    "color": G["label_color"], "anchor": "left"})
    return out


def lens_chrome(view):
    """The rim and the glint of a lens bubble, in frame units."""
    (cx, cy), r = view["center"], view["radius"]
    return [{"kind": "circle", "part": "rim", "center": [cx, cy],
             "radius": r, "stroke": "#e8f6ff", "stroke_width": 0.07 * r,
             "stroke_opacity": 0.9},
            {"kind": "circle", "part": "glint",
             "center": [cx - 0.42 * r, cy + 0.42 * r], "radius": 0.13 * r,
             "fill": "#ffffff", "fill_opacity": 0.75}]


def banner_chrome(G, f):
    """The banner, in frame units."""
    text = banner(G, f)
    if not text:
        return []
    w = text_width(text, BANNER_TEXT_H)
    k = min(1.0, (FRAME_W - 0.8) / (w + 0.6))
    return [{"kind": "rect", "part": "banner_box",
             "box": [0.0, BANNER_Y, (w + 0.6) * k, BANNER_H * k],
             "fill": G["banner_fill"], "fill_opacity": 0.92,
             "stroke": G["border"], "stroke_width": 0.02},
            {"kind": "text", "part": "banner", "text": text,
             "at": [0.0, BANNER_Y], "height": BANNER_TEXT_H * k,
             "width": w * k, "color": G["banner_color"],
             "anchor": "center"}]


def place(item, t):
    """A furniture item given in tile units, on tile *t* ([cx, cy, w,
    h]): the same item in frame units."""
    s = t[3]
    out = dict(item)

    def pt(p):
        return [t[0] + p[0] * s, t[1] + p[1] * s]
    if "box" in item:
        b = item["box"]
        out["box"] = pt(b[:2]) + [b[2] * s, b[3] * s]
    for k in ("at", "from", "to", "center"):
        if k in item:
            out[k] = pt(item[k])
    for k in ("height", "width", "stroke_width", "radius"):
        if k in item:
            out[k] = item[k] * s
    return out


def chrome(G, f, target_of=None):
    """All the furniture on frame *f*, in frame units, back to front."""
    out = []
    if not is_open(G, f):
        return out
    for wid in G["order"]:
        t = tile(G, wid, f)
        if t is None:
            continue
        for item in window_chrome(G, wid, f):
            out.append({**place(item, t), "window": wid})
    for v in viewports(G, f, target_of):
        if v["kind"] == "lens":
            out += [{**it, "window": v["window"], "lens": v["id"],
                     "clip": v["tile"]}
                    for it in lens_chrome(v)]
    out += banner_chrome(G, f)
    return out


def bubble_bounds(G, wid, f):
    """The part of the stage a speech bubble of a member of window
    *wid* is kept inside: (x0, x1, y_top) of the window's camera."""
    x0, _y0, x1, y1 = camera_box(G, wid, f)
    return x0, x1, y1


def summary(G, f):
    """One line about frame *f*, for the console."""
    if not is_open(G, f):
        return f"grid '{G['id']}' closed"
    return (f"grid '{G['id']}' shows " + ", ".join(shown(G, f))
            + (f"; banner {banner(G, f)!r}" if banner(G, f) else ""))
