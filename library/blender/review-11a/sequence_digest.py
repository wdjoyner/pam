"""
Milestone 11a: one digest for a folder of PNG frames.

    python sequence_digest.py FOLDER [FOLDER ...]

As the Milestone 10 report defines it: in sorted file order, the
lowercase SHA-256 hex digest of each frame's decoded RGBA pixels, one LF
after each, and the SHA-256 of those lines.  Prints the folder, the
number of frames and the digest.  Needs Pillow.
"""
import hashlib
import sys
from pathlib import Path

from PIL import Image


def sequence_digest(folder):
    h, n = hashlib.sha256(), 0
    for p in sorted(Path(folder).glob("*.png")):
        px = Image.open(p).convert("RGBA").tobytes()
        h.update(hashlib.sha256(px).hexdigest().encode() + b"\n")
        n += 1
    return n, h.hexdigest()


if __name__ == "__main__":
    for d in sys.argv[1:]:
        print(d, *sequence_digest(d))
