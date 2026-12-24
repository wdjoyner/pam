"""Blender 4.5 armature, absolute sample writer and mechanical test skins."""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector

from .contract import axes, validate


def create(m, name, collection):
    validate(m)
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    collection.objects.link(rig)
    rig["asset"] = m["asset"]
    rig["version"] = m["version"]
    rig.show_in_front = True
    layer = bpy.context.view_layer
    previous = layer.objects.active
    layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        for b in m["bones"]:
            bone = data.edit_bones.new(b["id"])
            bone.head = m["rest"][b["start"]]
            bone.tail = m["rest"][b["end"]]
            bone.align_roll(Vector(b["axes"][2]))
            bone.use_deform = b["deform"]
            bone.inherit_scale = 'NONE'
            if b["parent"] >= 0:
                bone.parent = data.edit_bones[m["bones"][b["parent"]]["id"]]
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        layer.objects.active = previous
    return rig


def key(rig, m, points, k, frame):
    """Bake an independently solved world sample to an identity armature."""
    if rig["asset"] != m["asset"] or not math.isfinite(k) or k <= 0:
        raise ValueError("asset or scale mismatch")
    sign = 1 if points["fl_toe"][0] > points["fl_paw"][0] else -1
    if "support_drop" in rig:
        for leg in ("fl", "fr", "rl", "rr"):
            drop = points[leg+"_paw"][2] - points[leg+"_sole"][2]
            if abs(drop-rig["support_drop"]) > 1e-6:
                raise ValueError("solve and proxy must use the same support_drop")
    world = {}
    for b in m["bones"]:
        a, end = points[b["start"]], points[b["end"]]
        rotation = Matrix(axes(a, end, sign).tolist()).transposed().to_4x4()
        stretch = (Vector(end)-Vector(a)).length / b["length"]
        mat = rotation @ Matrix.Diagonal((k, stretch, k, 1))
        mat.translation = Vector(a)
        pb = rig.pose.bones[b["id"]]
        parent = pb.parent
        kw = {}
        if parent:
            kw.update(parent_matrix=world[parent.name],
                      parent_matrix_local=parent.bone.matrix_local)
        pb.matrix_basis = pb.bone.convert_local_to_pose(
            mat, pb.bone.matrix_local, invert=True, **kw)
        world[pb.name] = mat
        for channel in ("location", "rotation_quaternion", "scale"):
            pb.keyframe_insert(channel, frame=frame, group=pb.name)


def finish(rig):
    """Importer supplies every output frame, including turn boundaries."""
    for curve in rig.animation_data.action.fcurves:
        for pt in curve.keyframe_points:
            pt.interpolation = 'CONSTANT'


def validate_weights(rows, count, allowed):
    if len(rows) != count:
        raise ValueError("one weight map per vertex required")
    for row in rows:
        if (not row or not set(row) <= allowed or
                any(not math.isfinite(w) or w <= 0 or w > 1 for w in row.values())
                or abs(sum(row.values())-1) > 1e-6):
            raise ValueError(f"invalid weights: {row}")


def bind(rig, obj, rows):
    validate_weights(rows, len(obj.data.vertices),
                     {b.name for b in rig.data.bones if b.use_deform})
    if obj.vertex_groups:
        raise ValueError("mesh already has groups")
    groups = {}
    for i, row in enumerate(rows):
        for name, w in row.items():
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=name)
            groups[name].add([i], w, 'REPLACE')
    obj.modifiers.new("Quadruped", "ARMATURE").object = rig


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = [((int(color[i:i+2], 16)/255 + .055)/1.055)**2.4
                         for i in (1,3,5)] + [1]
    return mat


def proxy(rig, m, support_drop=0):
    """One skinned mesh. First four vertices of each sole form its footprint."""
    if not math.isfinite(support_drop) or support_drop < 0:
        raise ValueError("invalid support_drop")
    rig["support_drop"] = float(support_drop)
    seat_start = None
    verts, faces, rows, slots = [], [], [], []
    palette = dict(m["materials"], axial="#257e88", joint="#e69647",
                   support="#24374b", marker="#ba5346", saddle="#a66a36")
    ids = list(palette)
    soles = {}
    for b in m["bones"]:
        if not b["deform"]:
            continue
        name = b["id"]
        if name in m["contacts"] or (name == "seat" and not m["seat"]):
            continue
        matrix = rig.data.bones[name].matrix_local
        length = b["length"]
        start = len(verts)
        first = len(faces)
        if name == "seat" or name.endswith("_sole"):
            if name == "seat":
                seat_start = start + 4
                seat = m["seat"]
                w, l = seat["width"]/2, seat["length"]/2
                center = Vector(m["rest"]["socket.saddle"])
                for z in (-seat["thickness"], 0):
                    for x,y in ((-l,-w),(l,-w),(l,w),(-l,w)):
                        verts.append(center + Vector((x,y,z)))
                color = "saddle"
            else:
                paw = name[:2] + "_paw"
                c = m["contacts"][paw]
                soles[paw] = start
                w, l = c["half_width"], c["half_length"]
                for z in (0, .083 if c["surface"]=="hoof" else .048):
                    for x,y in ((-w,-l),(w,-l),(w,l),(-w,l)):
                        verts.append(matrix @ Vector((x, y, z)))
                color = "support"
            for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                         (2,3,7,6),(3,0,4,7)):
                faces.append(tuple(start+i for i in face))
        else:
            trunk = name in ("pelvis","spine","chest")
            radius = .135 if trunk else .045
            color = "axial" if trunk else "joint"
            if name in ("head", "jaw", "neck"):
                radius = {"head":.132, "jaw":.045, "neck":.085}[name]
                color = "coat" if name!="jaw" else "marker"
            if name.startswith("ear"):
                radius = .055
                color = "ear"
            if name.startswith("tail") or name.endswith("heel"):
                radius = .028
                color = "support"
            # Closed tapered rings, local Y along the bone.
            for i, (t, r) in enumerate(((0,.65),(.22,1),(.77,.92),(1,.53))):
                if name.endswith("heel"):
                    t *= .88  # terminate inside the pad, clear of its sole
                for j in range(12):
                    angle = j * math.pi/6
                    v = Vector((math.cos(angle)*r*radius, t*length,
                                math.sin(angle)*r*radius))
                    verts.append(matrix @ v)
                    if i:
                        a = start + (i-1)*12 + j
                        d = start + (i-1)*12 + (j+1)%12
                        faces.append((a,a+12,d+12,d))
            faces.extend([tuple(range(start,start+12)), tuple(range(start+47,start+35,-1))])
        rows.extend([{name:1.0} for _ in range(len(verts)-start)])
        slots.extend([ids.index(color)] * (len(faces)-first))
    # Indicate joint volumes and the back under the seat proxy.
    def volume(point, radii, weights, color):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1)
        bm.verts.index_update()
        origin = m["rest"][point]
        start = len(verts)
        for v in bm.verts:
            verts.append(tuple(x+d*r for x,d,r in zip(origin, v.co, radii)))
            rows.append(weights)
        for face in bm.faces:
            faces.append(tuple(start+v.index for v in face.verts))
            slots.append(ids.index(color))
        bm.free()

    volume("head", (.215,.18,.215), {"head":1.}, "coat")
    volume("nose", (.045,.08,.042), {"head":1.}, "nose")
    volume("spine_rear", (.137,.155,.158), {"pelvis":1.}, "axial")
    volume("spine_front", (.137,.155,.158), {"chest":1.}, "axial")
    for leg in m["contacts"]:
        name = leg[:2]+"_hip"
        volume(name, (.07,.07,.10), {name:1.}, "joint")
    height = m["rest"]["socket.saddle"][2]-m["rest"]["spine_mid"][2]
    volume("spine_mid", (.32,.17,height), {"pelvis":.5,"spine":.5}, "axial")
    mesh = bpy.data.meshes.new(rig.name+".proxy")
    mesh.from_pydata(verts, [], faces)
    for name, color in palette.items():
        mesh.materials.append(material(rig.name+"."+name, color))
    for poly, index in zip(mesh.polygons, slots):
        poly.material_index = index
    obj = bpy.data.objects.new(mesh.name, mesh)
    rig.users_collection[0].objects.link(obj)
    obj["sole_indices"] = soles
    if seat_start is not None:
        obj["seat_top"] = seat_start
    bind(rig, obj, rows)
    return obj
