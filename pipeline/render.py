"""GPU check renders (moderngl): flat filament colours per face, and a face-ID buffer for the same camera.

Generalised from projects/family_70th_birthday/color/quick_view.py.  Three looks:
  lit     soft studio key/fill/rim on flat colours (what quick_view makes)
  unlit   pure label colour, no lighting: a dark line here is PAINT, never shading
  ids     face id per pixel (-1 = background), for visibility and for mapping pixels to faces
Every image written by save() gets a <image>.cam.json sidecar so a pixel can be turned back into a ray later.
"""
from __future__ import annotations

import numpy as np

from .camera import Camera
from .model import hex_rgb

_VS = """#version 330
uniform mat4 mvp; in vec3 pos; out vec3 wp;
void main(){ wp = pos; gl_Position = mvp * vec4(pos, 1.0); }"""
_FS = """#version 330
uniform usampler2D lab; uniform vec3 pal[32]; uniform int metal[32]; uniform vec3 eye; uniform int texw; uniform int mode;
in vec3 wp; out vec4 o;
void main(){
  if (mode == 2) {
    int id = gl_PrimitiveID + 1;
    o = vec4(float(id & 255) / 255.0, float((id >> 8) & 255) / 255.0, float((id >> 16) & 255) / 255.0,
             float((id >> 24) & 255) / 255.0);
    return;
  }
  uint k = texelFetch(lab, ivec2(gl_PrimitiveID % texw, gl_PrimitiveID / texw), 0).r;
  vec3 a = pal[min(int(k), 31)];
  if (mode == 1) { o = vec4(a, 1.0); return; }
  vec3 n = normalize(cross(dFdx(wp), dFdy(wp)));
  vec3 v = normalize(eye - wp);
  if (dot(n, v) < 0.0) n = -n;
  vec3 L1 = normalize(vec3(-0.45, -0.75, 0.55)), L2 = normalize(vec3(0.7, -0.5, 0.1)), L3 = normalize(vec3(0.0, 0.6, 0.8));
  float d = 0.30 + 0.62 * max(dot(n, L1), 0.0) + 0.22 * max(dot(n, L2), 0.0) + 0.12 * max(dot(n, L3), 0.0);
  float s = pow(max(dot(n, normalize(L1 + v)), 0.0), 40.0) * 0.12;
  if (metal[min(int(k), 31)] == 1) {      // silk / metallic filament (silk gold): the blind-test shading, in display space
    float l = max(dot(n, L1), 0.0);
    float sp = pow(max(dot(n, normalize(L1 + v)), 0.0), 36.0) + 0.5 * pow(max(dot(n, normalize(L2 + v)), 0.0), 30.0);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 2.0);
    vec3 c = a * (0.50 + 0.50 * l) + vec3(1.0, 0.96, 0.82) * 0.60 * sp - a * 0.25 * rim;
    o = vec4(pow(clamp(c, 0.0, 1.0), vec3(2.2)), 1.0);
    return;
  }
  o = vec4(pow(a, vec3(2.2)) * d + s, 1.0);
}"""


METALLIC_HEX = {"D4AF37", "EFC13A"}     # silk gold (render / slicer swatch)


def _ctx():
    import moderngl as gl
    try:
        return gl.create_standalone_context(backend="egl")
    except Exception:
        return gl.create_standalone_context()


class Renderer:
    def __init__(self, model, hexes=None):
        import moderngl as gl
        self.gl = gl
        self.ctx = _ctx()
        self.prog = self.ctx.program(vertex_shader=_VS, fragment_shader=_FS)
        hexes = hexes or model.hexes
        if not hexes:
            raise ValueError("no palette: pass hexes")
        pal = [tuple(hex_rgb(h) / 255.0) for h in hexes][:32]
        pal += [(1.0, 0.0, 1.0)] * (32 - len(pal))
        self.texw = 4096
        nf = model.nf
        rows = (nf + self.texw - 1) // self.texw
        lab = np.zeros(rows * self.texw, np.uint8)
        lab[:nf] = np.clip(model.L, 0, 31)
        self.tex = self.ctx.texture((self.texw, rows), 1, lab.tobytes(), dtype="u1")
        self.tex.filter = (gl.NEAREST, gl.NEAREST)
        self.tex.use(0)
        self.prog["lab"] = 0
        self.prog["texw"] = self.texw
        self.prog["pal"].value = pal
        # silk filaments render metallic (owner 2026-12-11: the test renders' gold "looks same like spool and shines
        # where ours look like yellow"); MEM filament-stock: Silk Gold = #EFC13A slicer, #D4AF37 renders
        met = [1 if str(h).upper().lstrip("#") in METALLIC_HEX else 0 for h in hexes][:32]
        met += [0] * (32 - len(met))
        if "metal" in self.prog:
            self.prog["metal"].value = met
        self.vbo = self.ctx.buffer(np.ascontiguousarray(model.V, np.float32).tobytes())
        self.ibo = self.ctx.buffer(np.ascontiguousarray(model.F, np.uint32).tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, "3f", "pos")], index_buffer=self.ibo,
                                         index_element_size=4)

    def _draw(self, cam: Camera, mode, ss):
        gl = self.gl
        self.prog["mvp"].write(cam.mvp().T.astype("f4").tobytes())
        if "eye" in self.prog:
            self.prog["eye"].value = tuple(cam.eye)
        self.prog["mode"] = mode
        fb = self.ctx.simple_framebuffer((cam.W * ss, cam.H * ss), components=4)
        fb.use()
        self.ctx.enable(gl.DEPTH_TEST)
        self.ctx.disable(gl.CULL_FACE)
        bg = (0, 0, 0, 0) if mode == 2 else (0.93, 0.93, 0.94, 1.0)
        fb.clear(*bg, depth=1.0)
        self.vao.render()
        img = np.frombuffer(fb.read(components=4), np.uint8).reshape(cam.H * ss, cam.W * ss, 4)[::-1]
        fb.release()
        return img

    def colour(self, cam: Camera, lit=True, ss=2):
        """(H, W, 3) uint8 sRGB."""
        img = self._draw(cam, 0 if lit else 1, ss)[..., :3].astype(np.float32) / 255
        img = img.reshape(cam.H, ss, cam.W, ss, 3).mean((1, 3))
        if lit:
            img = np.clip(img, 0, 1) ** (1 / 2.2)
        return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)

    def ids(self, cam: Camera):
        """(H, W) int32 face id per pixel, -1 = background."""
        img = self._draw(cam, 2, 1).astype(np.int64)
        return (img[..., 0] | (img[..., 1] << 8) | (img[..., 2] << 16) | (img[..., 3] << 24)).astype(np.int32) - 1

    def save(self, cam: Camera, path, lit=True):
        from PIL import Image
        Image.fromarray(self.colour(cam, lit)).save(path)
        cam.save(str(path) + ".cam.json")
        return path
