"""Speak a film's lines with free voices (Kokoro).

    python library/voices/speak.py projects/balak-balaam --scenes 1

Reads the compiled scenes and the project's voices.json, and writes one clip
for each line to the project's voices/ folder: s1.l01.wav is the first line of
Scene 1.  A line whose words and voice have not changed is kept.  To use a
recording or another service's voice for a line, put it in voices/ under that
line's name and give the line "own": true in voices/lines.json: it is then
never spoken over.

Only this step needs Kokoro (pip install kokoro-onnx), and its two model
files, in $KOKORO_ONNX_DIR.
"""
import json
import os
import re
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lines import join, scene_lines                   # noqa: E402

SR = 24000


def phonemes(k, text, respell):
    """The line in Kokoro's phonemes, with the words it says wrong put
    right."""
    text = re.sub(r"\bMr\.", "Mister", text)
    out = []
    for part in re.split("(" + "|".join(map(re.escape, respell)) + ")", text) \
            if respell else [text]:
        if part in respell:
            out.append(" " + respell[part])
        elif re.search(r"\w", part):
            out.append(" " + k.tokenizer.phonemize(part.strip(), "en-us"))
        else:
            out.append(part.strip())
    return re.sub(r"\s+([,.!?])", r"\1", "".join(out)).strip()


def without_hiss(x, last):
    """The line without the breath of hiss that some voices let out after
    it.  Only a line that ends in a vowel, m, n, l or r is cut: an s, f, t
    or d ends in a hiss of its own."""
    if last not in "mnŋlɹɾɚəɐaæɑɒɔoʊuʌɛeɪiɜIAOWYᵊːˈˌ":
        return x
    n, hop = SR // 50, SR // 200
    f = np.fft.rfftfreq(n, 1 / SR)
    power = [np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n))) ** 2
             for i in range(0, len(x) - n + 1, hop)]
    hiss = np.array([p[f > 4000].sum() for p in power])
    voice = np.array([p[(f > 80) & (f <= 4000)].sum() for p in power])
    voiced = np.flatnonzero((voice > 2 * hiss)
                            & (voice > 1e-3 * voice.max()))
    end = voiced[-1] * hop + n // 2
    x, fade = x[:end + n].copy(), SR // 60
    x[-fade:] *= np.linspace(1, 0, fade)
    return x


def say(k, text, voice, respell):
    blend = sum(np.asarray(k.voices[n]) * w
                for n, w in voice["blend"].items()).astype(np.float32)
    sounds = phonemes(k, text, respell)
    x, sr = k.create(sounds, voice=blend, lang="en-us",
                     speed=voice.get("speed", 1.0), is_phonemes=True)
    assert sr == SR
    x = without_hiss(np.asarray(x, float),
                     re.sub(r"[^\w]", "", sounds)[-1:])
    loud = np.flatnonzero(np.abs(x) > 0.004 * np.abs(x).max())
    x = x[max(loud[0] - SR // 16, 0):loud[-1] + SR // 12]
    level = np.sqrt(np.mean(x[np.abs(x) > 0.02 * np.abs(x).max()] ** 2))
    return x * min(0.14 / level, 0.95 / np.abs(x).max())


def main(argv):
    root = Path(argv[0])
    scenes = argv[argv.index("--scenes") + 1:] if "--scenes" in argv else []
    cfg = json.loads((root / "voices.json").read_text(encoding="utf-8"))
    out = root / "voices"
    out.mkdir(exist_ok=True)
    book = out / "lines.json"
    old = json.loads(book.read_text(encoding="utf-8")) if book.exists() else {}
    k = None
    for path in sorted(root.glob("scene[0-9]*.json")):
        n = re.search(r"\d+", path.name)[0]
        if scenes and n not in scenes:
            continue
        steps = join(json.loads(path.read_text(encoding="utf-8")))
        for lid, step in scene_lines(steps, n):
            who, text = step["who"], " ".join(step["text"].split())
            row = {"who": who, "text": text}
            if old.get(lid, {}).get("own"):
                if old[lid]["text"] != text:
                    print(f"{lid}: the words have changed since your own "
                          f"clip was made: {text}")
                continue
            if who not in cfg["cast"]:
                sys.exit(f"voices.json has no voice for {who}")
            voice = {k_: v for k_, v in cfg["cast"][who].items()
                     if k_ != "before"}
            row["voice"] = {**voice,
                            **cfg.get("lines", {}).get(text, {})}
            row["respell"] = {w: p for w, p in cfg["respell"].items()
                              if w in text}
            if old.get(lid) == row and (out / f"{lid}.wav").exists():
                continue
            if k is None:
                from kokoro_onnx import Kokoro
                d = os.environ["KOKORO_ONNX_DIR"]
                k = Kokoro(f"{d}/kokoro-v1.0.onnx", f"{d}/voices-v1.0.bin")
            x = say(k, text, row["voice"], row["respell"])
            with wave.open(str(out / f"{lid}.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes((x * 32767).astype("<i2").tobytes())
            old[lid] = row
            print(f"{lid} {who}: {len(x) / SR:.1f} s  {text}")
    book.write_text(json.dumps(old, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
