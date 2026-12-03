"""
PAM — Pose And Motion library.

grid_camera.py
~~~~~~~~~~~~~~
Drawing the video-meeting grid in Manim (Phase C6a; ``pam/panels.py``
has the geometry and explains the idea).

``GridStage``   what the player keeps for a scene: the grid block (or
                none), the frame of the scene's clock, and where a lens
                looks.  The steps ``meeting_grid``, ``window`` and
                ``grid`` write through it.
``GridCamera``  the player's camera.  With no grid open it is Manim's
                ``MovingCamera``, exactly.  While a grid is open it
                draws the stage once for every window that is shown,
                clipped to the window's tile and scaled from the
                window's own camera; then once more, closer, through
                each lens bubble; then the furniture (borders, labels,
                gray panels, captions, the banner); and last whatever
                belongs to the screen and not to the stage (an
                ``on_screen_text`` card, a caption, a ``screen_fade``),
                as always.

The grid is on the plane the main camera looks at: its tiles are in the
units of the full frame, and the main camera's own frame (which stays
on the full frame while a grid is open, unless a screenplay moves it)
decides where that plane falls on the picture.
"""
from __future__ import annotations

import math

import cairo
import numpy as np
from manim import MovingCamera, Text, BOLD
from manim.camera.camera import Camera
from manim.utils.color import ManimColor

from . import panels as _panels

FPS = 15
SCREEN_ATTR = "pam_screen"      # a mobject drawn on the screen, not on
                                # the stage (set by the player)


def mark_screen(mob):
    """Mark *mob* (and its family) as belonging to the screen: while a
    grid is open it is drawn over the grid, not through a window."""
    try:
        for m in mob.get_family():
            setattr(m, SCREEN_ATTR, True)
    except Exception:
        pass
    return mob


class GridStage:
    """The grid of one scene (see the module docstring)."""

    def __init__(self, scene, get_fig=None):
        self.scene = scene
        self.get_fig = get_fig
        self.G = None
        self.grids = []             # every grid block of the scene

    # ── the clock ────────────────────────────────────────────────────
    def frame(self):
        """The frame being drawn (a fraction between the frames of the
        15 fps clock when a film is rendered at a higher rate)."""
        f = float(self.scene.renderer.time) * FPS
        # (Manim's clock is a sum of floats: a time meant to fall on a
        # frame can land a hair before it)
        r = round(f)
        return float(r) if abs(f - r) < 1e-6 else f

    def frame_now(self):
        """The whole frame a step that starts now starts on."""
        return int(math.floor(self.frame() + 0.5))

    # ── the block ────────────────────────────────────────────────────
    def declare(self, spec):
        self.G = _panels.new_grid(spec, self.frame_now())
        self.grids.append(self.G)
        return self.G

    def is_open(self):
        return self.G is not None and _panels.is_open(self.G, self.frame())

    def window_of(self, fig_or_x):
        """The window a figure (by where it stands) or a stage x is
        in, or None."""
        if self.G is None:
            return None
        x = fig_or_x
        if not isinstance(x, (int, float)):
            try:
                x = float(fig_or_x.offset[0])
            except Exception:
                return None
        return _panels.member_of(self.G, float(x))

    # ── lenses ───────────────────────────────────────────────────────
    def target_of(self, L):
        """The stage point lens *L* looks at now, or None."""
        on = L.get("on") or {}
        fig = self.get_fig(on.get("who")) if self.get_fig else None
        if fig is None:
            return None
        point = on.get("point")
        dp = getattr(fig, "drawn_points", None)
        if callable(dp):
            try:
                pts = dp()
                if point in pts:
                    return [float(pts[point][0]), float(pts[point][1])]
            except Exception:
                pass
        dot = getattr(fig, "dots", {}).get(point)
        if dot is not None:
            c = dot.get_center()
            return [float(c[0]), float(c[1])]
        return None

    def viewports(self):
        if self.G is None:
            return []
        return _panels.viewports(self.G, self.frame(), self.target_of)

    def chrome(self):
        if self.G is None:
            return []
        return _panels.chrome(self.G, self.frame(), self.target_of)

    def probe(self):
        """What is drawn on this frame, for the frame probe
        (``pam_trace.FrameProbe``): the viewports and the banner."""
        if self.G is None or not self.is_open():
            return None
        f = self.frame()
        r5 = lambda v: round(float(v), 5)       # noqa: E731
        views = []
        for v in self.viewports():
            if v["kind"] == "window":
                views.append({"kind": "window", "id": v["id"],
                              "tile": [r5(x) for x in v["tile"]],
                              "at": [r5(x) for x in v["at"]],
                              "scale": r5(v["scale"]),
                              "video": v["video"],
                              "muted": _panels.muted(self.G, v["id"], f)})
            else:
                views.append({"kind": "lens", "id": v["id"],
                              "window": v["window"],
                              "tile": [r5(x) for x in v["tile"]],
                              "center": [r5(x) for x in v["center"]],
                              "radius": r5(v["radius"]),
                              "at": [r5(x) for x in v["at"]],
                              "scale": r5(v["scale"])})
        return {"id": self.G["id"], "views": views,
                "banner": _panels.banner(self.G, f)}


def _rgba(color, opacity=1.0):
    # (cairo's ARGB32 is blue, green, red in memory, where Manim keeps
    # red, green, blue: Manim's own camera swaps them the same way)
    r, g, b = ManimColor(color).to_rgb()
    return float(b), float(g), float(r), float(opacity)


class GridCamera(MovingCamera):
    """Manim's MovingCamera, and the meeting grid when one is open."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pam_grid = None        # the scene's GridStage
        self._pam_view = None       # the viewport being drawn
        self._pam_texts = {}

    # ── the cairo context of one viewport ────────────────────────────
    def _plane_context(self, pixel_array):
        """A context in the units of the grid's plane (the main
        camera's)."""
        return MovingCamera.get_cairo_context(self, pixel_array)

    def get_cairo_context(self, pixel_array):
        v = self._pam_view
        ctx = self._plane_context(pixel_array)
        if v is None:
            return ctx
        if v["kind"] == "window":
            cx, cy, w, h = v["tile"]
            ctx.rectangle(cx - w / 2, cy - h / 2, w, h)
        else:
            # a bubble on a window's lens: inside the window's tile
            tx, ty, tw, th = v["tile"]
            ctx.rectangle(tx - tw / 2, ty - th / 2, tw, th)
            ctx.clip()
            cx, cy = v["center"]
            ctx.arc(cx, cy, v["radius"], 0, 2 * math.pi)
        ctx.clip()
        s = v["scale"]
        ctx.translate(cx - v["at"][0] * s, cy - v["at"][1] * s)
        ctx.scale(s, s)
        return ctx

    # ── drawing ──────────────────────────────────────────────────────
    @staticmethod
    def _box(mob):
        pts = mob.points
        if pts is None or len(pts) == 0:
            return None
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        return lo[0], lo[1], hi[0], hi[1]

    def capture_mobjects(self, mobjects, **kwargs):
        stage = self.pam_grid
        if stage is None or not stage.is_open():
            return super().capture_mobjects(mobjects, **kwargs)
        mobjects = list(mobjects)
        mobs = self.get_mobjects_to_display(mobjects, **kwargs)
        marked = {id(m) for top in mobjects
                  if getattr(top, SCREEN_ATTR, False)
                  for m in top.get_family()}
        on_screen = [getattr(m, SCREEN_ATTR, False) or id(m) in marked
                     for m in mobs]
        world = [m for m, sc in zip(mobs, on_screen) if not sc]
        screen = [m for m, sc in zip(mobs, on_screen) if sc]
        boxes = [self._box(m) for m in world]
        try:
            for v in stage.viewports():
                if v["kind"] == "window":
                    if not v["video"]:
                        continue
                    cx, cy, w, h = v["tile"]
                    hw, hh = w / 2 / v["scale"], h / 2 / v["scale"]
                else:
                    hw = hh = v["radius"] / v["scale"]
                ax, ay = v["at"]
                pad = 0.3
                seen = [m for m, b in zip(world, boxes)
                        if b is not None
                        and b[2] >= ax - hw - pad and b[0] <= ax + hw + pad
                        and b[3] >= ay - hh - pad and b[1] <= ay + hh + pad]
                self._pam_view = v
                Camera.capture_mobjects(self, seen, include_submobjects=False)
        finally:
            self._pam_view = None
        self._draw_chrome(stage.chrome())
        if screen:
            Camera.capture_mobjects(self, screen,
                                    include_submobjects=False)

    # ── the furniture ────────────────────────────────────────────────
    def _text(self, text, color):
        key = (text, str(color))
        mob = self._pam_texts.get(key)
        if mob is None:
            mob = Text(text, font="Courier New", font_size=24,
                       color=color, weight=BOLD)
            self._pam_texts[key] = mob
        return mob

    def _draw_chrome(self, items):
        if not items:
            return
        for it in items:
            ctx = self._plane_context(self.pixel_array)
            kind = it["kind"]
            if it.get("clip"):
                tx, ty, tw, th = it["clip"]
                ctx.rectangle(tx - tw / 2, ty - th / 2, tw, th)
                ctx.clip()
            if kind == "rect":
                cx, cy, w, h = it["box"]
                ctx.rectangle(cx - w / 2, cy - h / 2, w, h)
                self._paint(ctx, it)
            elif kind == "circle":
                cx, cy = it["center"]
                ctx.new_sub_path()
                ctx.arc(cx, cy, it["radius"], 0, 2 * math.pi)
                self._paint(ctx, it)
            elif kind == "line":
                ctx.move_to(*it["from"])
                ctx.line_to(*it["to"])
                ctx.set_source_rgba(*_rgba(it["color"]))
                ctx.set_line_width(it["width"])
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.stroke()
            elif kind == "text" and it.get("text", "").strip():
                mob = self._text(it["text"], it["color"])
                w0, h0 = float(mob.width), float(mob.height)
                if w0 <= 0 or h0 <= 0:
                    continue
                # the letters are fitted into the width the label was
                # given, whatever font the machine has
                s = min(it["width"] / w0, 1.35 * it["height"] / h0)
                c0 = mob.get_center()
                x = it["at"][0] + (s * w0 / 2 if it.get("anchor") == "left"
                                   else 0.0)
                ctx.translate(x - c0[0] * s, it["at"][1] - c0[1] * s)
                ctx.scale(s, s)
                for g in mob.family_members_with_points():
                    self.display_vectorized(g, ctx)

    @staticmethod
    def _paint(ctx, it):
        if it.get("fill"):
            ctx.set_source_rgba(*_rgba(it["fill"],
                                       it.get("fill_opacity", 1.0)))
            if it.get("stroke"):
                ctx.fill_preserve()
            else:
                ctx.fill()
        if it.get("stroke"):
            ctx.set_source_rgba(*_rgba(it["stroke"],
                                       it.get("stroke_opacity", 1.0)))
            ctx.set_line_width(it.get("stroke_width", 0.02))
            ctx.stroke()
        ctx.new_path()
