#!/usr/bin/env python3
"""parts_to_3mf: one STL per colour -> ONE multi-colour 3MF that opens coloured in Bambu Studio / OrcaSlicer /
Snapmaker Orca (per-triangle `paint_color`, the same encoding the slicer writes when you paint by hand).

Why this exists: STL carries no colour, so a multi-colour part leaves OpenSCAD / Blender / Python as one STL per
filament (body, letters, ornaments ...). Loading them as parts of one object and assigning filaments by hand works,
but every hand step is a chance to mis-assign. This merges them into one object with the colour baked in.

    python parts_to_3mf.py body.stl:#1A1A1A letters.stl:#F5F5F5 heart.stl:#D62828 -o plate.3mf --name plate

Rules it follows (each one was learned the hard way, see ../SKILL.md "Lessons"):
  * paint_color only. Never <m:colorgroup> or <basematerials>: Bambu and Snapmaker Orca import those UNCOLOURED.
  * The parts must be cut from the same booleans (a pocket in the body + a plug that fills it exactly). Then they
    share faces but never overlap; the volumes add up to the fused body. Overlapping parts interpenetrate and the
    slicer picks the colour arbitrarily.
  * Shared pocket walls make the merged mesh non-manifold BY DESIGN (coincident faces). Open edges must stay 0.
Checks printed: per-part triangles, open edges, volume; total volume; colour share by area. Exit 1 if a part is open.
Needs only numpy."""
import argparse
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np

PAINT = ["4", "8", "0C", "1C", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C", "AC", "BC", "CC", "DC"]  # slot 1..16
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"


def read_stl(path):
    b = Path(path).read_bytes()
    n = struct.unpack("<I", b[80:84])[0] if len(b) >= 84 else -1
    if len(b) == 84 + 50 * n:                                   # binary
        a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        tri = a["v"].astype(np.float64)
    else:                                                       # ASCII
        vals = [ln.split()[1:4] for ln in b.decode("ascii", "replace").splitlines() if ln.strip().startswith("vertex")]
        tri = np.array(vals, np.float64).reshape(-1, 3, 3)
    flat = tri.reshape(-1, 3)
    v, inv = np.unique(np.round(flat, 6), axis=0, return_inverse=True)   # weld exact duplicates only
    f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v, f


def open_edges(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c == 1).sum())


def volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def area(v, f):
    return 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)


def write_3mf(path, v, f, paint, hexes, name, layer=None):
    vx = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in v)
    tx = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"' + (f' paint_color="{p}"' if p else "") + "/>"
                 for (a, b, c), p in zip(f.tolist(), paint))
    obj = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}" '
           f'xmlns:p="{PROD}"><resources><object id="1" type="model" name="{name}"><mesh><vertices>{vx}</vertices>'
           f'<triangles>{tx}</triangles></mesh></object></resources><build/></model>')
    root = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}" '
            f'xmlns:p="{PROD}"><resources><object id="1" type="model"><components>'
            f'<component p:path="/3D/Objects/object_1.model" objectid="1"/></components></object></resources>'
            f'<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/></build></model>')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
              'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
              'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing'
              '-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/'
            f'2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="{REL}"/></Relationships>')
    mrels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/'
             f'2006/relationships"><Relationship Target="/3D/Objects/object_1.model" Id="rel-obj-1" Type="{REL}"/>'
             '</Relationships>')
    msettings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="1"><metadata key="name" value="'
                 f'{name}"/><metadata key="extruder" value="1"/><part id="1" subtype="normal_part"><metadata key="name"'
                 f' value="{name}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/></part></object>'
                 '</config>')
    import json
    cfg = {"filament_colour": hexes, "filament_type": ["PLA"] * len(hexes), "version": "1.10.0.0", "from": "project"}
    if layer:
        cfg.update(layer_height=f"{layer:g}", different_settings_to_system=["layer_height"])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", root)
        z.writestr("3D/_rels/3dmodel.model.rels", mrels)
        z.writestr("3D/Objects/object_1.model", obj)
        z.writestr("Metadata/model_settings.config", msettings)
        z.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=2))


def merge(parts):
    """parts: list of (v, f, slot) -> v, f, paint codes. Vertices shared between parts are welded (6 decimals)."""
    V, Fs, P = [], [], []
    off = 0
    for v, f, slot in parts:
        V.append(v); Fs.append(f + off); P += [PAINT[slot] if slot else ""] * len(f); off += len(v)
    v = np.concatenate(V); f = np.concatenate(Fs)
    v2, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True)
    return v2, inv.ravel()[f], P


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("parts", nargs="+", help="file.stl:#RRGGBB, one per colour; the first is filament slot 1")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--name", default="part")
    ap.add_argument("--layer", type=float, default=None, help="layer height to embed (e.g. 0.2)")
    ap.add_argument("--glb", default=None, help="also write a coloured GLB (browser / phone / AR / Blender preview)")
    g = ap.parse_args()
    hexes, parts, ok, tot = [], [], True, 0.0
    for spec in g.parts:
        p, _, hx = spec.rpartition(":")
        hx = "#" + hx.lstrip("#").upper()
        if hx not in hexes:
            hexes.append(hx)
        if len(hexes) > len(PAINT):
            sys.exit(f"more than {len(PAINT)} colours: the 3MF paint format holds {len(PAINT)}")
        v, f = read_stl(p)
        oe, vol = open_edges(f), volume(v, f)
        ok &= oe == 0; tot += vol
        print(f"  {Path(p).name:28s} {hx}  {len(f):8d} tri  open edges {oe}  volume {vol:10.1f} mm3")
        parts.append((v, f, hexes.index(hx)))
    v, f, paint = merge(parts)
    ar = area(v, f); codes = np.array(paint)
    share = {hx: 100 * ar[codes == (PAINT[i] if i else "")].sum() / ar.sum() for i, hx in enumerate(hexes)}
    write_3mf(g.out, v, f, paint, hexes, g.name, g.layer)
    if g.glb:
        from export_glb import write_glb
        n = write_glb(g.glb, v, f, np.array([PAINT.index(p) if p else 0 for p in paint]), hexes, g.name)
        print(f"-> {g.glb}: GLB {n / 1e6:.2f} MB")
    ext = v.max(0) - v.min(0)
    print(f"-> {g.out}: {len(f)} tri, {ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f} mm, volume sum {tot:.1f} mm3, "
          f"filaments {len(hexes)}: " + ", ".join(f"{h} {s:.1f}%" for h, s in share.items()))
    if not ok:
        print("FAIL: a part has open edges (not watertight); fix it before printing", file=sys.stderr)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
