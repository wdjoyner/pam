"""Adam's connected seat and trouser study; deliberately opt-in."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import trace2blender as replay
from library.blender.human import armature, build_human, importer, materials
from library.blender.human.spatial_correctives import corrected_offsets, compact_basis
from library.blender.eve.build_eve import studio

ANGLES = (0, 45, 52.5, 90, 120, 135, 150, 165)
BONES = ("pelvis-torso", "rhip-rknee", "rknee-rankle",
         "lhip-lknee", "lknee-lankle")


def smooth(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


def geometry(rig, config, skin=False):
    """Two ring lofts, a crotch bridge, and a shared closed waistband.

    The coincident traced hips are not split. The depth separation is a
    rest-mesh offset only. A single bridge joins the leg boundaries;
    the resulting perimeter is lofted to a pelvis-weighted waist.
    """
    n = config["sides"]
    verts, centers, weights, faces, compression = [], [], [], [], []
    side = rig["pam_facing"]
    shrink = config["skin_ratio"] if skin else 1.
    hip = np.array(rig.data.bones["pelvis-torso"].head_local)
    tops = []

    def point(v, c, w, compress=0.):
        idx = len(verts)
        verts.append(np.asarray(v))
        centers.append(np.asarray(c))
        weights.append(w)
        compression.append(compress)
        return idx

    def ring(c, lateral, depth, rx, ry, w, compress):
        return [point(c+shrink*(rx*math.cos(2*math.pi*j/n)*lateral+
                                ry*math.sin(2*math.pi*j/n)*depth),
                      c, w, compress) for j in range(n)]

    def bridge(a,b):
        for j in range(len(a)):
            k = (j+1)%len(a)
            faces.append((a[j], a[k], b[k], b[j]))

    for limb, index in (("r",1),("l",3)):
        near = (limb == "r") == (side == "right")
        offset = (-1 if near else 1)*config["leg_depth"]
        upper, lower = [rig.data.bones[BONES[k]] for k in (index,index+1)]
        depth = np.array((0.,1.,0.))
        u = np.array(upper.tail_local-upper.head_local)
        l = np.array(lower.tail_local-lower.head_local)
        U, L = np.linalg.norm(u), np.linalg.norm(l)
        previous = None
        for station, rx, ry in config["profile"]:
            # Keep the skin cap within the closed garment.
            t = station if not skin else min(station, .965)
            bone, v, length = (upper,u,U) if t <= 0 else (lower,l,L)
            axis = v/length
            lateral = np.cross(axis, depth)
            lateral /= np.linalg.norm(lateral)
            c = np.array(upper.tail_local) + t*v + offset*depth
            # station -1 is the hip, 0 knee, 1 ankle.
            knee = smooth(.5 + t/(2*config["knee_blend"]))
            pelvis = (1-smooth((t+1)/config["hip_blend"])) if t < 0 else 0.
            w = np.zeros(len(BONES))
            w[0] = pelvis
            w[index] = (1-pelvis)*(1-knee)
            w[index+1] = (1-pelvis)*knee
            row = ring(c,lateral,depth,rx,ry,w,
                       (1-smooth((t+1)/.5)) if t < 0 else 0.)
            if previous is None:
                tops.append(row)
            else:
                bridge(previous,row)
            previous = row
        faces.append(tuple(previous))

    # Find facing edges on the two proximal rings, then stitch them.
    a,b = tops
    def inner_edge(row, other):
        mid = np.mean([verts[k] for k in other],axis=0)
        j = min(range(n),key=lambda j: np.linalg.norm(
            (verts[row[j]]+verts[row[(j+1)%n]])/2-mid))
        return row[j],row[(j+1)%n]
    p,q = inner_edge(a,b)
    r,s = inner_edge(b,a)
    if np.linalg.norm(verts[p]-verts[r])+np.linalg.norm(verts[q]-verts[s]) > (
            np.linalg.norm(verts[p]-verts[s])+np.linalg.norm(verts[q]-verts[r])):
        r,s = s,r
    faces.append((p,q,s,r))
    # Remaining boundary of the two rings plus the bridge's side edges.
    adjacency = {k: [] for k in a+b}
    def edge(i,j):
        adjacency[i].append(j)
        adjacency[j].append(i)
    for row, removed in ((a,{p,q}),(b,{r,s})):
        for j in range(n):
            i,k = row[j],row[(j+1)%n]
            if {i,k} != removed:
                edge(i,k)
    edge(p,r)
    edge(q,s)
    assert all(len(v)==2 for v in adjacency.values())
    boundary = [a[0]]
    prev = None
    while True:
        nxt = next(k for k in adjacency[boundary[-1]] if k!=prev)
        if nxt == boundary[0]:
            break
        prev = boundary[-1]
        boundary.append(nxt)
    assert len(boundary)==2*n
    # Loft the joined boundary up to a waist ellipse. Parameterize by
    # perimeter order, not sorting vertices (which would tear the fork).
    c = hip + np.array((0.,0.,config["waist_height"]-(.04 if skin else 0)))
    radial = np.array(verts[boundary[0]])-hip
    phase = math.atan2(radial[1],radial[0])
    xy = np.array([verts[k][:2] for k in boundary])
    signed = np.sum(xy[:,0]*np.roll(xy[:,1],-1)-
                    xy[:,1]*np.roll(xy[:,0],-1))
    sign = 1 if signed > 0 else -1
    waist = []
    for j in range(len(boundary)):
        theta = phase+sign*2*math.pi*j/len(boundary)
        radial = np.array((config["waist_radius"][0]*math.cos(theta),
                           config["waist_radius"][1]*math.sin(theta),0.))
        waist.append(point(c+shrink*radial,c,np.eye(len(BONES))[0]))
    bridge(boundary,waist)
    faces.append(tuple(waist))
    return (np.array(verts), np.array(centers), np.array(weights),
            faces, np.array(compression))


def bind(rig, config, slot, name, skin=False):
    V,C,W,F,compression = geometry(rig,config,skin)
    mesh = bpy.data.meshes.new(rig.name+"_"+name)
    mesh.from_pydata(V.tolist(),[],F)
    mesh.update()
    # The two mirrored variants retain their own outward winding.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if not all(e.is_manifold for e in bm.edges):
        raise ValueError("Nonmanifold garment")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if not np.allclose(np.asarray([tuple(v.co) for v in mesh.vertices]),V,atol=1e-6):
        raise ValueError("Normal recalculation changed vertex order")
    obj = bpy.data.objects.new(mesh.name,mesh)
    rig.users_collection[0].objects.link(obj)
    obj.parent = rig
    mesh.materials.append(slot)
    for poly in mesh.polygons:
        poly.use_smooth = True
    for i,name in enumerate(BONES):
        group = obj.vertex_groups.new(name=name)
        for k in np.flatnonzero(W[:,i]):
            group.add([int(k)],float(W[k,i]),"REPLACE")
    mod = obj.modifiers.new("Linear blend","ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = False
    return obj,V,C,W,compression


def transforms(rig):
    return np.array([np.array(rig.pose.bones[k].matrix @
                              rig.data.bones[k].matrix_local.inverted())
                     for k in BONES])


def pose_metrics(rig):
    """True spatial bend, independent of the importer's bone roll."""
    def unit(k):
        b = rig.pose.bones[k]
        return (b.tail-b.head).normalized()
    down = -unit(BONES[0])
    hip = [math.degrees(down.angle(unit(BONES[i]))) for i in (1,3)]
    knee = [math.degrees(unit(BONES[i]).angle(unit(BONES[i+1]))) for i in (1,3)]
    return hip,knee


def bake(scene,rig,layers,config):
    frames, samples = [], [[] for _ in layers]
    metrics, misses = [], [0.]*len(layers)
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        if rig.hide_render:
            continue
        frames.append(frame)
        hip,knee = pose_metrics(rig)
        metrics.append(dict(frame=frame,hip=hip,knee=knee))
        T = transforms(rig)
        for i,(_,V,C,W,compression) in enumerate(layers):
            seat = W[:,1:3].sum(axis=1)*smooth(max(0.,hip[0]-25)/65)
            seat += W[:,3:5].sum(axis=1)*smooth(max(0.,hip[1]-25)/65)
            squeeze = 1-config["seat_compression"]*compression*seat
            d,miss = corrected_offsets(V,C,W,T,compression=squeeze)
            samples[i].append(d)
            misses[i] = max(misses[i],miss)
    result = []
    for i,(obj,V,_,_,_) in enumerate(layers):
        obj.shape_key_add(name="Basis")
        keys,coeffs,error = compact_basis(samples[i],config["rank"],
                                          config["tolerance"]) if frames else ([],[],0.)
        for j,(delta,values) in enumerate(zip(keys,coeffs)):
            key = obj.shape_key_add(name=f"Spatial {j+1:02}",from_mix=False)
            key.slider_min,key.slider_max = -1.,1.
            key.data.foreach_set("co",(V+delta).astype(np.float32).ravel())
            for f,value in zip(frames,values):
                key.value = float(value)
                key.keyframe_insert("value",frame=f)
        if keys:
            for curve in replay._id_fcurves(obj.data.shape_keys):
                for p in curve.keyframe_points:
                    p.interpolation = "LINEAR"
        result.append(dict(mesh=obj.name,keys=len(keys),bind_residual=error,
                           regularization_miss=misses[i],vertices=len(V)))
    # Copy the already solved facing/visibility schedule to the meshes.
    curve = next(fc for fc in replay._id_fcurves(rig) if fc.data_path=="hide_render")
    seq = [((p.co.x-1)/scene.render.fps,p.co.y<.5) for p in curve.keyframe_points]
    replay.key_visibility([x[0] for x in layers],seq,scene.render.fps)
    return dict(layers=result,poses=metrics)


def study(scene,data,opt):
    joints = armature.RIG["joints"]
    targets = []
    labels = []
    for side in ("right","left"):
        sign = 1 if side=="right" else -1
        for hip,knee,up,low in [(0,a,1.,1.) for a in ANGLES]+[
                (a,a,1.,1.) for a in ANGLES[1:]]+[
                (90,90,.50,1.40),(75,52.5,.60,1.20)]:
            j = armature.variant_joints(data,side)
            for limb in ("r","l"):
                h = np.array(j[limb+"hip"])
                U = data["bones"][limb+"hip-"+limb+"knee"]["length"]*up
                L = data["bones"][limb+"knee-"+limb+"ankle"]["length"]*low
                a,b = map(math.radians,(hip,hip-knee))
                k = h+np.array((sign*U*math.sin(a),0.,-U*math.cos(a)))
                j[limb+"knee"] = k
                j[limb+"ankle"] = k+np.array((sign*L*math.sin(b),0.,-L*math.cos(b)))
            targets.append([[j[k][0],j[k][2]] for k in joints])
            labels.append(dict(frame=len(targets),side=side,hip=hip,knee=knee,
                               upper=up,lower=low))
    scene.frame_end = len(targets)
    T = dict(body_scales={"adam":[[0,1,1,1]]},
             cast={"adam":{"joints":joints}},visibility={"adam":[[0,True]]})
    stats = importer.add_armatures(bpy,scene,T,opt,[("adam","adam")],
                                   lambda name,frames: targets,replay.key_visibility,
                                   replay._fcurve,replay.write_fcurve)
    return stats,labels,targets,joints


def diagnostic_camera(scene,objects,three_quarter):
    graph = bpy.context.evaluated_depsgraph_get()
    points = [o.matrix_world@Vector(v) for ob in objects
              for o in [ob.evaluated_get(graph)] for v in o.bound_box]
    lo,hi = [Vector([f(v[i] for v in points) for i in range(3)])
             for f in (min,max)]
    center = (lo+hi)/2
    cam = scene.camera
    direction = Vector((.65,-1,.22) if three_quarter else (0,-1,0))
    cam.location = center+direction.normalized()*8
    cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(3.1,(hi-lo).length*1.35)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--trace",type=Path)
    p.add_argument("--actor",default="adam")
    p.add_argument("--look",choices=("paint","fabric"),default="paint")
    p.add_argument("--lift",action="store_true")
    p.add_argument("--render",action="store_true")
    p.add_argument("--eevee",action="store_true")
    p.add_argument("--frames",nargs="+",type=int,help="Blender frames (one-based)")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    out = args.output.resolve()/args.look/("lift" if args.lift else "planar")
    out.mkdir(parents=True,exist_ok=True)
    config = json.loads((HERE/"adam.json").read_text())["seat"]
    data = build_human.load_asset("adam")
    opt = replay.Options()
    opt.armatures = args.actor+"=adam"
    opt.tilt = 0
    opt.lift = args.lift
    opt.hips = 1
    opt.locomotion = "exact"
    opt.footlock = False
    opt.bob = 0
    if args.trace:
        # Keep the untouched rigid build as the comparison file; reuse
        # its real chair geometry and already animated armature objects.
        stats = replay.build(str(args.trace),str(out/"rigid-control.blend"),opt)["_armatures"]
        scene = bpy.context.scene
        T = replay.load_trace(str(args.trace))
        T["_floor_lift"] = opt.floor_lift
        joints = T["cast"][args.actor]["joints"]
        targets = replay.sample_character(args.actor,T,replay.load_rates(T),opt,
                                          np.arange(1,scene.frame_end+1))
        labels = []
        for col in scene.collection.children:
            if col.name not in ("props",args.actor+"_armature"):
                col.hide_render = True
        for obj in scene.objects:
            if obj.type=="CAMERA" or obj.type=="LIGHT":
                obj.hide_render = True
        # A diagnostic camera must not inherit the production camera keys.
    else:
        if args.actor!="adam":
            p.error("--actor requires --trace")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = opt.fps
        stats,labels,targets,joints = study(scene,data,opt)
    data["variants"] = {side:args.actor+"_facing_"+side for side in ("right","left")}
    slots = materials.palette(config["colors"],args.look)
    reports = {}
    objects = []
    for side,name in data["variants"].items():
        rig = bpy.data.objects[name]
        layers = [bind(rig,config,slots["MAT_SKIN"],"underbody",True),
                  bind(rig,config,slots["MAT_TROUSERS"],"trousers")]
        reports[side] = bake(scene,rig,layers,config)
        objects.extend(x[0] for x in layers)
    before = set(scene.objects)
    studio(scene,"BLENDER_EEVEE_NEXT" if args.eevee else "CYCLES")
    # Ensure diagnostic lights and camera are not in a hidden rigid collection.
    diagnostic = bpy.data.collections.new("Adam diagnostic studio")
    scene.collection.children.link(diagnostic)
    for o in set(scene.objects)-before:
        for col in list(o.users_collection):
            col.objects.unlink(o)
        diagnostic.objects.link(o)
    scene.render.resolution_x = scene.render.resolution_y = 640
    frames = args.frames or ([1,4,11,15,16,17,18,21,28,33,34] if not args.trace else
                              [next((x["frame"] for v in reports.values()
                                     for x in v["poses"]),1)])
    if any(not scene.frame_start<=f<=scene.frame_end for f in frames):
        p.error("Frame outside study")
    scene.frame_set(frames[0])
    visible = [o for o in objects if not o.hide_render]
    if visible:
        diagnostic_camera(scene,visible,False)
    expected = {str(i+1):{k:[float(x) for x in targets[i][j]]
                          for j,k in enumerate(joints) if k.endswith(("hip","knee","ankle"))}
                for i in range(len(targets))}
    for name,value in (("adam.manifest",data),("import",stats),("projection",expected),
                       ("build",dict(blender=bpy.app.version_string,look=args.look,
                                     lift=args.lift,labels=labels,frames=frames,
                                     reports=reports,config=config))):
        (out/(name+".json")).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"adam.blend"))
    if args.render:
        for f in frames:
            scene.frame_set(f)
            visible = [o for o in objects if not o.hide_render]
            if not visible:
                continue
            for view in ("side","three-quarter"):
                diagnostic_camera(scene,visible,view=="three-quarter")
                scene.render.filepath = str(out/f"seat-{f:04}-{view}.png")
                bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
