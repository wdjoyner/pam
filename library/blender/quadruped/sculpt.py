"""Shared parts of the animals' finished skins (Milestone 11c and 11e).

A skin module (shepard/skin.py, donkey/skin.py) fills a Sculpt with pieces in
the armature's unit rest space, then wear() puts them on the mechanical proxy
the importer made. The object keeps its name, visibility keys and fades.
"""

from functools import lru_cache
from math import cos, sin

import bpy  # registers bmesh and mathutils in the standalone Python wheel

import bmesh  # isort: skip
import numpy as np
from mathutils import Vector

from trace2blender import _id_fcurves

from . import importer, rig


@lru_cache(None)
def sphere(level):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1)
    bm.verts.index_update()
    points = np.array([tuple(v.co) for v in bm.verts])
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return points, faces


def fleece(points, depth):
    """Round locks with shallow valleys. Distance in rest space keeps
    the locks similar in size on the flanks and around the haunches."""
    centers = points[[0]]
    nearest = np.full(len(points), np.inf)
    while True:
        nearest = np.minimum(nearest, ((points - centers[-1]) ** 2).sum(axis=1))
        if nearest.max() < (5.6 * depth) ** 2:
            break
        centers = np.vstack((centers, points[nearest.argmax()]))
    # Smooth maximum of overlapping domes, swept slightly back at the tips.
    field = np.zeros(len(points))
    for center in centers:
        delta = (points - center) / depth
        delta[:, 0] -= 0.32 * delta[:, 2]
        field += np.exp(-0.24 * (delta**2).sum(axis=1))
    return depth * (0.83 + np.log(field) * 0.26)


def surface(template, name, color, owner, glossy=(), soft=()):
    # Copy the actual slot, including the importer's animated fade node.
    mat = template.copy()
    mat.name = owner + "." + name
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.diffuse_color = color
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.27 if name in glossy else 0.89
    if name in soft:
        # Reduce grazing reflectance against the film's white cyclorama.
        shader.inputs["Specular IOR Level"].default_value = 0.08
        facing = tree.nodes.new("ShaderNodeLayerWeight")
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = color
        mix.inputs[2].default_value = [c * 0.24 for c in color[:3]] + [1]
        tree.links.new(facing.outputs["Facing"], mix.inputs[0])
        tree.links.new(mix.outputs[0], shader.inputs["Base Color"])
    return mat


class Sculpt:
    def __init__(self, manifest):
        self.rest = {k: np.array(v) for k, v in manifest["rest"].items()}
        self.points, self.faces, self.weights, self.colors = [], [], [], []
        self.soles = {}
        self.eyes = []

    def piece(self, points, faces, bone, color):
        start = len(self.points)
        self.points.extend(points)
        self.faces.extend(tuple(i + start for i in f) for f in faces)
        self.colors.extend([color] * len(faces))
        if isinstance(bone, list):
            self.weights.extend(bone)
        elif callable(bone):
            self.weights.extend(map(bone, points))
        else:
            self.weights.extend([{bone: 1.0}] * len(points))

    def form(self, center, radii, bone, color="coat", angle=0, wool=0, taper=0, level=3):
        unit, faces = sphere(6 if wool else level)
        p = unit * radii
        p[:, :2] *= 1 - taper * unit[:, 2:3]
        if wool:
            normal = unit / radii
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            p += normal * fleece(p, wool)[:, None]
        c, s = cos(angle), sin(angle)
        self.piece(p @ [[c, 0, s], [0, 1, 0], [-s, 0, c]] + center, faces, bone, color)

    def sole(self, paw, contact, color):
        """The flat patch a foot stands on. Returns its bone and center."""
        sole = paw[:2] + "_sole"
        p = self.rest[sole]
        # The four vertices of the actual contact patch stay first for verify_import.
        self.soles[paw] = len(self.points)
        w, l = contact["half_width"], contact["half_length"]
        corners = [(l, -w), (l, w), (-l, w), (-l, -w)]
        points = [p + [x, y, z] for z in (0, 0.012) for x, y in corners]
        self.piece(
            points,
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
            sole,
            color,
        )
        return sole, p


def wear(arm, shape, palette, owner, suffix, glossy=(), soft=()):
    """Replace only the mechanical geometry on an imported animal's proxy."""
    obj = bpy.data.objects[arm.name + ".proxy"]
    mesh = bpy.data.meshes.new(arm.name + suffix)
    mesh.from_pydata(shape.points, [], shape.faces)
    names = sorted(set(shape.colors))
    for name in names:
        swatch = rig.material("swatch", palette[name])
        color = tuple(swatch.diffuse_color)
        template = obj.material_slots[0].material
        mesh.materials.append(surface(template, name, color, owner, glossy, soft))
        bpy.data.materials.remove(swatch)
    for poly, color in zip(mesh.polygons, shape.colors):
        poly.material_index = names.index(color)
        poly.use_smooth = True
    obj.vertex_groups.clear()
    obj.modifiers.remove(obj.modifiers["Quadruped"])
    obj.data = mesh
    for slot in obj.material_slots:
        slot.link = "DATA"
    obj["sole_indices"] = shape.soles
    rig.bind(arm, obj, shape.weights)
    obj.shape_key_add(name="Basis")
    return obj


def gaze(obj, eyes, blink):
    """Shape keys for the recorded blink and look. *eyes* holds
    (first vertex, end, center); *blink* moves one vertex of an eye."""
    for name in ("blink", "look_x", "look_z"):
        key = obj.shape_key_add(name=name)
        key.slider_min = 0 if name == "blink" else -1
        for start, end, center in eyes:
            for v in key.data[start:end]:
                if name == "blink":
                    blink(v, center)
                elif name == "look_x":
                    v.co += Vector((0.013, -0.014 * np.sign(center[1]), 0))
                else:
                    v.co.z += 0.017


def follow_eyes(sc, obj, replay, who):
    """Key blink and look from the trace's face rows, one step a frame."""
    keys = obj.data.shape_keys
    previous = None
    for b in range(sc.frame_start, sc.frame_end + 1):
        f = importer.trace_frame(b, sc.render.fps, replay.T["fps"])
        face = replay.face(who, f)
        x, z = face.get("look", (0, 0))
        sign = (
            1 if face.get("facing", replay.T["cast"][who]["animal"]["facing"]) == "right" else -1
        )
        values = (face.get("blink", 0), sign * x, z)
        if values != previous:
            for name, value in zip(("blink", "look_x", "look_z"), values):
                key = keys.key_blocks[name]
                key.value = value
                key.keyframe_insert("value", frame=b)
            previous = values
    # Blender 4.5 can share the visibility action with the shape keys.
    # The action's first slot may only contain hide_render/hide_viewport.
    for curve in _id_fcurves(keys):
        for pt in curve.keyframe_points:
            pt.interpolation = "CONSTANT"


def corrective(arm, obj, name, offsets, formula, **bones):
    """A shape key driven by the heights of bones, with k the drawing scale."""
    key = obj.shape_key_add(name=name)
    for i, delta in offsets.items():
        key.data[i].co += Vector(delta)
    driver = key.driver_add("value").driver
    for var, bone in dict(bones, k="pelvis").items():
        channel = driver.variables.new()
        channel.name, channel.type = var, "TRANSFORMS"
        target = channel.targets[0]
        target.id, target.bone_target = arm, bone
        target.transform_space = "WORLD_SPACE"
        target.transform_type = "SCALE_X" if var == "k" else "LOC_Z"
    driver.expression = formula
