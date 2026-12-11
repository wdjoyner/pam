"""Draft 5 source/cue integrity, plus checks of locally compiled scenes."""
import hashlib
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "projects" / "balak-balaam"


def test_draft5_source_and_cues():
    manifest = json.loads((PROJECT / "project.json").read_text())
    raw = (PROJECT / manifest["source"]["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == manifest["source"]["copy_of"]["sha256"]
    script = raw.decode("utf-8")
    blocks = re.split(r"^EXT\.", script, flags=re.M)[1:]
    assert len(blocks) == len(manifest["scenes"]) == 4
    data = json.loads((PROJECT / manifest["cues"]).read_text())
    beats = []
    for n, block in enumerate(blocks, 1):
        ids = re.findall(r"\[\[beat:\s*([\w.-]+)\s*\]\]", block)
        assert all(k.startswith(f"s{n:02}_") for k in ids)
        assert all(data["cues"][k]["scene"] == f"scene{n}" for k in ids)
        beats.extend(ids)
    assert len(beats) == len(set(beats)) == 64
    assert set(beats) == set(data["cues"])
    assert set(data["scenes"]) == {f"scene{n}" for n in range(1, 5)}
    cont = next(x for x in json.loads((PROJECT / manifest["sidecar"]).read_text())
                if x["action"] == "continuity")
    assert cont["scenes"] == [f"scene{n}" for n in range(1, 5)]
    assert set(cont["ledger"]).issubset(cont["scenes"])
    assert "s04_guard_path" not in data["cues"]
    assert "s04_donkey_exits" in data["cues"]
