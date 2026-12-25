"""Record or compare a finished animal's mesh, exactly.

    python -m library.blender.quadruped.skin_digest OUT.json shepard:A shepard:B
    python -m library.blender.quadruped.skin_digest --compare BEFORE.json AFTER.json

Run it on two commits to show that a change of code left a skin alone.
It hashes the raw vertex coordinates, faces, smoothing, material indices,
vertex groups and weights, shape keys, their drivers, every material's node
settings and links, and the object's custom properties. Nothing is rounded.
"""

import hashlib
import importlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

from trace2blender import _id_fcurves, fade_objects

from . import contract, importer, rig


def sha(data):
    if not isinstance(data, bytes):
        data = json.dumps(data, sort_keys=True).encode()
    return hashlib.sha256(data).hexdigest()


def column(rows, name, size, kind):
    values = np.empty(len(rows) * size, dtype=kind)
    rows.foreach_get(name, values)
    return values.tobytes()


def plain(value):
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if hasattr(value, "__len__") and not isinstance(value, str):
        return [plain(v) for v in value]
    return value


def material(mat):
    nodes = [
        [
            n.name,
            n.bl_idname,
            [[s.name, plain(s.default_value)] for s in n.inputs if hasattr(s, "default_value")],
        ]
        for n in mat.node_tree.nodes
    ]
    links = [
        [ln.from_node.name, ln.from_socket.identifier, ln.to_node.name, ln.to_socket.identifier]
        for ln in mat.node_tree.links
    ]
    fades = [
        [c.data_path, [list(p.co) for p in c.keyframe_points]]
        for c in (_id_fcurves(mat.node_tree) if mat.node_tree.animation_data else [])
    ]
    return [mat.name, plain(mat.diffuse_color), nodes, sorted(links), fades]


def digest(obj):
    mesh = obj.data
    out = {
        "object": obj.name,
        "counts": [len(mesh.vertices), len(mesh.edges), len(mesh.polygons)],
        "vertices": sha(column(mesh.vertices, "co", 3, np.float32)),
        "faces": sha([list(p.vertices) for p in mesh.polygons]),
        "material_index": sha(column(mesh.polygons, "material_index", 1, np.int32)),
        "smooth": sha(column(mesh.polygons, "use_smooth", 1, bool)),
        "groups": [g.name for g in obj.vertex_groups],
        "weights": sha([[(g.group, g.weight) for g in v.groups] for v in mesh.vertices]),
        "materials": [material(s.material) for s in obj.material_slots],
        "slot_links": [s.link for s in obj.material_slots],
        "modifiers": [[m.name, m.type, m.object.name] for m in obj.modifiers],
        "properties": {k: plain(obj[k]) for k in sorted(obj.keys())},
    }
    keys = mesh.shape_keys
    if keys:
        out["shape_keys"] = {
            k.name: [k.slider_min, k.slider_max, k.value, sha(column(k.data, "co", 3, np.float32))]
            for k in keys.key_blocks
        }
        drivers = keys.animation_data.drivers if keys.animation_data else []
        out["drivers"] = [
            [
                d.data_path,
                d.driver.expression,
                [
                    [v.name, v.type, t.id.name, t.bone_target, t.transform_space, t.transform_type]
                    for v in d.driver.variables
                    for t in v.targets
                ],
            ]
            for d in drivers
        ]
    return out


def dressed(asset, *options):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = contract.load(asset)
    arm = rig.create(m, asset + ".quad", bpy.context.scene.collection)
    proxy = rig.proxy(arm, m, support_drop=0.12)
    # As on an animal that fades in a film.
    importer.node_materials(bpy, proxy)
    fade_objects(bpy, [proxy], [{"from": 0, "to": 1, "t0": 0, "t1": 1}], 4, asset)
    skin = importlib.import_module(f"library.blender.{asset}.skin")
    return skin.dress(arm, *options)


def main(argv):
    if argv[0] == "--compare":
        before, after = (json.loads(Path(p).read_text()) for p in argv[1:3])
        changed = [
            f"{skin}.{part}"
            for skin in sorted(before.keys() | after.keys())
            for part in sorted(before.get(skin, {}).keys() | after.get(skin, {}).keys())
            if before.get(skin, {}).get(part) != after.get(skin, {}).get(part)
        ]
        print("changed:", ", ".join(changed) if changed else "nothing")
        return 1 if changed else 0
    out = {spec: digest(dressed(*spec.split(":"))) for spec in argv[1:]}
    Path(argv[0]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print({k: v["counts"] for k, v in out.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
