"""Distance-driven profile walk for a timed human walk_to on level ground."""

from math import acos, atan2, ceil, cos, hypot, pi, radians, sin, sqrt

import numpy as np


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _angle(v):
    return atan2(v[0], -v[1])


def _link(angle, length):
    return length * np.array([sin(angle), -cos(angle), 0.0])


def _length(v):
    return hypot(v[0], v[1])


def _knee(hip, ankle, thigh, shin, direction):
    delta = ankle - hip
    d = _length(delta)
    if not abs(thigh - shin) < d <= thigh + shin + 1e-8:
        raise ValueError("Unreachable planted foot")
    c = (thigh**2 + d**2 - shin**2) / (2 * thigh * d)
    return hip + _link(_angle(delta) + direction * acos(min(1.0, max(-1.0, c))), thigh)


def walk(rest, start, distance, frames):
    """Yield (scaled pose relative to root, root travel) for frames 1..N.

    A contact is shared by the outgoing and incoming swing. The first and
    last swings travel half as far so both feet begin and end at rest.
    """
    direction = 1 if distance >= 0 else -1
    legs = {}
    for side in "lr":
        h, k, a = (rest[side + j] for j in ("hip", "knee", "ankle"))
        legs[side] = _length(k - h), _length(a - k)
    length = min(sum(pair) for pair in legs.values())
    if length <= 0 or frames < 1:
        raise ValueError("A walk needs positive leg length and duration")
    count = max(
        1,
        round(abs(distance) / (2 * length * sin(radians(20)))),
        ceil(abs(distance) / (0.85 * length)),
    )
    if frames < count + 1:
        raise ValueError("Too few frames for alternating foot contacts")
    stride = distance / count
    # Relative to each hip, the first and last supporting feet have the
    # exact horizontal offsets of the neutral stance.
    neutral = {s: rest[s + "ankle"][0] - rest[s + "hip"][0] for s in "lr"}
    sites = [j * stride for j in range(count + 1)]
    sites[0] += neutral["l"]
    sites[-1] += neutral["lr"[count % 2]]
    centres = [0.0] + [(a + b) / 2 for a, b in zip(sites, sites[1:])] + [distance]
    beats = [round(i * frames / (count + 1)) for i in range(count + 2)]
    for i in range(count + 1):
        moving = "r" if i % 2 == 0 else "l"
        for f in range(beats[i] + 1, beats[i + 1] + 1):
            if f == frames:
                yield rest, distance
                return
            u = (f - beats[i]) / (beats[i + 1] - beats[i])
            phase = u * u if i == 0 else 1 - (1 - u) ** 2 if i == count else u
            travel = centres[i] + (centres[i + 1] - centres[i]) * phase
            weight = _smooth((i + u) * 2) * _smooth((count + 1 - i - u) * 2)
            stance = "l" if moving == "r" else "r"

            def foot(side, site):
                a = rest[side + "ankle"].copy()
                a[0] = rest[side + "hip"][0] + site - travel
                return a

            feet = {stance: foot(stance, sites[i])}
            h = rest[stance + "hip"]
            reach = sum(legs[stance])
            dx = feet[stance][0] - h[0]
            # Inverted pendulum over the fixed foot, with the supporting
            # knee absorbing weight just after contact.
            drop = h[1] - feet[stance][1] - sqrt(reach**2 - dx**2)
            drop += weight * length * (0.001 + 0.008 * sin(pi * u) ** 2)
            a = foot(moving, sites[i - 1] if i else neutral[moving])
            b = foot(moving, sites[i + 1] if i < count else distance + neutral[moving])
            ankle = a + (b - a) * _smooth((u + phase) / 2)
            h = rest[moving + "hip"]
            dx = ankle[0] - h[0]
            # Swing clearance follows the leg arc. Lift the heel early,
            # then extend the knee before landing instead of pulling the
            # supporting hip down to reach a forward toe.
            low = h[1] - drop - sqrt(sum(legs[moving]) ** 2 - dx**2)
            lift = (
                min(0.047 * length, 0.10 * abs(stride))
                * sin(pi * u) ** 2
                * (1.75 - 1.55 * u)
            )
            ankle[1] = max(ankle[1], low) + lift
            feet[moving] = ankle
            pose = {k: v - [0.0, drop, 0.0] for k, v in rest.items()}
            for side in "lr":
                pose[side + "ankle"] = feet[side]
                pose[side + "knee"] = _knee(
                    pose[side + "hip"], feet[side], *legs[side], direction
                )
                # Swing opposite the advancing leg. Interpolate angles
                # from the incoming gesture to avoid shortening the arm.
                sign = -1 if side == moving else 1
                sweep = sign * direction * radians(14) * weight * (-cos(pi * u))
                blend = _smooth(f / min(10, frames * 0.5))
                for parent, child in (("shoulder", "elbow"), ("elbow", "wrist")):
                    p, q = side + parent, side + child
                    v = rest[q] - rest[p]
                    old = _angle(start[q] - start[p])
                    angle = _angle(v) + sweep
                    if child == "wrist":
                        angle += direction * weight * radians(7)
                    pose[q] = pose[p] + _link(old + (angle - old) * blend, _length(v))
            yield pose, travel


def plan(mover, x, frames):
    """Convert world-sized steps back to PAM's anchored pose coordinates."""
    from pam.acting_poses import mirror

    distance = x - mover.offset[0]
    if abs(distance) < 0.01:
        return
    base = mover._bp["standing_side"]
    if distance < 0:
        base = mirror(base)
    rest = mover._apply_scale(base)
    start = {k: mover.dots[k].get_center() - mover.offset for k in rest}
    inv = np.array([mover._inv_scale_x(), mover._inv_scale_y(), 1.0])
    previous = 0.0
    for pose, travel in walk(rest, start, distance, frames):
        local = {k: base[k] + (v - rest[k]) * inv for k, v in pose.items()}
        # Horizontal scale pivots about a live joint, often the swinging ankle.
        shift = pose["neck"][0] - mover._apply_scale(local)["neck"][0]
        for v in local.values():
            v[0] += shift
        yield local, travel - previous
        previous = travel
