"""Planar two-link bend correctives, sampled in bind space."""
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


def bind_rings(rows, pivot, upper, lower, radius, angle):
    """Invert the weighted planar rotations about the common pivot.

    Rows contain signed distance, distal weight and radial (lateral, depth)
    samples. This fit assumes unit stretches. Replay still uses 10b lambda.
    """
    for t, weight, samples in rows:
        rotation = (1-weight)*(-1j/upper) + weight*tangent_lower(angle)/lower
        for lateral, depth in samples:
            # The inside needs a wide turn to avoid folding. Let the
            # outside wrap closer to the pivot to retain the elbow tip.
            outside = max(0, -lateral if angle > 0 else lateral)
            center, tangent = section(t, angle, max(.012, radius-1.25*outside))
            # A shallow outer bulge at flexion, fading into the shaft.
            swell = .09 * (angle/radians(120))**2 * max(0, 1-(t/.32)**2)**2
            lateral *= 1 + swell*min(1, outside/.15)
            p = pivot + (center + 1j*tangent*lateral)/rotation
            yield p.real, depth, p.imag


def tangent_lower(angle):
    return -1j * exp(1j*angle)


def install(obj, rig, distal, rest_angle, coordinates, step=15, limit=120):
    """Piecewise linear hats on signed local Z rotation, no Python callbacks."""
    obj.shape_key_add(name="Basis")
    for degrees in range(-limit, limit+1, step):
        if not degrees:
            continue
        key = obj.shape_key_add(name=f"Bend {degrees:+d}", from_mix=False)
        for v, co in zip(key.data, coordinates(radians(degrees)), strict=True):
            v.co = co
        driver = key.driver_add("value").driver
        var = driver.variables.new()
        var.name, var.type = "bend", "TRANSFORMS"
        target = var.targets[0]
        target.id, target.bone_target = rig, distal
        target.transform_space = "LOCAL_SPACE"
        target.transform_type = "ROT_Z"
        target.rotation_mode = "XYZ"
        # Positive world Y turns clockwise in the XZ drawing.
        a = f"min({limit},max(-{limit},({rest_angle:.10f}-bend)*57.295779513))"
        driver.expression = f"max(0,1-abs({a}-({degrees}))/{step})"
