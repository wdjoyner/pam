"""Shepard v1. All dimensions in the v2 armature's unit rest space."""

from functools import lru_cache
from math import cos, sin, tau

import bpy  # registers bmesh and mathutils in the standalone Python wheel

import bmesh  # isort: skip
import numpy as np
from mathutils import Vector

from ..quadruped import contract, rig

NOSES = {"A": 0.335, "B": 0.385}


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


def surface(template, name, color):
    # Copy the actual slot, including the importer's animated fade node.
    mat = template.copy()
    mat.name = "Shepard." + name
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.diffuse_color = color
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.27 if name in ("eye", "nose") else 0.89
    if name in ("coat", "leg", "ear", "muzzle"):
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
        self.fold = {"rl": {}, "rr": {}}
        self.haunch = {}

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

    def torso(self):
        def back(p):
            t = np.clip(0.5 + p[0] * 2, 0.001, 0.999)
            return {"pelvis": 1 - t, "spine": t}

        first = len(self.points)
        self.form((0, 0, 0.644), (0.575, 0.226, 0.26), back, wool=0.024)
        # Spread the fleece over the folded hips when the chest is low.
        # Give the rump a rounder outline without widening the chest.
        self.resting = {}
        for i in range(first, len(self.points)):
            x, y, z = self.points[i]
            gain = np.exp(-((x + 0.315) / 0.29) ** 2)
            self.resting[i] = gain * np.array([0.06 * x, 0.30 * y, 0.36 * (z - 0.644)])
        self.form((0.42, 0, 0.643), (0.18, 0.19, 0.214), "chest", wool=0.021)
        self.form((0.59, 0, 0.757), (0.242, 0.154, 0.152), "neck", angle=0.69)

        def plume(p):
            t = np.clip((0.75 - p[2]) / 0.12, 0.001, 0.999)
            return {"tail0": (1 - t) ** 2, "tail1": 2 * t * (1 - t), "tail2": t * t}

        self.form(
            (-0.611, 0, 0.689), (0.088, 0.092, 0.153), plume, angle=-0.83, taper=-0.12, wool=0.011
        )

    def face(self, length):
        head = self.rest["head"]

        def detail(offset, radii, color="coat", bone="head", **kw):
            self.form(head + offset, radii, bone, color, **kw)

        detail((0, 0, 0), (0.219, 0.211, 0.223), wool=0.013)
        # A parted forelock, with cheeks below the eyes.
        for side, ear in [(-1, "ear_near"), (1, "ear_far")]:
            base = self.rest[ear + "_base"]
            tip = self.rest[ear + "_tip"]
            self.form(
                0.42 * base + 0.58 * tip,
                (0.103, 0.078, 0.17),
                ear,
                "ear",
                angle=-0.28,
                taper=0.28,
                level=4,
            )
            detail((0.115, side * 0.074, 0.162), (0.093, 0.09, 0.062), angle=-0.48, level=4)
            detail((0.112, side * 0.117, -0.082), (0.106, 0.078, 0.094), level=4)
            center = np.array([0.16, side * 0.14, 0.027])
            start = len(self.points)
            detail(center, (0.042, 0.04, 0.046), "eye", level=4)
            detail(center + [0.023, side * 0.02, 0.021], (0.011,) * 3, "glint")
            self.eyes.append((start, len(self.points), head + center))

        # Build the bridge along the nose axis. Only its distal end varies.
        def along(t, z=0):
            return (t * 0.937 + z * 0.35, 0, -t * 0.35 + z * 0.937)

        detail(
            along(length * 0.59), (length * 0.44, 0.116, 0.094), "muzzle", angle=-0.358, level=4
        )
        detail(along(length * 0.74, -0.067), (0.098, 0.092, 0.031), "nose", "jaw", angle=-0.28)
        detail(along(length * 0.71, -0.081), (0.101, 0.089, 0.038), "leg", "jaw", angle=-0.31)
        for side in (-1, 1):
            offset = np.array(along(length - 0.056, -0.022)) + [0, side * 0.049, 0]
            detail(offset, (0.088, 0.072, 0.07), "muzzle", angle=-0.31, level=4)
        detail(along(length, 0.028), (0.056, 0.078, 0.053), "nose", taper=-0.24, level=4)

    def leg(self, paw, contact):
        leg = paw[:2]
        # Overlapping upper and lower sleeves let the knee fold all the
        # way back in dog_sitting. Blend the pastern into the lower sleeve.
        hip, knee, heel = [leg + "_" + part for part in ("hip", "knee", "heel")]
        a, b, c = (self.rest[n] for n in (hip, knee, heel))
        d = self.rest[leg + "_sole"]
        slope = np.arctan2(b[0] - a[0], a[2] - b[2])
        first = len(self.points)
        self.form(
            a * 0.58 + b * 0.42, (0.095, 0.089, 0.221), hip, "leg", slope, taper=-0.23, level=4
        )
        if leg.startswith("r"):
            # A seated thigh lies across the body. Broaden it into a haunch
            # around its own long axis as the pelvis drops.
            axis = (b - a) / np.linalg.norm(b - a)
            for i in range(first, len(self.points)):
                offset = self.points[i] - a
                radial = offset - axis * np.dot(offset, axis)
                self.haunch[i] = radial * [1.2, 0.29, 1.2]
        rows = [
            (b + [0, 0, 0.069], 0.016, 0),
            (b + [0, 0, 0.045], 0.057, 0),
            (b, 0.071, 0),
            (0.6 * b + 0.4 * c, 0.067, 0),
            (0.22 * b + 0.78 * c, 0.061, 0.08),
            (c, 0.061, 0.48),
            (0.8 * c + 0.2 * d, 0.058, 0.94),
            (0.48 * c + 0.52 * d, 0.054, 1),
            (0.28 * c + 0.72 * d, 0.047, 1),
            (0.21 * c + 0.79 * d, 0.027, 1),
        ]
        n = 16
        points, faces, weights = [], [], []
        across = np.array([c[2] - d[2], 0, d[0] - c[0]]) / np.linalg.norm(d - c)
        for i, (center, radius, t) in enumerate(rows):
            for j in range(n):
                angle = j * tau / n
                if leg.startswith("r") and t >= 0.94:
                    # When folded flat, use rings perpendicular to the
                    # pastern so their forward edge cannot stretch past d.
                    self.fold[leg][len(self.points) + len(points)] = (
                        radius
                        * cos(angle)
                        * (min(1.0, (len(rows) - i) * 0.22) * across - [1, 0, 0])
                    )
                points.append(center + [radius * cos(angle), radius * sin(angle), 0])
                weights.append({k: v for k, v in ((knee, 1 - t), (heel, t)) if v})
                if i:
                    u, v = i * n + j, i * n + (j + 1) % n
                    faces.append((u - n, u, v, v - n))
        faces.extend([tuple(range(n)), tuple(reversed(range(len(points) - n, len(points))))])
        self.piece(points, faces, weights, "leg")
        sole = leg + "_sole"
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
            "leg",
        )
        unit, faces = sphere(4)
        foot = unit * [0.11, 0.084, 0.072] + [0.008, 0, 0.052]
        foot[:, 2] = np.maximum(foot[:, 2], 0.001)
        self.piece(foot + p, faces, sole, "leg")
        for i in (-1, 0, 1):
            self.form(
                p + [0.079 - 0.012 * abs(i), 0.041 * i, 0.041],
                (0.047, 0.033, 0.04),
                sole,
                "muzzle",
            )


def dress(arm, nose="A"):
    """Replace only the mechanical geometry in an existing 11b.2 scene."""
    m = contract.load("shepard")
    if arm["asset"] != m["asset"] or arm["version"] != m["version"]:
        raise ValueError("Expected the current Shepard armature")
    obj = bpy.data.objects[arm.name + ".proxy"]
    shape = Sculpt(m)
    shape.torso()
    shape.face(NOSES[nose])
    for paw, contact in m["contacts"].items():
        shape.leg(paw, contact)
    mesh = bpy.data.meshes.new(arm.name + ".fleece")
    mesh.from_pydata(shape.points, [], shape.faces)
    palette = dict(
        m["materials"],
        eye="#231921",
        glint="#ffffff",
        ear="#aa8162",
        coat="#e4d6bd",
        leg="#d4c1a6",
    )
    names = sorted(set(shape.colors))
    for name in names:
        swatch = rig.material("swatch", palette[name])
        mesh.materials.append(
            surface(obj.material_slots[0].material, name, tuple(swatch.diffuse_color))
        )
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
    obj["shepard_skin"] = "1." + nose
    rig.bind(arm, obj, shape.weights)
    obj.shape_key_add(name="Basis")
    for name in ("blink", "look_x", "look_z"):
        key = obj.shape_key_add(name=name)
        key.slider_min = 0 if name == "blink" else -1
        for start, end, center in shape.eyes:
            for v in key.data[start:end]:
                if name == "blink":
                    v.co.z = center[2] + 0.09 * (v.co.z - center[2])
                elif name == "look_x":
                    v.co += Vector((0.013, -0.014 * np.sign(center[1]), 0))
                else:
                    v.co.z += 0.017

    def corrective(name, offsets, formula, **bones):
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

    # Normalize by the unstretched transverse scale. These are evaluated
    # from the keyed pose, even on the first frame after an arbitrary seek.
    for leg, offsets in shape.fold.items():
        corrective(
            leg + "_fold",
            offsets,
            "min(1,max(0,(0.19-(knee-foot)/k)*20))",
            knee=leg + "_knee",
            foot=leg + "_paw",
        )
    corrective(
        "haunch",
        shape.haunch,
        "min(1,max(0,((front-rear)/k-0.20)*4))",
        rear="pelvis",
        front="chest",
    )
    corrective(
        "resting_coat",
        shape.resting,
        "min(1,max(0,(0.52-(front-(left+right)/2)/k)/0.20))",
        front="chest",
        left="fl_paw",
        right="fr_paw",
    )
    return obj
