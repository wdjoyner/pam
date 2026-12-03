"""
Read the meeting grid of a built .blend on the keyed frames of its
trace (Phase C6a, tests/test_c6a.py).

    python blender_grid_probe.py scene.blend trace.json out.json

``trace2blender.py`` builds a scene per window and per lens bubble, a
scene of furniture and a compositor that lays them over one another
(its "The video-meeting grid" comment).  For every trace frame f (keyed
on Blender frame 1 + 2f at 30 fps) this reads the animation curves and
writes what Blender shows; it compares nothing (the test does, with
trace_replay.py).  All positions are Blender x and z (PAM's x and y).

  {"fps", "scenes": [name, ...], "members": {window: [object, ...]},
   "figures": {window: [figure collection, ...]},
   "sea": {window: bool}, "holdout": {scene: bool},
   "nodes": [compositor node name, ...],
   "frames": [{"f",
       "open": 0 | 1,                    # the grid's background shows
       "windows": {id: {"on": 0 | 1,     # the window's render shows
                        "cam": [x, z], "ortho",   # its camera
                        "hole": [x, z, w],        # its matte's hole
                        "furniture": [x, z, scale]}},
       "lenses": {id: {"on", "cam", "ortho", "hole": [x, z, r],
                       "furniture": [x, z, scale]}},
       "shown": [furniture object, ...]}, ...]}

From these a window's tile follows: the frame is ``FW`` = 128/9 wide,
so the window draws its stage ``m = FW / ortho`` times larger; the
tile's center is (hole - cam) * m and its width hole w * m.
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trace2blender as t2b                               # noqa: E402


def curves(idblock):
    """{(data_path, index): fcurve} of an ID block."""
    return {(fc.data_path, fc.array_index): fc
            for fc in t2b._id_fcurves(idblock)}


def value(cv, idblock, path, index, frame):
    fc = cv.get((path, index))
    if fc is not None:
        return float(fc.evaluate(frame))
    v = idblock.path_resolve(path)
    try:
        return float(v[index])
    except TypeError:
        return float(v)


def main(blend, trace_path, out_path):
    T = json.load(open(trace_path))
    fps_t = int(T.get("fps", 15))
    n = int(math.floor(float(T["duration"]) * fps_t + 0.5))
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = next(s for s in bpy.data.scenes if "pam_grid" in s)
    meta = json.loads(sc["pam_grid"])
    step = sc.render.fps / fps_t
    tree = sc.node_tree if bpy.app.version < (5, 0, 0) \
        else sc.compositing_node_group
    tcv = curves(tree)

    def factor(node, frame):
        idx = meta["nodes"][node]
        return value(tcv, tree,
                     f'nodes["{node}"].inputs[{idx}].default_value', 0,
                     frame)

    def rig(m):
        cam = bpy.data.objects[m["camera"]]
        matte = bpy.data.objects[m["matte"]]
        root = bpy.data.objects.get(m.get("furniture", ""))
        return (cam, curves(cam), cam.data, curves(cam.data), matte,
                curves(matte), root, curves(root) if root else {})

    rigs = {("w", k): rig(m) for k, m in meta["windows"].items()}
    rigs.update({("l", k): rig(m) for k, m in meta["lenses"].items()})
    furniture = [o for o in bpy.data.objects
                 if o.name.startswith(t2b.GRID_PREFIX + "grid.")
                 and o.type != "EMPTY"]
    fcv = {o.name: curves(o) for o in furniture}

    def read(key, m, frame, node):
        cam, ccv, cd, dcv, matte, mcv, root, rcv = rigs[key]
        row = {"on": int(round(factor(node, frame))),
               "cam": [value(ccv, cam, "location", 0, frame),
                       value(ccv, cam, "location", 2, frame)],
               "ortho": value(dcv, cd, "ortho_scale", 0, frame),
               "hole": [value(mcv, matte, "location", 0, frame),
                        value(mcv, matte, "location", 2, frame),
                        value(mcv, matte, "scale", 0, frame)]}
        if root is not None:
            row["furniture"] = [value(rcv, root, "location", 0, frame),
                                value(rcv, root, "location", 2, frame),
                                value(rcv, root, "scale", 0, frame)]
        return row

    frames = []
    for f in range(n):
        b = 1.0 + f * step
        row = {"f": f, "open": int(round(factor("grid background", b))),
               "windows": {}, "lenses": {}}
        for k, m in meta["windows"].items():
            row["windows"][k] = read(("w", k), m, b, m["scene"] + " over")
        for k, m in meta["lenses"].items():
            row["lenses"][k] = read(("l", k), m, b, m["scene"] + " over")
        row["shown"] = sorted(
            o.name for o in furniture
            if value(fcv[o.name], o, "hide_render", 0, b) < 0.5)
        frames.append(row)

    members, figures = {}, {}
    for k, m in meta["windows"].items():
        ws = bpy.data.scenes[m["scene"]]
        col = bpy.data.collections.get(m["scene"] + " members")
        members[k] = sorted(o.name for o in col.objects) if col else []
        figures[k] = sorted(c.name for c in ws.collection.children
                            if c.name in (T.get("cast") or {}))
    out = {"fps": sc.render.fps,
           "scenes": sorted(s.name for s in bpy.data.scenes),
           "members": members, "figures": figures,
           "sea": {k: bool(m.get("sea"))
                   for k, m in meta["windows"].items()},
           "holdout": {m["scene"]: bool(bpy.data.objects[m["matte"]]
                                        .is_holdout)
                       for m in list(meta["windows"].values())
                       + list(meta["lenses"].values())},
           "lights": {k: sorted(o.name for o in
                                bpy.data.scenes[m["scene"]].collection.objects
                                if o.type == "LIGHT")
                      for k, m in meta["windows"].items()},
           "nodes": sorted(nd.name for nd in tree.nodes),
           "frames": frames}
    with open(out_path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print(f"GRID {len(frames)} frames")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv \
        else sys.argv[1:]
    main(*args[:3])
