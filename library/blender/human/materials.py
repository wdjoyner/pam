"""One palette per scene, stable pass IDs across looks."""
import bpy
from .armature import MATERIALS


def linear(hex_rgb):
    def channel(x):
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(channel(x / 255) for x in bytes.fromhex(hex_rgb)) + (1,)


def palette(colors, look):
    if look not in ("paint", "fabric"):
        raise ValueError(look)
    result = {}
    for name, color in colors.items():
        if name in bpy.data.materials:
            raise ValueError("Existing slot " + name)
        mat = result[name] = bpy.data.materials.new(name)
        mat.pass_index = MATERIALS[name]
        mat.use_nodes = True
        tree = mat.node_tree
        bs = tree.nodes.get("Principled BSDF")
        mat.diffuse_color = bs.inputs["Base Color"].default_value = linear(color)
        bs.inputs["Roughness"].default_value = .8
        if look == "fabric" and name != "MAT_SKIN":
            # Rest coordinates follow the garment, even when bones stretch.
            tex = tree.nodes.new("ShaderNodeTexCoord")
            noise = tree.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 68
            noise.inputs["Detail"].default_value = 2
            bump = tree.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = .003
            bump.inputs["Strength"].default_value = .45
            tex.location, noise.location, bump.location = (-850,0), (-640,0), (-380,0)
            tree.links.new(tex.outputs["Generated"], noise.inputs["Vector"])
            tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
            bs.inputs["Sheen Weight"].default_value = .22
    return result
