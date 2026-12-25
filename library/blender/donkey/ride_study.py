"""Study views of the rider: the donkey, Balaam and what they carry, alone.

    python -m library.blender.donkey.ride_study SCENE.blend OUT_DIR
        [--frames A-B] [--step N] [--views side tq front head]

The camera follows her. The scene file is not changed.
"""

import argparse
import re
from pathlib import Path

import bpy
from mathutils import Vector

KEEP = re.compile(
    r"^(balaam(\.|$)|donkey|prop\.balaam_(tunic|sash|sleeves|sandals)"
    r"|prop\.(meter|tablet|stylus|card|receipt)|Floor|Key|Fill)"
)
# View: camera offset, height of the target, width of the picture
VIEWS = {
    "side": ((0, -12, 1.7), 0.62, 4.6),
    "tq": ((7, -10, 3), 0.62, 4.6),
    "front": ((12, -3, 2.2), 0.62, 4.6),
    "head": ((5, -10, 2.4), 0.25, 2.1),
}


def plain(kind, name, color):
    data = getattr(bpy.data, kind).new(name)
    data.use_nodes = True
    node = next(n for n in data.node_tree.nodes if n.type in ("BSDF_PRINCIPLED", "BACKGROUND"))
    node.inputs[0].default_value = (*color, 1)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("blend", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames", default="593-783")
    parser.add_argument("--step", type=int, default=2)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=["side", "tq"])
    parser.add_argument("--samples", type=int, default=6)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()))
    sc = bpy.context.scene
    for obj in list(bpy.data.objects):
        if not KEEP.match(obj.name) and obj.type != "CAMERA":
            bpy.data.objects.remove(obj, do_unlink=True)
    floor = sc.objects["Floor"].data.materials
    floor.clear()
    floor.append(plain("materials", "study", (0.33, 0.42, 0.42)))
    sc.world = plain("worlds", "study", (0.62, 0.70, 0.74))
    cam = sc.camera = bpy.data.objects.new("study", bpy.data.cameras.new("study"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.clip_end = "ORTHO", 200
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_x, sc.render.resolution_y = 720, 600
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = a.samples
    first, last = map(int, a.frames.split("-"))
    for frame in range(first, last + 1, a.step):
        sc.frame_set(frame)
        bones = sc.objects["donkey.quad"].pose.bones
        for view in a.views:
            offset, height, width = VIEWS[view]
            bone, ahead = ("head", 0) if view == "head" else ("spine", 0.25)
            target = bones[bone].head + Vector((ahead, 0, height))
            cam.data.ortho_scale = width
            cam.location = target + Vector(offset)
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = str(a.out.resolve() / f"{frame:04d}-{view}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
