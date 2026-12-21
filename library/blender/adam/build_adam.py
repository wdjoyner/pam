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
from library.blender.human.spatial_correctives import compact_basis, solve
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
    verts, weights, faces = [], [], []
    side = rig["pam_facing"]
    shrink = config["skin_ratio"] if skin else 1.
    hip = np.array(rig.data.bones["pelvis-torso"].head_local)
    tops = []

    def point(v, w):
        idx = len(verts)
        verts.append(np.asarray(v))
        weights.append(w)
        return idx

    def ring(c, lateral, depth, rx, ry, w):
        return [point(c+shrink*(rx*math.cos(2*math.pi*j/n)*lateral+
                                ry*math.sin(2*math.pi*j/n)*depth),
                      w) for j in range(n)]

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
            v, length = (u,U) if t <= 0 else (l,L)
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
            row = ring(c,lateral,depth,rx,ry,w)
            if previous is None:
                tops.append(row)
            else:
                bridge(previous,row)
            previous = row
        faces.append(tuple(previous))

    if skin:
        faces.extend(tuple(row) for row in tops)
        return np.array(verts), np.array(weights), faces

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
    c = hip + np.array((0.,0.,config["waist_height"]))
    radial = np.array(verts[boundary[0]])-hip
    xy = np.array([verts[k][:2] for k in boundary])
    signed = np.sum(xy[:,0]*np.roll(xy[:,1],-1)-
                    xy[:,1]*np.roll(xy[:,0],-1))
    sign = 1 if signed > 0 else -1
    phase = math.copysign(math.pi/4,radial[1])
    waist = []
    for j in range(len(boundary)):
        theta = phase+sign*2*math.pi*j/len(boundary)
        radial = np.array((config["waist_radius"][0]*math.cos(theta),
                           config["waist_radius"][1]*math.sin(theta),0.))
        waist.append(point(c+radial,np.eye(len(BONES))[0]))
    bridge(boundary,waist)
    faces.append(tuple(waist))
    return np.array(verts), np.array(weights), faces


def bind(rig, config, slot, name, skin=False):
    V,W,F = geometry(rig,config,skin)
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
    return obj,V,W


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


def bend(a, b, distances, limit, radius):
    """Circular fillet between spatial unit tangents, sampled by signed
    distance from the pivot. Return frame rotations and safe inside widths.
    """
    axis = np.cross(a,b)
    sine = np.linalg.norm(axis)
    angle = math.atan2(sine, a@b)
    slope = max(1e-7, math.tan(angle/2))
    trim = min(limit, radius*slope)
    r = trim/slope
    axis /= max(1e-12,sine)
    K = np.cross(axis,np.eye(3)).T
    t = np.clip(.5+.5*distances/trim,0,1)*angle
    R = (np.eye(3)+np.sin(t)[:,None,None]*K+
         (1-np.cos(t))[:,None,None]*(K@K))
    centers = (np.minimum(distances,-trim)[:,None]*a+
               r*(np.sin(t)[:,None]*a+(1-np.cos(t))[:,None]*(K@a))+
               np.maximum(distances-trim,0)[:,None]*b)
    return centers,R,np.maximum(r,abs(distances)/slope),R@(K@a)


def target(rig, config, V, skin):
    """Sweep both shells along the same fillets in posed armature space."""
    n = config["sides"]
    profile = np.array(config["profile"])
    theta = np.arange(n)*2*math.pi/n
    down = np.array([0.,0.,-1.])
    result = []
    pelvis = np.array(rig.pose.bones[BONES[0]].head)
    waist_width = config["waist_radius"][0]
    for i in (1,3):
        thigh,shin = [rig.pose.bones[k] for k in BONES[i:i+2]]
        h,k,end = map(np.array,(thigh.head,thigh.tail,shin.tail))
        # Optional presentation ankle for the full figure. The original
        # traced bone remains available for replay and endpoint checks.
        if "ankle_floor" in config:
            end[2] = max(end[2], (config["ankle_floor"]-rig.location.z)/rig.scale.z)
        u,l = k-h,end-k
        U,L = np.linalg.norm(u),np.linalg.norm(l)
        u,l = u/U,l/L
        t,rx,ry = profile.T.copy()
        if skin:
            t[-1] = .965
            t[0] += .025
        d = np.where(t<0,t*U,t*L)
        hip_d = np.where(t<-1,(1+t)*1.2,(1+t)*U)
        hc,hr,hw,hn = bend(down,u,hip_d,min(.19,.4*U),.23)
        waist_width = min(waist_width,hw[0]*.78)
        kc,kr,kw,kn = bend(u,l,d,min(.18,.42*min(U,L)),.20)
        proximal = t<-.5
        centers = np.where(proximal[:,None],h+hc,k+kc)
        # Blend the separated hips back to the common waistband.
        centers += np.clip(-t/.3-2.86,0,1)[:,None]*(pelvis-h)
        R = np.where(proximal[:,None,None],hr,kr@hr[-1])
        # Compress only the inside of each bend along its curvature
        # normal. Shift both shells together to keep the outside full.
        left,right = rx.copy(),rx.copy()
        for normal,width,active in ((hn,hw,t<=0),(kn,kw,t>=-1)):
            along = np.einsum("ni,ni->n",normal,R[:,:,0])
            limit = width*.80
            left = np.where(active & (along<0),np.minimum(left,limit),left)
            right = np.where(active & (along>0),np.minimum(right,limit),right)
        # Restore part of the lost section on the outside only when
        # the opposite bend leaves that side free.
        left += np.where(left == rx, .45*(rx-right), 0.)
        right += np.where(right == rx, .45*np.maximum(0.,rx-left), 0.)
        centers += ((right-left)/2)[:,None]*R[:,:,0]
        rx = (right+left)/2
        sign = -1 if (i==1)==(rig["pam_facing"]=="right") else 1
        # At a double fold neither side may expand laterally. Use the
        # space between the legs while preserving the outer envelope.
        extra = .020*np.clip((.65-rx/profile[:,1])/.25,0.,1.)
        ry += extra
        centers[:,1] += sign*(config["leg_depth"]-extra)
        shrink = config["skin_ratio"] if skin else 1.
        rings = centers[:,None,:]+shrink*(
            (rx[:,None]*np.cos(theta))[:,:,None]*R[:,None,:,0]+
            (ry[:,None]*np.sin(theta))[:,:,None]*R[:,None,:,1])
        result.append(rings.reshape(-1,3))
    if not skin:
        waist = V[-2*n:]+pelvis-np.array(rig.data.bones[BONES[0]].head_local)
        # The rising thigh needs room in front of the waistband.
        waist[:,0] = pelvis[0]+(waist[:,0]-pelvis[0])*(waist_width/config["waist_radius"][0])
        result.append(waist)
    return np.vstack(result)


def support(rig, seats, config, goals):
    """Compress each ring against the chair, sharing the cloth displacement
    field with the skin. Leave the skeleton and prop animation untouched.
    """
    hip = np.array(rig.pose.bones[BONES[0]].head)
    for seat in seats:
        if seat.hide_render:
            continue
        matrix = rig.matrix_world.inverted() @ seat.matrix_world
        box = np.array([matrix @ Vector(v) for v in seat.bound_box])
        lo,hi = box.min(0),box.max(0)
        margin = min(hip[0]-lo[0],hi[0]-hip[0])
        # A swinging shin can reach the chair before the hip. Start the
        # approach from the leading surface, in either facing.
        x = goals[-1][:,0]
        clearance = max(lo[0]-x.max(),x.min()-hi[0])
        if clearance >= .30:
            continue
        top = hi[2]
        load = smooth((.42-(hip[2]-top))/.22)*smooth((margin+.1)/.2)
        n = config["sides"]
        count = 2*len(config["profile"])
        rings = [p[:count*n].reshape(count,n,3) for p in goals]
        cloth = rings[-1]
        # Tuck the far side towards the camera during approach. Limit
        # the compression to the garment offset, never cancel bone lift.
        tuck = smooth(1-clearance/.30)*(1-load)
        factor = min(1.,(lo[1]-.012+.20)/.42)
        if 0 < factor < 1:
            for p in goals:
                y = p[:,1]
                # Leave a lifted leg behind the chair on its own side.
                fade = np.clip((hi[1]-y)/(hi[1]-.22),0,1) if hi[1]>.22 else 1.
                y -= tuck*(1-factor)*np.clip(y+.20,0,.42)*fade
        if not load or cloth[:,:,1].max()<lo[1]:
            continue
        # Include the rings straddling the edge so that faces between
        # samples cannot cut across the seat. Ease back into the free thigh.
        bottom = cloth[:,:,2].min(axis=1)
        center = cloth.mean(axis=1)
        distance = np.maximum(lo[0]-center[:,0],center[:,0]-hi[0])
        influence = np.clip((.33-distance)/.19,0,1)
        shift = np.clip(top+.0018-bottom,0,.21)
        # At initial contact the thigh may still point upwards.
        if not shift[influence>0].any() and np.any(influence==1):
            shift[:] = max(-.10,top+.0018-bottom[influence==1].min())
        for p in rings:
            z = p[:,:,2]
            z += (load*influence*shift)[:,None]*np.clip(1-(z-bottom[:,None])/.42,0,1)


def bake(scene,rig,layers,config):
    seats = [o for o in scene.objects if o.type=="MESH" and o.name.endswith(".seat")]
    frames, samples = [], [[] for _ in layers]
    matrices = []
    metrics, misses = [], [0.]*len(layers)
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        if rig.hide_render:
            continue
        frames.append(frame)
        hip,knee = pose_metrics(rig)
        metrics.append(dict(frame=frame,hip=hip,knee=knee))
        T = transforms(rig)
        matrices.append(T)
        goals = [target(rig,config,layer[1],i==0) for i,layer in enumerate(layers)]
        support(rig,seats,config,goals)
        for i,(_,V,W) in enumerate(layers):
            goal = goals[i]
            d,miss = solve(V,W,T,goal)
            samples[i].append(d)
            misses[i] = max(misses[i],miss)
    result = []
    for i,(obj,V,W) in enumerate(layers):
        obj.shape_key_add(name="Basis")
        keys,coeffs,error = compact_basis(samples[i],config["rank"],
                                          config["tolerance"]) if frames else ([],[],0.)
        posed = 0.
        if keys:
            approx = np.asarray(coeffs).T @ np.reshape(keys,(len(keys),-1))
            for matrix,actual,reduced in zip(matrices,samples[i],approx):
                linear = (W@matrix[:,:3,:3].reshape(len(W.T),9)).reshape(-1,3,3)
                diff = np.einsum("nij,nj->ni",linear,actual-reduced.reshape(-1,3))
                posed = max(posed,float(np.linalg.norm(diff,axis=1).max()))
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
                           posed_residual=posed,regularization_miss=misses[i],vertices=len(V)))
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
        # Isolate chair meshes without altering their parent transforms.
        chairs = bpy.data.collections.new("Study chairs")
        scene.collection.children.link(chairs)
        for seat in list(scene.objects):
            if seat.type=="MESH" and seat.name.endswith(".seat"):
                for obj in seat.parent.children:
                    if obj.type=="MESH":
                        chairs.objects.link(obj)
        for obj in scene.collection.objects:
            obj.hide_render = True
        for col in scene.collection.children:
            if col.name not in ("Study chairs",args.actor+"_armature"):
                col.hide_render = col.hide_viewport = True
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
