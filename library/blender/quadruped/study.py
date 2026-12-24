"""Standalone acceptance fixture. Run from the repo root with python -m."""
import gzip
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from trace_replay import Replay
from . import contract as c, rig

CASES = {"shepard": ("abe-isaac_scene3", [612, 508, 500, 612]),
         "donkey": ("balak-balaam_scene1_staged", [241, 440, 560, 241])}


def samples(m, support_drop=0):
    """Rest and mirrored replay fixtures, with no state from earlier frames."""
    asset = m["asset"]
    scene, frames = CASES[asset]
    path = c.HERE.parent/"review-11a/traces"/(scene+".trace.json.gz")
    r = Replay(json.loads(gzip.decompress(path.read_bytes())))
    info = r.T["cast"][asset]
    animal = info["animal"]
    for sign in (1,-1):
        for k in (1., .65):
            j = {n:(sign*m["rest"][n][0]*k, m["rest"][n][2]*k)
                 for n in m["traced"]}
            yield j, k, c.solve(m["build"], j, "right" if sign==1 else "left", k, support_drop=support_drop)
    for f in frames:
        face = r.face(asset,f)
        j = r.joints(asset,f)
        k = face.get("k", animal["size"])
        p = c.solve(m["build"], j, face.get("facing",animal["facing"]), k,
                    face, info["head_radius"], depth=-.85, support_drop=support_drop)
        parts = r.animal_points(asset,f)
        for n in ("mouth","nose","withers","back"):
            assert max(abs(p["socket."+n][[0,2]]-parts[n])) < 1e-8
        yield j, k, p


def build(path, support_drop=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_end = 8
    for asset in CASES:
        m = c.load(asset)
        arm = rig.create(m, asset, sc.collection)
        skin = rig.proxy(arm, m, support_drop=support_drop)
        for f, (_, k, p) in enumerate(samples(m, support_drop), 1):
            rig.key(arm, m, p, k, f)
        rig.finish(arm)
        if asset=="donkey":
            bpy.ops.mesh.primitive_cube_add(size=1)
            rider = bpy.context.object
            rider.name = "seat_test"
            for v in rider.data.vertices:
                v.co.x *= .18
                v.co.y = (v.co.y+.5)*.25
                v.co.z *= .18
            con = rider.constraints.new("COPY_TRANSFORMS")
            con.target, con.subtarget = arm, "socket.saddle"
            rider.data.materials.append(rig.material("rider", "#a35572"))
        # Separate display collections for inspection without changing coordinates.
        group = bpy.data.collections.new(asset + " study")
        sc.collection.children.link(group)
        for obj in ([arm, skin, rider] if asset=="donkey" else [arm, skin]):
            group.objects.link(obj)
            sc.collection.objects.unlink(obj)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


def verify(path, support_drop=0):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    worst = dict(joint=0., control=0., socket=0., sole=0., rider=0., seek=0.)
    for asset in CASES:
        m = c.load(asset)
        expected = list(samples(m, support_drop))
        saved = {}
        for f in [*range(1,9), 6, 3, 8, 1, 5, 2, 7, 4]:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            arm = sc.objects[asset].evaluated_get(dg)
            obj = sc.objects[asset+".proxy"].evaluated_get(dg)
            j,k,p = expected[f-1]
            got = {}
            for b in m["bones"]:
                pb = arm.pose.bones[b["id"]]
                for n,v in ((b["start"],pb.head),(b["end"],pb.tail)):
                    kind = "socket" if n.startswith("socket.") else (
                        "joint" if n in j else "control")
                    err = (v-Vector(p[n])).length
                    worst[kind] = max(worst[kind],err)
                    got[n] = v.copy()
            assert set(j) <= got.keys()
            for n, (x,z) in j.items():
                assert abs(got[n].x-x)<.002 and abs(got[n].z-z)<.002
            for paw, i in obj["sole_indices"].items():
                vs = [obj.data.vertices[t].co for t in range(i,i+4)]
                center = sum(vs, Vector())/4
                target = Vector(p[paw]) - Vector((0,0,support_drop))
                worst["sole"] = max(worst["sole"],(center-target).length)
                assert max(abs(v.z-target.z) for v in vs)<.005
                if f<=4:
                    assert min(v.co.z for v in obj.data.vertices)>-support_drop-.005
            if asset=="donkey":
                top = obj["seat_top"]
                corners = [obj.data.vertices[i].co for i in range(top,top+4)]
                saddle = Vector(p["socket.saddle"])
                for v in corners:
                    dx,dy,dz = v-saddle
                    assert abs(abs(dx)-.20*k)<1e-5
                    assert abs(abs(dy)-.14*k)<1e-5
                    assert abs(dz)<1e-5
                rider = sc.objects["seat_test"].evaluated_get(dg)
                bottom = [rider.matrix_world @ v.co for v in rider.data.vertices if v.co.y == 0]
                assert len(bottom) == 4
                base = sum(bottom, Vector()) / 4
                worst["rider"] = max(worst["rider"],(base-Vector(p["socket.saddle"])).length)
            if f in saved:
                worst["seek"] = max(worst["seek"],max(
                    (v-saved[f][n]).length for n,v in got.items()))
            saved[f] = got
    print(json.dumps(worst))
    assert max(worst.values())<.0001
    return worst


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    drop = float(sys.argv[2]) if len(sys.argv)>2 else 0.
    build(path, drop)
    verify(path, drop)
