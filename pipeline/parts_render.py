"""Textured renders + face-ID buffers for 2D models (semantic parts).  moderngl, per-face RGB.

pipeline/render.py draws at most 32 flat label colours.  A 2D parser needs the texture, so this renderer takes one
RGB per face (a Tripo mesh has triangles far smaller than a pixel, so per-face colour is the texture).  Looks:
  tex    texture colour with a soft key light (what a photo model expects)
  flat   texture colour only
  clay   grey sculpt
  ids    face id per pixel (-1 = background)
"""
from __future__ import annotations

import math

import numpy as np

_VS = """#version 330
uniform mat4 mvp; in vec3 pos; out vec3 wp;
void main(){ wp = pos; gl_Position = mvp * vec4(pos, 1.0); }"""
_FS = """#version 330
uniform sampler2D col; uniform vec3 eye; uniform int texw; uniform int mode; uniform vec3 up; uniform vec3 rt;
in vec3 wp; out vec4 o;
void main(){
  if (mode == 2) {
    int id = gl_PrimitiveID + 1;
    o = vec4(float(id & 255) / 255.0, float((id >> 8) & 255) / 255.0, float((id >> 16) & 255) / 255.0,
             float((id >> 24) & 255) / 255.0);
    return;
  }
  vec3 a = texelFetch(col, ivec2(gl_PrimitiveID % texw, gl_PrimitiveID / texw), 0).rgb;
  if (mode == 1) { o = vec4(a, 1.0); return; }
  if (mode == 3) a = vec3(0.80, 0.77, 0.74);
  vec3 n = normalize(cross(dFdx(wp), dFdy(wp)));
  vec3 v = normalize(eye - wp);
  if (dot(n, v) < 0.0) n = -n;
  vec3 L1 = normalize(v + 0.55 * up - 0.45 * rt), L2 = normalize(v + 0.6 * rt);
  float d = (mode == 3 ? 0.22 : 0.62) + (mode == 3 ? 0.70 : 0.30) * max(dot(n, L1), 0.0) + 0.12 * max(dot(n, L2), 0.0);
  o = vec4(a * min(d, 1.08), 1.0);
}"""


def look(eye, tgt, up=(0, 0, 1.0)):
    eye, tgt = np.asarray(eye, float), np.asarray(tgt, float)
    f = tgt - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m, f, s, u


def persp(fovy, asp, n, f):
    t = 1 / math.tan(fovy / 2)
    return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


class View:
    """One camera: target point, yaw (0 = front, camera looks along +y), pitch (+ = from above), span in mm."""

    def __init__(self, tgt, yaw, pitch, span, W=1024, H=1024, fov_deg=14.0, name=""):
        self.tgt = np.asarray(tgt, float)
        self.yaw, self.pitch, self.span, self.W, self.H, self.name = float(yaw), float(pitch), float(span), W, H, name
        a, b = math.radians(yaw), math.radians(pitch)
        self.d = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)])
        self.fov = math.radians(fov_deg)
        self.dist = span * 1.08 / 2 / math.tan(self.fov / 2)
        self.eye = self.tgt - self.d * self.dist
        m, self.f, self.s, self.u = look(self.eye, self.tgt)
        self.mvp = persp(self.fov, W / H, max(self.dist - 400.0, 2.0), self.dist + 400.0) @ m

    def project(self, P):
        """3D points -> pixel x, pixel y (floats), depth."""
        P = np.asarray(P, float) - self.eye
        z = P @ self.f
        t = math.tan(self.fov / 2)
        x = (P @ self.s) / (z * t * self.W / self.H)
        y = (P @ self.u) / (z * t)
        return (x + 1) / 2 * self.W - 0.5, (1 - y) / 2 * self.H - 0.5, z

    @property
    def mm_per_px(self):
        return 2 * self.dist * math.tan(self.fov / 2) / self.H


class TexRenderer:
    def __init__(self, V, F, rgb=None):
        import moderngl as gl
        self.gl = gl
        try:
            self.ctx = gl.create_standalone_context()
        except Exception:
            self.ctx = gl.create_standalone_context(backend="egl")
        self.prog = self.ctx.program(vertex_shader=_VS, fragment_shader=_FS)
        self.nf = len(F)
        self.texw = 4096
        self.rows = (self.nf + self.texw - 1) // self.texw
        self.tex = self.ctx.texture((self.texw, self.rows), 3, dtype="f1")
        self.tex.filter = (gl.NEAREST, gl.NEAREST)
        self.set_colours(rgb if rgb is not None else np.full((self.nf, 3), 200, np.uint8))
        self.vbo = self.ctx.buffer(np.ascontiguousarray(V, np.float32).tobytes())
        self.ibo = self.ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, "3f", "pos")], index_buffer=self.ibo,
                                         index_element_size=4)

    def set_colours(self, rgb):
        buf = np.zeros((self.rows * self.texw, 3), np.uint8)
        buf[: self.nf] = rgb
        self.ctx.pixel_store = None if False else None
        self.tex.write(buf.tobytes(), alignment=1)

    def _draw(self, view, mode, ss=1, bg=(1.0, 1.0, 1.0)):
        gl = self.gl
        self.tex.use(0)
        self.prog["mvp"].write(view.mvp.T.astype("f4").tobytes())
        for k, val in (("eye", view.eye), ("up", view.u), ("rt", view.s)):
            if k in self.prog:
                self.prog[k].value = tuple(map(float, val))
        if "col" in self.prog:
            self.prog["col"] = 0
        if "texw" in self.prog:
            self.prog["texw"] = self.texw
        self.prog["mode"] = mode
        fb = self.ctx.simple_framebuffer((view.W * ss, view.H * ss), components=4)
        fb.use()
        self.ctx.enable(gl.DEPTH_TEST)
        self.ctx.disable(gl.CULL_FACE)
        c = (0, 0, 0, 0) if mode == 2 else (*bg, 1.0)
        fb.clear(*c, depth=1.0)
        self.vao.render()
        img = np.frombuffer(fb.read(components=4, alignment=1), np.uint8).reshape(view.H * ss, view.W * ss, 4)[::-1]
        fb.release()
        return img

    def image(self, view, look_="tex", ss=2, bg=(1.0, 1.0, 1.0)):
        mode = {"tex": 0, "flat": 1, "clay": 3}[look_]
        img = self._draw(view, mode, ss, bg)[..., :3].astype(np.float32)
        img = img.reshape(view.H, ss, view.W, ss, 3).mean((1, 3))
        return (np.clip(img, 0, 255) + 0.5).astype(np.uint8)

    def ids(self, view):
        img = self._draw(view, 2, 1).astype(np.int64)
        return (img[..., 0] | (img[..., 1] << 8) | (img[..., 2] << 16) | (img[..., 3] << 24)).astype(np.int32) - 1

    def release(self):
        for o in (self.vao, self.vbo, self.ibo, self.tex, self.prog):
            try:
                o.release()
            except Exception:
                pass
        try:
            self.ctx.release()
        except Exception:
            pass
