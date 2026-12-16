"""Private cache for pam-review: reuse only a proven movie + marker pair."""
from __future__ import annotations

import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


def digest(path):
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def key(*parts):
    # Keep JSON object order: PAM may play objects in declaration order.
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode()).hexdigest()


def command_output(*args):
    return subprocess.check_output(args, stderr=subprocess.STDOUT, timeout=30).decode(
        errors="replace"
    )


def common(quality, fps, manim):
    """Fingerprint the shared renderer, configuration and runtime once per run."""
    root = Path.cwd()
    files = [Path(__file__), root / "pam_player.py", root / "pam-review",
             root / "manim.cfg", Path.home() / ".config/manim/manim.cfg",
             Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "manim/manim.cfg"]
    for folder in ("pam", "library/builds", "library/outfits", "library/props", "library/rigs"):
        files.extend(p for p in (root / folder).rglob("*") if p.is_file()
                     and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo"))
    env = {k: os.environ[k] for k in sorted(os.environ)
           if k.startswith(("PAM_", "MANIM_", "FONTCONFIG_", "LC_"))
           and k not in {"PAM_SCRIPT", "PAM_MARKERS", "PAM_SIDECAR", "PAM_PROMPTS"}}
    for name in ("PATH", "LANG", "PYTHONPATH", "VIRTUAL_ENV", "CONDA_PREFIX"):
        env[name] = os.environ.get(name)
    packages = sorted((d.metadata.get("Name") or "", d.version)
                      for d in metadata.distributions())
    fonts = []
    if shutil.which("fc-list"):
        for name in sorted(set(command_output("fc-list", "--format", "%{file}\n").splitlines())):
            p = Path(name)
            if p.is_file():
                st = p.stat()
                fonts.append((name, st.st_size, st.st_mtime_ns))
    return key(
        str(root), quality, fps, sys.executable, sys.version, platform.platform(), env, packages,
        str(Path(manim).resolve()), digest(Path(manim)), command_output(manim, "--version"),
        command_output("ffmpeg", "-version"), fonts,
        [(str(f), digest(f)) for f in sorted(set(files))],
    )


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for item in obj:
            yield from strings(item)
    elif isinstance(obj, dict):
        for item in obj.values():
            yield from strings(item)


def scene_state(scene, shared):
    """Identify a scene's inputs and, separately, its saved continuity output."""
    sidecar_override = os.environ.get("PAM_SIDECAR")
    sidecar = Path(sidecar_override or scene.with_name("pam_sidecar.json"))
    # PAMPlayer loads prompts this way, including an explicitly missing file.
    prompts = Path(os.environ.get("PAM_PROMPTS", str(scene).replace(".json", "_prompts.json")))
    actions = json.loads(scene.read_bytes())
    side = json.loads(sidecar.read_bytes()) if sidecar.is_file() else None
    opening = None
    closing = None
    needs_closing = False
    if isinstance(side, list):
        continuity = next((b for b in side if isinstance(b, dict)
                           and b.get("action") == "continuity"), None)
        if continuity is not None:
            ledger = continuity.pop("ledger", None)
            entries = ledger if isinstance(ledger, dict) else {}
            names = continuity.get("scenes")
            if isinstance(names, list) and scene.stem in names:
                needs_closing = True
                closing = entries.get(scene.stem)
                if not isinstance(closing, dict) or not isinstance(closing.get("props"), dict):
                    closing = None
                for sid in reversed(names[:names.index(scene.stem)]):
                    entry = entries.get(sid) if isinstance(sid, str) else None
                    if isinstance(entry, dict) and isinstance(entry.get("props"), dict):
                        opening = (sid, entry["props"])
                        break
    # Include both possible audio locations. Also cover direct face/image paths,
    # including a once-missing asset that appears between runs.
    assets = set()
    for value in strings([actions, side, opening]):
        if not value.lower().endswith((".wav", ".mp3", ".ogg", ".flac", ".m4a",
                                      ".svg", ".png", ".jpg", ".jpeg")):
            continue
        p = Path(value)
        assets.update([p] if p.is_absolute() else [
            scene.parent / p, Path.cwd() / p, Path.cwd() / "pam" / "assets" / p,
        ])
    fingerprint = key(shared, str(scene.resolve()), digest(scene),
                      sidecar_override, str(sidecar.resolve()), side, opening,
                      str(prompts.resolve()), digest(prompts),
                      [(str(p), digest(p)) for p in sorted(assets)])
    return fingerprint, needs_closing, closing


def record(scene, shared, video):
    fingerprint, needs_closing, closing = scene_state(scene, shared)
    marker_file = video.with_suffix(".markers.json")
    try:
        mark_data = json.loads(marker_file.read_bytes())
    except (OSError, ValueError):
        return None
    if (not isinstance(mark_data, dict) or mark_data.get("pam_markers") != 1
            or mark_data.get("scene") != scene.stem or not mark_data.get("frames")
            or not isinstance(mark_data.get("markers"), list)):
        return None
    hashes = [digest(video), digest(marker_file)]
    if not all(hashes) or (needs_closing and closing is None):
        return None
    return {"input": fingerprint, "closing": key(closing), "outputs": hashes}


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            json.dump(data, out)
            out.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main(args):
    action, *rest = args
    if action == "common":
        print(common(*rest))
        return 0
    scene, shared = Path(rest[0]), rest[1]
    if action == "key":
        print(scene_state(scene, shared)[0])
        return 0
    video, stamp = map(Path, rest[2:4])
    if action == "hit":
        try:
            cached = json.loads(stamp.read_bytes())
        except (OSError, ValueError):
            return 1
        current = record(scene, shared, video)
        return 0 if current is not None and current == cached else 1
    if action == "save":
        current = record(scene, shared, video)
        if current is None or current["input"] != rest[4]:
            return 1
        atomic_write(stamp, current)
        return 0
    raise ValueError(f"unknown cache command: {action}")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        print(f"pam-review cache unavailable: {exc}", file=sys.stderr)
        sys.exit(2)
