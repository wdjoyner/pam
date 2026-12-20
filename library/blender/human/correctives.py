"""Planar two-link bend correctives, sampled in bind space."""
from itertools import product
from cmath import exp
from math import radians, tan


def section(t, angle, radius):
    """Center and tangent in complex X+iZ, upper segment pointing down.

    Replace the sharp corner by a tangent arc. Both layers use the same
    centerline. The rig pivot and the segments outside the fillet stay put.
    """
    down = -1j
    trim = radius * tan(abs(angle) / 2)
    if t <= -trim:
        return down*t, down
    if t >= trim:
        direction = down * exp(1j*angle)
        return direction*t, direction
    turn = angle * (1 + t/trim) / 2
    r = radius if angle > 0 else -radius
    return -trim*down + r*(1-exp(1j*turn)), down*exp(1j*turn)


def bind_rings(rows, pivot, upper, lower, radius, angle, up=1., low=1.):
    """Invert the weighted planar transforms about the common pivot.

    Rows contain signed distance, distal weight and radial (lateral, depth)
    samples. Reduce the inner profile when a segment shortens.
    """
    slope = max(.001, tan(abs(angle)/2))
    arc = min(radius, .34*min(up, low)/slope)
    direction = -1j * exp(1j*angle)
    for t, weight, samples in rows:
        def deform(z):
            a, b = z/upper, z/lower
            return ((1-weight)*(-1j)*complex(up*a.real, a.imag)
                    + weight*direction*complex(low*b.real, b.imag))
        x, y = deform(1), deform(1j)
        det = x.real*y.imag - x.imag*y.real
        distance = t*(up if t < 0 else low)
        if abs(det) < 1e-6:
            raise ValueError("Singular corrective transform")
        # Keep the inside edge on its own side of the angle bisector.
        # Restore the full section where the two segments separate.
        width = min(1, max(arc, abs(distance)/slope)/radius)
        for lateral, depth in samples:
            # The inside needs a wide turn to avoid folding. Let the
            # outside wrap closer to the pivot to retain the elbow tip.
            outside = max(0, -lateral if angle > 0 else lateral)
            center, tangent = section(distance, angle, max(.012, arc-1.25*outside))
            # A shallow outer bulge at flexion, fading into the shaft.
            swell = .09 * (angle/radians(120))**2 * max(0, 1-(t/.32)**2)**2
            lateral *= 1 + swell*min(1, outside/.15)
            # Center both ends on the original sockets, even in a deep fold.
            taper = min(1, max(0, (abs(t)-.36)/.17)) if outside else 1
            lateral *= 1 - taper*(1-width)
            v = center + 1j*tangent*lateral
            p = pivot + complex(v.real*y.imag-v.imag*y.real,
                                x.real*v.imag-x.imag*v.real)/det
            yield p.real, depth, p.imag


# Near a fully folded elbow the inverse changes rapidly. Concentrate
# angle and stretch samples there, keeping the ordinary bends cheaper.
ANGLES = (*range(0, 121, 15), 127.5, 135, 142.5, 150, 153.75, 157.5, 161.25, 165)


def hat(var, grid, index):
    """Linear interpolation weight with constant extension at endpoints."""
    x = grid[index]
    terms = ["1"]
    if index:
        a = grid[index-1]
        terms.append(f"({var}-{a:g})/{x-a:g}")
    if index+1 < len(grid):
        b = grid[index+1]
        terms.append(f"({b:g}-{var})/{b-x:g}")
    return f"max(0,min({','.join(terms)}))"


def install(obj, rig, distal, rest_angle, coordinates):
    """Simple drivers blend the signed bend and two local Y stretches."""
    obj.shape_key_add(name="Basis")
    proximal = rig.data.bones[distal].parent.name
    for i, magnitude in enumerate(ANGLES[1:], 1):
        grid = (.6, 1.)
        if magnitude >= 135:
            grid = (.6, .85, 1.)
        if magnitude >= 150:
            grid += (1.15,)
        for sign in (-1, 1):
            degrees = sign*magnitude
            angle = f"(({rest_angle:.10f}-bend)*{sign*57.295779513})"
            for j,k in product(range(len(grid)), repeat=2):
                up, low = grid[j], grid[k]
                label = "Bend" if up==low==1 else f"{up:g}x{low:g}"
                key = obj.shape_key_add(name=f"{label} {degrees:+g}", from_mix=False)
                coords = coordinates(radians(degrees), up, low)
                for v, co in zip(key.data, coords, strict=True):
                    v.co = co
                driver = key.driver_add("value").driver
                for name, bone, channel in (("bend", distal, "ROT_Z"),
                                            ("up", proximal, "SCALE_Y"),
                                            ("low", distal, "SCALE_Y")):
                    var = driver.variables.new()
                    var.name, var.type = name, "TRANSFORMS"
                    target = var.targets[0]
                    target.id, target.bone_target = rig, bone
                    target.transform_space = "LOCAL_SPACE"
                    target.transform_type = channel
                    target.rotation_mode = "XYZ"
                driver.expression = "*".join((hat(angle, ANGLES, i),
                                              hat("up", grid, j),
                                              hat("low", grid, k)))
