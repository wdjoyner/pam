"""Read a saved scene on every output frame (Milestone 11g).

    python -m library.blender.acceptance.sample SCENE.blend TRACE OUT.npz
        [--frames A-B] [--order seq|FILE] [--no-rays]

Opens the file as saved, evaluates each Blender frame and stores, with
no comparison made:

  camera      world matrix, orthographic width, aspect
  floor       the builder's floor height (it is keyed)
  figures     every cast member: the joint empties (world), the root's
              depth, and how many of its rigid meshes and of its face
              parts show in the render and in the viewport
  rigs        every articulated animal: both ends of every bone, each
              bone's cross scale, whether rig and skin show in render
              and viewport, the fade factor, the four contact points
              of each sole, the skin's lowest point, and the eyes,
              nose, muzzle and ear tips of the finished skin
  rays        for each of those face points, what the film camera sees
              first on the line to it: the animal itself at the point
              ("clear"), the animal in front of it ("self"), or
              another object, named
  props       every prop object's root (world), whether it shows
  bubbles     every bubble's root, scale and the four corners of its
              box, whether it shows

--order FILE visits the Blender frames listed in a JSON file in that
order (for the seeking check) instead of 1..N.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from .store import load_trace, save

RAY = 60.0
FACE_HUMAN = ("mouth", "head.ball")
FACE_ANIMAL = ("animal_part.eye_near", "animal_part.eye_far",
               "animal_part.muzzle", "animal_part.nose",
               "animal_part.mouth", "animal_part.ear_near",
               "animal_part.ear_far")
MESHY = ("MESH", "CURVE", "FONT")


def owned(name, who):
    return name == who or name.startswith(who + ".")


def feature_sets(skin):
    """{feature: vertex indices} of a finished skin, from its materials:
    the two eyes (split by side), the nose or muzzle, the two ears."""
    me = skin.data
    mats = [s.material.name.split(".")[1] if s.material else ""
            for s in skin.material_slots]
    by = {}
    for p in me.polygons:
        by.setdefault(mats[p.material_index], set()).update(p.vertices)
    co = np.array([v.co for v in me.vertices])
    out = {}

    def sides(tag, idx):
        idx = np.array(sorted(idx))
        y = co[idx, 1]
        mid = (y.min() + y.max()) / 2
        out[tag + "_near"] = idx[y < mid]
        out[tag + "_far"] = idx[y >= mid]

    if "eye" in by:
        sides("eye", by["eye"])
    if "ear" in by:
        sides("ear", by["ear"])
    for tag in ("nose", "muzzle"):
        if tag in by:
            out[tag] = np.array(sorted(by[tag]))
    return out


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    blend, trace, dest = args[:3]
    lo = hi = None
    order = None
    if "--frames" in argv:
        a, b = argv[argv.index("--frames") + 1].split("-")
        lo, hi = int(a), int(b)
    if "--order" in argv:
        order = json.loads(Path(argv[argv.index("--order") + 1]).read_text())
    rays = "--no-rays" not in argv
    T = load_trace(trace)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    data = collect(T, lo, hi, order, rays)
    save(dest, data)


def collect(T, lo=None, hi=None, order=None, rays=True, scene=None):
    sc = scene or bpy.context.scene
    cast = list(T["cast"])
    lo = sc.frame_start if lo is None else lo
    hi = sc.frame_end if hi is None else hi
    frames = list(order) if order is not None else list(range(lo, hi + 1))
    objs = list(bpy.data.objects)
    floor0 = sc.objects.get("Floor")
    cam0 = sc.camera
    fig = {}
    for who in cast:
        info = T["cast"][who]
        mine = [o for o in objs if owned(o.name, who)
                and ".quad" not in o.name]
        animal = bool(info.get("animal"))
        tags = FACE_ANIMAL if animal else FACE_HUMAN
        fig[who] = dict(
            joints=[sc.objects.get(f"{who}.{j}") for j in info["joints"]],
            root=sc.objects.get(who),
            meshes=[o for o in mine if o.type in MESHY],
            face=[o for o in mine if o.type in MESHY
                  and any(o.name == f"{who}.{t}" for t in tags)])
    rigs = {}
    for o in objs:
        if o.type == "ARMATURE" and "pam_character" in o:
            skin = sc.objects.get(o.name + ".proxy")
            rigs[o["pam_character"]] = dict(
                arm=o, skin=skin, bones=[b.name for b in o.pose.bones],
                soles=dict(skin["sole_indices"]) if skin else {},
                feats=feature_sets(skin) if skin and any(
                    k.endswith("_skin") for k in skin.keys()) else {})
    props = {}
    for rec in T.get("prop_objects") or []:
        tag = f"prop.{rec['name']}.{rec['id']}"
        root = sc.objects.get(tag)
        parts = [o for o in objs if owned(o.name, tag) and o.type in MESHY]
        if root is not None or parts:
            props[rec["id"]] = dict(root=root, parts=parts, tag=tag)
    bubbles = {}
    for b in T.get("bubbles") or []:
        root = sc.objects.get(f"bubble.{b['id']}")
        box = sc.objects.get(f"bubble.{b['id']}.box")
        if root is not None and box is not None:
            bubbles[b["id"]] = dict(root=root, box=box, parts=[
                o for o in objs if owned(o.name, f"bubble.{b['id']}")
                and o.type in MESHY])
    n = len(frames)
    D = dict(frames=np.array(frames), cam=np.zeros((n, 4, 4)),
             ortho=np.zeros(n), floor=np.full(n, np.nan))
    for who, f in fig.items():
        D[f"fig/{who}/joints"] = np.full((n, len(f["joints"]), 3), np.nan)
        D[f"fig/{who}/depth"] = np.full(n, np.nan)
        D[f"fig/{who}/shown"] = np.zeros((n, 4), dtype=np.int32)
    for who, r in rigs.items():
        nb = len(r["bones"])
        D[f"rig/{who}/head"] = np.full((n, nb, 3), np.nan)
        D[f"rig/{who}/tail"] = np.full((n, nb, 3), np.nan)
        D[f"rig/{who}/cross"] = np.full((n, nb), np.nan)
        D[f"rig/{who}/shown"] = np.zeros((n, 4), dtype=np.int32)
        D[f"rig/{who}/fade"] = np.full(n, np.nan)
        D[f"rig/{who}/soles"] = np.full((n, 4, 4, 3), np.nan)
        D[f"rig/{who}/low"] = np.full(n, np.nan)
        D[f"rig/{who}/feat"] = np.full((n, len(r["feats"]), 3), np.nan)
        D[f"rig/{who}/ray"] = np.full((n, len(r["feats"])), -1,
                                      dtype=np.int32)
    for pid in props:
        D[f"prop/{pid}/loc"] = np.full((n, 3), np.nan)
        D[f"prop/{pid}/shown"] = np.zeros((n, 2), dtype=np.int32)
    for bid in bubbles:
        D[f"bubble/{bid}/loc"] = np.full((n, 3), np.nan)
        D[f"bubble/{bid}/box"] = np.full((n, 4, 3), np.nan)
        D[f"bubble/{bid}/shown"] = np.zeros((n, 2), dtype=np.int32)
    names = ["clear", "self"]                  # ray codes 0, 1, then objects
    for i, b in enumerate(frames):
        sc.frame_set(int(b))
        dg = bpy.context.evaluated_depsgraph_get()
        cam = cam0.evaluated_get(dg)
        D["cam"][i] = np.array(cam.matrix_world)
        D["ortho"][i] = cam.data.ortho_scale
        if floor0 is not None:
            D["floor"][i] = floor0.evaluated_get(dg).matrix_world.translation.z
        for who, f in fig.items():
            J = D[f"fig/{who}/joints"]
            for k, o in enumerate(f["joints"]):
                if o is not None:
                    J[i, k] = o.evaluated_get(dg).matrix_world.translation
            if f["root"] is not None:
                D[f"fig/{who}/depth"][i] = \
                    f["root"].evaluated_get(dg).matrix_world.translation.y
            ev = [o.evaluated_get(dg) for o in f["meshes"]]
            fa = [o.evaluated_get(dg) for o in f["face"]]
            D[f"fig/{who}/shown"][i] = (
                sum(not e.hide_render for e in ev),
                sum(not e.hide_viewport for e in ev),
                sum(not e.hide_render for e in fa),
                sum(not e.hide_viewport for e in fa))
        for who, r in rigs.items():
            arm = r["arm"].evaluated_get(dg)
            skin = r["skin"].evaluated_get(dg) if r["skin"] else None
            D[f"rig/{who}/shown"][i] = (
                not arm.hide_render, not arm.hide_viewport,
                bool(skin) and not skin.hide_render,
                bool(skin) and not skin.hide_viewport)
            if arm.hide_viewport and arm.hide_render:
                continue                   # Blender does not evaluate it
            M = arm.matrix_world
            for k, name in enumerate(r["bones"]):
                pb = arm.pose.bones[name]
                D[f"rig/{who}/head"][i, k] = M @ pb.head
                D[f"rig/{who}/tail"][i, k] = M @ pb.tail
                D[f"rig/{who}/cross"][i, k] = (
                    M.to_3x3() @ pb.matrix.col[0].xyz).length
            if skin is None:
                continue
            me = skin.data
            co = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            xyz = co.reshape(-1, 3).astype(float)
            W = np.array(skin.matrix_world)
            xyz = xyz @ W[:3, :3].T + W[:3, 3]
            for k, leg in enumerate(("fl", "fr", "rl", "rr")):
                s = r["soles"].get(leg + "_paw")
                if s is not None:
                    D[f"rig/{who}/soles"][i, k] = xyz[s:s + 4]
            D[f"rig/{who}/low"][i] = xyz[:, 2].min()
            fades = [s.material.node_tree.nodes.get("fade")
                     for s in skin.material_slots
                     if s.material and s.material.node_tree]
            vals = [nd.inputs[0].default_value for nd in fades if nd]
            D[f"rig/{who}/fade"][i] = min(vals) if vals else 1.0
            view = -Vector(cam.matrix_world.col[2].xyz).normalized()
            for k, (tag, idx) in enumerate(r["feats"].items()):
                pts = xyz[idx]
                c = pts.mean(0)
                D[f"rig/{who}/feat"][i, k] = c
                if not rays or skin.hide_viewport:
                    continue
                size = float(np.linalg.norm(pts - c, axis=1).max())
                origin = Vector(c) - view * RAY
                hit, loc, _, _, ob, _ = sc.ray_cast(dg, origin, view,
                                                    distance=RAY + 1.0)
                if not hit:
                    code = 0
                elif ob.name == r["skin"].name:
                    code = 0 if (loc - origin).length >= RAY - 1.5 * size \
                        - 1e-4 else 1
                elif (loc - origin).length >= RAY - 1e-4:
                    code = 0
                else:
                    if ob.name not in names:
                        names.append(ob.name)
                    code = names.index(ob.name)
                D[f"rig/{who}/ray"][i, k] = code
        for pid, p in props.items():
            if p["root"] is not None:
                D[f"prop/{pid}/loc"][i] = \
                    p["root"].evaluated_get(dg).matrix_world.translation
            ev = [o.evaluated_get(dg) for o in p["parts"]]
            D[f"prop/{pid}/shown"][i] = (
                sum(not e.hide_render for e in ev),
                sum(not e.hide_viewport for e in ev))
        for bid, bb in bubbles.items():
            root = bb["root"].evaluated_get(dg)
            box = bb["box"].evaluated_get(dg)
            D[f"bubble/{bid}/loc"][i] = root.matrix_world.translation
            vs = [box.matrix_world @ Vector(c) for c in box.bound_box]
            P = np.array(vs)
            ci = np.array(cam.matrix_world.inverted())
            q = P @ ci[:3, :3].T + ci[:3, 3]
            pick = [int(np.argmin(q[:, 0] + q[:, 1])),
                    int(np.argmax(q[:, 0] - q[:, 1])),
                    int(np.argmax(q[:, 0] + q[:, 1])),
                    int(np.argmin(q[:, 0] - q[:, 1]))]
            D[f"bubble/{bid}/box"][i] = P[pick]
            ev = [o.evaluated_get(dg) for o in bb["parts"]]
            D[f"bubble/{bid}/shown"][i] = (
                sum(not e.hide_render for e in ev),
                sum(not e.hide_viewport for e in ev))
    r_ = sc.render
    meta = dict(
        fps=r_.fps, frame_start=sc.frame_start, frame_end=sc.frame_end,
        aspect=r_.resolution_y / r_.resolution_x,
        cast={w: T["cast"][w]["joints"] for w in cast},
        rigs={w: dict(asset=r["arm"]["asset"],
                      lane=r["arm"].get("pam_lane", 0.0),
                      drop=r["arm"].get("pam_support_drop",
                                        r["arm"].get("support_drop", 0.0)),
                      parity=bool(r["arm"].get("pam_parity")),
                      skinned=bool(r["feats"]),
                      bones=r["bones"], feats=list(r["feats"]))
              for w, r in rigs.items()},
        props={str(pid): p["tag"] for pid, p in props.items()},
        bubbles=[int(b) for b in bubbles], ray_names=names)
    D["meta"] = np.array(json.dumps(meta))
    return D


if __name__ == "__main__":
    main(sys.argv[1:])
