"""
Editing markers (Dec 2026): what a render did, and on which frame, for
reading in an editor.

When ``PAM_MARKERS=1`` is set, ``pam_player.py`` records, as it plays a
scene, every

* scene heading (``# SCENE: ...``, from fountain2pam),
* shot (each ``_subscene_marker``, with its framing and subject),
* cue (each ``# CUE <id> (n steps): <note>`` a compiled project scene
  carries before the steps of a beat), and
* line of dialogue (each ``say``, in a parallel block too, at its
  ``at`` frame),

with the frame it starts on, and writes them next to the video as
``<video>.markers.json`` when the scene is done.  Nothing else about the
render changes, and nothing is recorded without ``PAM_MARKERS``.

``pam_markers.py`` then joins the scene videos into one film and turns
the markers into chapters and a subtitle track in the film, a review
copy with a slate burned in (scene, shot, cue, line and the film's
timecode), and a Final Cut Pro timeline (FCPXML) with a marker at each
cue and shot.

The file::

    {"pam_markers": 1,
     "scene": "scene3",                 # the scene file's name
     "heading": "EXT. PALACE TERRACE OF MOAB - NEXT DAY",
     "fps": 15, "frames": 1310,         # frames in the scene
     "markers": [
        {"frame": 0,  "kind": "shot", "label": "shot 01",
         "note": "wide on ensemble"},
        {"frame": 2,  "kind": "cue",  "label": "s02_opening",
         "note": "On the first hill, seven stone altars ..."},
        {"frame": 95, "kind": "line", "label": "BALAAM",
         "note": "Good day, your highness."},
        ...]}
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

KINDS = ("scene", "shot", "cue", "line")

_CUE = re.compile(r"^#\s*CUE\s+(\S+)\s*(?:\([^)]*\))?\s*:?\s*(.*)$")
_SCENE = re.compile(r"^#\s*SCENE:\s*(.*)$")


def enabled() -> bool:
    """True when ``PAM_MARKERS`` asks for markers."""
    return os.environ.get("PAM_MARKERS", "").strip().lower() not in (
        "", "0", "false", "no", "off")


def _shot_note(meta) -> str:
    if not isinstance(meta, dict):
        return ""
    framing = (meta.get("framing") or "").strip()
    subject = (meta.get("subject") or "").strip()
    note = framing
    if subject and subject.lower() != "ensemble":
        note += f" on {subject}"
    elif subject:
        note += " on ensemble"
    if framing.lower() == "pov" and meta.get("pov_from"):
        note += f" (through the eyes of {meta['pov_from']})"
    move = (meta.get("move") or "static").lower()
    if move != "static":
        note += f", {move}"
    return note


class Recorder:
    """Collects the markers of one scene as the player runs it."""

    def __init__(self, scene: str = "", fps: float = 15.0):
        self.scene = scene
        self.heading = ""
        self.fps = float(fps)
        self.frames = 0
        self.markers: list[dict] = []
        self._shots = 0

    # ── what the player tells it ───────────────────────────────────────
    def observe(self, step: dict, frame: int) -> None:
        """Note *step*, which starts on *frame*."""
        if not isinstance(step, dict):
            return
        comment = step.get("_comment")
        if isinstance(comment, str):
            m = _SCENE.match(comment.strip())
            if m:
                self.heading = self.heading or m.group(1).strip()
                self._add(frame, "scene", self.scene or "scene",
                          m.group(1).strip())
                return
            m = _CUE.match(comment.strip())
            if m:
                self._add(frame, "cue", m.group(1), m.group(2).strip())
            return
        if "_subscene_marker" in step:
            self._shots += 1
            self._add(frame, "shot", f"shot {self._shots:02d}",
                      _shot_note(step.get("_shot_meta")),
                      marker=str(step.get("_subscene_marker")))
            return
        self._lines(step, frame)

    def _lines(self, step: dict, frame: int) -> None:
        act = step.get("action")
        if act == "say" and step.get("text"):
            who = str(step.get("who") or "").upper()
            self._add(frame, "line", who, str(step["text"]))
        elif act == "parallel":
            for sub in step.get("do") or []:
                if isinstance(sub, dict):
                    at = sub.get("at") or 0
                    try:
                        at = int(round(float(at)))
                    except (TypeError, ValueError):
                        at = 0
                    self._lines(sub, frame + max(0, at))

    def _add(self, frame, kind, label, note="", **more) -> None:
        rec = {"frame": int(max(0, frame)), "kind": kind,
               "label": str(label), "note": str(note)}
        rec.update(more)
        self.markers.append(rec)

    # ── the file ───────────────────────────────────────────────────────
    def to_dict(self) -> dict:
        marks = sorted(self.markers,
                       key=lambda m: (m["frame"], KINDS.index(m["kind"])))
        return {"pam_markers": 1, "scene": self.scene,
                "heading": self.heading, "fps": self.fps,
                "frames": int(self.frames), "markers": marks}

    def save(self, path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=1,
                                   ensure_ascii=False) + "\n")
        return path


def path_for(video) -> Path:
    """Where the markers of *video* are kept: ``scene3.mp4`` ->
    ``scene3.markers.json`` beside it."""
    video = Path(video)
    return video.with_name(video.stem + ".markers.json")


def load(path) -> dict | None:
    path = Path(path)
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    if data.get("pam_markers") != 1:
        return None
    return data
