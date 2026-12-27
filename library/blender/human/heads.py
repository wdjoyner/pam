"""PAM 12d. The heads of the finished people, one builder for everybody.

A head is one mesh, seen well from any side: a skull with ears and a nose,
modeled eyes with lids that shut, a mouth that opens, brows, and hair and a
beard that are fitted to the skull.  library/blender/people/<name>.json
says how a person looks.  Shape keys: "open" (the mouth); "blink" and
"half" (the lids; "half" keeps them outside the eye on the way); "left_a",
"left_b", "right_a", "right_b" (the eyes look to the left or the right of
the picture, half way and all the way: see gaze_keys).

Head space: he faces -y, x is the right of the picture when he faces the
camera, z is up, and the skull is 1 high from its center.  build() scales
it.  Directions on the skull are (theta, phi) in degrees: theta from the
top, phi from the front, toward +x.
"""
import json
import math
from pathlib import Path

import numpy as np

PEOPLE = Path(__file__).resolve().parents[1] / "people"
EYE = (0.285, 0.10)              # an eye's place, across and up
EYE_R = 0.165
MOUTH_Z = -0.47
SKIN_SHADE = 0.72
LOOK = 26.0                      # degrees: as far as the eyes turn
LOOKS = {"left_a": -LOOK / 2, "left_b": -LOOK,
         "right_a": LOOK / 2, "right_b": LOOK}
KEYS = ("open", "blink", "half") + tuple(LOOKS)

DEFAULT = {
    "size": 0.54, "skin": "#B07D48", "width": 0.80, "depth": 0.88,
    "jaw": 0.16, "chin": 0.0,
    "nose": 1.0, "iris": "#5A3418", "lip": "#8A4A34",
    "hair": None, "beard": None, "brow": None,
}
HAIR = {"color": "#2E2018", "thick": 0.085, "front": 43, "temple": 60,
        "side": 96, "nape": 122, "locks": 0.012, "part": 0.0, "curls": 0.0,
        "quiff": 0.0, "fade": 0.0}
BEARD = {"color": "#2E2018", "thick": 0.085, "long": 0.0, "point": 1.0,
         "cheek": 92, "locks": 0.010, "mustache": 1.0}
BROW = {"color": None, "thick": 0.034, "tilt": 0.0, "high": 0.0}


def load(name):
    """The look of person *name*, every key filled in."""
    raw = json.loads((PEOPLE / f"{name}.json").read_text(encoding="utf8"))
    return complete(raw["head"])


def complete(head):
    """A head's description with the defaults under it.  Raises for a key
    that does not exist."""
    out = dict(DEFAULT)
    for k, v in head.items():
        if k not in DEFAULT:
            raise ValueError(f"head: unknown key {k!r}")
        out[k] = v
    for part, base in (("hair", HAIR), ("beard", BEARD), ("brow", BROW)):
        given = out[part]
        if given is None and part != "brow":
            continue
        for k in given or ():
            if k not in base:
                raise ValueError(f"head: unknown key {part}.{k!r}")
        out[part] = dict(base, **(given or {}))
    if out["brow"]["color"] is None:
        src = out["hair"] or out["beard"] or HAIR
        out["brow"]["color"] = src["color"]
    return out


def _smooth(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _curve(x, xs, ys):
    """A smooth line through the points (xs, ys), flat at each."""
    x = np.asarray(x, float)
    k = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2)
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    return ys[k] + (ys[k + 1] - ys[k]) * _smooth(
        (x - xs[k]) / (xs[k + 1] - xs[k]))


class Skull:
    """The skin's shape: an egg with a jaw."""

    def __init__(self, look):
        self.a, self.b, self.jaw = look["width"], look["depth"], look["jaw"]
        self.chin = look["chin"]

    def _breadth(self, z):
        """How broad the skull is at height z, over an egg's: the jaw
        narrows it, a square chin fills it out again."""
        return 1 - self.jaw * _smooth(-z) \
            + self.chin * _smooth(-z / 0.8) * _smooth((1.02 + z) / 0.35)

    def _shape(self, d):
        x, y, z = d[..., 0], d[..., 1], d[..., 2]
        low = _smooth(-z)
        back = _smooth((y + 0.1) / 0.9)
        return np.stack([
            self.a * x * self._breadth(z),
            self.b * y * (1 - 0.10 * low - 0.10 * low * back)
            - 0.05 * low, z], -1)

    def at(self, theta, phi):
        """(points, outward normals) at directions in degrees."""
        t, p = np.radians(theta), np.radians(phi)
        t, p = np.broadcast_arrays(t, p)
        d = np.stack([np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p),
                      np.cos(t)], -1)
        P = self._shape(d)
        n = P / np.array([self.a ** 2, self.b ** 2, 1.0])
        return P, n / np.linalg.norm(n, axis=-1, keepdims=True)

    def front(self, x, z):
        """(points, normals) of the face at (x, z) of the picture."""
        x, z = np.broadcast_arrays(np.asarray(x, float),
                                   np.asarray(z, float))
        zz = np.clip(z, -0.999, 0.999)
        s = np.clip(x / (self.a * self._breadth(zz)), -0.999, 0.999)
        r = np.sqrt(np.maximum(1 - zz ** 2 - s ** 2, 1e-6))
        d = np.stack([s, -r, zz], -1)
        P = self._shape(d)
        n = P / np.array([self.a ** 2, self.b ** 2, 1.0])
        return P, n / np.linalg.norm(n, axis=-1, keepdims=True)


class Mesh:
    """Pieces of one mesh, each point with its place in the shape keys."""

    def __init__(self):
        self.points, self.faces, self.colors = [], [], []
        self.keys = {k: {} for k in KEYS}

    def grid(self, P, color, wrap=False, ends=(None, None), **keys):
        """A grid of points (rows, columns, 3); *wrap* joins the last
        column to the first; ends: a point that closes the first and the
        last row.  keys: the same grid in a shape key."""
        rows, cols = P.shape[:2]
        start = len(self.points)
        self.points += list(P.reshape(-1, 3))
        for name, Q in keys.items():
            for i, q in enumerate(Q.reshape(-1, 3)):
                self.keys[name][start + i] = q
        span = cols if wrap else cols - 1
        for i in range(rows - 1):
            for j in range(span):
                a, b = start + i * cols + j, start + i * cols + (j + 1) % cols
                self.faces.append((a, a + cols, b + cols, b))
                self.colors.append(color)
        for end, row in zip(ends, (0, rows - 1)):
            if end is None:
                continue
            tip = len(self.points)
            self.points.append(np.asarray(end, float))
            for j in range(span):
                a = start + row * cols + j
                b = start + row * cols + (j + 1) % cols
                self.faces.append((tip, a, b) if row == 0 else (tip, b, a))
                self.colors.append(color)

    def ball(self, center, radii, color, turn=None, n=20):
        t = np.linspace(0, math.pi, n)[1:-1, None]
        p = np.linspace(0, 2 * math.pi, 2 * n, endpoint=False)[None]
        P = np.stack(np.broadcast_arrays(np.sin(t) * np.cos(p),
                                         np.sin(t) * np.sin(p), np.cos(t)),
                     -1) * radii
        tips = np.array([[0, 0, radii[2]], [0, 0, -radii[2]]], float)
        if turn is not None:
            P, tips = P @ turn.T, tips @ turn.T
        self.grid(P + center, color, True, tuple(tips + center))

    def tube(self, line, across, out, thick, wide, color, taper=0.35, n=14,
             **lines):
        """A soft strip along *line* (k, 3), *wide* along across and
        *thick* along out, narrowing to its ends."""
        k = len(line)
        u = np.linspace(-1, 1, k)
        w = (1 - np.abs(u) ** 3) ** 0.5 * (1 - taper) + taper
        w = w * np.sqrt(np.clip(1 - np.abs(u) ** 12, 0, 1)) + 1e-3
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)

        def around(at):
            return (at[:, None] + (w * wide)[:, None, None]
                    * np.cos(a)[None, :, None] * across[:, None]
                    + (w * thick)[:, None, None]
                    * np.sin(a)[None, :, None] * out[:, None])
        self.grid(around(line), color, True, (line[0], line[-1]),
                  **{key: around(at) for key, at in lines.items()})


def jaw_drop(P):
    """How the lower face follows a wide open mouth."""
    P = np.asarray(P, float)
    w = _smooth((MOUTH_Z + 0.06 - P[..., 2]) / 0.30) \
        * _smooth((0.35 - P[..., 1]) / 0.6)
    out = P.copy()
    out[..., 2] -= 0.075 * w
    out[..., 1] += 0.02 * w
    return out


def _strands(t, phi, k, seed):
    """Shallow combed locks: 0 to 1 over the hair, along its fall."""
    r = np.random.RandomState(seed)
    out = np.zeros(np.broadcast(t, phi).shape)
    for f, w in ((k, 0.5), (k * 1.7, 0.3), (k * 2.9, 0.2)):
        out = out + w * (0.5 + 0.5 * np.sin(
            np.radians(phi) * round(f) + 1.2 * np.sin(3 * t + r.rand() * 6)
            + r.rand() * 6))
    return out


def skin(m, S, look):
    t = np.linspace(0, 180, 72)[1:-1, None]
    p = np.linspace(0, 360, 96, endpoint=False)[None]
    P, _ = S.at(t, p)
    top, _ = S.at(0.0, 0.0)
    low, _ = S.at(180.0, 0.0)
    m.grid(P[:, ::-1], "skin", True, (top, low), open=jaw_drop(P[:, ::-1]))
    # the nose: a bridge, a round tip and its wings
    k = look["nose"]
    at, _ = S.front(0.0, -0.13)
    m.ball(at + [0, -0.075 * k, 0], np.array([.115, .125, .110]) * k, "skin")
    up, _ = S.front(0.0, 0.03)
    lean = math.radians(14)
    turn = np.array([[1, 0, 0], [0, math.cos(lean), math.sin(lean)],
                     [0, -math.sin(lean), math.cos(lean)]])
    m.ball(up + [0, -0.012, -0.02], np.array([.068, .085, .185]) * k, "skin",
           turn)
    for s in (-1, 1):
        m.ball(at + [s * 0.085 * k, -0.03 * k, -0.02 * k],
               np.array([.062, .075, .062]) * k, "skin")
    for s in (-1, 1):                                       # the ears
        at, n = S.at(95.0, s * 96.0)
        a = math.radians(18) * s
        turn = np.array([[math.cos(a), -math.sin(a), 0],
                         [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        m.ball(at + n * 0.035, (.062, .115, .175), "skin", turn)
        m.ball(at + n * 0.080 + [0, -0.012, 0.005], (.028, .066, .115),
               "shade", turn)


def eyes(m, S):
    for s in (-1, 1):
        x, z = s * EYE[0], EYE[1]
        at, _ = S.front(x, z)
        c = at + [0, EYE_R * 0.62, 0]
        m.ball(c, (EYE_R,) * 3, "white", n=28)
        # iris, pupil and a light in it: caps of slightly larger balls,
        # looking a little inward
        inward = -s * 5.0
        for angle, r, color, off in ((33, 1.014, "iris", (0, 0)),
                                     (17, 1.026, "pupil", (0, 0)),
                                     (6.5, 1.036, "white", (-13, 14))):
            _add_cap(m, c, inward, EYE_R * r, angle, off, color)
        for lid, (edge, shut, half) in (("up", (28, -24, 6)),
                                        ("low", (-34, -28, -31))):
            keys = {"blink": shut, "half": half}
            m.grid(_lid(c, s, lid, edge), "skin",
                   **{k: _lid(c, s, lid, e) for k, e in keys.items()})


def _add_cap(m, c, turn, r, angle, off, color, n=20):
    """A cap of a ball round *c*, *off* degrees from where the eye looks:
    *turn* degrees to the right of straight ahead, and more in the looks."""
    t = np.radians(np.linspace(0, angle, 7))[1:, None, None]
    p = np.linspace(0, 2 * math.pi, 2 * n, endpoint=False)[None, :, None]
    b = math.radians(off[1])

    def cap(way):
        a = math.radians(way + off[0])
        axis = np.array([math.sin(a) * math.cos(b),
                         -math.cos(a) * math.cos(b), math.sin(b)])
        u = np.array([math.cos(a), math.sin(a), 0.0])
        v = np.cross(u, axis)
        return (c + r * (np.cos(t) * axis + np.sin(t) * (
            np.cos(p) * u + np.sin(p) * v)), c + r * axis)
    P, tip = cap(turn)
    looks = {k: cap(turn + way) for k, way in LOOKS.items()}
    m.grid(P, color, True, (tip, None), **{k: q for k, (q, _) in
                                           looks.items()})
    for k, (_, q) in looks.items():
        m.keys[k][len(m.points) - 1] = q


def gaze_keys(degrees):
    """{shape key: value} for eyes turned *degrees* to the right of the
    picture (his own axes), at most LOOK.  Two keys a side, so that on the
    way the iris stays on the ball."""
    g = max(-1.0, min(1.0, degrees / LOOK))
    out = dict.fromkeys(LOOKS, 0.0)
    side, g = ("right", g) if g >= 0 else ("left", -g)
    out[side + "_a"] = 2 * g if g <= 0.5 else 2 - 2 * g
    out[side + "_b"] = max(0.0, 2 * g - 1)
    return out


def _lid(c, s, which, edge):
    """A lid: part of a ball round the eye, from inside the skull to its
    edge, *edge* degrees above the middle of the eye."""
    back = 118 if which == "up" else -118
    r = EYE_R * (1.10 if which == "up" else 1.075)
    e = np.linspace(back, edge, 18)
    e = np.concatenate([e, [edge, edge]])
    rr = np.concatenate([np.full(18, r), [r * 0.985, EYE_R * 0.99]])
    e, rr = np.radians(e)[:, None], rr[:, None]
    w = np.radians(np.linspace(-90, 90, 29))[None]
    # great circles through the two corners of the eye
    P = np.stack(np.broadcast_arrays(
        rr * np.sin(w), -rr * np.cos(w) * np.cos(e),
        rr * np.cos(w) * np.sin(e) + 0 * rr), -1)
    tilt = math.radians(4) * s
    turn = np.array([[math.cos(tilt), 0, math.sin(tilt)], [0, 1, 0],
                     [-math.sin(tilt), 0, math.cos(tilt)]])
    P = P @ turn.T + c
    return P if which == "up" else P[:, ::-1]


def brows(m, S, brow):
    for s in (-1, 1):
        u = np.linspace(-1, 1, 21)
        x = s * (EYE[0] + 0.01 + 0.165 * u)
        z = EYE[1] + 0.245 + brow["high"] - 0.045 * u ** 2 \
            - brow["tilt"] * u
        P, n = S.front(x, z)
        m.tube(P + n * 0.018, np.tile([0, 0, 1.0], (21, 1)), n,
               brow["thick"], brow["thick"] * 1.15, "brow", 0.4)


def _mouth(S, wide, high, drop, lift, u, v):
    """Points of the mouth at (u, v) in the unit disc."""
    x = wide * u
    z = MOUTH_Z - drop + high * v + 0.018 * u ** 2
    P, n = S.front(x, z)
    return P + n * lift, n


def mouth(m, S):
    wide = 0.185
    shut, wide_open = (wide, 0.012, 0.0), (wide * 0.92, 0.105, 0.055)
    r = np.linspace(0, 1, 8)[1:, None]
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)[None]
    u, v = r * np.cos(a), r * np.sin(a)
    lift = 0.016
    inside = [_mouth(S, *k, lift, u[:, ::-1], v[:, ::-1])[0]
              for k in (shut, wide_open)]
    mid = [_mouth(S, *k, lift, 0.0, 0.0)[0] for k in (shut, wide_open)]
    m.grid(inside[0], "mouth", True, (mid[0], None), open=inside[1])
    m.keys["open"][len(m.points) - 1] = mid[1]
    # lips: a soft ring round it
    b = np.linspace(0, 2 * math.pi, 10, endpoint=False)[None, :, None]
    ring = []
    for k in (shut, wide_open):
        P, n = _mouth(S, *k, lift, np.cos(a[0]), np.sin(a[0]))
        out = np.stack([np.cos(a[0]), 0 * a[0], np.sin(a[0])], -1)
        fat = (0.020 + 0.014 * np.abs(np.sin(a[0])))[:, None, None]
        ring.append(P[:, None] + fat * np.cos(b) * out[:, None]
                    + fat * 0.8 * np.sin(b) * n[:, None])
    ring = [np.concatenate([q, q[:1]]) for q in ring]
    m.grid(ring[0], "lip", True, open=ring[1])


def hair(m, S, h, seed=1):
    """From one crown down to a hairline that goes round the head: over
    the brow, down before the ear, and behind it to the nape."""
    phi = np.linspace(-180, 180, 220, endpoint=False)
    line = _curve(np.abs(phi), [0, 38, 66, 82, 92, 108, 128, 180],
                  [h["front"], h["front"] + 3, h["temple"], h["side"] - 6,
                   h["side"], h["side"] - 8, h["nape"] - 6, h["nape"]])
    t = np.concatenate([np.linspace(0, 1, 60)[1:], [1.0, 0.985]])
    full = np.concatenate([
        np.sqrt(np.clip(1 - np.clip((np.linspace(0, 1, 60)[1:] - 0.86)
                                    / 0.14, 0, 1) ** 2.2, 0, 1)) * 0.86
        + 0.14, [0.0, -0.4]])
    T, F = t[:, None], phi[None]
    P, n = S.at(T * line, F)
    high = h["thick"] * full[:, None] * (
        1 + 0.25 * np.clip(np.cos(np.radians(T * line)), 0, 1))
    high = high * (1 + h["part"] * np.sin(np.radians(F)) * (1 - T)
                   * _smooth(T * 3))
    front = np.exp(-(F / 42.0) ** 2)
    high = high + h["quiff"] * front * np.sin(np.pi * T ** 1.6) \
        * full[:, None]
    high = high * (1 - h["fade"] * _smooth((T * line - 70) / 40))
    comb = _strands(T, F, 26, seed) * _smooth(T * 4) * (full[:, None] > 0.3)
    high = high - h["locks"] * comb
    if h["curls"]:
        high = high + h["curls"] * _curls(P, seed) * _smooth(
            full[:, None] * 1.3)
    top, up = S.at(0.0, 0.0)
    crown = top + up * (h["thick"] * 1.25 + h["curls"] * 0.5)
    m.grid((P + n * high[..., None])[:, ::-1], "hair", True, (crown, None))


def _curls(P, seed, size=0.15):
    """Round curls, close together, over the points: 0 to 1."""
    r = np.random.RandomState(seed)
    pts = P.reshape(-1, 3)
    pick = [pts[r.randint(len(pts))]]
    near = np.full(len(pts), np.inf)
    while True:
        near = np.minimum(near, ((pts - pick[-1]) ** 2).sum(1))
        if near.max() < size ** 2:
            break
        pick.append(pts[near.argmax()])
    d = np.sqrt(((pts[:, None] - np.array(pick)[None]) ** 2).sum(-1).min(1))
    return np.sqrt(np.clip(1 - (d / (size * 0.80)) ** 2, 0, 1)
                   ).reshape(P.shape[:-1])


def beard(m, S, b, seed=2):
    """From before the ears, under the lower lip, round the chin."""
    edge = 98.0
    phi = np.linspace(-edge, edge, 150)
    top = _curve(np.abs(phi), [0, 16, 30, 58, edge],
                 [128, 124, 113, b["cheek"] + 12, b["cheek"] - 14])
    low = _curve(np.abs(phi), [0, 45, 80, edge], [172, 158, 132, 104])
    v = np.concatenate([[-0.02, 0.0], np.linspace(0, 1, 46)[1:-1],
                        [1.0, 1.02]])
    full = np.where((v <= 0) | (v >= 1), -0.2,
                    np.clip(np.sin(np.pi * np.clip(v, 0, 1)), 0, 1) ** 0.42)
    V, F = v[:, None], phi[None]
    P, n = S.at(top + (low - top) * np.clip(V, 0, 1), F)
    ends = np.sqrt(np.clip(1 - np.abs(F / edge) ** 9, 0, 1))
    high = b["thick"] * full[:, None] * ends
    comb = _strands(V, F, 20, seed) * (full[:, None] > 0.3)
    high = high - b["locks"] * comb
    P = P + n * high[..., None]
    fall = b["long"] * np.exp(-(np.abs(F) / (46.0 / b["point"]))
                                ** (3.2 if b["point"] <= 1 else 2.0)) \
        * _smooth(V / 0.62) * _smooth((1.05 - V) / 0.30)
    P = P + fall[..., None] * np.array([0.0, -0.20, -1.0])
    P[..., 0] *= 1 - 0.45 * (b["point"] - 1) * _smooth(
        fall / max(b["long"], 1e-6))
    m.grid(P, "beard", open=jaw_drop(P))
    if b["mustache"]:
        for s in (-1, 1):
            u = np.linspace(0, 1, 23)
            x = s * (0.012 + 0.255 * u)
            z = MOUTH_Z + 0.125 - 0.115 * u ** 1.7
            Q, q = S.front(x, z)
            t = np.gradient(Q, axis=0)
            t /= np.linalg.norm(t, axis=1)[:, None]
            across = np.cross(q, t)
            r = b["mustache"]
            m.tube(Q + q * 0.024, across, q, 0.050 * r, 0.056 * r, "beard",
                   0.45, open=jaw_drop(Q + q * 0.024))


def shape(look):
    """The whole head as a Mesh, in head space."""
    m, S = Mesh(), Skull(look)
    skin(m, S, look)
    eyes(m, S)
    mouth(m, S)
    brows(m, S, look["brow"])
    if look["beard"]:
        beard(m, S, look["beard"])
    if look["hair"]:
        hair(m, S, look["hair"])
    return m


def _shade(hex_rgb, k):
    v = [int(hex_rgb.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(round(c * k)):02X}" for c in v)


def palette(look):
    """{part: (color, roughness)}: matte skin, as Adam's and Eve's, and
    shining eyes, as the donkey's."""
    return {"skin": (look["skin"], 0.85),
            "shade": (_shade(look["skin"], SKIN_SHADE), 0.85),
            "white": ("#FBFAF6", 0.22), "iris": (look["iris"], 0.22),
            "pupil": ("#0B0705", 0.15), "lip": (look["lip"], 0.6),
            "mouth": ("#2A0F0C", 0.9),
            "brow": (look["brow"]["color"], 0.9),
            "hair": ((look["hair"] or HAIR)["color"], 0.8),
            "beard": ((look["beard"] or BEARD)["color"], 0.85)}


def build(bpy, name, look, material, scale=None):
    """The head object of a look, its center at the head joint; *scale*:
    half its height, else the look's "size" (unscaled units: today's round
    heads are 0.50, and an egg must be higher to look as big).
    material(name, hex, roughness) makes a material."""
    m = shape(look)
    scale = look["size"] if scale is None else scale
    me = bpy.data.meshes.new(name)
    P = np.array(m.points) * scale
    me.from_pydata(P.tolist(), [], m.faces)
    names = sorted(set(m.colors))
    for part in names:
        color, rough = palette(look)[part]
        me.materials.append(material(f"{name}.{part}", color, rough))
    me.polygons.foreach_set("material_index",
                            [names.index(c) for c in m.colors])
    me.polygons.foreach_set("use_smooth", [True] * len(m.faces))
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.shape_key_add(name="Basis")
    for key, moved in m.keys.items():
        Q = P.copy()
        for i, q in moved.items():
            Q[i] = np.asarray(q) * scale
        block = ob.shape_key_add(name=key)
        block.data.foreach_set("co", Q.ravel())
    return ob
