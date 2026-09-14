"""Minimal GLB / glTF 2.0 reader: world-space vertices with per-vertex RGB.

Only what the colour pipeline needs -- positions, UVs, indices, node transforms,
and the base-colour texture -- sampled into a per-vertex colour array.  No
general mesh library involved, so there is nothing between us and the bytes
Tripo returns.

The GLB from Tripo is the COLOUR source only.  Its geometry is the raw
pre-repair mesh (many shells, thousands of open edges) and must never be
printed; the watertight geometry comes from the sibling convert_model 3MF.
"""

from __future__ import annotations

import base64
import json
import struct
from io import BytesIO
from pathlib import Path

import numpy as np

_COMP = {
    5120: ("b", 1, np.int8),
    5121: ("B", 1, np.uint8),
    5122: ("h", 2, np.int16),
    5123: ("H", 2, np.uint16),
    5125: ("I", 4, np.uint32),
    5126: ("f", 4, np.float32),
}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


class GLB:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        if raw[:4] == b"glTF":
            self.gltf, self.bin = self._parse_glb(raw)
        else:
            self.gltf = json.loads(raw.decode("utf-8"))
            self.bin = b""
        self._buffers: dict[int, bytes] = {}

    # -- container ---------------------------------------------------------
    @staticmethod
    def _parse_glb(raw: bytes):
        magic, version, _length = struct.unpack_from("<4sII", raw, 0)
        if magic != b"glTF":
            raise ValueError("not a GLB file")
        if version != 2:
            raise ValueError(f"unsupported GLB version {version}")
        off = 12
        js, bin_chunk = None, b""
        while off + 8 <= len(raw):
            clen, ctype = struct.unpack_from("<II", raw, off)
            data = raw[off + 8: off + 8 + clen]
            if ctype == 0x4E4F534A:
                js = json.loads(data.decode("utf-8").rstrip("\x00"))
            elif ctype == 0x004E4942:
                bin_chunk = data
            off += 8 + clen + ((4 - clen % 4) % 4 if clen % 4 else 0)
        if js is None:
            raise ValueError("GLB has no JSON chunk")
        return js, bin_chunk

    def _buffer(self, idx: int) -> bytes:
        if idx in self._buffers:
            return self._buffers[idx]
        buf = self.gltf["buffers"][idx]
        uri = buf.get("uri")
        if uri is None:
            data = self.bin
        elif uri.startswith("data:"):
            data = base64.b64decode(uri.split(",", 1)[1])
        else:
            data = (self.path.parent / uri).read_bytes()
        self._buffers[idx] = data
        return data

    # -- accessors ---------------------------------------------------------
    def accessor(self, idx: int) -> np.ndarray:
        acc = self.gltf["accessors"][idx]
        n = acc["count"]
        ncomp = _NCOMP[acc["type"]]
        fmt, size, dtype = _COMP[acc["componentType"]]

        if "bufferView" not in acc:
            return np.zeros((n, ncomp), dtype=dtype).squeeze()

        bv = self.gltf["bufferViews"][acc["bufferView"]]
        data = self._buffer(bv.get("buffer", 0))
        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride") or (size * ncomp)

        if stride == size * ncomp:
            arr = np.frombuffer(data, dtype=dtype, count=n * ncomp, offset=base)
            arr = arr.reshape(n, ncomp)
        else:  # interleaved
            raw = np.frombuffer(data, dtype=np.uint8, count=stride * n, offset=base)
            raw = raw.reshape(n, stride)[:, : size * ncomp].copy()
            arr = raw.view(dtype).reshape(n, ncomp)

        arr = np.asarray(arr)
        if acc.get("normalized") and dtype != np.float32:
            info = np.iinfo(dtype)
            arr = arr.astype(np.float64) / (info.max if info.min == 0 else info.max)
        return arr.squeeze() if ncomp == 1 else arr

    # -- node transforms ---------------------------------------------------
    @staticmethod
    def _node_matrix(node: dict) -> np.ndarray:
        if "matrix" in node:
            # glTF matrices are column-major
            return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
        M = np.eye(4)
        if "scale" in node:
            M[:3, :3] = M[:3, :3] @ np.diag(node["scale"])
        if "rotation" in node:
            x, y, z, w = node["rotation"]
            R = np.array([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ])
            M[:3, :3] = R @ M[:3, :3]
        if "translation" in node:
            M[:3, 3] = node["translation"]
        return M

    def _walk(self):
        """Yield (mesh_index, world_matrix) for every placed mesh."""
        nodes = self.gltf.get("nodes", [])
        scene_idx = self.gltf.get("scene", 0)
        scenes = self.gltf.get("scenes", [])
        roots = scenes[scene_idx].get("nodes", []) if scenes else list(range(len(nodes)))

        stack = [(r, np.eye(4)) for r in roots]
        seen = set()
        while stack:
            ni, parent = stack.pop()
            if ni in seen:
                continue
            seen.add(ni)
            node = nodes[ni]
            world = parent @ self._node_matrix(node)
            if "mesh" in node:
                yield node["mesh"], world, node.get("name", f"node{ni}")
            for ch in node.get("children", []):
                stack.append((ch, world))

        if not roots and "meshes" in self.gltf:  # degenerate: no scene graph
            for mi in range(len(self.gltf["meshes"])):
                yield mi, np.eye(4), f"mesh{mi}"

    # -- textures ----------------------------------------------------------
    def _image(self, image_index: int):
        from PIL import Image

        img = self.gltf["images"][image_index]
        if "bufferView" in img:
            bv = self.gltf["bufferViews"][img["bufferView"]]
            data = self._buffer(bv.get("buffer", 0))
            off = bv.get("byteOffset", 0)
            blob = data[off: off + bv["byteLength"]]
        else:
            uri = img["uri"]
            if uri.startswith("data:"):
                blob = base64.b64decode(uri.split(",", 1)[1])
            else:
                blob = (self.path.parent / uri).read_bytes()
        im = Image.open(BytesIO(blob)).convert("RGB")
        return np.asarray(im, dtype=np.uint8)

    def _material_color(self, mat_index):
        """Return (texture_rgb_array_or_None, base_color_factor_rgb_0_255)."""
        factor = np.array([255, 255, 255], dtype=np.float64)
        if mat_index is None or "materials" not in self.gltf:
            return None, factor
        mat = self.gltf["materials"][mat_index]
        pbr = mat.get("pbrMetallicRoughness", {})
        if "baseColorFactor" in pbr:
            bcf = pbr["baseColorFactor"][:3]
            # glTF factors are linear; convert to sRGB for consistency
            lin = np.clip(np.array(bcf, dtype=np.float64), 0, 1)
            srgb = np.where(lin <= 0.0031308, lin * 12.92,
                            1.055 * np.power(lin, 1 / 2.4) - 0.055)
            factor = srgb * 255.0
        tex = None
        bct = pbr.get("baseColorTexture")
        if bct is not None:
            t = self.gltf["textures"][bct["index"]]
            src = t.get("source")
            if src is not None:
                tex = self._image(src)
        return tex, factor


def _sample(tex: np.ndarray, uv: np.ndarray, filter_mode: str = "bilinear") -> np.ndarray:
    """Sample an (H,W,3) uint8 texture at (N,2) UVs. glTF UV origin is top-left."""
    h, w = tex.shape[:2]
    u = np.mod(uv[:, 0], 1.0)
    v = np.mod(uv[:, 1], 1.0)
    x = u * (w - 1)
    y = v * (h - 1)

    if filter_mode == "nearest":
        xi = np.clip(np.round(x).astype(np.int64), 0, w - 1)
        yi = np.clip(np.round(y).astype(np.int64), 0, h - 1)
        return tex[yi, xi].astype(np.float64)

    x0 = np.clip(np.floor(x).astype(np.int64), 0, w - 1)
    y0 = np.clip(np.floor(y).astype(np.int64), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    t = tex.astype(np.float64)
    return (t[y0, x0] * (1 - fx) * (1 - fy) + t[y0, x1] * fx * (1 - fy)
            + t[y1, x0] * (1 - fx) * fy + t[y1, x1] * fx * fy)


def load_colored(path: str | Path, filter_mode: str = "bilinear"):
    """Load a GLB and return (vertices Nx3 float64, faces Mx3 int64,
    colors Nx3 uint8) in world space, all primitives concatenated."""
    g = GLB(path)
    V, F, C = [], [], []
    voff = 0

    for mesh_idx, world, _name in g._walk():
        mesh = g.gltf["meshes"][mesh_idx]
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:  # triangles only
                continue
            attrs = prim["attributes"]
            if "POSITION" not in attrs:
                continue
            pos = np.atleast_2d(np.asarray(g.accessor(attrs["POSITION"]),
                                           dtype=np.float64))
            n = pos.shape[0]

            if "indices" in prim:
                idx = np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel()
            else:
                idx = np.arange(n, dtype=np.int64)
            faces = idx[: (len(idx) // 3) * 3].reshape(-1, 3)

            # world transform
            hom = np.hstack([pos, np.ones((n, 1))])
            pos_w = (hom @ world.T)[:, :3]

            # colour
            tex, factor = g._material_color(prim.get("material"))
            if tex is not None and "TEXCOORD_0" in attrs:
                uv = np.atleast_2d(np.asarray(g.accessor(attrs["TEXCOORD_0"]),
                                              dtype=np.float64))
                col = _sample(tex, uv, filter_mode) * (factor / 255.0)
            elif "COLOR_0" in attrs:
                c0 = np.atleast_2d(np.asarray(g.accessor(attrs["COLOR_0"]),
                                              dtype=np.float64))[:, :3]
                col = (c0 * 255.0) if c0.max(initial=0) <= 1.0001 else c0
            else:
                col = np.tile(factor, (n, 1))

            V.append(pos_w)
            F.append(faces + voff)
            C.append(np.clip(col, 0, 255).astype(np.uint8))
            voff += n

    if not V:
        raise ValueError(f"{path}: no triangle geometry found")
    return (np.vstack(V), np.vstack(F) if F else np.zeros((0, 3), np.int64),
            np.vstack(C))


def load_parts(path: str | Path):
    """Load a segmented GLB as a list of (name, vertices_world, faces).

    Tripo's mesh/segment returns one GLB whose scene holds each part as its own
    node.  The node transforms matter: read them in local frames and every part
    lands on the origin, which silently destroys the label map.
    """
    g = GLB(path)
    parts = []
    for mesh_idx, world, name in g._walk():
        mesh = g.gltf["meshes"][mesh_idx]
        V, F = [], []
        voff = 0
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            attrs = prim["attributes"]
            if "POSITION" not in attrs:
                continue
            pos = np.atleast_2d(np.asarray(g.accessor(attrs["POSITION"]),
                                           dtype=np.float64))
            n = pos.shape[0]
            if "indices" in prim:
                idx = np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel()
            else:
                idx = np.arange(n, dtype=np.int64)
            faces = idx[: (len(idx) // 3) * 3].reshape(-1, 3)
            hom = np.hstack([pos, np.ones((n, 1))])
            V.append((hom @ world.T)[:, :3])
            F.append(faces + voff)
            voff += n
        if V:
            parts.append((mesh.get("name", name),
                          np.vstack(V),
                          np.vstack(F) if F else np.zeros((0, 3), np.int64)))
    if not parts:
        raise ValueError(f"{path}: no parts found")
    return parts
