"""Check the finished donkey in a saved film scene, against its trace.

    python -m library.blender.donkey.check SCENE.blend TRACE.json [--step N] [--json OUT]

Reads only the evaluated meshes, the trace's own face rows and speech
bubbles, and the rig's bones. quadruped/verify_import.py checks the rig
itself. Distances are scene units; those marked k are over the drawing size.

sole, level  each sole's contact patch against its paw less the drop
under        the skin's lowest point below its lowest support
silent       how far the jaw hangs open on frames without speech (k)
tuck         how far it closes past its rest place, head lowered (reported, k)
speech       how far the jaw is from the opening the trace records (k)
timing       frames on which the jaw is open outside the donkey's own speech
             bubbles, or bubbles during which it opens on under half
side         every point of the skin against its own depth in the lane (k). A
             half turn of the rig must not pull the coat through the body
gaze         blink and look against the trace
seat         the saddle's flat top against its size and socket
rider        a locked rider's joint against the top of the saddle
meter        frames on which an ear passes through the taxi meter
ear_gap      the least distance between an ear and the meter (reported)
bubble       frames on which a speech bubble's box covers part of her head, ears,
             jaw or the meter, as the film camera (orthographic) sees them
seek         the same frame visited again, out of order
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from trace_replay import Replay

from ..quadruped import importer
from ..quadruped.verify_import import load_trace

LIMITS = dict(
    sole=0.005, level=0.005, under=0.005, silent=0.0005, speech=0.006, timing=0,
    side=0.03, gaze=1e-5, seat=0.005, rider=0.005, meter=0, bubble=0, seek=1e-4,
)  # fmt: skip
# The chin's drop for mouth_open 1, over the drawing size. PAM lowers the mouth
# mark by 0.028 along the head and the jaw by 0.0625 more; the chin is a little
# beyond the end of the jaw bone.
OPEN = 0.0917


class Skin:
    """The donkey's dressed mesh and rig in the open scene."""

    def __init__(self, sc, name="donkey"):
        self.sc, self.name = sc, name
        self.arm = sc.objects[name + ".quad"]
        self.obj = sc.objects[name + ".quad.proxy"]
        if "donkey_skin" not in self.obj:
            raise ValueError("This scene shows the mechanical proxy, not the finished donkey")
        mesh = self.obj.data
        groups = {g.index: g.name for g in self.obj.vertex_groups}
        main = [groups[max(v.groups, key=lambda g: g.weight).group] for v in mesh.vertices]
        self.jaw = np.array([n == "jaw" for n in main])
        self.rest = self.read(mesh)
        # The front of the chin, where the opening is widest.
        self.chin = self.jaw & (self.rest[:, 0] > np.quantile(self.rest[self.jaw, 0], 0.7))
        slots = [s.material.name for s in self.obj.material_slots]
        ear = [i for i, n in enumerate(slots) if n.startswith(("Donkey.ear", "Donkey.inner_ear"))]
        self.ears = [tuple(p.vertices) for p in mesh.polygons if p.material_index in ear]
        self.face = np.array([n in ("head", "jaw", "ear_near", "ear_far") for n in main])
        self.boxes = [
            o for o in sc.objects if o.name.startswith("bubble.") and o.name.endswith(".box")
        ]
        self.meters = [o for o in sc.objects if o.name.startswith("prop.meter.") and o.data]

    @staticmethod
    def read(mesh):
        values = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", values)
        return values.reshape(-1, 3).astype(float)

    def shown(self):
        return not self.obj.hide_render

    def look(self, frame):
        self.sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        self.dg = dg
        self.points = self.read(self.obj.evaluated_get(dg).data)
        self.bones = self.arm.evaluated_get(dg).pose.bones
        return self.points

    def opening(self, k):
        """How far the chin has dropped from its rest place in the head."""
        head = self.bones["head"]
        turn = np.array(head.matrix @ head.bone.matrix_local.inverted())
        # The head bone's own length can change; compare across it only.
        rest = self.rest[self.chin].mean(axis=0)
        place = turn[:3, :3] @ rest + turn[:3, 3]
        down = -turn[:3, 2] / np.linalg.norm(turn[:3, 2])
        return float((self.points[self.chin].mean(axis=0) - place) @ down) / k

    def meter_points(self):
        """The shown parts of the taxi meter: (points, faces)."""
        points, faces = [], []
        for o in self.meters:
            if o.hide_render:
                continue
            e = o.evaluated_get(self.dg)
            mesh = e.to_mesh()
            if mesh is None:
                continue
            start = len(points)
            points += [tuple(e.matrix_world @ v.co) for v in mesh.vertices]
            faces += [tuple(start + i for i in p.vertices) for p in mesh.polygons]
            e.to_mesh_clear()
        return points, faces

    def covered(self):
        """Is any of the head or the meter behind a bubble's box?"""
        boxes = [o for o in self.boxes if not o.hide_render]
        if not boxes:
            return False
        view = np.array(self.sc.camera.evaluated_get(self.dg).matrix_world.inverted())
        seen = [*self.points[self.face], *self.meter_points()[0]]
        seen = np.array(seen) @ view[:2, :3].T + view[:2, 3]
        for o in boxes:
            corners = np.array([o.evaluated_get(self.dg).matrix_world @ v.co for v in o.data.vertices])
            corners = corners @ view[:2, :3].T + view[:2, 3]
            low, high = corners.min(axis=0), corners.max(axis=0)
            if ((seen > low) & (seen < high)).all(axis=1).any():
                return True
        return False

    def meter(self):
        """(triangles of the ears that cross the meter, least distance)."""
        points, faces = self.meter_points()
        if not faces:
            return 0, None
        ears = BVHTree.FromPolygons([tuple(p) for p in self.points], self.ears)
        meter = BVHTree.FromPolygons(points, faces)
        gaps = [ears.find_nearest(p)[3] for p in points]
        return len(ears.overlap(meter)), min(g for g in gaps if g is not None)


def speech(T, name):
    """The donkey's own bubbles as (first, end) trace frames."""
    out = []
    for b in T.get("bubbles") or []:
        if b.get("owner") == name:
            on = next(t for t, shown in b["visibility"] if shown)
            off = next((t for t, shown in b["visibility"] if t > on and not shown), T["duration"])
            out.append((round(on * T["fps"]), round(off * T["fps"])))
    return out


def measure(sc, T, step=1, name="donkey", frames=None):
    skin, replay = Skin(sc, name), Replay(T)
    per = sc.render.fps // int(T["fps"])
    worst = {key: 0 for key in LIMITS}
    where = {}
    worst.update(tuck=0, ear_gap=9.0, frames=0, metered=0)
    lines = speech(T, name)
    talk = [[0, 0] for _ in lines]
    rides = importer.riders(T, [(name, "donkey")])

    def note(key, value, b):
        if value > worst[key]:
            worst[key], where[key] = float(value), b

    first = {}
    if frames is None:
        frames = [b for b in range(1, sc.frame_end + 1) if (b - 1) % per == 0]
        speaking = {f for on, off in lines for f in range(on - 3, off + 4)}
        frames = [
            b
            for b in frames
            if (b - 1) // per % step == 0 or (b - 1) // per in speaking
        ]
    drop = skin.arm["support_drop"]
    keys = skin.obj.data.shape_keys.key_blocks
    for b in list(frames) + list(frames)[:: max(1, len(frames) // 12)][::-1]:
        points = skin.look(b)
        if not skin.shown():
            continue
        if b in first:
            note("seek", abs(points - first[b]).max() if first[b] is not None else 0, b)
            continue
        first[b] = points if len(first) % 8 == 0 else None
        f = (b - 1) // per
        face = replay.face(name, f)
        k = float(face["k"])
        worst["frames"] += 1
        floor = min(skin.bones[p].head.z for p in skin.obj["sole_indices"]) - drop
        note("under", floor - points[:, 2].min(), b)
        for paw, i in skin.obj["sole_indices"].items():
            patch = points[i : i + 4]
            target = np.array(skin.bones[paw].head) - [0, 0, drop]
            note("sole", np.linalg.norm(patch.mean(axis=0) - target), b)
            note("level", np.ptp(patch[:, 2]), b)
        opened = skin.opening(k)
        said = float(face.get("mouth_open", 0))
        if said:
            note("speech", abs(opened - OPEN * said), b)
        else:
            note("silent", opened, b)
            note("tuck", -opened, b)
        depth = skin.arm["pam_lane"] + k * skin.rest[:, 1]
        note("side", abs(points[:, 1] - depth).max() / k, b)
        speaking = False
        for n, (on, off) in enumerate(lines):
            if on <= f < off:
                speaking = True
                talk[n][0] += opened > 0.005
                talk[n][1] += 1
        if opened > 0.005 and not speaking:
            worst["timing"] += 1
            where.setdefault("timing", b)
        sign = 1 if face.get("facing", T["cast"][name]["animal"]["facing"]) == "right" else -1
        x, z = face.get("look", (0, 0))
        for key, value in (("blink", face.get("blink", 0)), ("look_x", sign * x), ("look_z", z)):
            note("gaze", abs(keys[key].value - value), b)
        top = points[skin.obj["seat_top"] : skin.obj["seat_top"] + 4]
        socket = np.array(skin.bones["socket.saddle"].head)
        size = np.ptp(top, axis=0)
        note("seat", abs(size - [0.40 * k, 0.28 * k, 0]).max(), b)
        note("seat", np.linalg.norm(top.mean(axis=0) - socket), b)
        for r in rides:
            if r["f0"] + r["blend"] <= f <= r["f1"]:
                joint = sc.objects[f"{r['who']}.{r['joint']}"].evaluated_get(skin.dg)
                at = np.array(joint.matrix_world.translation)
                shift = [r["offset"][0], 0, r["offset"][1]]
                note("rider", np.linalg.norm(at - top.mean(axis=0) - shift), b)
        if skin.covered():
            worst["bubble"] += 1
            where.setdefault("bubble", b)
        hits, gap = skin.meter()
        if gap is not None:
            worst["metered"] += 1
            if gap < worst["ear_gap"]:
                worst["ear_gap"], where["ear_gap"] = gap, b
        if hits:
            worst["meter"] += 1
            where.setdefault("meter", b)
    for opened, count in talk:
        if count and opened < 0.5 * count:
            worst["timing"] += 1
    failed = [key for key, limit in LIMITS.items() if worst[key] > limit]
    return dict(worst=worst, where=where, lines=[[*a, *t] for a, t in zip(lines, talk)], failed=failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("blend", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--step", type=int, default=1, help="every Nth trace frame, and all speech")
    parser.add_argument("--json", type=Path)
    a = parser.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()))
    result = measure(bpy.context.scene, load_trace(a.trace), a.step)
    text = json.dumps(result, indent=1)
    print(text)
    if a.json:
        a.json.write_text(text + "\n")
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
