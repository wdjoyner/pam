"""PAM 12f. What the Balaam cast wears besides a tunic: a crown and caps
fitted to the head under them, a cape, and Kemuel's napkin.

Hats are made in the head's own space (heads.py) and hang on the skull, so
they go where the head goes with no gap.  Cloth is fitted to the body of
bodies.py, as round as it is, and has the body's bone weights, so it stays
on it.  Angles on the body are measured from the front, in radians, toward
the picture's left as he faces us ("l", the near side when he faces right).
"""
import math

import numpy as np

from . import bodies, heads

HATS = ("crown", "cap")
CROWN = {"gold": "#E0B030", "jewel": "#B03A2E"}
CROWN_AT = 0.40                  # its lower edge on the head: over the brows
CROWN_MOVE = 4                   # trace frames a crown takes to move
# where the crown sits in PAM's states of a hat, in head space: (forward,
# up, pitch forward, roll, as many times as wide)
CROWN_POSES = {"worn": (0, 0, 0, 0, 1.0),
               "crooked": (.05, -.06, 7, 15, 1.03),
               "over_eyes": (.05, -.50, 3, 0, 1.10)}


# ── hats ─────────────────────────────────────────────────────────────────

def _head_ring(look, z, high):
    """Half breadth, half depth and middle (y) of the head, hair and all,
    between z and z + high."""
    m = heads.shape(look)
    ids = sorted({i for f, c in zip(m.faces, m.colors)
                  if c in ("skin", "hair") for i in f})
    P = np.array([m.points[i] for i in ids])
    P = P[(P[:, 2] > z) & (P[:, 2] < z + high)]
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    return np.abs(P[:, 0]).max(), (y1 - y0) / 2, (y1 + y0) / 2


def crown(look):
    """(points, faces, colors) of a crown in head space: a gold band that
    widens upward, eight points with a ball on each, and jewels."""
    a, b, y = _head_ring(look, CROWN_AT, 0.16)
    a, b = a + .03, b + .03
    m = bodies.Shape()
    n, peaks = 96, 8

    def row(h, out, tooth):
        rows = []
        for i in range(n):
            t = 2 * math.pi * i / n
            up = abs(((t * peaks / (2 * math.pi)) % 1.0) - .5) * 2
            z = CROWN_AT + h + tooth * up ** 1.2
            k = 1 + .16 * (z - CROWN_AT) + 0.0
            rows.append([(a * k + out) * math.sin(t),
                         y - (b * k + out) * math.cos(t), z])
        return np.array(rows)
    m.tube([row(0, 0, 0), row(0, .045, 0), row(.10, .045, 0),
            row(.20, .045, 0), row(.30, .045, .34), row(.30, 0, .34),
            row(.20, 0, 0), row(.10, 0, 0), row(0, 0, 0)],
           lambda p, i: {}, "gold", (False, False))
    for h in (.02, .20):                              # two raised rims
        m.tube([row(h + .022 * math.sin(t), .052 + .022 * math.cos(t), 0)
                for t in np.linspace(0, 2 * math.pi, 9)],
               lambda p, i: {}, "gold", (False, False))

    def ball(c, r, color):
        m.tube([bodies._ring(c + [0, 0, r * math.cos(t)],
                             [r * math.sin(t), 0, 0], [0, r * math.sin(t), 0],
                             n=12)
                for t in np.linspace(math.pi - .2, .2, 8)],
               lambda p, i: {}, color)
    for i in range(peaks):
        t = 2 * math.pi * i / peaks
        k = 1 + .16 * .64
        ball(np.array([(a * k + .022) * math.sin(t),
                       y - (b * k + .022) * math.cos(t), CROWN_AT + .66]),
             .055, "gold")
        t += math.pi / peaks
        ball(np.array([(a * 1.02 + .035) * math.sin(t),
                       y - (b * 1.02 + .035) * math.cos(t), CROWN_AT + .11]),
             .055, "jewel")
    return m


def crown_pose(points, state):
    """The points of a crown moved as it is in *state*."""
    ahead, up, pitch, roll, wide = CROWN_POSES[state]
    P = np.asarray(points, float)
    c = np.array([0, P[:, 1].mean(), CROWN_AT])
    p, r = math.radians(pitch), math.radians(roll)
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)],
                   [0, math.sin(p), math.cos(p)]])
    Ry = np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0],
                   [-math.sin(r), 0, math.cos(r)]])
    return (P - c) * [wide, wide, 1] @ (Ry @ Rx).T + c + [0, -ahead, up]


def cap(look):
    """A guard's round cap with a peak in front, over his hair."""
    S = heads.Skull(look)
    thick = (look["hair"] or {}).get("thick", 0.0) + .035
    m, n = bodies.Shape(), 64
    phi = np.linspace(0, 360, n, endpoint=False)
    front = np.cos(np.radians(phi))
    rim = 80 - 14 * front                       # lower behind

    def row(u, off):
        P, N = S.at(rim * u, phi)
        return P + N * off
    rows = [row(u, thick) for u in np.linspace(.03, 1, 18)]
    edge = rows[-1]
    rows += [row(1.02, thick - .015), row(1.0, thick - .05),
             row(.9, thick - .05)]
    m.tube(rows[::-1], lambda p, i: {}, "cap", (False, True))
    # a band round it
    m.tube([row(.965 + .035 * math.sin(t), thick + .012 + .014 * math.cos(t))
            for t in np.linspace(0, 2 * math.pi, 9)],
           lambda p, i: {}, "band", (False, False))
    # the peak: from the front third of the rim, out and a little down
    k = np.argsort((phi + 180) % 360)
    arc = [i for i in k if front[i] > math.cos(math.radians(62))]
    sheet = []
    for t in np.linspace(0, 1, 7):
        line = []
        for i in arc:
            s = math.sin(math.radians(phi[i])) / math.sin(math.radians(62))
            reach = .46 * math.sqrt(max(0, 1 - s * s)) * t
            line.append(edge[i] + [0, .03 - reach, -.10 * t * t
                                   - .06 * s * s])
        sheet.append(np.array(line))
    top, low = [r + [0, 0, .016] for r in sheet], [r - [0, 0, .016]
                                                   for r in sheet]
    m.tube([np.concatenate([a, b[::-1]]) for a, b in zip(top, low)],
           lambda p, i: {}, "cap")
    knob = np.array([0, 0, 1.0 + thick])
    m.tube([bodies._ring(knob + [0, 0, .05 * math.cos(t)],
                         [.07 * math.sin(t), 0, 0], [0, .07 * math.sin(t), 0],
                         n=12) for t in np.linspace(math.pi - .2, .2, 6)],
           lambda p, i: {}, "cap")
    return m


def hat(bpy, col, rig, rest, look, kind, color, name, material):
    """A hat's object on the skull bone; a crown has shape keys for its
    states."""
    m = crown(look) if kind == "crown" else cap(look)
    at, size = np.array(rest["head"], float), look["size"]
    for i in range(len(m.points)):
        m.weights[i] = {"skull": 1.0}
    own = np.array(m.points)
    m.points = list(own * size + at)
    colors = {"gold": (color or CROWN["gold"], .30),
              "jewel": (CROWN["jewel"], .2), "cap": (color, .9),
              "band": (heads._shade(color or "#922B21", .72), .9)}
    ob = bodies.dress(bpy, col, rig, [m], colors, name, material)
    if kind == "crown":
        ob.shape_key_add(name="Basis")
        for state in CROWN_POSES:
            if state != "worn":
                key = ob.shape_key_add(name=state)
                key.data.foreach_set("co", (crown_pose(own, state) * size
                                            + at).ravel())
    return ob


def crown_values(T, prop, frames, fps):
    """{state: how much of it on every frame} of the crown *prop*."""
    fps_t = float(T.get("fps", 15))
    rows = next((s["states"] for s in T.get("prop_states") or ()
                 if s["name"] == prop), [[0, "worn"]])
    out = {k: np.zeros(len(frames)) for k in CROWN_POSES}
    f = (frames - 1) * fps_t / fps
    for i, (f0, state) in enumerate(rows):
        u = np.ones(len(f)) if i == 0 else \
            heads._smooth((f - f0) / CROWN_MOVE)
        for k in out:
            out[k] = out[k] * (1 - u)
        out[state if state in out else "worn"] += u
    del out["worn"]
    return out


# ── cloth on the body ────────────────────────────────────────────────────

def section(rest, look, z):
    """(half breadth, half depth, how far forward, squareness) of him
    dressed, at height z: the trunk, or the skirt under the belt."""
    waist = rest["rhip"][2] + look["belt_high"]
    up = bodies._section(bodies._trunk_table(rest, look),
                         max(z, waist - .1))
    if z >= waist + .16:
        return up
    down = list(bodies.skirt_section(rest, look, z)) + [2.3]
    if z <= waist - .02:
        return down
    k = bodies._s((z - waist + .02) / .18)
    return [k * a + (1 - k) * b for a, b in zip(up, down)]


def _around(rest, look, z, angle, off):
    """The point at *angle* round him at height z, *off* outside him."""
    b, e, f, q = section(rest, look, z)
    k = 2.0 / q
    s, c = math.sin(angle), math.cos(angle)
    return np.array([
        -(b + off) * math.copysign(abs(s) ** k, s),
        -f - (e + off) * math.copysign(abs(c) ** k, c), z])


class Wrap:
    """Cloth laid on him: at(u, v, off) is the point *u* across (to the
    right as one looks at it) and *v* down from the middle of its top, at
    *angle* and height *top*."""

    def __init__(self, rest, look, angle, top):
        self.rest, self.look, self.angle, self.top = rest, look, angle, top
        self.rows = {}

    def _row(self, z):
        key = round(z, 4)
        if key not in self.rows:
            a = np.linspace(self.angle - 2.2, self.angle + 2.2, 221)
            P = np.array([_around(self.rest, self.look, z, t, 0) for t in a])
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(
                np.diff(P, axis=0), axis=1))])
            self.rows[key] = a, d - np.interp(self.angle, a, d)
        return self.rows[key]

    def at(self, u, v, off):
        z = self.top - v
        a, d = self._row(z)
        return _around(self.rest, self.look, z,
                       float(np.interp(-u, d, a)), off)


def _hemmed(line, at):
    """Rows of a cloth's two sides, line(v, 1) outside and line(v, 0)
    inside, that meet at its upper and lower edges."""
    rows = [np.array(list(line(v, 1)) + list(line(v, 0))[::-1]) for v in at]
    ends = [np.array(list(line(v, .5)) + list(line(v, .5))[::-1])
            for v in (at[0], at[-1])]
    return [ends[0]] + rows + [ends[1]]


def sheet(m, wrap, wide, high, color, weight, off=.03, thick=.022,
          narrow=0.0, sag=0.0, wave=0.0):
    """A cloth of *wide* by *high* on *wrap*, with a thickness: narrower at
    the foot by *narrow*, its middle lower by *sag*, in soft folds."""
    nu, nv = 21, 13

    def line(v, lift):
        w = wide * (1 - narrow * v) / 2
        return [wrap.at(w * u, high * v + sag * (1 - u * u) * v, off + lift
                        + wave * v * math.cos(3.1 * math.pi * u))
                for u in np.linspace(-1, 1, nu)]
    m.tube(_hemmed(lambda v, k: line(v, thick * k), np.linspace(0, 1, nv)),
           weight, color, (False, False))


def napkin(rest, look, place, girth):
    """Kemuel's napkin as a Shape: "sash" (it hangs out of the sash),
    "neck" (tied on, as a bib) or "seam" (over the split of his tunic).
    Its word is made by print_on, on the same Wrap: (shape, wrap, height
    of the word's middle)."""
    look = bodies.grown(look, girth)
    m, waist = bodies.Shape(), rest["rhip"][2] + look["belt_high"]
    if place == "sash":
        wrap = Wrap(rest, look, .75, waist + .07)
        sheet(m, wrap, .52, .66, "napkin", bodies.skirt_weights(rest, look),
              .045, narrow=-.25, wave=.018)
        return m, wrap, None
    trunk = bodies.trunk_weights(rest)
    if place == "neck":
        neck = rest["neck"][2]
        wrap = Wrap(rest, look, .42, neck - .34)
        sheet(m, wrap, 1.0, .90, "napkin", trunk, .035, sag=.06, wave=.008)
        # tied round the neck
        rows = []
        big = look["muscle"]
        for t in np.linspace(0, 2 * math.pi, 9):
            z = neck - .10 + .05 * math.sin(t)
            r = .215 * big + .020 * math.cos(t) - .03 * math.sin(t)
            ring = bodies._ring([0, 0, 0], [r, 0, 0], [0, r * .92, 0])
            ring[:, 2] = z - .16 * np.clip(-ring[:, 1] / r, 0, 1)
            ring[:, 1] -= .10 * np.clip(-ring[:, 1] / r, 0, 1)
            rows.append(ring)
        m.tube(rows, trunk, "napkin", (False, False))
        return m, wrap, .46
    wrap = Wrap(rest, look, SEAM_AT, .60 + .45)
    sheet(m, wrap, 1.0, .90, "napkin", trunk, .022, wave=.004)
    return m, wrap, .45


SEAM_AT = 1.05                   # where a tunic splits, round the belly


def seam(rest, look, girth):
    """The split in a tunic: a gap with skin in it and frayed edges."""
    look = bodies.grown(look, girth)
    m, trunk = bodies.Shape(), bodies.trunk_weights(rest)
    wrap = Wrap(rest, look, SEAM_AT, .95)
    r = np.random.RandomState(5)
    for color, wide, long, off, ragged in (
            ("fray", .150, .86, .010, .014), ("skin", .105, .76, .016, .008)):
        rows = []
        rough = r.uniform(-1, 1, (2, 25)) * ragged
        for i, v in enumerate(np.linspace(0, 1, 25)):
            w = wide * math.sin(math.pi * min(max(v, .02), .98)) ** .8
            y = (.86 - long) / 2 + long * v
            across = np.linspace(-w - rough[0, i], w + rough[1, i], 7)
            rows.append(np.array([wrap.at(u, y, off) for u in across]
                                 + [wrap.at(u, y, off - .02)
                                    for u in across[::-1]]))
        m.tube(rows, trunk, color, (False, False))
    return m


def napkins(bpy, col, rig, rest, look, place, girths, name, material):
    """The object of Kemuel's napkin in *place*, its word printed on it
    where it lies open, at each girth."""
    letters, shapes = None, []
    for g in girths:
        m, wrap, middle = napkin(rest, look, place, g)
        if middle is not None:
            letters = letters or word(bpy, "NAPKIN", .72)
            print_on(m, wrap, middle, letters,
                     .070 if place == "neck" else .052,
                     bodies.trunk_weights(rest))
        shapes.append(m)
    return bodies.dress(bpy, col, rig, shapes,
                        {"napkin": ("#F4F1E8", .9),
                         "print": ("#1F3A6E", .9)}, name, material)


def word(bpy, text, wide):
    """(points (u, v), faces) of a word *wide* across, its middle at 0,
    v down."""
    cu = bpy.data.curves.new("word", "FONT")
    cu.body, cu.resolution_u = text, 3
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.offset = 0.012                                       # bold
    ob = bpy.data.objects.new("word", cu)
    me = ob.to_mesh()
    P = np.array([v.co[:2] for v in me.vertices])
    F = [tuple(f.vertices) for f in me.polygons]
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    P = P - (P.max(0) + P.min(0)) / 2
    return P * [1, -1] * wide / np.ptp(P[:, 0]), F


def print_on(m, wrap, middle, letters, off, weight):
    """Print a word on the cloth of *wrap*."""
    P, F = letters
    start = len(m.points)
    for u, v in P:
        p = wrap.at(u, middle + v, off)
        m.points.append(p)
        m.weights.append(weight(p))
    for f in F:
        m.faces.append(tuple(start + i for i in f))
        m.colors.append("print")


# ── the cape ─────────────────────────────────────────────────────────────

def cape(rest, look, girth=1.0, blown=0.0, wave=0.0):
    """A cape from his shoulders to his calves, behind him.  *blown*: how
    far the air takes it back as he walks; *wave*: a wave in it."""
    look = bodies.grown(look, girth)
    sh = rest["rshoulder"][2]
    top, foot = sh + .27, rest["rankle"][2] + .62
    m, nu = bodies.Shape(), 41
    trunk, skirt = bodies.trunk_weights(rest), bodies.skirt_weights(rest,
                                                                    look)
    waist = rest["rhip"][2] + look["belt_high"]

    def row(t, off):
        z = top + (foot - top) * t
        down = bodies._s((sh - z) / 1.1)
        half = 1.75 - .85 * bodies._s(t * 6)    # over the shoulders, then
        out = []                                # behind the arms
        for i, u in enumerate(np.linspace(-1, 1, nu)):
            a = math.pi + half * u
            p = _around(rest, look, z, a, .045 + off + .06 * down)
            fold = .035 * down * math.cos(5 * math.pi * u)
            back = .16 * down + .30 * t * t + fold \
                + blown * (.95 * t ** 1.6 + wave * .16 * t
                           * math.sin(2.2 * math.pi * t))
            wide = 1 + .30 * t * t
            out.append(p * [wide, 1, 1] + [0, back, blown * .28 * t * t])
        return out

    def weight(p, i):
        z = p[2]
        if z >= waist:
            return trunk(p)
        # it hangs from the shoulders: the legs move it only a little
        w, k = skirt(p), .35
        return {b: v * k + (1 - k if b == "pelvis-torso" else 0)
                for b, v in w.items()}
    m.tube(_hemmed(lambda t, k: row(t, .03 * k), np.linspace(0, 1, 34)),
           weight, "cape", (False, False))
    # a gold cord across the chest, from one shoulder to the other
    ends = [_around(rest, look, sh + .10, a, .05) for a in (1.2, -1.2)]
    cord = []
    for t in np.linspace(0, 1, 25):
        z = sh + .10 - .16 * math.sin(math.pi * t)
        p = _around(rest, look, z, 1.2 - 2.4 * t, .030)
        cord.append(p)
    cord = np.array(cord)
    rows = []
    for i, p in enumerate(cord):
        d = cord[min(i + 1, 24)] - cord[max(i - 1, 0)]
        d = d / np.linalg.norm(d)
        o = np.cross(d, [0, 0, 1.0])
        o = o / np.linalg.norm(o)
        rows.append(bodies._ring(p, o * .024, np.cross(d, o) * .024, n=10))
    m.tube(rows, lambda p, i: trunk(p), "clasp")
    for p in ends:
        m.tube([bodies._ring(p + [0, y, 0], [.07 * r, 0, 0], [0, 0, .07 * r],
                             n=16)
                for y, r in ((.04, 1), (-.01, 1), (-.03, .6))],
               lambda q, i: trunk(q), "clasp")
    return m


def cape_values(X, joints, S, yaw, fps):
    """(how far it is blown, its wave) on every frame: from how fast he
    walks the way he faces."""
    x = X[:, joints.index("neck")][:, 0]
    v = np.gradient(x) * fps / S * np.sin(np.radians(yaw))
    n = int(fps * .5) | 1
    w = np.hanning(n + 2)[1:-1]
    v = np.convolve(np.pad(v, n // 2, mode="edge"), w / w.sum(), "valid")
    blown = np.clip(v / 3.2, 0, 1)
    return blown, np.sin(2 * math.pi * 1.6 * np.arange(len(v)) / fps)
