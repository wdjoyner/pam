"""Ring loft and normalized two-bone binding for a planar chain."""
from cmath import phase
from math import cos, sin, tau

import bpy

from . import correctives


def loft(rig, chain, profile, config, name, material, cuff=None, offset=0):
    """Profile stations run from -1 (proximal) via 0 to 1 (distal).

    Repeated stations and returns are allowed at hems. Add support loops
    through the bend, using the same spacing in both shells.
    """
    a, b, c = chain
    proximal, distal = a+"-"+b, b+"-"+c
    first, second = (rig.data.bones[k] for k in (proximal, distal))

    def plan(v):
        return complex(v.x, v.z)

    pivot = plan(first.tail_local)
    upper, lower = plan(first.tail_local - first.head_local), plan(second.tail_local - second.head_local)
    n = config["sides"]
    rows = []
    for i, (u, radius) in enumerate(profile):
        t = u * (abs(upper) if u < 0 else abs(lower))
        count = 1
        if i:
            prev, r0 = profile[i-1]
            start = prev * (abs(upper) if prev < 0 else abs(lower))
            count = max(1, round((t-start)/.032))
        for k in range(1, count+1):
            d = t if k == count else start + (t-start)*k/count
            r = radius if k == count else r0 + (radius-r0)*k/count
            x = min(1, max(0, .5 + d/(2*config["blend_width"])))
            depth = config.get("depth_ratio", 1.)
            samples = [(r*cos(tau*j/n), offset+depth*r*sin(tau*j/n)) for j in range(n)]
            rows.append((d, x*x*(3-2*x), samples))

    # Tight outer turns need more than a single segment per quadrant.
    fine = []
    for row, following in zip(rows, rows[1:]):
        fine.append(row)
        if min(abs(row[0]), abs(following[0])) < .04:
            for k in range(1, 8):
                u = k / 8
                d, w = [a + u*(b-a) for a,b in zip(row[:2], following[:2])]
                samples = [(x+u*(xx-x), y+u*(yy-y))
                           for (x,y),(xx,yy) in zip(row[2], following[2])]
                fine.append((d,w,samples))
    rows = fine + [rows[-1]]
    # A shared half-weight band avoids ill-conditioned, nearly cancelling
    # unequal transforms near the pivot at deep bends with unequal scales.
    rows = [(d, .5 if .25 < w < .75 else w, samples) for d,w,samples in rows]

    def coordinates(angle, up=1., low=1.):
        return correctives.bind_rings(rows, pivot, upper/abs(upper),
                                      lower/abs(lower), config["bend_radius"], angle, up, low)

    faces = []
    for i in range(len(rows)-1):
        for j in range(n):
            p, q = i*n+j, i*n+(j+1)%n
            faces.append((p, p+n, q+n, q))
    faces.append(tuple(range(n)))
    # The full-length cuff terminates inside the rigid hand. Keep its
    # cap and shoulder in the ray tests, including straight down the arm.
    closed = config.get("closed_cuff", False)
    if cuff is None or closed:
        faces.append(tuple(reversed(range((len(rows)-1)*n, len(rows)*n))))
    mesh = bpy.data.meshes.new(rig.name+"_"+name)
    mesh.from_pydata(list(coordinates(0)), [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    rig.users_collection[0].objects.link(obj)
    obj.parent = rig
    mesh.materials.append(material)
    if cuff:
        mesh.materials.append(cuff)
    groups = [obj.vertex_groups.new(name=k) for k in (proximal, distal)]
    if cuff and not closed:
        seam = obj.vertex_groups.new(name="qa_exclude_collar_seam")
        hem = obj.vertex_groups.new(name="qa_exclude_cuff")
    start = config.get("cuff_start", 0.)
    cuff_distance = start * abs(upper if start < 0 else lower)
    for i, (d, weight, _) in enumerate(rows):
        ids = list(range(i*n, (i+1)*n))
        for group, w in zip(groups, (1-weight, weight)):
            if w > 0:
                group.add(ids, w, "REPLACE")
        if cuff and not closed and i <= 2:
            seam.add(ids, 1, "REPLACE")
        if cuff and not closed and i >= len(rows)-3:
            hem.add(ids, 1, "REPLACE")
        if i < len(rows)-1:
            for j in ids:
                face = mesh.polygons[j]
                face.use_smooth = True
                if cuff and d >= cuff_distance-1e-6:
                    face.material_index = 1
    if cuff and closed:
        mesh.polygons[-1].material_index = 1
    mod = obj.modifiers.new("Linear blend", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = False
    # A short sleeve entirely above the blend band follows one bone.
    if any(w for _, w, _ in rows):
        correctives.install(obj, rig, distal, phase(lower/upper), coordinates)
    return obj
