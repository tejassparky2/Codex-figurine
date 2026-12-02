"""Family 70th: SAM 2.1 multi-view lifting for the objects the front view keeps getting wrong (glasses frames, teeth).
Owner 2026-12-01: "worst teeth mouth frame"; Gemini's neon pipeline lifts SAM 2.1 masks the same way.

For each target object:
  1. render the head from 15 angles (yaw -50..50, pitch -20..20) twice: clay-shaded RGB for SAM, and a face-ID buffer
  2. prompt SAM 2.1 (facebook/sam2.1-hiera-tiny, Apache-2.0) with positive points on faces that currently carry the
     object's colour and sit in its zone, negative points on the skin (and, for black frames, on the irises)
  3. every face visible in a view gets a vote: inside the mask = object, outside = not
Output: views/sam_<target>.npz (face ids, object votes, visible votes) for apply_sam.py.  Run with the Python that has
torch + transformers:  py -3.13 sam_lift.py whole/final_cut.npz [target ...]
"""
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

H = Path(__file__).resolve().parent
OUT = H / "views"
DBG = H.parent / "renders" / "sam"
DBG.mkdir(parents=True, exist_ok=True)
W = 1024
EYES = [("grandpa_R", (-66.5, 116.5), (5.4, 3.0)), ("grandpa_L", (-51.5, 116.3), (5.2, 3.0)),
        ("grandma_R", (-30.5, 106.3), (5.2, 3.0)), ("grandma_L", (-17.5, 107.0), (5.2, 3.0)),
        ("dad_R", (6.0, 117.5), (5.0, 3.8)), ("dad_L", (20.3, 119.6), (4.8, 3.4)),
        ("mom_R", (52.0, 107.3), (4.8, 3.2)), ("mom_L", (62.8, 109.8), (4.8, 3.2)),
        ("girl_R", (3.5, 62.9), (3.6, 3.0)), ("girl_L", (14.5, 65.3), (3.4, 2.8)),
        ("boy_R", (37.2, 76.8), (3.8, 2.8)), ("boy_L", (46.3, 76.8), (3.8, 2.8))]
# target: person, zone box (x0, x1, z0, z1), colour, framing box
TARGETS = {
    "frame_grandpa": (0, (-90.0, -38.0, 108.0, 124.5), 1, (-92.0, -36.0, 104.0, 128.0)),
    "frame_grandma": (1, (-45.0, -2.0, 98.0, 115.5), 1, (-47.0, 0.0, 95.0, 118.0)),
    "frame_boy": (5, (28.0, 59.0, 69.0, 84.0), 3, (26.0, 61.0, 66.0, 87.0)),
    "teeth_dad": (2, (4.0, 26.0, 105.0, 114.0), 2, (2.0, 28.0, 102.0, 116.0)),
    "teeth_mom": (4, (51.0, 67.0, 95.0, 103.5), 2, (49.0, 69.0, 93.0, 106.0)),
}
VS = """#version 330
uniform mat4 mvp; in vec3 pos; out vec3 wp;
void main(){ wp = pos; gl_Position = mvp * vec4(pos, 1.0); }"""
FS_CLAY = """#version 330
uniform vec3 eye; in vec3 wp; out vec4 o;
void main(){
  vec3 n = normalize(cross(dFdx(wp), dFdy(wp))); vec3 v = normalize(eye - wp); if (dot(n, v) < 0.0) n = -n;
  vec3 L1 = normalize(vec3(-0.45, -0.75, 0.55)), L2 = normalize(vec3(0.7, -0.5, 0.1));
  float d = 0.25 + 0.65 * max(dot(n, L1), 0.0) + 0.25 * max(dot(n, L2), 0.0);
  o = vec4(vec3(0.82, 0.78, 0.74) * d, 1.0);
}"""
FS_ID = """#version 330
in vec3 wp; out vec4 o;
void main(){ int i = gl_PrimitiveID + 1;
  o = vec4(float(i & 255), float((i >> 8) & 255), float((i >> 16) & 255), 255.0) / 255.0; }"""


def look(eye, tgt, up):
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def persp(fovy, n, f):
    t = 1 / math.tan(fovy / 2)
    return np.array([[t, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


class Sam:
    def __init__(self):
        import torch
        from transformers import Sam2Processor, Sam2Model
        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.proc = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-tiny")
        self.model = Sam2Model.from_pretrained("facebook/sam2.1-hiera-tiny").to(self.dev).eval()

    def mask(self, rgb, pos, neg):
        pil = Image.fromarray(rgb)
        pts = [[float(x), float(y)] for x, y in pos] + [[float(x), float(y)] for x, y in neg]
        lbl = [1] * len(pos) + [0] * len(neg)
        inp = self.proc(images=pil, input_points=[[pts]], input_labels=[[lbl]], return_tensors="pt").to(self.dev)
        with self.torch.no_grad():
            out = self.model(**inp, multimask_output=True)
        masks = self.proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"].cpu())[0][0]   # (3, H, W)
        iou = out.iou_scores.cpu().numpy().reshape(-1)
        k = int(np.argmax(iou))
        return masks[k].numpy().astype(bool), float(iou[k])


def main():
    import moderngl as gl
    src = Path(sys.argv[1]); names = sys.argv[2:] or list(TARGETS)
    z = np.load(src)
    V = np.asarray(z["v"], np.float32); F = np.asarray(z["f"], np.uint32)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    c = V[F.astype(np.int64)].mean(1)
    ctx = gl.create_standalone_context()
    pc = ctx.program(vertex_shader=VS, fragment_shader=FS_CLAY)
    pi = ctx.program(vertex_shader=VS, fragment_shader=FS_ID)
    vbo = ctx.buffer(V.tobytes()); ibo = ctx.buffer(F.tobytes())
    vc = ctx.vertex_array(pc, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    vi = ctx.vertex_array(pi, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    sam = Sam()
    eyem = np.zeros(len(F), bool)
    for _n, (ex, ez), (hx, hz) in EYES:
        eyem |= (np.abs(c[:, 0] - ex) < hx + 0.3) & (np.abs(c[:, 2] - ez) < hz + 0.3)
    rng = np.random.default_rng(0)
    for name in names:
        t0 = time.time()
        p, (x0, x1, z0, z1), col, (fx0, fx1, fz0, fz1) = TARGETS[name]
        zone = (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        pos_f = zone & (L == col)
        if name.startswith("frame") and col == 1:
            # black frames: not the eyes, not the brows (above the lenses)
            brow = np.zeros(len(F), bool)
            for _n, (ex, ez), (hx, hz) in EYES:
                brow |= (np.abs(c[:, 0] - ex) < hx + 1.3) & (c[:, 2] > ez + hz + 1.0)
            pos_f &= ~eyem & ~brow
        neg_f = zone & (L == 0)
        if name.startswith("frame"):
            neg_f |= zone & eyem & (L == 1)            # irises are not the frame
        tgt = np.array([(fx0 + fx1) / 2, np.percentile(c[zone, 1], 5), (fz0 + fz1) / 2])
        span = max(fx1 - fx0, fz1 - fz0)
        votes = np.zeros(len(F), np.float32); seen = np.zeros(len(F), np.float32)
        nv = 0
        for yaw in (-50, -25, 0, 25, 50):
            for pitch in (-20, 0, 20):
                a, b = math.radians(yaw), math.radians(pitch)
                d = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)])
                fov = math.radians(18)
                dist = span * 1.1 / 2 / math.tan(fov / 2)
                eye = tgt - d * (dist + 30)
                mvp = persp(fov, 5.0, dist + 200) @ look(eye, tgt, np.array([0, 0, 1.0]))
                for prog in (pc, pi):
                    prog["mvp"].write(mvp.T.astype("f4").tobytes())
                pc["eye"].value = tuple(eye)
                fb = ctx.simple_framebuffer((W, W)); fb.use(); ctx.enable(gl.DEPTH_TEST)
                fb.clear(0.95, 0.95, 0.96, 1.0, depth=1.0); vc.render()
                rgb = np.frombuffer(fb.read(components=3), np.uint8).reshape(W, W, 3)[::-1].copy()
                fb.clear(0, 0, 0, 0, depth=1.0); vi.render()
                idb = np.frombuffer(fb.read(components=3), np.uint8).reshape(W, W, 3)[::-1].astype(np.int64)
                fb.release()
                fid = idb[..., 0] + 256 * idb[..., 1] + 65536 * idb[..., 2] - 1
                vis = fid >= 0
                fpx = np.where(vis, fid, 0)
                pmask = vis & pos_f[fpx]; nmask = vis & neg_f[fpx]
                if pmask.sum() < 50 or nmask.sum() < 50:
                    continue
                ys, xs = np.nonzero(pmask); k = rng.choice(len(xs), size=min(8, len(xs)), replace=False)
                pos = list(zip(xs[k], ys[k]))
                ys2, xs2 = np.nonzero(nmask); k2 = rng.choice(len(xs2), size=min(8, len(xs2)), replace=False)
                neg = list(zip(xs2[k2], ys2[k2]))
                m, iou = sam.mask(rgb, pos, neg)
                inzone = vis & zone[fpx]
                fi = fpx[inzone]
                np.add.at(seen, fi, 1.0)
                np.add.at(votes, fi, m[inzone].astype(np.float32))
                nv += 1
                if yaw in (0, 50) and pitch == 0:
                    dbg = rgb.copy(); dbg[m] = (0.5 * dbg[m] + [0, 90, 0]).astype(np.uint8)
                    for x_, y_ in pos:
                        dbg[max(int(y_) - 4, 0):int(y_) + 4, max(int(x_) - 4, 0):int(x_) + 4] = [0, 200, 0]
                    for x_, y_ in neg:
                        dbg[max(int(y_) - 4, 0):int(y_) + 4, max(int(x_) - 4, 0):int(x_) + 4] = [220, 0, 0]
                    Image.fromarray(dbg).resize((512, 512)).save(DBG / f"{name}_y{yaw}.png")
        idx = np.flatnonzero(seen > 0)
        np.savez(OUT / f"sam_{name}.npz", idx=idx, votes=votes[idx], seen=seen[idx])
        r = votes[idx] / seen[idx]
        print(f"{name}: {nv} views, {len(idx):,} faces seen, object (>0.6) {int((r > 0.6).sum()):,} faces "
              f"({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
