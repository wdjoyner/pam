"""Saved-file geometry diagnostics for the Adam seat study.

Run with Blender or bpy. Structural regressions raise immediately.
Artistic/geometric findings are recorded, with --strict available to
turn the flagged geometry findings into test failures.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def evaluated(obj,graph):
    o = obj.evaluated_get(graph)
    mesh = o.to_mesh()
    try:
        vertices = [o.matrix_world@v.co for v in mesh.vertices]
        polygons = [tuple(p.vertices) for p in mesh.polygons]
        normal_min = min((p.normal.length for p in mesh.polygons),default=0.)
        area_min = min((p.area for p in mesh.polygons),default=0.)
        return vertices,BVHTree.FromPolygons(vertices,polygons),normal_min,area_min
    finally:
        o.to_mesh_clear()


def area(tree,center,radius):
    """Orthographic mask area inside a fixed joint-centered disk."""
    step = radius/30
    hits = 0
    for i in range(-30,31):
        for j in range(-30,31):
            if i*i+j*j<=900:
                start = Vector((center.x+i*step,center.y-10,center.z+j*step))
                if tree.ray_cast(start,Vector((0,1,0)))[0] is not None:
                    hits += 1
    return hits*step*step


def main():
    p = argparse.ArgumentParser()
    p.add_argument("blend",type=Path)
    p.add_argument("--strict",action="store_true")
    p.add_argument("--trace",type=Path,help="Independent Replay comparison on source frames")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.blend))
    scene = bpy.context.scene
    expected = json.loads(args.blend.with_name("projection.json").read_text())
    replay = None
    if args.trace:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from trace_replay import Replay
        replay = Replay(json.loads(args.trace.read_text()))
        actor, = json.loads(args.blend.with_name("import.json").read_text())
    config = json.loads(args.blend.with_name("build.json").read_text())["config"]
    count = config["sides"]*len(config["profile"])
    rigs = [o for o in scene.objects if o.type=="ARMATURE" and
            "pam_facing" in o and any(c.name.endswith("_trousers") for c in o.children)]
    assert len(rigs)==2
    layers = {r.name:sorted([o for o in r.children if o.type=="MESH"],
                            key=lambda o:o.name) for r in rigs}
    topology = {}
    for rig in rigs:
        assert len(layers[rig.name])==2
        for o in layers[rig.name]:
            assert len(o.modifiers)==1 and o.modifiers[0].object==rig
            assert not o.modifiers[0].use_deform_preserve_volume
            assert o.data.materials[0].pass_index in (10,31)
            assert len(o.data.shape_keys.key_blocks)<=1+config["rank"]
            topology[o.name] = [set(p.vertices) for p in o.data.polygons]
            for v in o.data.vertices:
                assert abs(sum(g.weight for g in v.groups)-1)<1e-6
    chair = [o for o in scene.objects if o.type=="MESH" and
             o.parent and any(c.name.endswith(".seat") for c in o.parent.children)
             and o.name.startswith("prop.")]
    rows,flags,snapshots = [],[],{}
    for f in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        active = [r for r in rigs if not r.hide_render]
        assert len(active)<=1,(f,"both facings visible")
        for rig in rigs:
            for o in layers[rig.name]:
                assert o.hide_viewport==o.hide_render==rig.hide_render,(f,o.name)
        if not active:
            continue
        rig = active[0]
        cloth = next(o for o in layers[rig.name] if o.data.materials[0].pass_index==31)
        skin = next(o for o in layers[rig.name] if o.data.materials[0].pass_index==10)
        vertices,tree,norm,face_area = evaluated(cloth,graph)
        inner,inner_tree,_,_ = evaluated(skin,graph)
        scale = rig.scale.x
        joint = {}
        for limb in ("l","r"):
            for label,bone,tail in (("hip",limb+"hip-"+limb+"knee",False),
                                    ("knee",limb+"hip-"+limb+"knee",True),
                                    ("ankle",limb+"knee-"+limb+"ankle",True)):
                pb = rig.pose.bones[bone]
                joint[limb+label] = rig.matrix_world@(pb.tail if tail else pb.head)
        projection_error = max(math.hypot(v.x-expected[str(f)][k][0],
                                          v.z-expected[str(f)][k][1])
                               for k,v in joint.items())
        replay_error = None
        if replay and f%2:
            reference = replay.joints(actor,(f-1)//2)
            replay_error = max(math.dist(v.xz,reference[k]) for k,v in joint.items())
            if replay_error>.002:
                flags.append(f)
        if projection_error>.002:
            flags.append(f)
        leaks = len(tree.overlap(inner_tree))
        # Surface overlap and projected skin leak are different diagnostics.
        projected_leaks = 0
        coords = np.asarray(vertices)
        lo,hi = coords.min(axis=0),coords.max(axis=0)
        for x in np.linspace(lo[0],hi[0],35):
            for z in np.linspace(lo[2],hi[2],55):
                start = Vector((x,lo[1]-2,z))
                c = tree.ray_cast(start,Vector((0,1,0)))
                s = inner_tree.ray_cast(start,Vector((0,1,0)))
                if s[0] is not None and (c[0] is None or s[3]<c[3]-1e-5):
                    projected_leaks += 1
        contact = []
        for seat in chair:
            if seat.hide_render:
                continue
            sv,st,_,_ = evaluated(seat,graph)
            a = np.asarray(sv)
            sl,sh = a.min(axis=0),a.max(axis=0)
            over = coords[(coords[:,0]>=sl[0])&(coords[:,0]<=sh[0])&
                          (coords[:,1]>=sl[1])&(coords[:,1]<=sh[1])]
            # Signed gap to the actual seat top for vertices above its
            # footprint. Report crossings separately (legs may pass below).
            gap = float(np.min(np.abs(over[:,2]-sh[2]))) if len(over) else None
            # Only the hip neighborhood is relevant to sitting support.
            h = (joint["lhip"]+joint["rhip"])/2
            near = over[np.linalg.norm(over-np.asarray(h),axis=1)<.45*scale]
            hip_gap = float(np.min(near[:,2]-sh[2])) if len(near) else None
            # A cloth correction cannot clear a solid pierced by its
            # supporting bone while still enclosing that bone.
            crossings = []
            for limb in ("l","r"):
                for start,end in (("hip","knee"),("knee","ankle")):
                    a,b = joint[limb+start],joint[limb+end]
                    if st.ray_cast(a,(b-a).normalized(),(b-a).length)[0] is not None:
                        crossings.append(limb+start+"-"+limb+end)
            contact.append(dict(prop=seat.name,triangles=len(tree.overlap(st)),
                                bone_crossings=crossings,
                                skin_hits=len(inner_tree.overlap(st)),
                                closest_top=gap,hip_signed_gap=hip_gap))
        joint_depth = [v.y for v in joint.values()]
        excess = max(min(joint_depth)-lo[1],hi[1]-max(joint_depth))
        # Each leg must be assessed against its own depth interval.
        limb_excess = {}
        for i,limb in enumerate(("r","l")):
            y = coords[i*count:(i+1)*count,1]
            depths = [v.y for k,v in joint.items() if k.startswith(limb)]
            limb_excess[limb] = float(max(min(depths)-y.min(),y.max()-max(depths))/scale)
        faces = topology[cloth.name]
        hits = [(a,b) for a,b in tree.overlap(tree) if a<b and faces[a].isdisjoint(faces[b])]
        skin_faces = topology[skin.name]
        inner_hits = sum(a<b and skin_faces[a].isdisjoint(skin_faces[b])
                         for a,b in inner_tree.overlap(inner_tree))
        if hits or inner_hits or max(limb_excess.values())>.24:
            flags.append(f)
        # Vector area of each transverse polygon in 3D, normalized by
        # its regular elliptical rest polygon. Exclude waist and caps.
        n = config["sides"]
        rings = coords[:2*count].reshape(2,-1,n,3)
        rings = rings-rings.mean(axis=2,keepdims=True)
        area_vectors = np.cross(rings,np.roll(rings,-1,axis=2)).sum(axis=2)
        t,rx,ry = np.asarray(config["profile"]).T
        ratios = np.linalg.norm(area_vectors,axis=2)/(n*math.sin(2*math.pi/n)*rx*ry*scale**2)
        sections = dict(knee=float(ratios[:,t==0].min()),
                        thigh=float(ratios[:,(t<0)&(t>-1)].min()))
        row = dict(sections=sections,self_hits=len(hits),self_examples=hits[:3],
                   inner_self_hits=inner_hits,limb_excess=limb_excess,replay_error=replay_error,frame=f,side=rig["pam_facing"],
                   joint_area={k:area(tree,v,.32*scale) for k,v in joint.items()
                               if not k.endswith("ankle")},
                   projected_joint_error=projection_error,
                   skin_intersections=leaks,projected_skin_leaks=projected_leaks,
                   normal_min=norm,face_area_min=face_area,
                   depth_excess=float(excess),chair=contact)
        rows.append(row)
        if leaks or projected_leaks or face_area<1e-9 or norm<.99 or excess>.24*scale:
            flags.append(f)
        if any(c["triangles"] or c["skin_hits"] for c in contact):
            flags.append(f)
        assert np.isfinite(coords).all()
        snapshots[f] = coords
    # Seek backwards through representative poses; no previous-frame state.
    for f in list(snapshots)[::-max(1,len(snapshots)//20)]:
        scene.frame_set(f)
        rig = next(r for r in rigs if not r.hide_render)
        cloth = next(o for o in layers[rig.name] if o.data.materials[0].pass_index==31)
        v,_,_,_ = evaluated(cloth,bpy.context.evaluated_depsgraph_get())
        assert np.allclose(v,snapshots[f],atol=2e-5,rtol=0),(f,"seek")
    baseline = {}
    for row in rows:
        ref = baseline.setdefault(row["side"],row["joint_area"])
        row["area_change"] = {k:(v/ref[k]-1) if ref[k] else None
                              for k,v in row["joint_area"].items()}
        if any(v is not None and abs(v)>.1 for v in row["area_change"].values()):
            row["area_review"] = True
    report = dict(blender=bpy.app.version_string,frames=rows,
                  geometry_flags=sorted(set(flags)),
                  seek_frames=len(list(snapshots)[::-max(1,len(snapshots)//20)]))
    args.blend.with_name("qa.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Adam QA: visible frames",len(rows),"geometry flags",len(set(flags)))
    if args.strict:
        assert not flags,sorted(set(flags))


if __name__=="__main__":
    main()
