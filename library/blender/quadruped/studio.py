"""Side-by-side rest proxies. Presentation transforms never enter the rig file."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from .rig import material


def studio(source, out):
    bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
    sc = bpy.context.scene
    sc.frame_set(1)
    for asset, x in (("shepard",-1.35), ("donkey",1.10)):
        for suffix in ("", ".proxy"):
            sc.objects[asset+suffix].location.x = x
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(material("slate", "#344457"))
    bpy.ops.object.camera_add(location=(2,-11,3.5))
    cam = sc.camera = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 5.35
    cam.rotation_euler = (Vector((0,0,.88))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.color = (.38,.42,.5)
    for loc, power in [((-2,-4,5),420), ((2,2,4),300)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size = power, 4
        lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 8
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 600
    sc.render.resolution_percentage = 100
    sc.render.filepath = str(Path(out).resolve())
    sc.frame_start = sc.frame_end = 1
    for asset in ("shepard", "donkey"):
        sc.objects[asset].show_in_front = False
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve().with_suffix(".blend")),
                               compress=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    studio(*sys.argv[1:])
