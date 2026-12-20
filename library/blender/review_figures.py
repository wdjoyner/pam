"""Supplement the production view with level closeups and a floor cutaway."""
from pathlib import Path
import sys

import bpy


def closeups(out):
    scene = bpy.context.scene
    camera = scene.camera.copy()
    camera.data = camera.data.copy()
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.frame_set(251)
    camera.location.x, camera.location.z = -4., 1.47
    camera.data.ortho_scale = 4.75
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.filepath = str(out / "heads.png")
    bpy.ops.render.render(write_still=True)
    camera.location.x, camera.location.z = -3.38, -.23
    camera.data.ortho_scale = 6.7
    scene.render.resolution_x = scene.render.resolution_y = 960
    for frame in (22, 125, 149):
        scene.frame_set(1 + 2*frame)
        if frame == 149:
            scene.objects["Floor"].hide_render = True
        scene.render.filepath = str(out / f"detail-{frame:03}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    out = Path(sys.argv[-1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(out / "paint.blend"))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    closeups(out)
