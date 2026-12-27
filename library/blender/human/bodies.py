"""PAM 12e. The finished bodies: arms, legs, hands, feet and clothes.

One mesh on the turning skeleton (turning.py, plain.rig), made from the
person's rest joints and the "body" part of library/blender/people/
<name>.json.  The arms and legs are smooth and bend at the elbow and the
knee.  Cloth covers the shoulders: a sleeve starts inside it, or, without
sleeves, the bare arm comes out of an armhole.  Below the belt a robe or a
tunic hangs from the hips and goes with both legs, so that it opens as he
strides and lies over his knees as he sits.

Rest space: he faces -y, x is the right of the picture, z is up, unscaled.
"""
import json
import math

import numpy as np

from . import heads, turning

SIDES = 28
DEFAULT = {
    "cloth": "#3D5A80", "trim": None, "belt": "#5A3B22", "buckle": "#C9A227",
    "sandal": "#7A5230",         # None: barefoot
    "collar": None, "strap": None,
    "sleeve": None,              # None, or how far down the arm, 0 to 2
    "hem": -2.05,                # height of the hem
    "flare": 0.10,               # how much wider the hem is than the hips
    "depth": 0.27, "chest": 0.0, "belly": 0.0, "muscle": 1.0,
    "belt_high": 0.10, "belt_big": False,
    "sash": None,                # -1, 0 or 1: a sash, and where its knot is
    "cape": None, "clasp": "#D4AC0D", "hat": None,      # see wear.py
}


def load(name):
    """The body's description for person *name*, every key filled in."""
    raw = json.loads((heads.PEOPLE / f"{name}.json").read_text("utf8"))
    out = dict(DEFAULT)
    for k, v in (raw.get("body") or {}).items():
        if k not in DEFAULT:
            raise ValueError(f"body: unknown key {k!r}")
        out[k] = v
    return out


def grown(look, girth):
    """The look of a person as round as *girth* (PAM's, 1 as built).  Over
    1 he has a belly, as far out as PAM's tunic draws it, and a little
    more on his arms and neck; under 1 he is thin."""
    out = dict(look)
    r = float(girth) - 1.0
    if r > 0:
        out["belly"] = look["belly"] + 0.52 * r
        out["muscle"] = look["muscle"] * (1 + 0.10 * r)
    elif r < 0:
        out["depth"] = look["depth"] * (1 + 0.45 * r)
        out["muscle"] = look["muscle"] * (1 + 0.55 * r)
    return out


def _s(u):
    return turning._smooth(float(u))


class Shape:
    """Points, faces, colors and bone weights of one mesh."""

    def __init__(self):
        self.points, self.faces, self.colors, self.weights = [], [], [], []

    def tube(self, rows, weight, color, close=(True, True)):
        """A tube through rows of SIDES points each; weight(point, row)
        gives {bone: share}."""
        start, n = len(self.points), len(rows[0])
        for i, row in enumerate(rows):
            for p in row:
                self.points.append(np.asarray(p, float))
                self.weights.append(weight(p, i))
        for i in range(len(rows) - 1):
            for j in range(n):
                a, b = start + i * n + j, start + i * n + (j + 1) % n
                self.faces.append((a, b, b + n, a + n))
                self.colors.append(color)
        for end, i in zip(close, (0, len(rows) - 1)):
            if end:
                tip = len(self.points)
                self.points.append(np.mean(rows[i], axis=0))
                self.weights.append(weight(self.points[-1], i))
                for j in range(n):
                    a = start + i * n + j
                    b = start + i * n + (j + 1) % n
                    self.faces.append((tip, b, a) if i == 0 else (tip, a, b))
                    self.colors.append(color)


def _ring(center, u, v, square=2.0, n=SIDES):
    """A closed curve round *center* with half axes u and v: an ellipse,
    or squarer with *square* over 2."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    k = 2.0 / square
    return (np.asarray(center, float)
            + (np.sign(c) * np.abs(c) ** k)[:, None] * np.asarray(u, float)
            + (np.sign(s) * np.abs(s) ** k)[:, None] * np.asarray(v, float))


def _rounded(rows, end, reach, steps=(0.4, 0.8, 1.15, 1.42)):
    """Close a tube softly at its *end*, *reach* beyond it."""
    row = rows[end]
    c = row.mean(axis=0)
    extra = [c + reach * math.sin(t) + (row - c) * math.cos(t)
             for t in steps]
    return list(reversed(extra)) + rows if end == 0 else rows + extra


def _limb(rest, chain, radii, blend, depth=1.0):
    """Rows and the lower bone's share for a limb.  radii: [(place,
    radius)], place -1 at the top joint, 0 at the middle, 1 at the end."""
    a, b, c = (np.array(rest[j], float) for j in chain)
    at = [r[0] for r in radii]
    rows, low = [], []
    for u in np.linspace(at[0], at[-1], 46):
        p, q = (a, b) if u < 0 else (b, c)
        d = (q - p) / np.linalg.norm(q - p)
        o = b + d * abs(u) * np.linalg.norm(q - p) * (1 if u > 0 else -1)
        r = float(heads._curve(u, at, [x[1] for x in radii]))
        side = np.cross([0, 1, 0], d)
        side = side / np.linalg.norm(side)
        rows.append(_ring(o, side * r, np.array([0, r * depth, 0])))
        dist = u * np.linalg.norm(q - p)
        low.append(_s(0.5 + dist / (2 * blend)))
    return rows, low


def _below(radii, place):
    """The part of a limb's *radii* from *place* on."""
    r = float(heads._curve(place, [q[0] for q in radii],
                           [q[1] for q in radii]))
    return [(place, r)] + [q for q in radii if q[0] > place + .02]


def _hand(rest, axes, k):
    """Rows of a mitten and of its thumb, in the hand's rest axes: y to
    the fingertips, z ahead, thin across x."""
    M, w = axes[k + "hand"], np.array(rest[k + "wrist"], float)
    inward = 1.0 if k == "l" else -1.0          # the palm faces the thigh
    inward *= np.sign(M[0, 0]) or 1.0

    def at(x, y, z):
        return w + M @ np.array([x, y, z], float)
    palm = []
    for y, wide, thin, curl in (
            (-0.05, .062, .058, 0), (0.02, .072, .052, 0),
            (0.08, .098, .050, 0), (0.15, .108, .048, .006),
            (0.22, .102, .044, .020), (0.29, .088, .040, .044),
            (0.345, .066, .034, .070), (0.372, .034, .022, .084)):
        palm.append(_ring(at(inward * curl, y, -0.004), M[:, 0] * thin,
                          M[:, 2] * wide, 2.4))
    thumb = []
    for t, r in ((0.0, .034), (0.35, .040), (0.7, .036), (0.92, .024)):
        thumb.append(_ring(at(inward * (0.010 + 0.035 * t), 0.045 + 0.16 * t,
                              0.070 + 0.085 * t),
                           M[:, 0] * r, _unit(M @ [0, -0.5, 0.85]) * r))
    return palm, thumb


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _foot(rest, k, sole, thick=0.030):
    """Rows of a bare foot, heel to toes, on a floor *sole* under the ankle
    or on a sandal that is *thick*."""
    a = np.array(rest[k + "ankle"], float)
    out = 1.0 if k == "r" else -1.0
    rows = []
    for y, wide, top, turn in (
            (-.150, .040, .060, 0), (-.125, .078, .120, 0),
            (-.060, .092, .185, 0), (.040, .098, .200, 0),
            (.140, .108, .150, .004), (.240, .122, .105, .010),
            (.320, .122, .080, .012), (.375, .100, .066, .010),
            (.405, .055, .045, .006)):
        floor = a[2] - sole + thick
        rows.append(_ring([a[0] + out * turn, a[1] - y, floor + top / 2],
                          [wide, 0, 0], [0, 0, top / 2], 2.5))
    return rows


def _hips(rest, look):
    """Half the breadth of the trunk at the belt."""
    return rest["rhip"][0] + 0.04 + 0.19 * look["muscle"]


def _trunk_table(rest, look):
    """The trunk's half breadth and half depth at a few heights."""
    sh, neck = rest["rshoulder"], rest["neck"][2]
    waist, big = rest["rhip"][2] + look["belt_high"], look["muscle"]
    d, w = look["depth"], _hips(rest, look)
    chest, belly = look["chest"], look["belly"]
    # a belly goes forward by half of what it adds, so his back stays,
    # and it is rounder than a trunk
    q = 2.3 - 0.4 * min(1.0, belly / 0.3)
    return [  # height, half breadth, half depth, how far forward, square
        (waist - 0.10, w + belly * .1, d * 0.98 + belly * .1, belly * .1,
         2.3),
        (waist + 0.20, w - .02 + belly * .38, d * 0.95 + belly * .42,
         belly * .42, q),
        (rest["torso"][2] - .05, w + .02 + belly * .42, d + belly * .5,
         belly * .5, q),
        (sh[2] - 0.62, sh[0] - .11 + belly * .2,
         d * 1.08 + chest * .5 + belly * .32, chest * .6 + belly * .32, 2.4),
        (sh[2] - 0.36, sh[0] - .025, d * 1.12 + chest * .6 + belly * .08,
         chest * .8 + belly * .08, 2.5),
        (sh[2] - 0.14, sh[0] + .035, d * 1.04 + chest * .3, chest * .4, 2.5),
        (sh[2] + 0.05, sh[0] + .045, d * .88, 0, 2.4),
        (sh[2] + 0.14, sh[0] - .010, d * .80, 0, 2.3),
        (sh[2] + 0.22, sh[0] * .82, d * .74, 0, 2.1),
        (sh[2] + 0.31, sh[0] * .54, d * .68, 0, 2.0),
        (neck - 0.17, 0.205 * big + .05, d * .30 + .13 * big, 0, 2.0),
        (neck - 0.08, 0.172 * big + .02, .165 * big + .02, 0, 2.0)]


def _section(table, z):
    """(half breadth, half depth, how far forward, squareness) at z."""
    H = [r[0] for r in table]
    return [float(heads._curve(z, H, [r[c] for r in table]))
            for c in (1, 2, 3, 4)]


def surface(rest, look, x, z):
    """(front, back) of the trunk at (x, z): its y on either side."""
    table = _trunk_table(rest, look)
    z = min(max(z, table[0][0]), table[-1][0])
    b, e, f, q = _section(table, z)
    y = e * max(0.0, 1 - min(1.0, abs(x) / b) ** q) ** (1 / q)
    row = _chest(np.array([[x, -f - y, z]]), rest["rshoulder"],
                 look["chest"])
    return float(row[0, 1]), y - f


def _chest(row, sh, chest):
    """Two muscles on the front of a strong man's chest."""
    if chest <= 0:
        return row
    out = row.copy()
    front = np.clip(-row[:, 1] / 0.2, 0, 1)
    for x in (-1, 1):
        d = ((row[:, 0] - x * .40 * sh[0]) / .30) ** 2 \
            + ((row[:, 2] - sh[2] + .36) / .26) ** 2
        out[:, 1] -= front * .9 * chest * np.exp(-d ** 1.5)
    return out


def _legwear(rest, look):
    """How far down the leg the lining goes (-1 the hip, 0 the knee): a
    little less than the skirt."""
    hip, knee = rest["rhip"][2], rest["rknee"][2]
    return float(np.clip(-1 + (hip - look["hem"] - 0.09) / (hip - knee),
                         -.9, .35))


def trunk_weights(rest):
    """weight(point) of what is on the trunk."""
    sh = rest["rshoulder"]
    lo, hi = rest["torso"][2] - 0.40, rest["torso"][2] + 0.30

    def trunk(p, _=None):
        up = _s((p[2] - lo) / (hi - lo))
        arm = _s((abs(p[0]) - 0.35 * sh[0]) / (0.62 * sh[0])) \
            * _s((p[2] - hi) / 0.45)
        k = "r" if p[0] > 0 else "l"
        return {"pelvis-torso": 1 - up, "torso-neck": up * (1 - arm),
                f"neck-{k}shoulder": up * arm}
    return trunk


def skirt_weights(rest, look):
    """weight(point) of what hangs from the belt: with both legs."""
    waist, knee = rest["rhip"][2] + look["belt_high"], rest["rknee"][2]
    w = _hips(rest, look)

    def skirt(p, _=None):
        r = _s(0.5 + p[0] / (2.0 * w * 0.62))
        leg = _s((waist - 0.02 - p[2]) / 0.50)
        shin = _s(0.5 + (knee - p[2]) / 0.44)
        out = {"pelvis-torso": 1 - leg}
        for k, share in (("l", 1 - r), ("r", r)):
            out[f"{k}hip-{k}knee"] = leg * share * (1 - shin)
            out[f"{k}knee-{k}ankle"] = leg * share * shin
        return out
    return skirt


def skirt_section(rest, look, z):
    """(half breadth, half depth, how far forward) of the skirt at z."""
    waist, belly = rest["rhip"][2] + look["belt_high"], look["belly"]
    t = (waist - z) / max(waist - look["hem"], 1e-6)
    grow, down = look["flare"] * _s(t * 1.1), 1 - .6 * _s(t)
    return (_hips(rest, look) + 0.015 + grow + belly * .17 * down,
            look["depth"] + 0.015 + grow * .9 + belly * .19 * down,
            belly * .18 * down)


def sandal(m, rest, k, sole):
    """A sandal: a sole, a strap over the toes and one round the ankle."""
    only = {k + "foot": 1.0}
    a = np.array(rest[k + "ankle"], float)
    z = a[2] - sole
    out = .008 if k == "r" else -.008
    m.tube([_ring([a[0] + out, -.125, z + h], [.128 * r, 0, 0],
                  [0, .292 * r, 0], 2.7)
            for h, r in ((0, .97), (.008, 1), (.028, 1), (.034, .97))],
           lambda p, i: only, "sandal")
    for y, wide, high in ((-.235, .128, .108), (-.05, .105, .200)):
        band = []
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]:
            band.append(_ring(
                [a[0] + out, y + .030 * math.cos(t), z + .030 + high / 2],
                [wide + .010 + .010 * math.sin(t), 0, 0],
                [0, 0, high / 2 + .008 + .010 * math.sin(t)], 2.5))
        band.append(band[0])
        m.tube(band, lambda p, i: only, "sandal", (False, False))


def _sash(m, rest, look):
    """A sash: a broad soft band with a knot in front and two ends."""
    waist = rest["rhip"][2] + look["belt_high"]
    b, e, f = skirt_section(rest, look, waist)
    still = lambda p, i: {"pelvis-torso": 1.0}              # noqa: E731
    rows = []
    for t in np.linspace(0, 2 * math.pi, 13)[:-1]:
        fold = 0.006 * math.cos(5 * t)
        z = waist + 0.105 * math.sin(t)
        thick = 0.012 + 0.024 * math.cos(t) + fold
        rows.append(_ring([0, -f, z], [b + thick, 0, 0], [0, e + thick, 0],
                          2.3))
    rows.append(rows[0])
    m.tube(rows, still, "belt", (False, False))
    x = 0.5 * b * look["sash"]

    def front(x, z):
        b, e, f = skirt_section(rest, look, z)
        return -f - e * (1 - min(1, abs(x) / b) ** 2.3) ** (1 / 2.3)
    y = front(x, waist)
    m.tube([_ring([x, y - .035 + h, waist], [.085 * r, 0, 0],
                  [0, 0, .080 * r], 2.2)
            for h, r in ((.03, 1), (-.02, 1), (-.045, .8), (-.055, .4))],
           still, "belt")
    skirt = skirt_weights(rest, look)
    for lean, long in ((-.10, .52), (.09, .44)):
        rows = []
        for t in np.linspace(0, 1, 9):
            z, at = waist - .03 - long * t, x + lean * t
            wide = .045 + .030 * t
            rows.append(_ring([at, front(at, z) - .030, z], [wide, 0, 0],
                              [0, .012, 0], 3, 12))
        m.tube(rows, skirt, "belt")


def shape(rest, axes, look, skin_sole, girth=1.0, bare=()):
    """The body as a Shape.  axes: {bone: 3x3 rest axes}, with the hands';
    skin_sole: how far the floor is under an ankle, unscaled; girth: how
    round he is; bare: the feet ("l", "r") whose sandal is not made."""
    look = grown(look, girth)
    m = Shape()
    sh, hip = rest["rshoulder"], rest["rhip"]
    neck, waist = rest["neck"][2], hip[2] + look["belt_high"]
    big = look["muscle"]
    trunk, skirt = trunk_weights(rest), skirt_weights(rest, look)

    w = _hips(rest, look)
    d, chest, belly = look["depth"], look["chest"], look["belly"]
    table = _trunk_table(rest, look)
    H = [r[0] for r in table]

    def section(z):
        b, e, f, q = _section(table, z)
        return _ring([0, -f, z], [b, 0, 0], [0, e, 0], q)
    rows = [_chest(section(z), sh, chest) for z in
            np.linspace(H[0], H[-1], 60)]
    rows.append(rows[-1] * [.93, .93, 1] + [0, 0, -.004])
    rows.append(rows[-2] * [.88, .88, 1] + [0, 0, -.06])
    m.tube(rows, trunk, "cloth", (True, False))

    # the skirt: from the belt to the hem, with both legs
    hem = look["hem"]
    rows = []
    for z in np.linspace(waist + 0.04, hem, 44):
        t = (waist - z) / max(waist - hem, 1e-6)
        b, e, f = skirt_section(rest, look, z)
        fold = 0.012 * _s(t * 1.5)
        a = np.linspace(0, 2 * math.pi, SIDES * 2, endpoint=False)
        wave = 1 + fold * np.cos(7 * a) / 0.35
        ring = _ring([0, -f, z], [b, 0, 0], [0, e, 0], 2.3, SIDES * 2)
        rows.append(np.array([0, 0, z]) + (ring - [0, 0, z])
                    * np.stack([wave, wave, 0 * wave + 1], 1))
    # the hem turns in, so that no edge is seen from below
    last = rows[-1]
    rows.append(last * [0.96, 0.95, 1] + [0, 0, 0.02])
    rows.append(last * [0.93, 0.90, 1] + [0, 0, 0.22])
    m.tube(rows, skirt, "cloth", (True, False))
    if look["trim"]:
        band = [r * [1.012, 1.015, 1] for r in rows[-6:-2]]
        m.tube(band, skirt, "trim", (False, False))

    # the belt, and its buckle
    thick = 0.075 if look["belt_big"] else 0.055
    bw, bh = (0.20, 0.13) if look["belt_big"] else (0.065, 0.055)
    b, e, f = skirt_section(rest, look, waist)
    front = -f - (e - 0.015) - 0.045
    if look["sash"] is not None:
        _sash(m, rest, look)
    else:
        rows = []
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]:
            z = waist + thick * math.sin(t)
            rows.append(_ring([0, -f, z],
                              [b + 0.007 + 0.018 * math.cos(t), 0, 0],
                              [0, e + 0.007 + 0.018 * math.cos(t), 0], 2.3))
        rows.append(rows[0])
        m.tube(rows, lambda p, i: {"pelvis-torso": 1.0}, "belt",
               (False, False))
    if look["sash"] is None and look["buckle"]:
        m.tube([_ring([0, front + y, waist], [bw * r, 0, 0], [0, 0, bh * r],
                      2.6)
                for y, r in ((0.03, 1.0), (-0.004, 1.0), (-0.016, 0.88))],
               lambda p, i: {"pelvis-torso": 1.0}, "buckle")
    if look["belt_big"]:
        for x in (-0.30, 0.30):
            m.tube([_ring([x, front + 0.035 + y, waist], [.075 * r, 0, 0],
                          [0, 0, .085 * r], 2.4)
                    for y, r in ((0.05, 1.0), (0.0, 1.0), (-0.012, 0.85))],
                   lambda p, i: {"pelvis-torso": 1.0}, "buckle")

    # a neck that goes well into the trunk and the head, and a collar
    top = np.array(rest["head"], float)
    rows = [_ring([0, 0, z], [r, 0, 0], [0, r * .98, 0])
            for z, r in ((neck - .30, .10), (neck - .16, .150 * big),
                         (neck - .02, .152 * big), (neck + .14, .146 * big),
                         (neck + .30, .146 * big), (top[2] - .12, .15 * big))]
    m.tube(rows, lambda p, i: {"torso-neck": 1 - _s((p[2] - neck + .15) / .4),
                               "neck-head": _s((p[2] - neck + .15) / .4)},
           "skin")
    if look["collar"]:
        rows = []
        for t in np.linspace(0, 2 * math.pi, 11)[:-1]:
            z = neck - 0.075 + 0.070 * math.sin(t)
            r = 0.200 * big + 0.026 * math.cos(t) - 0.016 * math.sin(t)
            rows.append(_ring([0, 0.0, z], [r, 0, 0], [0, r * .92, 0]))
        rows.append(rows[0])
        m.tube(rows, trunk, "collar", (False, False))

    for k in ("l", "r"):
        arm = (k + "shoulder", k + "elbow", k + "wrist")
        names = [f"{arm[0]}-{arm[1]}", f"{arm[1]}-{arm[2]}"]
        radii = [(-1.0, .150 * big), (-.86, .162 * big), (-.62, .140 * big),
                 (-.40, .142 * big), (-.12, .112 * big), (0, .106 * big),
                 (.22, .118 * big), (.55, .096 * big), (.92, .070),
                 (1.0, .066)]
        if look["sleeve"]:           # no skin where cloth always covers it
            radii = _below(radii, look["sleeve"] - 1.0 - .30)
        rows, low = _limb(rest, arm, radii, 0.13)
        up = _unit(np.array(rest[arm[0]]) - np.array(rest[arm[1]]))
        rows = _rounded(rows, 0, up * .10 * big)
        low = [low[0]] * 4 + low
        m.tube(rows, lambda p, i, w=low, n=names: {n[0]: 1 - w[i],
                                                   n[1]: w[i]}, "skin")
        if look["sleeve"]:
            end = look["sleeve"] - 1.0
            radii = [(-1.0, .180), (-.7, .185), (-.3, .165), (0, .160),
                     (max(end * .6, .05), .165), (max(end, .1), .180)]
            rows, low = _limb(rest, arm, radii, 0.16)
            rows = _rounded(rows, 0, up * .13)
            low = [0.0] * 4 + low
            c = rows[-1].mean(axis=0)
            back = _unit(rows[-3].mean(axis=0) - c)
            rows += [c + (rows[-1] - c) * .90 + back * .010,
                     c + (rows[-1] - c) * .82 + back * .08]
            low += [low[-1]] * 2
            m.tube(rows, lambda p, i, w=low, n=names: {
                n[0]: 1 - w[i], n[1]: w[i]}, "cloth", (True, False))
        palm, thumb = _hand(rest, axes, k)
        for rows in (palm, thumb):
            m.tube(rows, lambda p, i, q=k: {q + "hand": 1.0}, "skin")

        leg = (k + "hip", k + "knee", k + "ankle")
        names = [f"{leg[0]}-{leg[1]}", f"{leg[1]}-{leg[2]}"]
        # (slimmer under the cloth, which hangs from the hips)
        radii = [(-1.0, .120 * big), (-.80, .140 * big), (-.52, .158 * big),
                 (-.3, .150 * big),
                 (-.06, .128 * big), (.08, .124 * big), (.32, .136 * big),
                 (.65, .100 * big), (.95, .072), (1.0, .074)]
        radii = _below(radii, _legwear(rest, look) - .22)
        rows, low = _limb(rest, leg, radii, 0.17, 1.04)
        rows = _rounded(rows, 0, np.array([0, 0, .06]))
        # down into the foot: under a small person's ankle PAM leaves more
        # room (0.12 of the film, whatever his size)
        rows.append(rows[-1] - [0, 0, 0.05 if skin_sole < .26
                                else skin_sole - .15])
        low = [low[0]] * 4 + low + [1.0]
        m.tube(rows, lambda p, i, w=low, n=names: {n[0]: 1 - w[i],
                                                   n[1]: w[i]}, "skin")
        # under the skirt, of the same cloth: nothing shows when he sits
        end = _legwear(rest, look)
        radii = [(-1.0, .150 * big), (-.80, .168 * big),
                 (-.5, .180 * big)] + ([(end, .165 * big)]
                                       if end > -.45 else [])
        radii = [r for r in radii if r[0] <= end + 1e-6] or radii[:2]
        if radii[-1][0] < end:
            radii.append((end, .178 * big))
        rows, low = _limb(rest, leg, radii, 0.17, 1.04)
        rows = _rounded(rows, 0, np.array([0, 0, .06]))
        low = [0.0] * 4 + low
        rows.append(rows[-1].mean(axis=0) + (rows[-1] - rows[-1].mean(axis=0))
                    * .80 + [0, 0, .06])
        low.append(low[-1])
        m.tube(rows, lambda p, i, w=low, n=names: {n[0]: 1 - w[i],
                                                   n[1]: w[i]}, "cloth",
               (True, False))
        shod = look["sandal"] and k not in bare
        foot = _foot(rest, k, skin_sole, 0.030 if shod else 0.0)
        only = {k + "foot": 1.0}
        m.tube(foot, lambda p, i, o=only: o, "skin")
        if shod:
            sandal(m, rest, k, skin_sole)
    return m


def palette(look, skin):
    return {"skin": (skin, 0.85), "cloth": (look["cloth"], 0.9),
            "trim": (look["trim"] or look["cloth"], 0.9),
            "belt": (look["belt"], 0.7), "buckle": (look["buckle"] or look["belt"], 0.35),
            "sandal": (look["sandal"] or skin, 0.8),
            "collar": (look["collar"] or look["cloth"], 0.9)}


def build(bpy, col, rig, rest, axes, look, skin, sole, name, material,
          girths=(1.0,), bare=()):
    """The body object on armature *rig*.  With more than one girth, each
    is a shape key: see dress."""
    return dress(bpy, col, rig,
                 [shape(rest, axes, look, sole, g, bare) for g in girths],
                 palette(look, skin), name, material)


def dress(bpy, col, rig, shapes, colors, name, material):
    """An object on armature *rig* of a Shape at each girth: the first as
    built, the others shape keys "girth 1", "girth 2", ... of it."""
    m = shapes[0]
    names = sorted(set(m.colors))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in m.points], [], m.faces)
    for part in names:
        color, rough = colors[part]
        me.materials.append(material(f"{name}.{part}", color, rough))
    me.polygons.foreach_set("material_index",
                            [names.index(c) for c in m.colors])
    me.polygons.foreach_set("use_smooth", [True] * len(m.faces))
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = rig
    if len(shapes) > 1:
        ob.shape_key_add(name="Basis")
        for i, other in enumerate(shapes[1:], 1):
            key = ob.shape_key_add(name=f"girth {i}")
            key.data.foreach_set("co", np.array(other.points, float).ravel())
    groups = {}
    for i, weights in enumerate(m.weights):
        for bone, w in weights.items():
            if w > 1e-5:
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([i], float(w), "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    return ob
