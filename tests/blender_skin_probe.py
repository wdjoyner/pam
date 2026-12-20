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
  * visibility: at most one facing variant is shown, and a variant's
    meshes are hidden and shown with its armature, in renders and in
    viewports (hiding an armature does not hide its meshes; 2.6).
  * joints (with --trace): on the Blender frames that are trace frames,
    every deforming bone's head and tail stands on the joint that
    trace_replay.py gives independently, in the picture plane (x and
    z), within PARITY_TOLERANCES["joint"].  A lifted joint (--lift) has
    a depth as well, which is reported.  Build with --hips 1 (or
    --parity) for this check: by default the builder narrows a man's
    hips, which moves them off the trace on purpose.  A limb held by a
    contact constraint of the trace (a hand on a prop, a foot on a
    point) is left out while the constraint holds: the builder solves
    that limb again, at its rigid length, onto the prop as Blender
    places it, and the skinned armature follows the rigid figure.  How
    far such a limb stands from the trace is reported apart
    ("constrained", by constraint id), not failed.
  * direct seeks: a sample of frames, read again in reverse order,
    gives the same vertices as the first pass.
  * no mesh edit: every mesh's own data (vertex and face counts, rest
    coordinates) is the same after the pass as before it.

deformation
  * skin leaks: a ray test from the camera's side (the plan's
    geometric equivalent of the two-render test).  A leak is a ray that
    meets skin before any garment, where a garment lies on that ray.
    Bare skin with no garment behind it (a hand, a face) is not a leak.
    Faces whose vertices are all in a vertex group named qa_exclude_*
    are left out.  The same test from the five other axis directions is
    reported for information ("leaks_other").  It is not what the
    camera sees, and it means something only for a garment that closes
    over the skin (Adam's trousers): looking along an open sleeve, the
    wrist is rightly seen before the cuff.
  * layers: skin and garment surfaces that cross (triangle pairs),
    and each mesh crossing itself (pairs of faces with no vertex in
    common).
  * projected joint area: the mask of the meshes skinned to a joint's
    bones, inside a disk of radius 0.32 s about each elbow, hip and
    knee that has such a mesh, against the same asset
    straight: the probed frame on which that joint of that variant is
    least bent ("area_reference" names the frame and its bend).  Where
    no probed frame has the joint within 15 degrees of straight, the
    asset at rest (armature in rest position, shape keys off) stands
    in.  A change over 10% is a flag for the director, not a failure.

depth
  * envelope: how far each figure's meshes reach in depth beyond its
    own joints, over s.  Up to CHEST_DEPTH / 2 is the envelope (the
    planar one where nothing is lifted, the articulated one of 2.7
    where a limb is).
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
CHECKS = ("visibility", "joints", "seeks", "mesh_edit", "leaks", "layers",
          "self", "envelope", "obstacles")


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


def leaks(skins, garments, skip_s, skip_g, s, direction, mask=None):
    """Rays from one side: how many meet skin before any garment where
    a garment lies on the ray."""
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
            leak = hs is not None and hg is not None and hs[0] < hg[0] - 1e-5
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


def held_joints(constraints, name, tf):
    """{joint: constraint id} for the joints of figure *name* that a
    contact constraint of the trace holds on trace frame *tf*: the
    joints of the constrained limb below its root, from the start of
    the blend in to the end of the blend out."""
    out = {}
    for c in constraints or ():
        if c.get("who") != name or not c.get("joints"):
            continue
        blend = int(c.get("blend") or 0)
        f0 = c.get("f0", 0) - blend
        f1 = c.get("f1")
        if tf >= f0 and (f1 is None or tf <= f1 + blend):
            for j in c["joints"][1:]:
                out[j] = c.get("id", "?")
    return out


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
        return {k: disk_area([shapes[i] for i in owners[k]], (v[0], v[2]),
                             AREA_RADIUS * s) / (s * s)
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

    figures = {}
    for o in sc.objects:
        if o.type == "ARMATURE" and "pam_figure" in o and "pam_facing" in o:
            meshes = [c for c in o.children if c.type == "MESH"
                      and (is_skin(c) or is_garment(c))]
            if meshes:
                figures.setdefault(o["pam_figure"], []).append((o, meshes))
    if not figures:
        raise SystemExit("no skinned figure in " + str(blend))

    replay, step, kinds = None, 2, None
    if args.trace:
        from trace_replay import Replay
        T = json.loads(args.trace.read_text())
        replay = Replay(T)
        step = max(1, int(round(sc.render.fps / float(T.get("fps", 15)))))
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
    review = {"area": []}
    rows, snapshots, worst = [], {}, {"joint_error": 0.0, "area_change": 0.0,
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
            if fig["problems"]:
                failures["visibility"].append(f)
            if len(shown) != 1:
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
                    held = held_joints(T.get("constraints"), name, tf)
                    err, off = 0.0, {}
                    for k, ends in B.items():
                        for e, j in zip(ends, k.split("-")):
                            d = math.hypot(e[0] - ref[j][0], e[2] - ref[j][2])
                            if j in held:
                                off[held[j]] = max(off.get(held[j], 0.0), d)
                            else:
                                err = max(err, d)
                    fig["joint_error"] = err
                    worst["joint_error"] = max(worst["joint_error"], err)
                    if off:
                        fig["constrained"] = off
                        for cid, d in off.items():
                            constrained[cid] = max(constrained.get(cid, 0.0), d)
                    if err > TOL:
                        failures["joints"].append(f)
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
            fig["area"] = {
                k: disk_area([shapes[i] for i in owners[k]], (v[0], v[2]),
                             AREA_RADIUS * s) / (s * s)
                for k, v in J.items() if k in owners}
            fig["bend"] = {k: b for k, b in bends(B).items() if k in owners}
            fig["rig"] = rig.name
            for k, b in fig["bend"].items():
                best = straight.setdefault((rig.name, k), (b, f, fig["area"][k]))
                if b < best[0]:
                    straight[(rig.name, k)] = (b, f, fig["area"][k])

            # depth
            ys = [v[1] for v in J.values()]
            allv = np.vstack([sh.V for sh in shapes])
            excess = max(min(ys) - allv[:, 1].min(),
                         allv[:, 1].max() - max(ys)) / s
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
    for (rig_name, k), (b, f, a) in straight.items():
        if b > 15.0:
            b, f, a = None, "rest", rest[rig_name][k]
        reference.setdefault(rig_name, {})[k] = {"frame": f, "bend": b,
                                                 "area": a}
    for row in rows:
        for fig in row["figures"].values():
            if "area" not in fig:
                continue
            ref = reference[fig.pop("rig")]
            fig["area_change"] = {
                k: (a / ref[k]["area"] - 1.0) if ref[k]["area"] else None
                for k, a in fig["area"].items()}
            big = max((abs(v) for v in fig["area_change"].values()
                       if v is not None), default=0.0)
            worst["area_change"] = max(worst["area_change"], big)
            if big > AREA_REVIEW:
                review["area"].append(row["frame"])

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

    failures = {k: sorted(set(v)) for k, v in failures.items()}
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
                  f"{'meshes' if k == 'mesh_edit' else 'frames'}, first {v[:6]}")
    for k, v in review.items():
        if v:
            print(f"  review {k}: {len(v)} frames, first {v[:6]}")
    print("  worst: " + ", ".join(f"{k} {v:.4g}" for k, v in worst.items()))
    far = {k: v for k, v in constrained.items() if v > TOL}
    if far:
        print("  constrained limbs off the trace (not failed): " + ", ".join(
            f"{k} {v:.3f}" for k, v in sorted(far.items())))
    if args.strict and not passed:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv)
