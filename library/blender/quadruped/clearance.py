"""PAM 11b.2. Does an articulated animal, in its depth lane, clear the
rest of the scene, with its rider and everything they carry?

    python -m library.blender.quadruped.clearance SCENE.blend TRACE
        OUT.json [--step N] [--frames A-B]

Reads a scene built with --quadrupeds.  A "party" is one rigged animal,
whoever rides it (the trace's root_lock) and every prop the trace puts
on either of them at that time (worn, held, or on a prop that is).  On
each frame sampled, for every party and every other shown mesh:

  world   the evaluated meshes intersect in three dimensions (triangle
          against triangle), by owner;
  gap     where the two outlines overlap as the film camera sees them,
          the depth between them: the other's nearest point minus the
          party member's farthest (Blender y; positive when the party
          is wholly in front).  The least over the frames is kept.

Speech bubbles and on-screen overlays are listed apart ("flat"): they
are pictures in front of the cast, and only their depth order matters.

Inside a party the same test says what a rigid rider's body passes
through ("inside"): expected until the rider is posed (Milestone 12).

Nothing in the scene is changed.  A mesh is built only when its
bounding box reaches a party's, so a scene costs about a second a
frame.
"""
import gzip
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import importer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "review-11a"))
from overlap_probe import hull, overlap_area, owner_of, ranges, shown, \
    world_mesh                                           # noqa: E402

FLAT = ("bubble", "overlay", "card", "caption", "label", "intro", "name")


def main(argv):
    blend, trace, out_path = argv[:3]
    step, lo, hi = 2, None, None
    if "--step" in argv:
        step = int(argv[argv.index("--step") + 1])
    if "--frames" in argv:
        a, b = argv[argv.index("--frames") + 1].split("-")
        lo, hi = int(a), int(b)
    raw = Path(trace).read_bytes()
    T = json.loads(gzip.decompress(raw) if trace.endswith(".gz") else raw)
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    fps, fps_t = sc.render.fps, int(T.get("fps", 15))
    arms = {o["pam_character"]: o for o in sc.objects
            if o.type == "ARMATURE" and "pam_character" in o}
    rides = importer.riders(T, [(n, a["asset"]) for n, a in arms.items()])
    recs = T.get("prop_objects") or []
    by_name = {r["name"]: r for r in recs}
    tags = {f"prop.{r['name']}.{r['id']}": r for r in recs}
    cam = sc.camera
    meshes = [o for o in bpy.data.objects
              if o.type in ("MESH", "CURVE", "FONT")
              and o.name not in ("Floor", "BackWall")]
    lo = sc.frame_start if lo is None else lo
    hi = sc.frame_end if hi is None else hi
    res = {n: {} for n in arms}
    inside = {n: {} for n in arms}
    members = {n: set() for n in arms}
    frames = {n: [] for n in arms}
    for b in range(lo, hi + 1, step):
        sc.frame_set(b)
        dg = bpy.context.evaluated_depsgraph_get()
        f = (b - 1) * fps_t / fps
        ci = cam.evaluated_get(dg).matrix_world.inverted()
        cache, boxes = {}, {}

        def box(o):
            """World bounds of a shown object from its bounding box, or
            None: cheap, so that only meshes near a party are built."""
            if o.name not in boxes:
                b_ = None
                if shown(o):
                    e = o.evaluated_get(dg)
                    P = np.array([e.matrix_world @ Vector(c_)
                                  for c_ in e.bound_box])
                    b_ = (P.min(0), P.max(0))
                boxes[o.name] = b_
            return boxes[o.name]

        def get(o):
            if o.name not in cache:
                m = world_mesh(o, dg) if shown(o) else None
                if m:
                    V = np.array(m[0])
                    m = dict(tree=BVHTree.FromPolygons(m[0], m[1]), V=V,
                             hull=hull(np.array([(ci @ v)[:2]
                                                 for v in m[0]])),
                             lo=V.min(0), hi=V.max(0))
                cache[o.name] = m
            return cache[o.name]

        for animal, arm in arms.items():
            if arm.evaluated_get(dg).hide_render:
                continue
            party = {animal}
            for r in rides:
                if r["on"] == animal and r["f0"] <= f <= r["f1"]:
                    party.add(r["who"])
            for tag, rec in tags.items():
                if importer.owner_at(T, by_name, rec, f / fps_t) in party:
                    party.add(tag)
            members[animal] |= party
            frames[animal].append(b)
            mine = [(o, get(o)) for o in meshes if owner_of(o.name) in party]
            mine = [(o, m) for o, m in mine if m]
            if not mine:
                continue
            amin = np.min([m["lo"] for _, m in mine], 0) - 0.05
            amax = np.max([m["hi"] for _, m in mine], 0) + 0.05
            for o in meshes:
                own = owner_of(o.name)
                if own in party:
                    continue
                bb = box(o)
                if bb is None or bb[1][0] < amin[0] or bb[0][0] > amax[0] \
                        or bb[1][2] < amin[2] or bb[0][2] > amax[2]:
                    continue
                m = get(o)
                if not m or m["hi"][0] < amin[0] or m["lo"][0] > amax[0] \
                        or m["hi"][2] < amin[2] or m["lo"][2] > amax[2]:
                    continue
                flat = own.split(".")[0] in FLAT
                e = res[animal].setdefault(own, dict(
                    world={}, gap=None, gap_at=None, flat=flat,
                    parts=set()))
                for ao, am in mine:
                    if overlap_area(am["hull"], m["hull"]) <= 1e-6:
                        continue
                    gap = float(m["lo"][1] - am["hi"][1])
                    if am["lo"][1] > m["hi"][1]:        # party is behind
                        gap = float(am["lo"][1] - m["hi"][1])
                    if e["gap"] is None or gap < e["gap"]:
                        e["gap"], e["gap_at"] = gap, [b, ao.name, o.name]
                    if not flat and am["tree"].overlap(m["tree"]):
                        e["world"][b] = e["world"].get(b, 0) + 1
                        e["parts"].add((owner_of(ao.name), ao.name, o.name))
            # a rigid rider through the animal
            body = [(o, m) for o, m in mine if owner_of(o.name) == animal]
            for o, m in mine:
                own = owner_of(o.name)
                if own == animal:
                    continue
                for ao, am in body:
                    if am["tree"].overlap(m["tree"]):
                        d = inside[animal].setdefault(o.name, [])
                        d.append(b)
    out = dict(blend=Path(blend).name, step=step, frames=[lo, hi],
               parties={})
    for animal in arms:
        others, flats = {}, {}
        for own, e in sorted(res[animal].items()):
            if e["gap"] is None:
                continue
            row = dict(least_gap=round(e["gap"], 4), at=e["gap_at"])
            if e["world"]:
                row["world"] = dict(
                    frames=len(e["world"]),
                    ranges=ranges(e["world"], step),
                    pairs=sorted({f"{a} x {o}" for _, a, o in e["parts"]}))
            (flats if e["flat"] else others)[own] = row
        out["parties"][animal] = dict(
            lane=arms[animal]["pam_lane"],
            members=sorted(members[animal]),
            shown=ranges(frames[animal], step),
            intersecting=sorted(o for o, r in others.items()
                                if "world" in r),
            others=others, flat=flats,
            inside={k: dict(frames=len(v), ranges=ranges(v, step))
                    for k, v in sorted(inside[animal].items())})
        print(f"{animal}: party {sorted(members[animal])}; intersects "
              f"{out['parties'][animal]['intersecting'] or 'nothing'}")
    Path(out_path).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
