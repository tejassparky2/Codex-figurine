#!/usr/bin/env python3
"""export_glb: painted 3MF -> coloured GLB (glTF 2.0 binary) for sharing and previewing.

    python export_glb.py part.3mf part.glb

GLB opens in web browsers (model-viewer, three.js, Sketchfab, gltf-viewer), Windows 3D Viewer, phones (AR Quick Look
after conversion, Android Scene Viewer), Blender, game engines and most marketplaces' 3D previews. It is for LOOKING:
print from the 3MF.

One primitive per filament colour, each with its own material (the 3MF's filament_colour, matte plastic). Units are
converted to glTF's: millimetres -> metres, Z-up -> Y-up, so the model stands the right way up at real size.
No normals are written: glTF viewers must compute flat normals, which keeps the file small and the edges crisp.
Needs only numpy."""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np

PAINT = ["4", "8", "0C", "1C", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C", "AC", "BC", "CC", "DC"]


def load_3mf(path):
    """painted 3MF -> V (n,3) mm, F (m,3), S (m,) filament slot per face (0 = slot 1), filament colours"""
    V, F, S, off = [], [], [], 0
    cols = ["#808080"]
    with zipfile.ZipFile(path) as z:
        for n in [n for n in z.namelist() if n.endswith(".model")]:
            s = z.read(n).decode("utf-8", "replace")
            v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
            if not len(v):
                continue
            tri = re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>', s)
            F.append(np.array([t[:3] for t in tri], np.int64) + off); V.append(v); off += len(v)
            for t in tri:
                m = re.search(r'paint_color="([^"]+)"', t[3])
                S.append(PAINT.index(m.group(1)) if m and m.group(1) in PAINT else 0)
        if "Metadata/project_settings.config" in z.namelist():
            cols = json.loads(z.read("Metadata/project_settings.config")).get("filament_colour", cols)
    return np.concatenate(V), np.concatenate(F), np.array(S), cols


def write_glb(path, V, F, S, cols, name="model"):
    """V (n,3) mm Z-up, F (m,3), S (m,) colour slot per face, cols list of '#RRGGBB'"""
    P = np.c_[V[:, 0], V[:, 2], -V[:, 1]] * 0.001                  # mm Z-up -> m Y-up
    P = P - [(P[:, 0].min() + P[:, 0].max()) / 2, P[:, 1].min(), (P[:, 2].min() + P[:, 2].max()) / 2]  # on the floor
    lin = lambda h: [((int(h.lstrip("#")[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)]
    blob, views, accs, prims, mats = bytearray(), [], [], [], []
    for k in np.unique(S):
        f = F[S == k]
        used, inv = np.unique(f, return_inverse=True)
        pos = P[used].astype(np.float32); idx = inv.reshape(-1).astype(np.uint32)
        for arr, target in ((pos, 34962), (idx, 34963)):
            while len(blob) % 4:
                blob.append(0)
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, "target": target})
            blob += arr.tobytes()
        accs.append({"bufferView": len(views) - 2, "componentType": 5126, "count": len(pos), "type": "VEC3",
                     "min": pos.min(0).tolist(), "max": pos.max(0).tolist()})
        accs.append({"bufferView": len(views) - 1, "componentType": 5125, "count": len(idx), "type": "SCALAR"})
        hx = cols[min(int(k), len(cols) - 1)]
        mats.append({"name": f"filament {int(k) + 1} {hx}", "pbrMetallicRoughness": {
            "baseColorFactor": lin(hx) + [1.0], "metallicFactor": 0.0, "roughnessFactor": 0.55}})
        prims.append({"attributes": {"POSITION": len(accs) - 2}, "indices": len(accs) - 1, "material": len(mats) - 1})
    while len(blob) % 4:
        blob.append(0)
    gl = {"asset": {"version": "2.0", "generator": "text-image-to-3mf export_glb.py"}, "scene": 0,
          "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
          "meshes": [{"name": name, "primitives": prims}], "materials": mats, "accessors": accs,
          "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(gl, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    Path(path).write_bytes(out)
    return len(out)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    V, F, S, cols = load_3mf(sys.argv[1])
    n = write_glb(sys.argv[2], V, F, S, cols, Path(sys.argv[2]).stem)
    print(f"-> {sys.argv[2]}: {len(F)} triangles, {len(np.unique(S))} colours, {n / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
