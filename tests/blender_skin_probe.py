"""Milestone 10e. Deformation, depth and parity probes for a skinned build.

Run in Blender, or with the bpy module, on any saved file that holds the
10b importer's armatures (objects carrying "pam_figure" and
"pam_facing") with meshes parented to them: Eve's arm study, Adam's
seat study, a trace2blender.py build, later the whole characters.

    blender -b --python tests/blender_skin_probe.py -- FILE.blend
        [--trace TRACE.json] [--out DIR] [--frames 1,5,9 | --every N]
        [--strict] [--masks]

It measures and reports; it changes nothing in the file.  Without
--strict it always exits 0 and the report says what failed; with
--strict a failure is exit status 1.  The report is DIR/skin_probe.json
(DIR defaults to the file's folder) and a short summary is printed.

Meshes are told apart by material pass index (2.8 of
pam-milestone-10.tex), never by name: MAT_SKIN is skin, every other
MAT_ index is a garment.

On each frame probed, for each figure (plan Sections 2 and 6):

parity
  * materials: every mesh parented to an armature carries material
    pass indices of 2.8 and nothing else (a mesh the probe cannot
    place as skin or garment would otherwise go unprobed).
  * visibility: at most one facing variant is shown, and a variant's
    meshes are hidden and shown with its armature, in renders and in
    viewports (hiding an armature does not hide its meshes; 2.6).
    With --trace, on trace frames, a figure is shown exactly while the
    trace shows it.  A figure never shown on any probed frame fails
    too.
  * faces: a figure whose head carries faces has exactly one of them
    shown on every probed frame the figure is shown, in renders and in
    viewports.  A face is what trace2blender.py builds for a face
    overlay: a collection instance named "....face.shape" whose parent
    follows the object "<figure>.head" by a Copy Location constraint.
    None shown is a figure with a bare head (a skinned body is opaque
    from the first frame of a fade in, and the trace brings the face in
    when the fade ends); two shown is one face drawn over another.  A
    file with no such object for a figure (the arm and seat studies) is
    not checked.
  * joints (with --trace): on the Blender frames that are trace frames,
    every deforming bone's head and tail stands on the joint that
    trace_replay.py gives independently, in the picture plane (x and
    z), within PARITY_TOLERANCES["joint"].  A lifted joint (--lift) has
    a depth as well, which is reported.  Build with --hips 1 (or
    --parity) for this check: by default the builder narrows a man's
    hips, which moves them off the trace on purpose.
  * held limbs (with --trace): a hand that a joint_to_prop constraint
    of the trace holds on a prop is moved by the builder to the prop
    as Blender places it (the "contact.<id>" marker) and its limb is
    solved again, so it stands off the trace on purpose.  From the
    constraint's first frame to its last (on a frame two constraints on
    one joint share, the last of one and the first of the next, only
    the one whose sampled piece is later in the trace, which is the
    one the builder poses the limb from), that limb is checked against
    the builder's rule, worked out again here from the trace, the
    marker, the prop it is parented to and nothing of the builder's:
    the held joint is at the marker (during the blend in, at its
    traced position carried by its share of the prop's displacement),
    the middle joint where the two bones, at their traced lengths, put
    it, on the traced side; out of reach, the limb is straight toward
    the marker.  How far the limb stands from the trace is reported
    ("constrained", by constraint id), and a limb that stops short of
    its prop is a flag for the director ("short_of_contact").  Outside
    those frames, with no marker in the file, where Blender has the
    prop where the trace has it, or for any other kind of constraint,
    the limb is checked against the trace like every other.
  * direct seeks: a sample of frames, read again in reverse order,
    gives the same vertices as the first pass.
  * no mesh edit: every mesh's own data (vertex and face counts, rest
    coordinates) is the same after the pass as before it.

deformation
  * skin leaks: a ray test from the camera's side (the plan's
    geometric equivalent of the two-render test).  A leak is a ray that
    meets skin before the garment that covers that skin, where such a
    garment lies on that ray.  A garment covers a skin mesh when the
    two are weighted to a bone in common: the sleeve covers the arm
    inside it, the trousers the legs.  Bare skin with no garment of
    its own behind it is not a leak: a hand, a face, a bare forearm
    passing in front of the shirt.
    Faces whose vertices are all in a vertex group named qa_exclude_*
    are left out.  The same test from the five other axis directions is
    reported for information ("leaks_other").  It is not what the
    camera sees, and it means something only for a garment that closes
    over the skin (Adam's trousers): looking along an open sleeve, the
    wrist is rightly seen before the cuff.
  * layers: skin and garment surfaces that cross (triangle pairs),
    and each mesh crossing itself (pairs of faces with no vertex in
    common).
  * projected joint area ("area_change"): the mask of the meshes
    skinned to a joint's bones, inside a disk of radius 0.32 s about
    each elbow, hip and knee that has such a mesh, against the same
    asset
    straight: the median of that area over the probed frames on which
    that joint of that variant is within 15 degrees of straight
    ("area_reference" gives the area, how many frames it is the median
    of, and the least bent of them).  The median, not the least bent
    frame alone: a single frame can be a poor example (Eve's two legs
    exactly in line as she turns, where the mask about a knee is a
    fifth smaller than when she stands).  Where no probed frame has the
    joint within 15 degrees of straight, the asset at rest (armature in
    rest position, shape keys off) stands in.  A change over 10% is a
    flag for the director, not a failure.
  * the same against the rigid figure in the same pose
    ("area_vs_rigid"): a bent limb covers itself in projection, which
    is no fault of the mesh.  The rigid figure's limbs are taken as
    capsules of radius LIMB_R s along the same bones; the ratio of the
    mesh's mask to theirs is compared with that ratio on the straight
    frame.  Over 10% is a second flag for the director.

depth
  * envelope: how far each vertex reaches in depth beyond the bones
    it is weighted to, over s (2.7: every limb has its own envelope,
    so one lifted arm gives the trousers no room).  Up to
    CHEST_DEPTH / 2 is allowed: the planar envelope where the bones lie
    in the plane, the articulated one where they are lifted.
  * obstacles: figure meshes crossing a prop's meshes ("prop." objects;
    with --trace only chairs, desks and tables), and crossing another
    figure's meshes.

"failures" lists the frames that fail a check, by check; "review" the
frames flagged for the director.  With --masks the camera-side mask of
the worst frames is saved as a PGM (white garment, gray bare skin,
black leak).
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import trace2blender as t2b                                   # noqa: E402
from library.blender.human import pose                        # noqa: E402
from library.blender.human.armature import MATERIALS          # noqa: E402

SKIN = MATERIALS["MAT_SKIN"]
PASSES = set(MATERIALS.values())
TOL = t2b.PARITY_TOLERANCES["joint"]
AREA_RADIUS = 0.32          # of s, about a joint
AREA_REVIEW = 0.10
ENVELOPE = t2b.CHEST_DEPTH / 2
GRID = 0.02                 # of s: spacing of the leak rays
AREA_JOINTS = ("elbow", "hip", "knee")
DIRECTIONS = {"camera": (0, 1, 0), "back": (0, -1, 0), "left": (1, 0, 0),
              "right": (-1, 0, 0), "below": (0, 0, 1), "above": (0, 0, -1)}
CHECKS = ("materials", "visibility", "faces", "joints", "held", "seeks",
          "mesh_edit", "leaks", "layers", "self", "envelope", "obstacles")
STRAIGHT = 15.0             # degrees: a joint this near straight is straight


def faces_of(scene, name):
    """The faces figure *name*'s head carries: collection instances
    named "....face.shape" under an object that follows "<name>.head"."""
    head = scene.objects.get(f"{name}.head")
    if head is None:
        return []
    return [o for o in scene.objects
            if o.name.endswith(".face.shape") and o.instance_collection
            and o.parent is not None
            and any(c.type == "COPY_LOCATION" and c.target == head
                    for c in o.parent.constraints)]


def median(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def passes(obj):
    return [m.pass_index for m in obj.data.materials if m is not None]


def is_skin(obj):
    p = passes(obj)
    return bool(p) and all(x == SKIN for x in p)


def is_garment(obj):
    return any(x in PASSES and x != SKIN for x in passes(obj))


def excluded_faces(obj):
    """Indices of the faces whose vertices are all in a qa_exclude_*
    vertex group."""
    groups = {g.index for g in obj.vertex_groups
              if g.name.startswith("qa_exclude_")}
    if not groups:
        return set()
    vs = {v.index for v in obj.data.vertices
          if any(g.group in groups and g.weight > 0 for g in v.groups)}
    return {p.index for p in obj.data.polygons
            if all(i in vs for i in p.vertices)}


class Shape:
    """One mesh as it stands on the current frame, in world space."""

    def __init__(self, obj, graph):
        ev = obj.evaluated_get(graph)
        mesh = ev.to_mesh()
        try:
            M = np.array(ev.matrix_world)
            co = np.empty(len(mesh.vertices) * 3)
            mesh.vertices.foreach_get("co", co)
            self.V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            self.F = [tuple(p.vertices) for p in mesh.polygons]
            self.area_min = min((p.area for p in mesh.polygons), default=0.0)
        finally:
            ev.to_mesh_clear()
        self.obj = obj
        self.tree = BVHTree.FromPolygons([Vector(v) for v in self.V], self.F)

    def self_hits(self):
        sets = [set(f) for f in self.F]
        return sum(1 for a, b in self.tree.overlap(self.tree)
                   if a < b and sets[a].isdisjoint(sets[b]))


def first_hit(shapes, origin, direction, skip):
    """(distance, shape index, face) of the nearest face of *shapes* on
    the ray, leaving out the faces in skip[shape index]."""
    best = None
    for k, sh in enumerate(shapes):
        o = Vector(origin)
        travelled = 0.0
        for _ in range(8):                  # step past excluded faces
            loc, _, face, dist = sh.tree.ray_cast(o, direction)
            if loc is None:
                break
            if face not in skip[k]:
                if best is None or travelled + dist < best[0]:
                    best = (travelled + dist, k, face)
                break
            travelled += dist + 1e-5
            o = loc + Vector(direction) * 1e-5
    return best


def covering(skins, garments):
    """For each skin mesh, the indices of the garments that cover it:
    those weighted to a bone the skin is weighted to.  (A sleeve covers
    the arm inside it; a shirt does not cover a bare forearm that
    passes in front of it.)"""
    def bones(sh):
        return {g.name for g in sh.obj.vertex_groups if "-" in g.name}
    return [[k for k, g in enumerate(garments) if bones(g) & bones(sk)]
            for sk in skins]


def leaks(skins, garments, skip_s, skip_g, s, direction, mask=None):
    """Rays from one side: how many meet skin before the garment that
    covers that skin, where such a garment lies on the ray."""
    if not skins or not garments:
        return 0
    d = np.array(direction, float)
    ax = int(np.argmax(np.abs(d)))
    o1, o2 = [i for i in range(3) if i != ax]
    allv = np.vstack([sh.V for sh in skins + garments])
    sv = np.vstack([sh.V for sh in skins])
    lo, hi = sv.min(0), sv.max(0)
    start = (allv[:, ax].min() - 1.0) if d[ax] > 0 else (allv[:, ax].max() + 1.0)
    step = GRID * s
    count = 0
    dv = Vector(direction)
    over = [([garments[k] for k in ks], [skip_g[k] for k in ks])
            for ks in covering(skins, garments)]
    xs = np.arange(lo[o1] + step / 2, hi[o1], step)
    ys = np.arange(lo[o2] + step / 2, hi[o2], step)
    if mask is not None:
        mask["shape"] = (len(ys), len(xs))
        mask["pixels"] = np.zeros((len(ys), len(xs)), np.uint8)
    for i, a in enumerate(xs):
        for j, b in enumerate(ys):
            p = [0.0, 0.0, 0.0]
            p[ax], p[o1], p[o2] = start, a, b
            hs = first_hit(skins, p, dv, skip_s)
            hg = first_hit(garments, p, dv, skip_g)
            own = first_hit(over[hs[1]][0], p, dv, over[hs[1]][1]) \
                if hs is not None else None
            leak = own is not None and hs[0] < own[0] - 1e-5
            count += leak
            if mask is not None:
                mask["pixels"][len(ys) - 1 - j, i] = (
                    0 if leak else 255 if hg is not None
                    else 150 if hs is not None else 60)
    return count


def disk_area(shapes, center, radius):
    """Area of the figure's mask from the camera inside a disk about
    *center* (x, z)."""
    step = radius / 24
    hits = 0
    d = Vector((0, 1, 0))
    y0 = min(sh.V[:, 1].min() for sh in shapes) - 1.0
    for i in range(-24, 25):
        for j in range(-24, 25):
            if i * i + j * j > 576:
                continue
            o = Vector((center[0] + i * step, y0, center[1] + j * step))
            if any(sh.tree.ray_cast(o, d)[0] is not None for sh in shapes):
                hits += 1
    return hits * step * step


def joints_of(rig):
    """{joint: world position} from the deforming bones' heads and
    tails, and {bone: (head, tail)}."""
    M = rig.matrix_world
    J, B = {}, {}
    for pb in rig.pose.bones:
        if "-" not in pb.name:
            continue
        a, b = pb.name.split("-")
        h, t = np.array(M @ pb.head), np.array(M @ pb.tail)
        B[pb.name] = (h, t)
        J.setdefault(a, h)
        J[b] = t
    return J, B


def bends(B):
    """{joint: bend in degrees} at the elbows, hips and knees: the
    angle between the bone that ends at the joint and the one that
    starts there (for a hip, the spine reversed and the thigh)."""
    out = {}
    for name, (h, t) in B.items():
        j = name.split("-")[0]
        if j[1:] not in AREA_JOINTS:
            continue
        up = next((b for k, b in B.items() if k.split("-")[1] == j), None)
        if up is not None:
            u = up[1] - up[0]
        elif "pelvis-torso" in B:
            u = B["pelvis-torso"][0] - B["pelvis-torso"][1]
        else:
            continue
        v = t - h
        c = float(u @ v) / max(1e-12, np.linalg.norm(u) * np.linalg.norm(v))
        out[j] = math.degrees(math.acos(max(-1.0, min(1.0, c))))
    return out


def joint_meshes(meshes):
    """{joint: [index into meshes]} for the elbows, hips and knees: the
    meshes with a vertex group of a bone that starts or ends there."""
    out = {}
    for i, m in enumerate(meshes):
        for g in m.vertex_groups:
            for j in g.name.split("-"):
                if j[1:] in AREA_JOINTS and i not in out.setdefault(j, []):
                    out[j].append(i)
    return out


CONTACT_EPS = 0.002     # a prop the builder moved less than this is not moved
#                         (trace2blender.CONTACT_EPS, the joint tolerance)


def world_point(obj, graph):
    """World position of an object, through its parents: the evaluated
    top parent (which may be keyed or constrained) and the fixed
    offsets below it."""
    chain = [obj]
    while chain[-1].parent is not None:
        chain.append(chain[-1].parent)
    m = chain[-1].evaluated_get(graph).matrix_world.copy()
    for o in reversed(chain[:-1]):
        m = m @ o.matrix_parent_inverse @ o.matrix_basis
    return np.array(m.translation)


def held_contacts(sc, constraints, markers, prop_recs, replay, step):
    """{constraint id: (constraint, marker, prop record)} for the
    joint_to_prop constraints whose hands the builder moves: the file
    has the contact marker, and Blender has the prop somewhere else
    than the trace on some frame of the hold.  (Where the builder
    leaves a prop where Manim had it, it leaves the hand on the trace,
    and so does the probe.)"""
    out = {}
    for c in constraints or ():
        if c.get("type") != "joint_to_prop" or c.get("f1") is None \
                or len(c.get("joints") or ()) != 3:
            continue
        marker = markers.get("contact." + str(c.get("id")))
        rec = prop_recs.get(marker.parent.name) \
            if marker is not None and marker.parent else None
        if rec is None:
            continue
        for tf in range(c["f0"], min(c["f1"], replay.frames - 1) + 1):
            sc.frame_set(1 + step * tf)
            root = world_point(marker.parent,
                               bpy.context.evaluated_depsgraph_get())
            box = replay.prop(rec, tf)["box"]
            if math.hypot(root[0] - box[0], root[2] - box[1]) >= CONTACT_EPS:
                out[c["id"]] = (c, marker, rec)
                break
    return out


def held_limbs(contacts, name, tf, track=()):
    """The contacts holding a limb of figure *name* on trace frame
    *tf*: from the constraint's first frame to its last.

    Two constraints on one joint may meet on a frame: the first is
    released on the frame the second begins (Adam's hand above the
    mouse, then pressed on it for a click), so that frame is the last
    of one and the first of the other.  The trace has a sampled piece
    for each, and its readers (trace2blender.py, trace_replay.py) take
    them in the order of *track*, so the piece that comes later there
    poses the limb.  On such a frame only the constraint of that piece
    holds the limb; the other is not checked."""
    out = []
    for v in contacts.values():
        c = v[0]
        if c.get("who") != name or not c["f0"] <= tf <= c["f1"]:
            continue
        end, last = c["joints"][-1], None
        for p in track:
            if p.get("kind") == "sampled" and p["f0"] <= tf <= p["f1"] \
                    and end in (p.get("joints") or ()):
                last = p
        if last is None or last.get("constraint") == c["id"]:
            out.append(v)
    return out


def held_target(c, tf, marker, root, box, traced_end):
    """Where the builder aims a held joint on trace frame *tf*, (x, z),
    and whether the hand has arrived:
    the contact marker once the hand has arrived (f0 + blend); on its
    way there, the traced position carried along by its share of the
    prop's displacement, which is where the prop stands in the file
    (*root*) less where its box is in the trace."""
    blend = int(c.get("blend") or 0)
    w = 1.0 if blend <= 0 else min(1.0, max(0.0, (tf - c["f0"]) / blend))
    if w >= 1.0:
        return np.array([marker[0], marker[2]]), True
    delta = np.array([root[0] - box[0], root[2] - box[1]])
    return np.array([traced_end[0], traced_end[2]]) + w * delta, False


def check_held(c, target, J, ref, lengths):
    """A held limb against the builder's rule (trace2blender.py, "a
    hand held on a prop"), worked out again here.  J: the armature's
    joints; ref: the traced ones; target: held_target; lengths: the two
    bones' lengths in the trace on this frame.  The limb reaches for
    the target with those lengths, its middle joint on the side it is
    on in the trace;
    out of reach it straightens toward the target and stops short.
    Returns (problem or None, distance from the trace, shortfall)."""
    a, b, e = c["joints"]
    xz = lambda v: np.array([v[0], v[2]])
    off = max(float(np.linalg.norm(xz(J[j]) - xz(ref[j]))) for j in (b, e))
    l1, l2 = lengths
    root = xz(J[a])
    d = target - root
    dist = float(np.linalg.norm(d))
    if dist < 1e-9:
        return None, off, 0.0
    u = d / dist
    short = max(0.0, dist - (l1 + l2))
    if short > 0:
        mid, end = root + u * l1, root + u * (l1 + l2)
    else:
        dist = max(dist, abs(l1 - l2) + 1e-9)
        x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        h = math.sqrt(max(l1 * l1 - x * x, 0.0))
        r0, r1, r2 = xz(ref[a]), xz(ref[b]), xz(ref[e])
        side = (r2 - r0)[0] * (r1 - r0)[1] - (r2 - r0)[1] * (r1 - r0)[0]
        mid = root + u * x + np.array([-u[1], u[0]]) * (h if side >= 0 else -h)
        end = root + u * dist
    if np.linalg.norm(xz(J[e]) - end) > 2 * TOL:
        return f"{e} is not where contact.{c['id']} puts it", off, short
    if np.linalg.norm(xz(J[b]) - mid) > 4 * TOL:
        return f"{b} is not where the held limb's bones put it", off, short
    if max(abs(J[j][1] - J[a][1]) for j in (b, e)) > 1e-6:
        return None, off, short         # lifted: lengths are not planar
    for (h0, k), want in (((a, b), l1), ((b, e), l2)):
        if abs(np.linalg.norm(xz(J[k]) - xz(J[h0])) - want) > 2 * TOL:
            return f"{h0}-{k} has not its traced length", off, short
    return None, off, short


def rigid_area(B, names, center, radius, s):
    """Area inside the disk about *center* (x, z) that the rigid
    figure's limbs cover in the same pose: capsules of radius LIMB_R s
    along the bones *names*, seen from the camera."""
    segs = [(np.array([B[k][0][0], B[k][0][2]]),
             np.array([B[k][1][0], B[k][1][2]])) for k in names if k in B]
    if not segs:
        return 0.0
    r = t2b.LIMB_R * s
    step = radius / 24
    g = np.arange(-24, 25) * step
    X, Z = np.meshgrid(center[0] + g, center[1] + g)
    inside = np.zeros(X.shape, bool)
    for p, q in segs:
        d = q - p
        L2 = float(d @ d)
        t = np.clip(((X - p[0]) * d[0] + (Z - p[1]) * d[1]) / max(L2, 1e-12),
                    0, 1)
        inside |= np.hypot(X - (p[0] + t * d[0]), Z - (p[1] + t * d[1])) <= r
    disk = (X - center[0]) ** 2 + (Z - center[1]) ** 2 <= radius * radius + 1e-12
    return float(np.count_nonzero(inside & disk)) * step * step


def joint_bones(meshes, owners):
    """{joint: bone names} of the vertex groups of the meshes that own
    the joint."""
    return {j: sorted({g.name for i in idx for g in meshes[i].vertex_groups
                       if "-" in g.name}) for j, idx in owners.items()}


def bone_reach(obj, bone_names):
    """For the envelope: per vertex of *obj*, which bones it is
    weighted to, as a (vertices, bones) truth table over bone_names."""
    index = {g.index: bone_names.index(g.name) for g in obj.vertex_groups
             if g.name in bone_names}
    table = np.zeros((len(obj.data.vertices), len(bone_names)), bool)
    for v in obj.data.vertices:
        for g in v.groups:
            if g.weight > 0 and g.group in index:
                table[v.index, index[g.group]] = True
    return table


def rest_areas(sc, rig, meshes):
    """Mask areas about the area joints with the armature at rest and
    the shape keys off, over s squared."""
    owners = joint_meshes(meshes)
    saved = [(o, o.show_only_shape_key, o.active_shape_key_index)
             for o in meshes]
    pose = rig.data.pose_position
    try:
        rig.data.pose_position = "REST"
        for o in meshes:
            if o.data.shape_keys:
                o.active_shape_key_index = 0
                o.show_only_shape_key = True
        rig.data.update_tag()
        for o in meshes:
            o.data.update_tag()
        sc.frame_set(sc.frame_current)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        shapes = [Shape(o, graph) for o in meshes]
        s = rig.scale.x
        J, _ = joints_of(rig)
        _, B = joints_of(rig)
        names = joint_bones(meshes, owners)
        return {k: (disk_area([shapes[i] for i in owners[k]], (v[0], v[2]),
                              AREA_RADIUS * s) / (s * s),
                    rigid_area(B, names[k], (v[0], v[2]), AREA_RADIUS * s, s)
                    / (s * s))
                for k, v in J.items() if k in owners}
    finally:
        rig.data.pose_position = pose
        for o, only, index in saved:
            o.show_only_shape_key = only
            o.active_shape_key_index = index
            o.data.update_tag()
        rig.data.update_tag()
        sc.frame_set(sc.frame_current)
        bpy.context.view_layer.update()


def signature(obj):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    return (len(obj.data.vertices), len(obj.data.polygons),
            hashlib.sha1(np.round(co, 7).tobytes()).hexdigest())


def write_mask(path, pixels):
    h, w = pixels.shape
    Path(path).write_bytes(b"P5\n%d %d\n255\n" % (w, h) + pixels.tobytes())


def main(argv):
    p = argparse.ArgumentParser(prog="blender_skin_probe.py")
    p.add_argument("blend", type=Path)
    p.add_argument("--trace", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--frames")
    p.add_argument("--every", type=int, default=1)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--masks", action="store_true")
    args = p.parse_args(argv[argv.index("--") + 1:] if "--" in argv
                        else argv[1:])
    blend = args.blend.resolve()
    out = (args.out or blend.parent).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    sc = bpy.context.scene

    figures, unplaced = {}, []
    for o in sc.objects:
        if o.type == "ARMATURE" and "pam_figure" in o and "pam_facing" in o:
            kids = [c for c in o.children if c.type == "MESH"]
            for c in kids:
                p = [m.pass_index if m else None for m in c.data.materials]
                if not p or any(x not in PASSES for x in p):
                    unplaced.append(c.name)
            meshes = [c for c in kids if c.name not in unplaced
                      and (is_skin(c) or is_garment(c))]
            if kids:
                figures.setdefault(o["pam_figure"], []).append((o, meshes))
    if not figures:
        raise SystemExit("no skinned figure in " + str(blend))

    markers = {o.name: o for o in sc.objects
               if o.type == "EMPTY" and o.name.startswith("contact.")}
    replay, step, kinds, T, prop_recs = None, 2, None, {}, {}
    if args.trace:
        from trace_replay import Replay
        T = json.loads(args.trace.read_text())
        replay = Replay(T)
        step = max(1, int(round(sc.render.fps / float(T.get("fps", 15)))))
        prop_recs = {f"prop.{r['name']}.{r['id']}": r
                     for r in replay.prop_objects()}
        kinds = {f"prop.{r['name']}.{r['id']}": t2b.prop_kind(r)
                 for r in replay.prop_objects()}
    props = {}
    for o in sc.objects:
        if o.type == "MESH" and o.name.startswith("prop.") and o.parent:
            root = o.parent.name
            if kinds is not None and \
                    kinds.get(root) not in ("chair", "desk", "table"):
                continue
            props.setdefault(root, []).append(o)

    contacts = held_contacts(sc, T.get("constraints"), markers, prop_recs,
                             replay, step) if replay else {}
    if args.frames:
        frames = [int(x) for x in args.frames.split(",")]
    else:
        frames = list(range(sc.frame_start, sc.frame_end + 1, args.every))

    all_meshes = [m for vs in figures.values() for _, ms in vs for m in ms]
    before = {m.name: signature(m) for m in all_meshes}
    skip = {m.name: excluded_faces(m) for m in all_meshes}
    sc.frame_set(frames[0])
    rest = {rig.name: rest_areas(sc, rig, ms)
            for vs in figures.values() for rig, ms in vs}

    failures = {k: [] for k in CHECKS}
    failures["materials"] = sorted(unplaced)
    review = {"area": [], "area_vs_rigid": [], "short_of_contact": []}
    fell_short = {}         # constraint id -> how far short of its prop
    ever_shown = set()
    faces = {name: faces_of(sc, name) for name in figures}
    reach = {}
    for vs in figures.values():
        for rig, ms in vs:
            names = [pb.name for pb in rig.pose.bones if "-" in pb.name]
            reach[rig.name] = (names, [bone_reach(m, names) for m in ms])
    rows, snapshots, worst = [], {}, {"joint_error": 0.0, "area_change": 0.0,
                                      "area_vs_rigid": 0.0,
                                      "envelope": 0.0, "depth": 0.0}
    mask_jobs = []
    constrained = {}        # constraint id -> its limb's worst distance
    straight = {}           # (rig, joint) -> (bend, frame, area)
    sample = set(frames[::max(1, len(frames) // 12)])
    for f in frames:
        sc.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        row = {"frame": f, "figures": {}}
        prop_shapes = {root: [Shape(o, graph) for o in ms
                              if not o.hide_render]
                       for root, ms in props.items()}
        frame_shapes = {}
        for name, variants in figures.items():
            fig = {"problems": []}
            shown = [(rig, ms) for rig, ms in variants if not rig.hide_render]
            for rig, ms in variants:
                for m in ms:
                    if not (m.hide_render == rig.hide_render
                            == m.hide_viewport == rig.hide_viewport):
                        fig["problems"].append(
                            f"{m.name} hidden apart from {rig.name}")
            if len(shown) > 1:
                fig["problems"].append("both variants shown")
            if shown:
                ever_shown.add(name)
            if replay and (f - 1) % step == 0 and \
                    (f - 1) // step < replay.frames:
                want = replay.figure_opacity(name, (f - 1) // step) > 0.01
                if want and not shown:
                    fig["problems"].append("hidden while the trace shows it")
                elif shown and not want:
                    fig["problems"].append("shown while the trace hides it")
            if shown and not all(ms for _, ms in shown):
                fig["problems"].append("shown with no mesh the probe can "
                                       "place")
            if fig["problems"]:
                failures["visibility"].append(f)
            if shown and faces[name]:
                seen = [o for o in faces[name] if not o.hide_render]
                fig["faces"] = len(seen)
                if len(seen) != 1 or \
                        seen != [o for o in faces[name]
                                 if not o.hide_viewport]:
                    fig["problems"].append(
                        "no face shown" if not seen else
                        f"{len(seen)} faces shown" if len(seen) > 1 else
                        "a face shown in renders is hidden in viewports")
                    failures["faces"].append(f)
            if len(shown) != 1 or not shown[0][1]:
                fig["shown"] = None
                row["figures"][name] = fig
                continue
            rig, ms = shown[0]
            s = rig.scale.x
            fig["shown"], fig["scale"] = rig["pam_facing"], s
            shapes = [Shape(m, graph) for m in ms]
            frame_shapes[name] = shapes
            skins = [sh for sh in shapes if is_skin(sh.obj)]
            garments = [sh for sh in shapes if is_garment(sh.obj)]
            skip_s = [skip[sh.obj.name] for sh in skins]
            skip_g = [skip[sh.obj.name] for sh in garments]
            J, B = joints_of(rig)

            # parity: the joints against an independent replay
            if replay and (f - 1) % step == 0:
                tf = (f - 1) // step
                if tf < replay.frames and \
                        replay.figure_opacity(name, tf) > 0.01:
                    ref = pose.points(replay.joints(name, tf))
                    limbs = held_limbs(contacts, name, tf,
                                       (T.get("tracks") or {}).get(name) or ())
                    held = {j for c, _, _ in limbs for j in c["joints"][1:]}
                    err = 0.0
                    for k, ends in B.items():
                        for e, j in zip(ends, k.split("-")):
                            if j not in held:
                                err = max(err, math.hypot(e[0] - ref[j][0],
                                                          e[2] - ref[j][2]))
                    fig["joint_error"] = err
                    worst["joint_error"] = max(worst["joint_error"], err)
                    if err > TOL:
                        failures["joints"].append(f)
                    for c, marker, rec in limbs:
                        ja, jb, je = c["joints"]
                        lengths = [float(np.linalg.norm(ref[jb] - ref[ja])),
                                   float(np.linalg.norm(ref[je] - ref[jb]))]
                        target, arrived = held_target(
                            c, tf, world_point(marker, graph),
                            world_point(marker.parent, graph),
                            replay.prop(rec, tf)["box"], ref[je])
                        problem, off, short = check_held(c, target, J, ref,
                                                         lengths)
                        fig.setdefault("constrained", {})[c["id"]] = off
                        constrained[c["id"]] = max(
                            constrained.get(c["id"], 0.0), off)
                        if arrived and short > TOL:
                            fig.setdefault("short", {})[c["id"]] = short
                            fell_short[c["id"]] = max(
                                fell_short.get(c["id"], 0.0), short)
                            review["short_of_contact"].append(f)
                        if problem:
                            fig["problems"].append(problem)
                            failures["held"].append(f)
            depth = max(abs(v[1]) for v in J.values())
            fig["joint_depth"] = depth
            worst["depth"] = max(worst["depth"], depth)

            # deformation
            mask = {} if args.masks else None
            fig["leaks"] = leaks(skins, garments, skip_s, skip_g, s,
                                 DIRECTIONS["camera"], mask)
            fig["leaks_other"] = {
                k: n for k, d in DIRECTIONS.items() if k != "camera"
                for n in [leaks(skins, garments, skip_s, skip_g, s, d)] if n}
            pairs = 0
            for a, sa in zip(skins, skip_s):
                for b, sb in zip(garments, skip_g):
                    pairs += sum(1 for i, j in a.tree.overlap(b.tree)
                                 if i not in sa and j not in sb)
            fig["layer_pairs"] = pairs
            fig["self_pairs"] = {sh.obj.name: n for sh in shapes
                                 for n in [sh.self_hits()] if n}
            fig["face_area_min"] = min(sh.area_min for sh in shapes)
            if fig["leaks"]:
                failures["leaks"].append(f)
                if mask:
                    mask_jobs.append((fig["leaks"], f, name, mask["pixels"]))
            if pairs:
                failures["layers"].append(f)
            if fig["self_pairs"]:
                failures["self"].append(f)
            owners = joint_meshes(ms)
            names = joint_bones(ms, owners)
            fig["area"] = {
                k: disk_area([shapes[i] for i in owners[k]], (v[0], v[2]),
                             AREA_RADIUS * s) / (s * s)
                for k, v in J.items() if k in owners}
            fig["rigid_area"] = {
                k: rigid_area(B, names[k], (J[k][0], J[k][2]),
                              AREA_RADIUS * s, s) / (s * s)
                for k in fig["area"]}
            fig["bend"] = {k: b for k, b in bends(B).items() if k in owners}
            fig["rig"] = rig.name
            for k, b in fig["bend"].items():
                straight.setdefault((rig.name, k), []).append(
                    (b, f, fig["area"][k], fig["rigid_area"][k]))

            # depth
            allv = np.vstack([sh.V for sh in shapes])
            names, tables = reach[rig.name]
            lo = np.array([min(B[k][0][1], B[k][1][1]) for k in names])
            hi = np.array([max(B[k][0][1], B[k][1][1]) for k in names])
            excess = 0.0
            for sh, table in zip(shapes, tables):
                if table.shape[0] != len(sh.V) or not table.any():
                    continue
                vlo = np.where(table, lo, np.inf).min(1)
                vhi = np.where(table, hi, -np.inf).max(1)
                ok = np.isfinite(vlo)
                y = np.asarray(sh.V)[:, 1]
                over = np.maximum(vlo - y, y - vhi)[ok]
                if len(over):
                    excess = max(excess, float(over.max()) / s)
            fig["envelope"] = float(excess)
            worst["envelope"] = max(worst["envelope"], float(excess))
            if excess > ENVELOPE + 1e-6:
                failures["envelope"].append(f)
            hits = []
            for root, pshapes in prop_shapes.items():
                n = sum(len(sh.tree.overlap(ps.tree))
                        for sh in shapes for ps in pshapes)
                if n:
                    hits.append({"with": root, "pairs": n})
            fig["obstacles"] = hits
            if f in sample:
                snapshots[(f, name)] = allv.copy()
            row["figures"][name] = fig
        # one figure's meshes against another's
        names = sorted(frame_shapes)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                n = sum(len(x.tree.overlap(y.tree))
                        for x in frame_shapes[a] for y in frame_shapes[b])
                if n:
                    row["figures"][a]["obstacles"].append(
                        {"with": "figure " + b, "pairs": n})
        if any(fig.get("obstacles") for fig in row["figures"].values()):
            failures["obstacles"].append(f)
        rows.append(row)

    # projected joint area against the same asset straight
    reference = {}
    for (rig_name, k), seen in straight.items():
        near = [x for x in seen if x[0] <= STRAIGHT]
        if near:
            b, f = min(near)[:2]
            a, ra = median(x[2] for x in near), median(x[3] for x in near)
        else:
            b, f, (a, ra) = None, "rest", rest[rig_name][k]
        reference.setdefault(rig_name, {})[k] = {
            "frame": f, "bend": b, "frames": len(near),
            "area": a, "rigid_area": ra}
    for row in rows:
        for fig in row["figures"].values():
            if "area" not in fig:
                continue
            ref = reference[fig.pop("rig")]
            fig["area_change"] = {
                k: (a / ref[k]["area"] - 1.0) if ref[k]["area"] else None
                for k, a in fig["area"].items()}
            fig["area_vs_rigid"] = {
                k: (a / fig["rigid_area"][k]) / (ref[k]["area"]
                                                 / ref[k]["rigid_area"]) - 1.0
                if ref[k]["area"] and ref[k]["rigid_area"]
                and fig["rigid_area"][k] else None
                for k, a in fig["area"].items()}
            for key, label in (("area_change", "area"),
                               ("area_vs_rigid", "area_vs_rigid")):
                big = max((abs(v) for v in fig[key].values()
                           if v is not None), default=0.0)
                worst[key] = max(worst[key], big)
                if big > AREA_REVIEW:
                    review[label].append(row["frame"])

    # direct seeks, in reverse
    for (f, name) in sorted(snapshots, reverse=True):
        sc.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        rig, ms = next((r, m) for r, m in figures[name] if not r.hide_render)
        now = np.vstack([Shape(m, graph).V for m in ms])
        if now.shape != snapshots[(f, name)].shape or \
                not np.allclose(now, snapshots[(f, name)], atol=2e-5, rtol=0):
            failures["seeks"].append(f)
    for m in all_meshes:
        if signature(m) != before[m.name]:
            failures["mesh_edit"].append(m.name)

    for name in figures:
        if name not in ever_shown:
            failures["visibility"].append(f"{name} never shown")
    failures = {k: sorted(set(v), key=lambda x: (isinstance(x, str), x))
                for k, v in failures.items()}
    review = {k: sorted(set(v)) for k, v in review.items()}
    passed = not any(failures.values())
    report = {
        "blender": bpy.app.version_string, "file": str(blend),
        "trace": str(args.trace) if args.trace else None,
        "figures": {n: [r["pam_facing"] for r, _ in vs]
                    for n, vs in figures.items()},
        "props": sorted(props), "frames_probed": len(rows),
        "seek_samples": len(snapshots), "tolerance": TOL,
        "envelope_limit": ENVELOPE, "passed": passed,
        "failures": failures, "review": review, "worst": worst,
        "area_reference": reference, "constrained": constrained,
        "short_of_contact": fell_short,
        "frames": rows}
    (out / "skin_probe.json").write_text(json.dumps(report, indent=1) + "\n")
    if args.masks:
        for n, f, name, pixels in sorted(mask_jobs, reverse=True)[:5]:
            write_mask(out / f"skin_probe_leak_{name}_{f:04}.pgm", pixels)
    print(f"skin probe: {len(rows)} frames, figures {sorted(figures)}, "
          f"{'PASSED' if passed else 'FAILED'}")
    for k in CHECKS:
        v = failures[k]
        if v:
            print(f"  FAIL {k}: {len(v)} "
                  f"{'meshes' if k in ('mesh_edit', 'materials') else 'frames'}"
                  f", first {v[:6]}")
    for k, v in review.items():
        if v:
            print(f"  review {k}: {len(v)} frames, first {v[:6]}")
    print("  worst: " + ", ".join(f"{k} {v:.4g}" for k, v in worst.items()))
    far = {k: v for k, v in constrained.items() if v > TOL}
    if far:
        print("  held limbs, distance from the trace (checked against the "
              "builder's rule): " + ", ".join(
            f"{k} {v:.3f}" for k, v in sorted(far.items())))
    if fell_short:
        print("  held limbs stopping short of their prop: " + ", ".join(
            f"{k} {v:.4f}" for k, v in sorted(fell_short.items())))
    if args.strict and not passed:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv)
