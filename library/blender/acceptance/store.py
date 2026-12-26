"""Reading and writing the samples and traces (no Blender needed)."""
import gzip
import json
from pathlib import Path

import numpy as np


def load_trace(path):
    raw = Path(path).read_bytes()
    if str(path).endswith(".gz"):
        raw = gzip.decompress(raw)
    return json.loads(raw)


def save(dest, D):
    np.savez_compressed(dest, **D)


def load(path):
    Z = np.load(path, allow_pickle=False)
    D = {k: Z[k] for k in Z.files}
    D["meta"] = json.loads(str(D["meta"]))
    return D
