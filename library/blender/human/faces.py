"""PAM 12d. A finished head on a body, and its face over a film.

put() hangs a head of heads.py on the "skull" bone of a turning body.
animate() keys its mouth, its eyes and its blinks on the film's frames.
Nothing here is in the trace but when a person speaks and how far he is
turned; the rest is worked out from those and from his name, so that a
frame reached out of order, or a second build, is the same.
"""
import math
import zlib

import numpy as np

from . import heads

CHEAT = 20.0             # degrees: in profile the eyes come toward us
BLINK_EVERY = (2.4, 5.2)         # seconds from one blink to the next
BLINK = (("half", 1), ("blink", 2), ("half", 1))         # Blender frames


def put(bpy, col, rig, rest, look, name, material):
    """The head object of *look*, its center at the head joint of *rig*,
    following the skull bone."""
    ob = heads.build(bpy, name, look, material)
    col.objects.link(ob)
    at = np.array(rest["head"], float)
    keys = ob.data.shape_keys.key_blocks
    for block in keys:
        co = np.empty(3 * len(ob.data.vertices))
        block.data.foreach_get("co", co)
        block.data.foreach_set("co", (co.reshape(-1, 3) + at).ravel())
    ob.data.vertices.foreach_set("co", _basis(keys[0], ob))
    ob.parent = rig
    group = ob.vertex_groups.new(name="skull")
    group.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    return ob


def _basis(block, ob):
    co = np.empty(3 * len(ob.data.vertices))
    block.data.foreach_get("co", co)
    return co


def blinks(name, last, fps):
    """[(first frame, shape key, frames)] of a person's blinks up to frame
    *last*: at uneven times, his own."""
    r = np.random.RandomState(zlib.crc32(name.encode()) & 0x7FFFFFFF)
    out, t = [], r.uniform(0.8, 3.0)
    while True:
        f = 1 + int(round(t * fps))
        if f + 4 > last:
            return out
        for key, n in BLINK:
            out.append((f, key, n))
            f += n
        t += r.uniform(*BLINK_EVERY)


def values(name, yaw, mouth, fps):
    """{shape key: value on every frame} from the body's yaw, the mouth's
    keys [(t, openness)] and the person's name."""
    n = len(yaw)
    t = np.arange(n) / fps
    out = {k: np.zeros(n) for k in heads.KEYS}
    if mouth:
        out["open"] = np.interp(t, [k[0] for k in mouth],
                                [k[1] for k in mouth], 0.0, 0.0)
    for i, y in enumerate(yaw):
        for k, v in heads.gaze_keys(-CHEAT * math.sin(math.radians(y))
                                    ).items():
            out[k][i] = v
    for f, key, count in blinks(name, n, fps):
        out[key][f - 1:f - 1 + count] = 1.0
    return out


def animate(bpy, ob, name, yaw, mouth, fps, fcurve, write_fcurve):
    """Key the face, only where something changes."""
    keys = ob.data.shape_keys
    for key, v in values(name, yaw, mouth, fps).items():
        d = np.flatnonzero(np.abs(np.diff(v)) > 1e-9)
        at = sorted({0, len(v) - 1} | set(d) | set(d + 1))
        step = key in ("blink", "half")
        write_fcurve(bpy, fcurve(keys, f'key_blocks["{key}"].value', 0),
                     np.array(at) + 1, v[at],
                     [("CONSTANT" if step else "LINEAR", "AUTO")] * len(at))
