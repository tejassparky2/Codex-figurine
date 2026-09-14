"""Minimal GLB writer -- positions and indices only.

Tripo's v3 mesh endpoints take GLB/GLTF/FBX/OBJ/STL, not 3MF, so the mesh has
to be re-containered before it can be segmented.  Nothing but geometry is sent:
the colour never leaves this machine.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np


def _pad4(b: bytes) -> bytes:
    return b + b"\x00" * ((4 - len(b) % 4) % 4)


def write_glb(path: str | Path, vertices: np.ndarray, faces: np.ndarray):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    V = np.asarray(vertices, dtype=np.float32)
    F = np.asarray(faces, dtype=np.uint32).ravel()

    blobs = [V.tobytes(), F.tobytes()]
    offsets, cur = [], 0
    for b in blobs:
        offsets.append(cur)
        cur += len(_pad4(b))
    binary = b"".join(_pad4(b) for b in blobs)

    gltf = {
        "asset": {"version": "2.0", "generator": "figurines"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [
            {"attributes": {"POSITION": 0}, "indices": 1, "mode": 4}]}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": int(len(V)),
             "type": "VEC3",
             "min": V.min(axis=0).tolist(), "max": V.max(axis=0).tolist()},
            {"bufferView": 1, "componentType": 5125, "count": int(F.size),
             "type": "SCALAR"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": offsets[0], "byteLength": len(blobs[0])},
            {"buffer": 0, "byteOffset": offsets[1], "byteLength": len(blobs[1])},
        ],
        "buffers": [{"byteLength": len(binary)}],
    }

    js = json.dumps(gltf).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(binary), 0x004E4942))
        f.write(binary)
    return path
