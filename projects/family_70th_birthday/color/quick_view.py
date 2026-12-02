"""Family 70th: FAST colour-check renders on the GPU (moderngl), seconds instead of Cycles minutes (owner 2026-12-01:
"speed up the render, we just check it for colour corrections").
Flat filament colours per face (gl_PrimitiveID -> label texture), flat normals from screen derivatives, a soft studio
key/fill/rim, 2x2 supersampling.  Same framings as render_front.sh: the full front, the two head close-ups, and
--sides adds right / back / left.  For the customer, keep the Cycles render (render_front.sh).
usage: python quick_view.py [model.npz] [--sides] [--views name ...]
out:   ../renders/qv_<view>.png
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

H = Path(__file__).resolve().parent
OUT = H.parent / "renders"
SS = 2
VS = """#version 330
uniform mat4 mvp; in vec3 pos; out vec3 wp;
void main(){ wp = pos; gl_Position = mvp * vec4(pos, 1.0); }"""
FS = """#version 330
uniform usampler2D lab; uniform vec3 pal[16]; uniform vec3 eye; uniform int texw;
in vec3 wp; out vec4 o;
void main(){
  vec3 n = normalize(cross(dFdx(wp), dFdy(wp)));
  vec3 v = normalize(eye - wp);
  if (dot(n, v) < 0.0) n = -n;
  uint k = texelFetch(lab, ivec2(gl_PrimitiveID % texw, gl_PrimitiveID / texw), 0).r;
  vec3 a = pal[min(int(k), 15)];
  vec3 L1 = normalize(vec3(-0.45, -0.75, 0.55)), L2 = normalize(vec3(0.7, -0.5, 0.1)), L3 = normalize(vec3(0.0, 0.6, 0.8));
  float d = 0.30 + 0.62 * max(dot(n, L1), 0.0) + 0.22 * max(dot(n, L2), 0.0) + 0.12 * max(dot(n, L3), 0.0);
  float s = pow(max(dot(n, normalize(L1 + v)), 0.0), 40.0) * 0.12;
  o = vec4(a * d + s, 1.0);
}"""


def look(eye, tgt, up):
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def persp(fovy, asp, n, f):
    t = 1 / math.tan(fovy / 2)
    return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


def ctx_():
    try:
        return gl.create_standalone_context(backend="egl")
    except Exception:
        return gl.create_standalone_context()


def main():
    args = [a for a in sys.argv[1:]]
    sides = "--sides" in args
    args = [a for a in args if a != "--sides"]
    only = None
    custom = {}
    while "--view" in args:            # --view name angle x0 x1 z0 z1   (a framed box seen from angle deg)
        i = args.index("--view")
        nm, ang, x0, x1, z0, z1 = args[i + 1:i + 7]
        custom[nm] = (float(ang), (float(x0), float(x1), float(z0), float(z1)), 1600, 1000)
        args = args[:i] + args[i + 7:]
    if "--views" in args:
        i = args.index("--views"); only = set(args[i + 1:]); args = args[:i]
    src = Path(args[0]) if args else H / "whole" / "final_cut.npz"
    t0 = time.time()
    z = np.load(src)
    V = np.asarray(z["v"], np.float32); F = np.asarray(z["f"], np.uint32); L = np.asarray(z["l"]).astype(np.uint8)
    pal = [tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) for h in json.loads((H / "palette.json").read_text())["palette"]]
    import os
    if os.environ.get("QV_MAGENTA_BLACK"):                                # debug: is a dark line paint or shading?
        pal[1] = (1.0, 0.0, 1.0)
    pal = [tuple(c ** 2.2 for c in p) for p in pal]                       # linear for lighting, back to sRGB below
    pal += [(1, 0, 1)] * (16 - len(pal))
    t1 = time.time()
    ctx = ctx_()
    prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
    texw = 4096
    nf = len(F); rows = (nf + texw - 1) // texw
    lab = np.zeros(rows * texw, np.uint8); lab[:nf] = L
    tex = ctx.texture((texw, rows), 1, lab.tobytes(), dtype="u1")
    tex.filter = (gl.NEAREST, gl.NEAREST)
    tex.use(0); prog["lab"] = 0; prog["texw"] = texw
    prog["pal"].value = pal
    vbo = ctx.buffer(V.tobytes()); ibo = ctx.buffer(F.tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    lo, hi = V.min(0), V.max(0)
    views = {"front": (0.0, (lo[0], hi[0], lo[2], hi[2]), 2400, 1700),
             "close_heads_left": (0.0, (-90, 0, 82, 151), 2400, 1500),
             "close_heads_right": (0.0, (-2, 90, 52, 140), 2400, 1500)}
    if custom:
        views = custom
    if sides:
        views.update({"right": (90.0, None, 1400, 1700), "back": (180.0, None, 2400, 1700),
                      "left": (270.0, None, 1400, 1700)})
    for name, (ang, box, W, Hh) in views.items():
        if only and name not in only:
            continue
        a = math.radians(ang)
        # camera direction: front looks along +y; rotate about z for the sides
        d = np.array([math.sin(a), math.cos(a), 0.0])
        right = np.array([math.cos(a), -math.sin(a), 0.0])
        cen = (lo + hi) / 2
        if box is None:
            pts = V[::50]
            u = (pts - cen) @ right; w = pts[:, 2]
            box_u, box_z = (u.min(), u.max()), (w.min(), w.max())
            tgt = cen + right * (sum(box_u) / 2); tgt[2] = sum(box_z) / 2
            span_w, span_h = box_u[1] - box_u[0], box_z[1] - box_z[0]
        else:
            x0, x1, z0, z1 = box
            tgt = np.array([(x0 + x1) / 2, cen[1], (z0 + z1) / 2]); span_w, span_h = x1 - x0, z1 - z0
            if ang:                                           # aim at the box's front surface
                near_ = V[(V[:, 0] > x0) & (V[:, 0] < x1) & (V[:, 2] > z0) & (V[:, 2] < z1)]
                if len(near_):
                    tgt[1] = np.percentile(near_[:, 1], 5)
        fov = math.radians(18.0)
        asp = W / Hh
        dist = max(span_h * 1.08, span_w * 1.08 / asp) / 2 / math.tan(fov / 2)
        eye = tgt - d * (dist + (hi[1] - lo[1]) / 2)
        mvp = persp(fov, asp, dist * 0.3, dist * 3) @ look(eye, tgt, np.array([0, 0, 1.0]))
        prog["mvp"].write(mvp.T.astype("f4").tobytes()); prog["eye"].value = tuple(eye)
        fb = ctx.simple_framebuffer((W * SS, Hh * SS)); fb.use()
        ctx.enable(gl.DEPTH_TEST); ctx.disable(gl.CULL_FACE)
        fb.clear(0.93, 0.93, 0.94, 1.0, depth=1.0)
        vao.render()
        img = np.frombuffer(fb.read(components=3), np.uint8).reshape(Hh * SS, W * SS, 3)[::-1].astype(np.float32) / 255
        fb.release()
        img = img.reshape(Hh, SS, W, SS, 3).mean((1, 3))
        bg = np.all(np.abs(img - 0.93) < 0.005, axis=2)
        img = np.clip(img, 0, 1) ** (1 / 2.2)
        img[bg] = (0.93, 0.93, 0.94)
        Image.fromarray((img * 255).astype(np.uint8)).save(OUT / f"qv_{os.environ.get('QV_TAG', '')}{name}.png")
    print(f"load {t1 - t0:.1f}s, render {time.time() - t1:.1f}s -> {OUT}\\qv_*.png ({len(F):,} faces)")


if __name__ == "__main__":
    main()
