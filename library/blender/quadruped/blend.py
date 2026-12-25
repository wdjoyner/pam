"""One smooth skin over overlapping rounded limbs (Milestone 11e).

Shepard's wool hides where his forms meet. A short coat does not, so the
donkey's limbs are blended: each Limb is a tapered capsule with its own bone
weights, the coat is where their smooth union crosses zero, and the weights
blend with the limbs. NumPy only; the result depends on nothing but the limbs.
"""

import numpy as np


class Limb:
    """From *a* to *b* with radii *ra*, *rb*; *wide* scales it across the
    animal. *bone* is a name, a weight map, or a function of a point array
    returning {bone: array}. *pale* runs from the coat (0) to the light
    muzzle and belly (1)."""

    def __init__(self, a, b, ra, rb, bone, wide=1.0, pale=0.0):
        self.a, self.b = np.asarray(a, float), np.asarray(b, float)
        self.ra, self.rb, self.wide, self.pale = ra, rb, wide, pale
        self.bone = {bone: 1.0} if isinstance(bone, str) else bone

    def distance(self, p):
        # Squash about the limb's own midplane, so mirrored limbs match.
        q = p - self.a
        d = self.b - self.a
        t = np.clip(q @ d / max(d @ d, 1e-12), 0, 1)
        gap = q - t[:, None] * d
        gap[:, 1] /= self.wide
        return np.sqrt((gap**2).sum(axis=1)) - (self.ra + t * (self.rb - self.ra))


class Skin:
    def __init__(self, limbs, soft=0.03, weight_soft=0.035):
        self.limbs, self.soft, self.weight_soft = limbs, soft, weight_soft

    def field(self, p):
        """Below zero inside. Smooth union of the limbs."""
        d = np.stack([limb.distance(p) for limb in self.limbs])
        low = d.min(axis=0)
        return low - self.soft * np.log(np.exp(-(d - low) / self.soft).sum(axis=0))

    def normal(self, p, e=1e-4):
        g = np.stack([self.field(p + s) - self.field(p - s) for s in np.eye(3) * e], axis=1)
        return g / np.linalg.norm(g, axis=1)[:, None]

    def shares(self, p):
        d = np.stack([limb.distance(p) for limb in self.limbs])
        w = np.exp(-(d - d.min(axis=0)) / self.weight_soft)
        return w / w.sum(axis=0)

    def weights(self, p):
        """One {bone: weight} for each point. Faint weights fade to none at 2%,
        without the crease that a plain cutoff leaves in a bent skin."""
        p = np.atleast_2d(np.asarray(p, float))
        total = {}
        for limb, share in zip(self.limbs, self.shares(p)):
            rule = limb.bone(p) if callable(limb.bone) else limb.bone
            for bone, w in rule.items():
                total[bone] = total.get(bone, 0) + share * w
        names = sorted(total)
        table = np.stack([total[n] * np.ones(len(p)) for n in names], axis=1)
        table = np.maximum(table - 0.02, 0)
        table /= table.sum(axis=1)[:, None]
        return [{names[i]: float(row[i]) for i in np.flatnonzero(row)} for row in table]

    def pale(self, p):
        return np.array([limb.pale for limb in self.limbs]) @ self.shares(p)

    def reach(self, start, direction, far=0.6):
        """Where rays from inside at *start* leave the skin, one or many."""
        start, d = np.broadcast_arrays(np.asarray(start, float), np.asarray(direction, float))
        single = start.ndim == 1
        start, d = np.atleast_2d(start), np.atleast_2d(d)
        d = d / np.linalg.norm(d, axis=1)[:, None]
        steps = np.linspace(0, far, 61)
        line = start[:, None] + steps[None, :, None] * d[:, None]
        outside = self.field(line.reshape(-1, 3)).reshape(len(start), -1) > 0
        first = outside.argmax(axis=1)
        if outside[:, 0].any() or not outside.any(axis=1).all():
            raise ValueError("A ray must start inside the skin and leave it")
        lo, hi = steps[first - 1], steps[first]
        for _ in range(24):
            mid = (lo + hi) / 2
            out = self.field(start + mid[:, None] * d) > 0
            lo, hi = np.where(out, lo, mid), np.where(out, mid, hi)
        end = start + lo[:, None] * d
        return end[0] if single else end

    def mesh(self, cell):
        """(points, quads), closed and facing outward: one vertex in each
        grid cell the surface crosses, then moved onto the surface."""
        ends = np.array([e for limb in self.limbs for e in (limb.a, limb.b)])
        big = max(max(limb.ra, limb.rb) * max(1, limb.wide) for limb in self.limbs) + 0.1
        n0 = np.floor((ends.min(axis=0) - big) / cell).astype(int)
        n1 = np.ceil((ends.max(axis=0) + big) / cell).astype(int)
        # Offset by half a cell so that y = 0 is never a grid plane.
        axes = [(np.arange(a, b + 1) + 0.5) * cell for a, b in zip(n0, n1)]
        shape = tuple(len(a) for a in axes)
        value = np.empty(shape)
        for i, x in enumerate(axes[0]):
            y, z = np.meshgrid(axes[1], axes[2], indexing="ij")
            slab = np.stack([np.full(y.size, x), y.ravel(), z.ravel()], axis=1)
            value[i] = self.field(slab).reshape(y.shape)
        inside = value < 0
        corners = np.stack(
            [
                inside[i : shape[0] - 1 + i, j : shape[1] - 1 + j, k : shape[2] - 1 + k]
                for i in (0, 1)
                for j in (0, 1)
                for k in (0, 1)
            ]
        )
        count = corners.sum(axis=0)
        cells = np.argwhere((count > 0) & (count < 8))
        index = np.full(count.shape, -1)
        index[tuple(cells.T)] = np.arange(len(cells))
        origin = np.array([a[0] for a in axes])
        points = origin + (cells + 0.5) * cell
        for _ in range(8):
            step = np.clip(self.field(points), -cell, cell)
            points = points - step[:, None] * self.normal(points)
        quads = []
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            first = [slice(1, -1)] * 3
            first[axis] = slice(0, -1)
            second = list(first)
            second[axis] = slice(1, None)
            a, b = inside[tuple(first)], inside[tuple(second)]
            for leaving in (True, False):
                at = np.argwhere(a & ~b if leaving else ~a & b)
                at[:, [u, v]] += 1
                ring = []
                for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                    c = at.copy()
                    c[:, u] += du
                    c[:, v] += dv
                    ring.append(index[tuple(c.T)])
                quads.append(np.stack(ring if leaving else ring[::-1], axis=1))
        quads = np.concatenate(quads)
        # Even out the net and lay it back on the surface, so that no two
        # vertices share a spot and fold a face over.
        a = np.concatenate([quads[:, i] for i in range(4)])
        b = np.concatenate([quads[:, (i + 1) % 4] for i in range(4)])
        degree = np.bincount(a, minlength=len(points))[:, None]
        for _ in range(4):
            total = np.stack(
                [np.bincount(a, points[b, i], minlength=len(points)) for i in range(3)], axis=1
            )
            points = total / degree
            for _ in range(3):
                step = np.clip(self.field(points), -cell, cell)
                points = points - step[:, None] * self.normal(points)
        return points, quads
