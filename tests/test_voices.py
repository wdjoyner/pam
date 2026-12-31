"""The voiced version of a film (library/voices)."""

import json
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "library" / "voices"))
import lines  # noqa: E402


def write(path, seconds):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\0\0" * int(24000 * seconds))


def test_a_line_lasts_as_long_as_its_clip(tmp_path):
    write(tmp_path / "s1.l01.wav", 2.01)
    write(tmp_path / "s1.l02.wav", 1.0)
    steps = [{"action": "say", "who": "a", "text": "One.", "hold": 0.9},
             {"action": "parallel", "id": "p", "do": [
                 {"action": "say", "who": "b", "text": "Two.", "frames": 9}]}]
    assert lines.retime(steps, "1", tmp_path, 4) == ["s1.l02"]
    assert steps[0]["frames"] == 31 and "hold" not in steps[0]
    assert steps[1] == {"action": "wait", "frames": 4}
    assert steps[2]["do"][0]["frames"] == 15


def test_a_missing_clip_stops_it(tmp_path):
    with pytest.raises(SystemExit):
        lines.retime([{"action": "say", "who": "a", "text": "One."}], "1",
                     tmp_path, 4)


def test_scene_1_has_the_clips_of_its_words():
    P = ROOT / "projects" / "balak-balaam"
    book = json.loads((P / "voices" / "lines.json").read_text())
    steps = json.loads((P / "scene1.json").read_text())
    for lid, s in lines.scene_lines(steps, 1):
        assert book[lid]["text"] == " ".join(s["text"].split()), lid
        assert (P / "voices" / f"{lid}.wav").exists()
