"""Milestone 10c. Read the turn frames of the saved Eve arm study.

Run in Blender (or with the bpy module) by tests/test_eve_turn.py:

    blender -b --python tests/blender_eve_turn_probe.py -- STUDY.blend OUT.json

It measures and writes; the test decides.  On each frame asked for, and
for each facing variant: whether the armature and its meshes are hidden,
and for the variant shown

* the sleeve: its material pass indices (found by pass index, never by
  a mesh name; 2.8 of pam-milestone-10.tex) and its mean depth;
* the marked cuff: where the centroid of the MAT_CUFF faces lies along
  the forearm bone (0 at the elbow, 1 at the wrist) and how far off
  the bone's axis, in units of the bone's length;
* the lettered mark: three sleeve vertices on the cuff, A, B a few
  rings farther down the arm and C a few vertices round the ring from
  A, on the side of the sleeve toward the camera.  They are the corner
  of a letter L.  Reported: whether each is the first surface a ray
  from the camera meets, whether its normal points at the camera, and
  the letter's handedness on the screen (the sign of AB x AC seen from
  the camera).  A variant built by negating x alone would show the
  letter mirrored: the sign would change.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library.blender.human.armature import MATERIALS  # noqa: E402

CUFF, SKIN = MATERIALS["MAT_CUFF"], MATERIALS["MAT_SKIN"]
FOREARM = "relbow-rwrist"
EPS = 1e-4


def evaluated(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    M = ev.matrix_world
    verts = [M @ v.co for v in ev.data.vertices]
    R = M.to_3x3().inverted().transposed()
    normals = [(R @ v.normal).normalized() for v in ev.data.vertices]
    faces = [tuple(p.vertices) for p in ev.data.polygons]
    return ev.data, verts, normals, faces


def passes(obj):
    return [m.pass_index for m in obj.data.materials]


def sleeve_of(rig):
    """(skin, sleeve) meshes of a variant, told apart by pass index."""
    sleeve = [o for o in rig.children if CUFF in passes(o)]
    skin = [o for o in rig.children if passes(o) == [SKIN]]
    assert len(sleeve) == 1 and len(skin) == 1, rig.name
    return skin[0], sleeve[0]


def measure(rig, sides):
    skin, sleeve = sleeve_of(rig)
    mesh, V, Nrm, F = evaluated(sleeve)
    _, SV, _, SF = evaluated(skin)
    trees = [BVHTree.FromPolygons(V, F), BVHTree.FromPolygons(SV, SF)]
    slot = passes(sleeve).index(CUFF)
    cuff = [p for p in mesh.polygons if p.material_index == slot]
    c = sum((V[i] for p in cuff for i in p.vertices), Vector()) \
        / sum(len(p.vertices) for p in cuff)
    bone = rig.pose.bones[FOREARM]
    head, tail = rig.matrix_world @ bone.head, rig.matrix_world @ bone.tail
    axis = tail - head
    t = (c - head).dot(axis) / axis.length_squared
    off = ((c - head) - t * axis).length / axis.length

    # the lettered mark, on the cuff's rings, camera side (ring vertex
    # 3/4 of the way round is the one nearest the camera)
    ring = min(p.index for p in cuff) // sides + 1
    j = 3 * sides // 4
    idx = {"A": ring * sides + j - 2, "B": (ring + 2) * sides + j - 2,
           "C": ring * sides + j + 2}
    P = {k: V[i] for k, i in idx.items()}
    first = {}
    for k, p in P.items():
        hits = [tr.ray_cast((p.x, -50.0, p.z), (0, 1, 0))[0] for tr in trees]
        ys = [h.y for h in hits if h is not None]
        first[k] = bool(ys) and abs(min(ys) - p.y) < EPS
    ab, ac = P["B"] - P["A"], P["C"] - P["A"]
    cross = ab.x * ac.z - ab.z * ac.x       # screen: x right, z up
    return {
        "sleeve_pass": sorted(passes(sleeve)),
        "skin_pass": passes(skin),
        "depth": sum(v.y for v in V) / len(V),
        "scale": rig.scale.x,
        "cuff_t": t, "cuff_off": off,
        "cuff_center": [c.x, c.z],
        "mark": {k: [p.x, p.y, p.z] for k, p in P.items()},
        "mark_first": first,
        "mark_normal_y": {k: Nrm[i].y for k, i in idx.items()},
        "mark_handedness": cross / (ab.length * ac.length),
    }


def main():
    blend, out = sys.argv[sys.argv.index("--") + 1:][:2]
    rest = sys.argv[sys.argv.index("--") + 3:]
    if bpy.data.filepath != blend:
        bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    build = json.loads((Path(blend).parent / "build.json").read_text())
    sides = build["arm"]["sides"]
    frames = [int(x) for x in rest[0].split(",")] if rest \
        else list(range(1, sc.frame_end + 1))
    rigs = sorted((o for o in bpy.data.objects
                   if o.type == "ARMATURE" and "pam_facing" in o),
                  key=lambda o: o["pam_facing"])
    rows = []
    for f in frames:
        sc.frame_set(f)
        row = {"frame": f, "variants": {}}
        for rig in rigs:
            objs = [rig, *rig.children]
            v = {"hidden": [bool(o.hide_render) for o in objs],
                 "hidden_viewport": [bool(o.hide_viewport) for o in objs]}
            if not rig.hide_render:
                v.update(measure(rig, sides))
            row["variants"][rig["pam_facing"]] = v
        rows.append(row)
    Path(out).write_text(json.dumps({"frames": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
