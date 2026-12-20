"""Fitted profile hair for the two Scene 1 face designs."""
from math import acos, cos, sin, tau

import bpy


def crown(head, face, material, facing, bob):
    """Loft from a single crown to a rounded hairline above the ear."""
    a, b, c = head.scale
    n = 80
    verts = [(0, 0, c*1.32)]
    faces = []
    rings = [(i/24, 1.) for i in range(1, 25)] + [(1.012, .98), (1., .91), (.97, .82)]
    for i, (t, inset) in enumerate(rings):
        for j in range(n):
            angle = tau*j/n
            forward = facing*cos(angle)
            # The temple sweeps up from behind the ear to the brow.
            u = min(1., max(0., (forward+.84)/1.24))
            u = u*u*(3-2*u)
            edge = -.42 + 1.08*u + .045*sin(5*forward)
            theta = t*acos(edge)
            radius = sin(theta)*inset
            x = a*1.12*radius*cos(angle)
            y = b*1.14*radius*sin(angle)
            z = c*(cos(theta)+.32*max(0., cos(theta))**3)
            if bob:
                # Carry the back of the bob down to the nape.
                fall = max(0., -forward)**2
                x -= facing*a*.36*fall*sin(theta)**2
                z -= c*.48*fall*sin(theta)**2
            verts.append((x, y, z))
            p = 1+i*n+j
            q = 1+i*n+(j+1)%n
            faces.append((0,p,q) if not i else (p-n,p,q,q-n))
    mesh = bpy.data.meshes.new(face.name+".hair")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.location = head.location
    face.users_collection[0].objects.link(obj)


def fit(trace, replay):
    """Replace only hair artwork in the existing animated face collections."""
    jobs = []
    for sid, shape in trace["shapes"].items():
        face = bpy.data.objects.get("shape."+sid)
        head = bpy.data.objects.get("shape."+sid+".head")
        if not head:
            continue
        parts = shape["parts"]
        plan = replay.face_plan(parts, (head.location.x, head.location.z))
        colors = {m.name.split()[1]: m for m in face.data.materials}
        hair = next((hx for hx in ("#2B1D14", "#7A2F1C") if hx in colors), None)
        if not hair:
            continue
        # Preserve part numbering because it determines decal depth.
        keep = [dict(p, fill_opacity=0., stroke_opacity=0.)
                if i == plan["disc"] or p["fill"] == hair else p
                for i, p in enumerate(parts)]
        eye = next(p for p in parts if p["fill"] == "#3A2412" or p["fill"] == "#2F5A3A")
        facing = 1 if replay._bbox(eye)[0] > head.location.x else -1
        crown(head, face, colors[hair], facing, hair == "#7A2F1C")
        jobs.append((face.name, keep, replay.face_xform(plan), colors.__getitem__))
    for name, replacement in replay.outline_meshes(bpy, jobs, None).items():
        bpy.data.objects[name].data = replacement.data
        bpy.data.objects.remove(replacement)
