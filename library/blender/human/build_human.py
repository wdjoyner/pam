"""Write a PAM rest manifest and optionally build the matching Blender objects."""
import argparse
import json
from pathlib import Path
import sys

if __package__:
    from . import armature
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import armature


def load_asset(character):
    path = armature.HERE.parent / character / (character + ".json")
    config = json.loads(path.read_text(encoding="utf8"))
    if config["character"] != character:
        raise ValueError(f"Character mismatch in {path}")
    config.pop("arm", None)  # Mesh parameters stay outside the v1 skeleton manifest.
    config.pop("seat", None)
    config.pop("lift", None)  # So does the importer's lift table (10d).
    return armature.manifest(**config)


def lift_overrides(character):
    """The character's own entries for the importer's lift table
    (pose.lift_table; Milestone 10d), or None: the "lift" key of its
    JSON, {view: {limb: direction}}."""
    path = armature.HERE.parent / character / (character + ".json")
    return json.loads(path.read_text(encoding="utf8")).get("lift")


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("character", choices=("adam", "eve"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--blend", action="store_true", help="Run inside Blender")
    options = parser.parse_args(args)
    data = load_asset(options.character)
    directory = options.output.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    if options.blend:
        import bpy
        if not bpy.app.background:
            raise RuntimeError("Use --background for standalone asset export")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        armature.build_armatures(data)
        path = directory / (options.character + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True)
    (directory / (options.character + ".manifest.json")).write_text(
        json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
