#!/usr/bin/env python3
"""Free checks on a fresh Tripo GLB, before any colouring or convert_model spend.

    python scripts/glb_check.py model.glb out_dir [--height 150]

Memory rules this automates (glb-often-printable-skip-convert, always-four-side-
turnaround, verify-before-declaring-done, previews-in-slicer-colours update):
  1. Load the textured GLB (Y up, front +Z), turn it to Z up / front -Y in mm at
     --height, centred on x/y and standing on z = 0.
  2. Weld by position (rounded to 1e-5 mm) and count open edges, non-manifold
     edges and bodies: often already printable, so convert_model is not needed.
  3. Save mesh.npz (v, f, vertex rgb) for colouring.
  4. Render, unlit Tripo texture: Front / Right / Back / Left (one locked lens),
     and flat grey clay: front, and close-ups of the top 40 % (faces) and the
     middle band (hands), so fingers, dots and crumpled bands are visible.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glbread  # noqa: E402
import meshops  # noqa: E402


def to_print_frame(V, height):
    P = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)          # Y-up/front+Z -> Z-up/front-Y
    s = height / np.ptp(P[:, 2])
    P = P * s
    P[:, 0] -= (P[:, 0].min() + P[:, 0].max()) / 2
    P[:, 1] -= (P[:, 1].min() + P[:, 1].max()) / 2
    P[:, 2] -= P[:, 2].min()
    return P, s


def weld(V, F, C, dec=5):
    q = np.round(V, dec)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    Fw = inv[F]
    keep = (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])
    return V[first], Fw[keep], C[first], int((~keep).sum())


def render(V, F, C, views, size=900, clay=False, box=None):
    """Orthographic renders. views: list of azimuths (deg, 0 = front from -Y)."""
    import moderngl as gl
    try:
        ctx = gl.create_standalone_context(backend="egl")
    except Exception:
        ctx = gl.create_standalone_context()
    nrm = np.zeros_like(V)
    fn, _ = meshops.face_normals_areas(V, F)
    for k in range(3):
        np.add.at(nrm, F[:, k], fn)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    prog = ctx.program(vertex_shader="""#version 330
uniform mat3 R; uniform vec3 c; uniform vec2 half_; uniform float dep;
in vec3 pos; in vec3 nrm; in vec3 col; out vec3 vc; out vec3 vn;
void main(){ vec3 q = R * (pos - c);
  gl_Position = vec4(q.x / half_.x, q.z / half_.y, q.y / dep, 1.0); vc = col; vn = R * nrm; }""",
                       fragment_shader="""#version 330
uniform int clay; in vec3 vc; in vec3 vn; out vec4 o;
void main(){ if (clay == 1) { vec3 L = normalize(vec3(-0.35, -0.8, 0.5));
    float d = max(dot(normalize(vn), L), 0.0); o = vec4(vec3(0.18 + 0.75 * d), 1.0); }
  else { o = vec4(vc, 1.0); } }""")
    data = np.hstack([V, nrm, C / 255.0]).astype("f4")
    buf = ctx.buffer(data[F.ravel()].tobytes())
    vao = ctx.vertex_array(prog, [(buf, "3f 3f 3f", "pos", "nrm", "col")])
    lo, hi = (V.min(0), V.max(0)) if box is None else box
    c = (lo + hi) / 2
    ext = hi - lo
    r = float(np.linalg.norm(ext[:2])) / 2 * 1.04
    hz = ext[2] / 2 * 1.04
    W = size
    H = int(round(size * hz / r))
    fbo = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=0)],
                          depth_attachment=ctx.depth_renderbuffer((W, H)))
    fbo.use()
    ctx.enable(gl.DEPTH_TEST)
    out = []
    for az in views:
        a = np.radians(az)
        # rotate the model by -az about Z so the camera (looking +Y) sees that side
        R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        prog["R"].write(R.T.astype("f4").tobytes())
        prog["c"].value = tuple(c)
        prog["half_"].value = (r, hz)
        prog["dep"].value = float(np.linalg.norm(ext)) / 2 + 1
        prog["clay"].value = 1 if clay else 0
        fbo.clear(1, 1, 1, 1, depth=1.0)
        vao.render()
        img = np.frombuffer(fbo.read(components=3), np.uint8).reshape(H, W, 3)[::-1]
        out.append(Image.fromarray(img))
    return out


def strip(images, labels, path):
    w, h = images[0].size
    s = Image.new("RGB", (w * len(images), h + 30), "white")
    d = ImageDraw.Draw(s)
    for i, (im, lb) in enumerate(zip(images, labels)):
        s.paste(im, (i * w, 30))
        d.text((i * w + 10, 8), lb, fill=(0, 0, 0))
    s.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--height", type=float, default=150.0)
    a = ap.parse_args(argv)
    a.outdir.mkdir(parents=True, exist_ok=True)

    V, F, C = glbread.load_colored(a.glb)
    P, s = to_print_frame(V, a.height)
    Pw, Fw, Cw, degen = weld(P, F, C)
    edges, _, cnt = meshops.unique_edges(Fw, len(Pw))
    rep = {
        "glb": str(a.glb), "faces": int(len(F)), "vertices_raw": int(len(V)),
        "vertices_welded": int(len(Pw)), "degenerate_dropped": degen,
        "size_mm": [round(float(x), 2) for x in np.ptp(Pw, 0)],
        "units_per_mm": round(1 / s, 6),
        "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
        "bodies": meshops.body_count(Fw, len(Pw)),
    }
    np.savez(a.outdir / "mesh.npz", v=Pw, f=Fw.astype(np.int32), rgb=Cw)
    print(json.dumps(rep, indent=2))
    (a.outdir / "glb_check.json").write_text(json.dumps(rep, indent=2))

    views = render(Pw, Fw, Cw, [0, 90, 180, 270])
    strip(views, ["Front", "Right side (figure's left)", "Back", "Left side (figure's right)"],
          a.outdir / "preview-4-sides.png")
    views[0].save(a.outdir / "preview-front.png")
    clay = render(Pw, Fw, Cw, [0], size=1400, clay=True)[0]
    clay.save(a.outdir / "clay-front.png")
    lo, hi = Pw.min(0), Pw.max(0)
    top = (np.array([lo[0], lo[1], lo[2] + 0.6 * (hi[2] - lo[2])]), hi)
    render(Pw, Fw, Cw, [0], size=1800, clay=True, box=top)[0].save(a.outdir / "clay-faces.png")
    render(Pw, Fw, Cw, [0], size=1800, clay=False, box=top)[0].save(a.outdir / "tex-faces.png")
    mid = (np.array([lo[0], lo[1], lo[2] + 0.3 * (hi[2] - lo[2])]),
           np.array([hi[0], hi[1], lo[2] + 0.7 * (hi[2] - lo[2])]))
    render(Pw, Fw, Cw, [0], size=1800, clay=True, box=mid)[0].save(a.outdir / "clay-hands.png")
    print(f"renders in {a.outdir}")


if __name__ == "__main__":
    main()
