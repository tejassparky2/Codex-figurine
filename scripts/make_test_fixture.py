#!/usr/bin/env python3
"""Build a synthetic Stage-3 output pair for offline testing.

    python3 scripts/make_test_fixture.py /tmp/fix

Writes fixture_textured.glb (a UV-mapped, textured mesh standing in for Tripo's
colour source) and fixture_geometry.3mf (a watertight mesh in the same frame,
standing in for convert_model's output), so the whole Stage 4-6 chain can be
exercised without spending a credit.

The texture deliberately reproduces the two defects the tuning knobs exist for:
a multiplicative ambient-occlusion gradient that drags shaded regions toward
black, and a thin light rim along every colour boundary.
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh3mf  # noqa: E402


# --------------------------------------------------------------------------
def uv_sphere(rings=48, sectors=96, radius=1.0, squash=(1.0, 1.0, 1.0),
              offset=(0.0, 0.0, 0.0), v_range=(0.0, 1.0)):
    """A closed UV sphere with seam-duplicated vertices and proper UVs."""
    phi = np.linspace(0, np.pi, rings + 1)
    th = np.linspace(0, 2 * np.pi, sectors + 1)
    P, T = np.meshgrid(phi, th, indexing="ij")
    x = radius * np.sin(P) * np.cos(T) * squash[0] + offset[0]
    y = radius * np.sin(P) * np.sin(T) * squash[1] + offset[1]
    z = radius * np.cos(P) * squash[2] + offset[2]
    V = np.stack([x.ravel(), y.ravel(), z.ravel()], axis=1)

    u = (T / (2 * np.pi)).ravel()
    v = v_range[0] + (P / np.pi).ravel() * (v_range[1] - v_range[0])
    UV = np.stack([u, v], axis=1)

    idx = np.arange((rings + 1) * (sectors + 1)).reshape(rings + 1, sectors + 1)
    a = idx[:-1, :-1].ravel()
    b = idx[:-1, 1:].ravel()
    c = idx[1:, 1:].ravel()
    d = idx[1:, :-1].ravel()
    F = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return V, F, UV


def make_texture(size=512):
    """Bands of flat colour + an AO gradient + a light rim on every boundary."""
    img = np.zeros((size, size, 3), dtype=np.float64)
    v = np.linspace(0, 1, size)[:, None]

    skin = np.array([232, 185, 143], float)
    hair = np.array([20, 16, 14], float)
    shirt = np.array([27, 60, 158], float)
    trousers = np.array([184, 30, 30], float)
    gold = np.array([217, 161, 40], float)

    band = np.zeros((size, size, 3))
    band[:] = skin
    band[(v < 0.18).repeat(size, 1)] = hair          # top of the head
    band[((v >= 0.42) & (v < 0.72)).repeat(size, 1)] = shirt
    band[((v >= 0.72) & (v < 0.78)).repeat(size, 1)] = gold   # thin gold trim
    band[(v >= 0.78).repeat(size, 1)] = trousers
    img[:] = band

    # thin light rim on every boundary -- the hairline/brow fringe
    edges = np.flatnonzero(np.any(np.diff(band[:, 0, :], axis=0) != 0, axis=1))
    for e in edges:
        lo, hi = max(0, e - 2), min(size, e + 3)
        img[lo:hi] = np.array([240, 233, 220], float)

    # multiplicative ambient occlusion: drives lightness AND chroma to zero
    ao = 0.35 + 0.65 * (0.5 + 0.5 * np.cos(np.linspace(0, 6 * np.pi, size)))
    img *= ao[None, :, None]

    return np.clip(img, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------
def write_glb(path: Path, V, F, UV, tex_png: bytes):
    """Minimal glTF 2.0 binary with one textured primitive. Y-up, as Tripo emits."""
    Vy = np.stack([V[:, 0], V[:, 2], -V[:, 1]], axis=1).astype(np.float32)
    UVf = UV.astype(np.float32)
    Fi = F.astype(np.uint32)

    def pad4(b):
        return b + b"\x00" * ((4 - len(b) % 4) % 4)

    blobs = [Vy.tobytes(), UVf.tobytes(), Fi.tobytes(), tex_png]
    offsets, cur = [], 0
    for b in blobs:
        offsets.append(cur)
        cur += len(pad4(b))
    binary = b"".join(pad4(b) for b in blobs)

    gltf = {
        "asset": {"version": "2.0", "generator": "figurines-test-fixture"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{
            "attributes": {"POSITION": 0, "TEXCOORD_0": 1},
            "indices": 2, "material": 0, "mode": 4}]}],
        "materials": [{"pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [1, 1, 1, 1],
            "metallicFactor": 0.0, "roughnessFactor": 1.0}}],
        "textures": [{"source": 0}],
        "images": [{"bufferView": 3, "mimeType": "image/png"}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(Vy),
             "type": "VEC3", "min": Vy.min(0).tolist(), "max": Vy.max(0).tolist()},
            {"bufferView": 1, "componentType": 5126, "count": len(UVf),
             "type": "VEC2"},
            {"bufferView": 2, "componentType": 5125, "count": Fi.size,
             "type": "SCALAR"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": offsets[0], "byteLength": len(blobs[0])},
            {"buffer": 0, "byteOffset": offsets[1], "byteLength": len(blobs[1])},
            {"buffer": 0, "byteOffset": offsets[2], "byteLength": len(blobs[2])},
            {"buffer": 0, "byteOffset": offsets[3], "byteLength": len(blobs[3])},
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


def build(out_dir: Path, rings=64, sectors=128):
    out_dir.mkdir(parents=True, exist_ok=True)

    # head + body, stacked: a crude figurine that is watertight per shell
    hv, hf, huv = uv_sphere(rings // 2, sectors, 0.42, (1, 0.92, 1),
                            (0, 0, 1.28), v_range=(0.0, 0.40))
    bv, bf, buv = uv_sphere(rings, sectors, 0.62, (1, 0.75, 1.35),
                            (0, 0, 0.62), v_range=(0.40, 1.0))
    V = np.vstack([hv, bv])
    F = np.vstack([hf, bf + len(hv)])
    UV = np.vstack([huv, buv])

    tex = make_texture(512)
    import io
    buf = io.BytesIO()
    Image.fromarray(tex).save(buf, "PNG")

    glb = write_glb(out_dir / "fixture_textured.glb", V, F, UV, buf.getvalue())

    # "watertight geometry": the SAME surface in the SAME frame, re-emitted as
    # a Z-up 3MF.  That is the relationship convert_model has to the GLB -- one
    # model task, one coordinate frame -- and it is why the nearest-vertex
    # transfer in Stage 4 measures ~0.000 mm.
    GV = V.copy()
    GF = F.copy()
    geo = mesh3mf.write_colorgroup_3mf(out_dir / "fixture_geometry.3mf",
                                       GV, GF, None, [], name="fixture")

    print(f"  -> {glb}  ({len(V):,} vertices, {len(F):,} faces)")
    print(f"  -> {geo}  ({len(GV):,} vertices, {len(GF):,} faces)")
    return glb, geo


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "test_fixture")
    build(d)
