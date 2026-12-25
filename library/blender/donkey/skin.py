"""The donkey, v1. All dimensions in the v2 armature's unit rest space."""

from functools import lru_cache
from math import cos, pi, sin, tau

import bpy  # noqa: F401  registers mathutils in the standalone Python wheel
import numpy as np
from mathutils import Vector

from ..quadruped import contract, sculpt
from ..quadruped.blend import Limb, Skin
from ..quadruped.sculpt import sphere

PALETTE = dict(
    coat="#a08c7b",
    pale="#eddcc3",
    ear="#8f7c6c",
    inner_ear="#d8b9a6",
    mane="#4a3f39",
    hoof="#3b322d",
    nose="#4a3d39",
    mouth="#5b3a37",
    eye="#231921",
    glint="#ffffff",
    leather="#8f5a34",
    strap="#6b4128",
    blanket="#a5503f",
    trim="#e0c48f",
)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def linear(color):
    return np.array([((int(color[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)])


class Sculpt(sculpt.Sculpt):
    def __init__(self, manifest):
        super().__init__(manifest)
        self.tones = []  # (first vertex, colors): the coat's painted light parts
        self.lids, self.lid_ranges = {}, []
        head, nose = self.rest["head"], self.rest["nose"]
        self.along = (nose - head) / np.linalg.norm(nose - head)
        self.up = np.array([-self.along[2], 0, self.along[0]])
        self.tilt = float(np.arctan2(self.along[2], self.along[0]))
        trunk = self.trunk()
        self.barrel = 5  # the trunk's first limbs: rump, barrel, belly, chest, brisket
        self.coat = Skin(trunk + self.head() + self.legs())

    def on_head(self, s, y, v):
        """A point *s* along the nose, *y* across, *v* above the axis."""
        return self.rest["head"] + s * self.along + v * self.up + [0, y, 0]

    # The forms under the coat -------------------------------------------

    def trunk(self):
        def back(p):
            t = step(-0.3, 0.3, p[:, 0])
            return {"pelvis": 1 - t, "spine": t}

        def shoulder(p):
            t = step(0.3, 0.62, p[:, 0])
            return {"spine": 1 - t, "chest": t}

        def neck(p):
            a, b = self.rest["neck"], self.rest["head"]
            axis = (b - a) / np.linalg.norm(b - a)
            t = step(-0.17, 0.13, (p - a) @ axis)
            return {"chest": 1 - t, "neck": t}

        return [
            Limb((-0.44, 0, 0.95), (-0.3, 0, 0.92), 0.168, 0.2, "pelvis"),
            Limb((-0.22, 0, 0.877), (0.22, 0, 0.872), 0.255, 0.255, back, wide=1.0),
            Limb((-0.08, 0, 0.83), (0.1, 0, 0.83), 0.225, 0.225, back),
            Limb((0.32, 0, 0.875), (0.49, 0, 0.89), 0.225, 0.185, shoulder, wide=0.92),
            Limb((0.55, 0, 0.84), (0.6, 0, 0.87), 0.12, 0.12, "chest", wide=1.05),
            Limb((0.3, 0, 1.06), (0.47, 0, 1.075), 0.07, 0.08, shoulder),
            # The neck is deep at the chest, so that it still leaves the
            # shoulders as one line when the head goes down.
            Limb((0.56, 0, 0.95), (0.95, 0, 1.26), 0.185, 0.105, neck, wide=0.76),
            Limb((0.5, 0, 1.07), (0.88, 0, 1.37), 0.09, 0.075, neck, wide=0.7),
        ]

    def head(self):
        at = self.on_head
        out = [
            Limb(at(-0.03, 0, 0.05), at(0.1, 0, 0.045), 0.142, 0.132, "head"),
            Limb(at(0.1, 0, 0.035), at(0.4, 0, -0.005), 0.115, 0.076, "head", wide=0.92),
            Limb(at(0.38, 0, -0.022), at(0.455, 0, -0.022), 0.086, 0.086, "head", wide=1.12, pale=1),
        ]
        for side, ear in ((-1, "ear_near"), (1, "ear_far")):
            base = self.rest[ear + "_base"]
            tip = self.rest[ear + "_tip"]
            out.append(
                Limb(at(0.05, side * 0.045, -0.055), at(0.16, side * 0.035, -0.05), 0.09, 0.07, "head")
            )
            out.append(
                Limb(at(0.0, side * 0.075, 0.09), base - 0.04 * (tip - base), 0.075, 0.034, "head")
            )
        return out

    def legs(self):
        out = []
        for leg in ("fl", "fr", "rl", "rr"):
            hip, knee, heel, sole = (self.rest[leg + "_" + n] for n in ("hip", "knee", "heel", "sole"))
            y = np.sign(hip[1])
            a, b, c = (leg + "_" + n for n in ("hip", "knee", "heel"))
            body = "chest" if leg[0] == "f" else "pelvis"

            def upper(p, body=body, a=a, z=hip[2]):
                t = step(z + 0.17, z - 0.07, p[:, 2])
                return {body: 1 - t, a: t}

            if leg[0] == "f":
                out += [
                    Limb((0.44, y * 0.095, 0.93), (0.435, y * 0.12, 0.72), 0.115, 0.082, upper),
                    Limb((0.435, y * 0.12, 0.7), knee + [0.004, 0, 0.05], 0.077, 0.044, a),
                ]
                joint = 0.043
            else:
                out += [
                    Limb((-0.44, y * 0.09, 0.9), (-0.43, y * 0.125, 0.7), 0.155, 0.1, upper),
                    Limb((-0.425, y * 0.12, 0.68), knee + [0.006, 0, 0.06], 0.098, 0.043, a),
                    # The point of the hock.
                    Limb(knee + [-0.034, 0, 0.05], knee + [-0.02, 0, 0], 0.026, 0.026, b),
                ]
                joint = 0.04
            middle = (knee + heel) / 2
            out += [
                Limb(knee, knee, joint, joint, {a: 0.5, b: 0.5}),
                Limb(middle + [0, 0, 0.04], middle - [0, 0, 0.03], 0.044, 0.04, b),
                Limb(heel, heel, 0.038, 0.038, {b: 0.5, c: 0.5}),
                # Ends inside the hoof, clear of the floor when she lies down.
                Limb(0.65 * heel + 0.35 * sole, 0.5 * heel + 0.5 * sole, 0.038, 0.046, c),
            ]
        return out

    # The pieces ----------------------------------------------------------

    def hide(self):
        first = len(self.points)
        p, quads = self.coat.mesh(0.0125)
        self.piece(p, [tuple(map(int, q)) for q in quads], self.coat.weights(p), "coat")
        pale = np.clip(1.35 * self.coat.pale(p), 0, 1)
        # A lighter belly, fading up the flanks and ending at the legs.
        n = self.coat.normal(p)
        belly = step(0.84, 0.64, p[:, 2]) * step(0.62, 0.45, p[:, 0]) * step(-0.62, -0.45, p[:, 0])
        belly *= step(0.3, -0.5, n[:, 2]) * self.coat.shares(p)[: self.barrel].sum(axis=0)
        pale = np.maximum(pale, belly)
        for _, _, center in self.eyes:
            pale = np.maximum(pale, 0.6 * step(0.1, 0.05, np.linalg.norm(p - center, axis=1)))
        self.paint(first, pale)

    def paint(self, first, pale):
        a, b = linear(PALETTE["coat"]), linear(PALETTE["pale"])
        self.tones.append((first, a + np.asarray(pale)[:, None] * (b - a)))

    def face(self):
        at, coat = self.on_head, self.coat
        unit, faces = sphere(4)
        # The eyes sit nearly level in the slanting face.
        a = 0.3 * self.tilt
        turn = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
        for side in (-1, 1):
            inner = at(0.115, side * 0.03, 0.078)
            skin = coat.reach(inner, [0.12, side, 0.1])
            center = skin - np.array([0.0, side * 0.012, 0.0])
            radii = np.array([0.046, 0.036, 0.052])
            start = len(self.points)
            self.piece((unit * radii) @ turn + center, faces, "head", "eye")
            glint = center + np.array([0.018, side * 0.03, 0.016])
            self.form(glint, (0.011,) * 3, "head", "glint")
            self.eyes.append((start, len(self.points), center))
            lids = len(self.points)
            # Lids are caps a little larger than the eye, cut level. The
            # upper one slides down over the eye when it blinks.
            for cut, closed in ((0.66, -0.6), (-0.7, None)):
                cap = unit.copy()
                size = [1.01, 1.15, 1.13] if closed is not None else [1.0, 1.14, 1.12]
                if closed is not None:
                    cap[:, 2] = np.maximum(cap[:, 2], cut)
                else:
                    cap[:, 2] = np.minimum(cap[:, 2], cut)
                first = len(self.points)
                self.piece((cap * radii * size) @ turn + center, faces, "head", "coat")
                self.paint(first, np.full(len(cap), 0.1))
                if closed is not None:
                    low = closed + (cap[:, 2] - cut) * (1 - closed) / (1 - cut)
                    ring = np.linalg.norm(cap[:, :2], axis=1)
                    grow = np.sqrt(np.maximum(0, 1 - low**2)) / np.maximum(ring, 1e-9)
                    grow = np.where(unit[:, 2] < cut, 1, grow)
                    shut = np.stack([cap[:, 0] * grow, cap[:, 1] * grow, low], axis=1)
                    for i, delta in enumerate(((shut - cap) * radii * size) @ turn):
                        self.lids[first + i] = delta
            self.lid_ranges.append((lids, len(self.points)))
            nostril = coat.reach(at(0.44, side * 0.02, 0.004), self.along + [0, side * 0.75, 0.2])
            out = coat.normal(nostril[None])[0]
            flare = np.cross(out, self.up + 0.7 * self.along)
            flare /= np.linalg.norm(flare)
            frame = np.array([flare, out, np.cross(flare, out)])
            self.piece((unit * [0.017, 0.009, 0.03]) @ frame + nostril, faces, "head", "nose")
        # The lower jaw hinges under the cheek.
        first = len(self.points)
        jaw = Skin(
            [
                Limb(at(0.17, 0, -0.082), at(0.4, 0, -0.098), 0.036, 0.034, "jaw", wide=1.35, pale=0.4),
                Limb(at(0.4, 0, -0.104), at(0.445, 0, -0.106), 0.036, 0.036, "jaw", wide=1.6, pale=1),
            ],
            soft=0.012,
        )
        p, quads = jaw.mesh(0.0125)
        self.piece(p, [tuple(map(int, q)) for q in quads], "jaw", "coat")
        self.paint(first, jaw.pale(p))
        self.form(at(0.37, 0, -0.088), (0.125, 0.07, 0.02), "head", "mouth", angle=self.tilt)

    def ear(self, side, ear):
        """A scooped leaf, open outward and a little forward."""
        base, tip = self.rest[ear + "_base"], self.rest[ear + "_tip"]
        length = np.linalg.norm(tip - base)
        long = (tip - base) / length
        front = np.array([long[2], 0, -long[0]])
        turn = 0.5
        out = np.array([0, side * cos(turn), 0]) + sin(turn) * front
        wide = np.cross(long, out)
        n, rows = 28, 30
        points, faces, inner = [], [], []
        for i in range(rows + 1):
            t = sin(0.5 * pi * i / rows)  # closer rows toward the tip
            # Narrow at the root, widest below the middle, a rounded tip.
            w = 0.082 * (0.55 + 0.45 * step(0, 0.42, t)) * (1 - max(0, (t - 0.42) / 0.58) ** 2.2) ** 0.5
            # The root closes like a bud inside the skull.
            w = max(w * (0.3 + 0.7 * step(0, 0.14, t)), 0.004)
            cup = w * (1.05 - 0.3 * step(0, 0.5, t))
            for j in range(n):
                angle = j * tau / n
                x, back = cos(angle), sin(angle)
                hollow = step(0.1, 0.3, t) * step(1.0, 0.8, t)
                y = -cup * back if back > 0 else -cup * back * (0.55 - 1.25 * hollow)
                points.append(
                    base + long * (t * (length + 0.045) - 0.045) + wide * w * x + out * (y + 0.35 * cup)
                )
                if i:
                    u, v = i * n + j, i * n + (j + 1) % n
                    faces.append((u - n, v - n, v, u))
                    mid = (j + 0.5) * tau / n
                    inner.append(sin(mid) < 0 and abs(cos(mid)) < 0.86 and 0.1 < t < 0.95)
        points.append(base + long * (length + 0.001) + out * 0.001)
        top, last = len(points) - 1, rows * n
        for j in range(n):
            faces.append((last + j, last + (j + 1) % n, top))
        faces.append(tuple(reversed(range(n))))
        inner += [False] * (n + 1)
        if np.dot(np.cross(wide, out), long) < 0:
            faces = [f[::-1] for f in faces]
        start = len(self.colors)
        self.piece(points, faces, ear, "ear")
        for i, hollow in enumerate(inner):
            if hollow:
                self.colors[start + i] = "inner_ear"

    def mane(self):
        """A short, upright brush from the withers to the poll."""
        a, b = np.array([0.5, 0, 1.0]), np.array([0.9, 0, 1.3])
        axis = (b - a) / np.linalg.norm(b - a)
        up = np.array([-axis[2], 0, axis[0]])
        lean = 0.25
        limbs = []
        rows = 10
        for i in range(rows):
            t = i / (rows - 1)
            root = self.coat.reach(a + t * (b - a), up)
            tall = 0.052 + 0.035 * sin(pi * (0.12 + 0.6 * t)) + 0.006 * (i * 7 % 3 - 1)
            side = 0.006 * (-1) ** i
            grown = root + tall * (up - lean * axis) + [0, side, 0]
            held = self.coat.weights(root)[0]
            limbs.append(Limb(root - 0.01 * up, grown, 0.026, 0.022, held, wide=0.9))
        self.locks(limbs)
        # A forelock between the ears, below the head-top socket.
        limbs = []
        for s, y, tall, r in ((-0.06, 0, 0.13, 0.03), (-0.05, -0.045, 0.09, 0.026), (-0.045, 0.045, 0.1, 0.026)):
            root = self.coat.reach(self.on_head(s, y, 0.05), self.up)
            end = self.coat.reach(self.on_head(s + tall, 0.7 * y, 0.05), self.up)
            limbs.append(Limb(root, end + 0.012 * self.up, r, 0.6 * r, "head"))
        self.locks(limbs)

    def locks(self, limbs):
        hair = Skin(limbs, soft=0.007, weight_soft=0.02)
        p, quads = hair.mesh(0.009)
        self.piece(p, [tuple(map(int, q)) for q in quads], hair.weights(p), "mane")

    def tail(self):
        q = [self.rest[f"tail_{i}"] for i in range(4)]
        first = len(self.points)
        dock = Skin(
            [
                Limb(q[0] + [0.03, 0, -0.01], q[1], 0.036, 0.027, "tail0"),
                Limb(q[1], q[2], 0.027, 0.023, "tail1"),
                Limb(q[2], 0.4 * q[2] + 0.6 * q[3], 0.023, 0.02, "tail2"),
            ],
            soft=0.02,
            weight_soft=0.03,
        )
        p, quads = dock.mesh(0.0125)
        self.piece(p, [tuple(map(int, r)) for r in quads], dock.weights(p), "coat")
        self.paint(first, np.zeros(len(p)))
        end = 0.25 * q[2] + 0.75 * q[3]
        for x, y, z, r, tall in (
            (0, 0, 0.02, 0.05, 0.11),
            (0.026, 0.012, -0.035, 0.036, 0.095),
            (-0.026, -0.012, -0.045, 0.036, 0.1),
            (0.0, -0.028, -0.03, 0.034, 0.09),
            (0.004, 0.028, -0.05, 0.034, 0.085),
        ):
            self.form(end + [x, y, z], (r, r, tall), "tail2", "mane", angle=x * 2, taper=0.42, level=4)

    def hoof(self, paw, contact):
        bone, p = self.sole(paw, contact, "hoof")
        # Rings of (height, half length, half width, forward shift): flat
        # underneath, sloping back up the front of the wall.
        rings = [
            (0.0005, 0.095, 0.067, 0.013),
            (0.006, 0.098, 0.071, 0.013),
            (0.075, 0.074, 0.06, 0.0),
            (0.088, 0.063, 0.055, -0.003),
            (0.094, 0.045, 0.04, -0.004),
        ]
        n = 28
        points, faces = [], []
        for i, (z, l, w, x) in enumerate(rings):
            for j in range(n):
                a = j * tau / n
                ca, sa = cos(a), sin(a)
                # Rounder in front, squarer at the heels.
                e = 0.6 if ca < 0 else 0.95
                points.append(
                    p + [x + l * np.sign(ca) * abs(ca) ** e, w * np.sign(sa) * abs(sa) ** e, z]
                )
                if i:
                    u, v = i * n + j, i * n + (j + 1) % n
                    faces.append((u - n, v - n, v, u))
        faces += [tuple(reversed(range(n))), tuple(range(len(points) - n, len(points)))]
        self.piece(points, faces, bone, "hoof")

    # The saddle ----------------------------------------------------------

    def drape(self, xs, angles, lift, thick, color, edge=None):
        """A sheet lying *lift* off the barrel: *angles* go round it from
        the top. It moves with the coat beneath it."""
        x, a = np.meshgrid(xs, angles, indexing="ij")
        d = np.column_stack([np.zeros(x.size), np.sin(a).ravel(), np.cos(a).ravel()])
        start = np.column_stack([x.ravel(), np.zeros(x.size), np.full(x.size, 0.88)])
        top = self.coat.reach(start, d) + d * lift
        mid = np.column_stack([top[:, 0], np.zeros(len(top)), np.full(len(top), 0.88)])
        away = (top - mid) / np.linalg.norm(top - mid, axis=1)[:, None]
        under = top - away * thick
        w, m = len(angles), len(xs)
        count = w * m
        faces, colors = [], []
        for i in range(m - 1):
            for j in range(w - 1):
                q = (i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1)
                hem = edge and (i in (0, m - 2) or j in (0, w - 2))
                faces += [q, tuple(count + v for v in reversed(q))]
                colors += [edge if hem else color, color]
        rim = [j for j in range(w)] + [i * w + w - 1 for i in range(1, m)]
        rim += [(m - 1) * w + j for j in range(w - 2, -1, -1)] + [i * w for i in range(m - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            faces.append((a, b, count + b, count + a))
            colors.append(edge or color)
        weights = self.coat.weights(top)
        start = len(self.colors)
        self.piece(np.concatenate([top, under]), faces, weights + weights, color)
        self.colors[start:] = colors

    def saddle(self, seat):
        self.drape(np.linspace(-0.27, 0.27, 25), np.linspace(-1.55, 1.55, 45), 0.016, 0.02, "blanket", "trim")
        self.drape(np.linspace(-0.035, 0.035, 5), np.linspace(-pi, pi, 73), 0.021, 0.012, "strap")
        for side in (-1, 1):
            self.drape(
                np.linspace(-0.15, 0.13, 13), side * np.linspace(0.3, 1.18, 15)[::side], 0.034, 0.02, "leather"
            )
        # A flat top of the agreed size, its corners first, then a rounded
        # rim down to the blanket. The rider's saddle socket is its center.
        c = self.rest["socket.saddle"]
        l, w, n = seat["length"] / 2, seat["width"] / 2, 9
        s = np.linspace(-1, 1, n + 1)[1:-1]
        corners = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
        around, order = [], []
        for i in range(4):
            order.append(len(around))
            around.append(corners[i])
            a, b = corners[i], corners[(i + 1) % 4]
            around += [(a + b) / 2 + (b - a) / 2 * t for t in s]
        around = np.array(around)
        first = order + [i for i in range(len(around)) if i not in order]
        place = {v: i for i, v in enumerate(first)}
        out = np.where(abs(around) > 0.999, around, 0)
        size = np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
        out = out / size
        rings = [(0.0, 0.0), (0.01, -0.002), (0.021, -0.009), (0.032, -0.023), (0.04, -0.043), (0.042, -0.066), (0.03, -0.1)]
        m = len(around)
        points = [c + [around[i][0] * l, around[i][1] * w, 0] for i in first]
        for grow, z in rings[1:]:
            for e, o in zip(around, out):
                points.append(c + [e[0] * l + o[0] * grow, e[1] * w + o[1] * grow, z])
        # An inner ring at the same height keeps the shading of the top flat.
        lid = len(points)
        points += [c + [e[0] * l * 0.96, e[1] * w * 0.95, 0] for e in around]
        faces = [tuple(range(lid, lid + m))]
        for j in range(m):
            k = (j + 1) % m
            faces.append((place[j], place[k], lid + k, lid + j))
            faces.append((m + j, m + k, place[k], place[j]))
            for r in range(1, len(rings) - 1):
                u, v = (r + 1) * m + j, (r + 1) * m + k
                faces.append((u, v, v - m, u - m))
        faces.append(tuple(reversed(range(lid - m, lid))))
        self.seat = len(self.points)
        self.piece(points, faces, "seat", "leather")


@lru_cache(None)
def sculpted():
    """The finished shape. It depends only on the manifest, so build it once."""
    m = contract.load("donkey")
    shape = Sculpt(m)
    shape.face()
    shape.hide()
    shape.ear(-1, "ear_near")
    shape.ear(1, "ear_far")
    shape.mane()
    shape.tail()
    for paw, contact in m["contacts"].items():
        shape.hoof(paw, contact)
    shape.saddle(m["seat"])
    return shape


def dress(arm):
    """Replace only the mechanical geometry in an existing 11b.2 scene."""
    m = contract.load("donkey")
    if arm["asset"] != m["asset"] or arm["version"] != m["version"]:
        raise ValueError("Expected the current donkey armature")
    shape = sculpted()
    obj = sculpt.wear(
        arm,
        shape,
        PALETTE,
        "Donkey",
        suffix=".coat",
        glossy=("eye", "nose"),
        soft=("coat", "ear", "inner_ear", "blanket", "trim"),
    )
    obj["donkey_skin"] = "1"
    obj["seat_top"] = shape.seat
    paint(obj, shape.tones)

    def blink(v, center):
        for i in range(3):
            v.co[i] = center[i] + 0.8 * (v.co[i] - center[i])

    sculpt.gaze(obj, shape.eyes, blink)
    # The lids close over the eye, and otherwise move with it.
    keys = obj.data.shape_keys.key_blocks
    for i, delta in shape.lids.items():
        keys["blink"].data[i].co += Vector(delta)
    for (_, _, center), (first, end) in zip(shape.eyes, shape.lid_ranges):
        side = float(np.sign(center[1]))
        for i in range(first, end):
            keys["look_x"].data[i].co += Vector((0.013, -0.014 * side, 0))
            keys["look_z"].data[i].co.z += 0.017
    turn_left(arm, obj, shape)
    return obj


def turn_left(arm, obj, shape):
    """Facing left is a half turn of the rig, but the legs and ears keep their
    depth. One skin over body and legs would be pulled through the body, so
    mirror it: every point then keeps its own side of the animal.

    All bones turn about the picture's depth axis, so a point's depth is
    lane - k (y - sum of w y_bone) facing left. It should be lane + k y."""
    basis = obj.data.shape_keys.key_blocks["Basis"].data
    lanes = {b.name: b.head_local.y for b in arm.data.bones}

    def driven(name, formula, value_of=None):
        key = obj.shape_key_add(name=name)
        driver = key.driver_add("value").driver
        seat = driver.variables.new()
        seat.name, seat.type = "turn", "TRANSFORMS"
        target = seat.targets[0]
        target.id, target.bone_target = arm, "seat"
        target.transform_space, target.transform_type = "WORLD_SPACE", "ROT_Z"
        if value_of:
            other = driver.variables.new()
            other.name = "value"
            other.targets[0].id_type = "KEY"
            other.targets[0].id = obj.data.shape_keys
            other.targets[0].data_path = f'key_blocks["{value_of}"].value'
        driver.expression = formula
        return key

    left = driven("facing_left", "1 if sin(turn) > 0 else 0").data
    for i, weights in enumerate(shape.weights):
        left[i].co.y = 2 * sum(w * lanes[b] for b, w in weights.items()) - basis[i].co.y
    # The eyes' own movement across the head has to turn with it.
    for name in ("blink", "look_x"):
        source = obj.data.shape_keys.key_blocks[name].data
        key = driven(name + "_left", "value if sin(turn) > 0 else 0", name)
        key.slider_min = -1
        for i in range(len(basis)):
            across = source[i].co.y - basis[i].co.y
            if across:
                key.data[i].co.y -= 2 * across


def paint(obj, tones):
    """Give the coat its light belly, muzzle and eye rings from a color
    kept on the vertices, so that they move with the skin."""
    layer = obj.data.color_attributes.new("coat", "FLOAT_COLOR", "POINT")
    for first, colors in tones:
        for i, color in enumerate(colors):
            layer.data[first + i].color = (*color, 1)
    mat = next(s.material for s in obj.material_slots if s.material.name.startswith("Donkey.coat"))
    tree = mat.node_tree
    mix = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeMixRGB")
    dark = [mix.inputs[2].default_value[i] / mix.inputs[1].default_value[i] for i in range(3)]
    source = tree.nodes.new("ShaderNodeVertexColor")
    source.layer_name = layer.name
    shade = tree.nodes.new("ShaderNodeMixRGB")
    shade.blend_type = "MULTIPLY"
    shade.inputs[0].default_value = 1
    shade.inputs[2].default_value = (*dark, 1)
    tree.links.new(source.outputs["Color"], mix.inputs[1])
    tree.links.new(source.outputs["Color"], shade.inputs[1])
    tree.links.new(shade.outputs[0], mix.inputs[2])
