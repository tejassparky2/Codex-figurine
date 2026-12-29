"""quick_render.py : our own studio renderer on the GPU (owner 2026-12-18: "should we use forma or make our own fast quick engine"). Seconds instead of minutes in Blender.
Full mesh, no face limit: one high-resolution geometry pass, then 320 soft studio lights, each with its own shadow map (soft shadows, dark creases, contact shadow on the floor).

  quick_render.py OUT_PREFIX mesh.npz [mesh2.npz ...] --pal "#E6BAA8,#141416,..." (or JOB.yaml) [--shot name:yaw[:x0,x1,y0,y1,z0,z1]] ... [--size 1600x2000] [--gold 6] [--clay]
No --shot = the 4 sides (front right back left) with one locked camera + OUT_PREFIX_4sides.jpg.  npz keys: v, f, l [, brush_gold = painted by hand, shown in palette colour --gold].
--fast = no shadows, for working checks (owner 2026-12-18: "for your work fixing things i think you don't need lights"); pictures for the owner or a customer are made without it.
--clay = everything light grey (for checking the sculpt).  The model turns by yaw; camera and lights stay (same yaw meaning as studio4.py)."""
import argparse, math, sys, time
import numpy as np, moderngl
from PIL import Image

GV = """#version 430
in vec3 p; in vec3 n; uniform mat4 M; uniform mat3 R; uniform vec3 c; out vec3 P; out vec3 N; void main(){ P=R*(p-c); N=R*n; gl_Position=M*vec4(P,1); }"""
GF = """#version 430
in vec3 P; in vec3 N; layout(std430,binding=0) buffer B{ uint lab[]; }; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
void main(){ uint i=uint(gl_PrimitiveID); uint l=(lab[i>>2]>>((i&3u)*8u))&255u; o0=vec4(P,1+float(l)); vec3 g=normalize(cross(dFdx(P),dFdy(P))); vec3 n=normalize(N); if(dot(g,n)<-.2) n=-n; o1=vec4(n,1); }"""
SV = """#version 430
in vec3 p; uniform mat4 M; uniform mat3 R; uniform vec3 c; void main(){ gl_Position=M*vec4(R*(p-c),1); }"""
SF = "#version 430\nvoid main(){}"
QV = "#version 430\nin vec2 q; void main(){ gl_Position=vec4(q,0,1); }"
LF = """#version 430
uniform sampler2D g0; uniform sampler2D g1; uniform sampler2DShadow sh; uniform mat4 S; uniform vec3 ld; uniform vec3 eye; uniform float w; uniform float px; out vec4 o;
void main(){ ivec2 t=ivec2(gl_FragCoord.xy); vec4 a=texelFetch(g0,t,0); if(a.w<.5){o=vec4(0);return;} vec3 n=texelFetch(g1,t,0).xyz; float c=dot(n,ld); if(c<=0){o=vec4(0);return;}
 float s=sqrt(1-c*c); vec4 q=S*vec4(a.xyz+n*px*(1.2+2.0*s)+ld*px,1); vec3 u=q.xyz*.5+.5; float v=0, h=1.0/textureSize(sh,0).x;
 for(int i=0;i<4;i++) v+=texture(sh,vec3(u.xy+h*vec2((i&1)*1.5-.75,(i>>1)*1.5-.75),u.z)); v*=.25;
 vec3 H=normalize(ld+normalize(eye-a.xyz)); o=vec4(w*c*v, w*v*c*pow(max(dot(n,H),0),28.0)*4.0, w*v*c*pow(max(dot(n,H),0),7.0)*1.6, 0); }"""
OF = """#version 430
uniform sampler2D g0; uniform sampler2D acc; uniform vec3 pal[32]; uniform int gold; uniform int ss; uniform float full; uniform vec4 bg; out vec4 o;
vec3 enc(vec3 x){ x=clamp(x,0,1); return mix(12.92*x,1.055*pow(x,vec3(1/2.4))-.055,step(.0031308,x)); }
void main(){ ivec2 b=ivec2(gl_FragCoord.xy)*ss; vec3 s=vec3(0); for(int j=0;j<ss;j++) for(int i=0;i<ss;i++){ ivec2 t=b+ivec2(i,j); vec4 a=texelFetch(g0,t,0); vec3 k=texelFetch(acc,t,0).xyz; float y=gl_FragCoord.y/bg.x; vec3 back=vec3(mix(.80,.985,smoothstep(0.,.45,y)));
  if(a.w<.5) s+=back; else if(a.w>90) s+=back*mix(1.,clamp(k.x/full,0.,1.),.85*exp(-dot(a.xy,a.xy)/(bg.y*bg.y)));
  else { int l=int(a.w+.5)-1; vec3 c=pal[l]; float e=k.x*(1+.10*(1-k.x)); if(l==gold) s+=enc(c*(e*.62+k.z*.55)+vec3(1,.93,.7)*k.y*.30); else s+=enc(c*e+vec3(.030)*k.z+vec3(.035)*k.y); } }
 o=vec4(s/float(ss*ss),1); }"""

def whiten():                                    # plain white behind the figurine, only its own soft shadow stays
    g = globals()
    for k, x in list(g.items()):
        if isinstance(x, str) and "vec3(mix(.80,.985,smoothstep(0.,.45,y)))" in x: g[k] = x.replace("vec3(mix(.80,.985,smoothstep(0.,.45,y)))", "vec3(1.)")
def shine(x):                                    # how much the plastic glares, 1 = as always; .35 = small black parts (pupils) look black, not grey (order 61, 2026-12-29)
    g = globals(); g["OF"] = g["OF"].replace("vec3(.030)*k.z+vec3(.035)*k.y", f"vec3({.030 * x:.4f})*k.z+vec3({.035 * x:.4f})*k.y")
def lin(h): x = np.array([int(h.strip().lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055)**2.4)
def look(eye, d, up=(0, 0, 1)):
    s = np.cross(d, up); s /= np.linalg.norm(s); u = np.cross(s, d); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -d; m[:3, 3] = -m[:3, :3] @ eye; return m
def lights(n=320):
    """white studio: even dome + big key soft box upper left in front + smaller fill on the right. (direction, weight); sums to about 1 on a surface that faces the camera."""
    i = np.arange(n) + .5; z = 1 - 1.15 * i / n; a = i * math.pi * (3 - 5**.5); r = np.sqrt(1 - z * z); D = np.c_[r * np.cos(a), r * np.sin(a), z]; D[:, 2] = np.maximum(D[:, 2], -.12); D /= np.linalg.norm(D, axis=1)[:, None]
    g = lambda v, k: np.exp(k * (D @ (np.array(v) / np.linalg.norm(v)) - 1)); W = .30 + 1.9 * g((-.55, -.75, .62), 7) + .55 * g((.8, -.7, .35), 5) + .35 * g((0, .6, .8), 4); f = np.array([-.1, -.97, .2]); f /= np.linalg.norm(f)
    return D, W * 1.02 / (W * np.clip(D @ f, 0, None)).sum()

class Studio:
    def __init__(s, V, F, L, pal, gold=6, sm=3072):
        s.ctx = moderngl.create_standalone_context(require=430); s.V = V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.stack([sum(np.bincount(F[:, k], fn[:, j], len(V)) for k in range(3)) for j in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
        c = s.ctx; s.vb, s.nb, s.ib = c.buffer(V.tobytes()), c.buffer(N.astype(np.float32).tobytes()), c.buffer(F.tobytes()); l = np.asarray(L).astype(np.uint8); s.lb = c.buffer(np.r_[l, np.zeros(-len(l) % 4, np.uint8)].tobytes()); s.gold = gold; s.sm = sm
        s.pg, s.ps, s.pl, s.po = c.program(vertex_shader=GV, fragment_shader=GF), c.program(vertex_shader=SV, fragment_shader=SF), c.program(vertex_shader=QV, fragment_shader=LF), c.program(vertex_shader=QV, fragment_shader=OF)
        s.vg, s.vs = c.vertex_array(s.pg, [(s.vb, "3f", "p"), (s.nb, "3f", "n")], s.ib), c.vertex_array(s.ps, [(s.vb, "3f", "p")], s.ib); q = c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes()); s.ql, s.qo = c.vertex_array(s.pl, [(q, "2f", "q")]), c.vertex_array(s.po, [(q, "2f", "q")])
        s.dt = c.depth_texture((sm, sm)); s.dt.compare_func = "<="; s.dt.filter = (moderngl.LINEAR, moderngl.LINEAR); s.df = c.framebuffer(depth_attachment=s.dt); P = np.zeros((32, 3), "f4"); P[:len(pal)] = [lin(h) for h in pal]; s.po["pal"].write(P.tobytes()); s.gpu = c.info["GL_RENDERER"]
        s.lo, s.hi = V.min(0), V.max(0); s.c = np.r_[(s.lo + s.hi)[:2] / 2, s.lo[2]].astype("f4"); s.rad = float(np.linalg.norm(V - np.r_[s.c[:2], (s.lo[2] + s.hi[2]) / 2], axis=1).max()) * 1.02; s.h = float(s.hi[2] - s.lo[2])
    def shot(s, *a, **k):
        with s.ctx: return s._shot(*a, **k)                     # several Studios may live at once
    def _shot(s, yaw=0, box=None, W=1600, H=2000, ss=2, elev=7, margin=.10, lock=None, flat=False, fast=False, cam=None):
        c = s.ctx; a = math.radians(yaw); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); V = s.V
        if box is not None: b = np.array(box).reshape(3, 2); V = V[((V >= b[:, 0]) & (V <= b[:, 1])).all(1)]
        P = (V[::max(1, len(V) // 200000)] - s.c) @ R.T; e = math.radians(elev); d = np.array([0, math.cos(e), -math.sin(e)]); tgt = (P.min(0) + P.max(0)) / 2; D = 1400.; 
        for _ in range(3):                                     # frame: centre, then zoom to fit
            m = look(tgt - d * D, d); Q = np.c_[P, np.ones(len(P))] @ m.T; x, y = Q[:, 0] / -Q[:, 2], Q[:, 1] / -Q[:, 2]; tgt = tgt + m[0, :3] * (x.min() + x.max()) / 2 * D + m[1, :3] * (y.min() + y.max()) / 2 * D
        t = max(np.ptp(y) / 2, np.ptp(x) / 2 * H / W) * (1 + margin * 2)
        if lock: t, tgt = lock
        s.last = (t, tgt); eye = tgt - d * D; m = look(eye, d); n, f = D - 600, D + 3000; pr = np.zeros((4, 4)); pr[0, 0], pr[1, 1], pr[2, 2], pr[2, 3], pr[3, 2] = H / W / t, 1 / t, -(f + n) / (f - n), -2 * f * n / (f - n), -1; M = pr @ m
        if cam is not None: M, eye = cam(s.c)                    # cam(c) -> (4x4 clip matrix for points p - c, eye): a photo's own camera, to put the model into the photo; returns (image, filament number + 1 per pixel, 0 = nothing)
        mat = lambda A: A.T.astype("f4").tobytes()
        w, h = W * ss, H * ss; g0, g1, ac = c.texture((w, h), 4, dtype="f4"), c.texture((w, h), 4, dtype="f2"), c.texture((w, h), 4, dtype="f4"); dp = c.depth_renderbuffer((w, h)); fb = c.framebuffer([g0, g1], dp); fa = c.framebuffer([ac]); o = c.texture((W, H), 4); fo = c.framebuffer([o])
        # floor plane z = 0 (under the model), written into the geometry buffer as label 99
        fb.use(); c.viewport = (0, 0, w, h); fb.clear(); floor = c.program(vertex_shader="#version 430\nin vec2 q; uniform mat4 M; uniform float r; out vec3 P; void main(){P=vec3(q*r,-.02); gl_Position=M*vec4(P,1);}", fragment_shader="#version 430\nin vec3 P; layout(location=0) out vec4 a; layout(location=1) out vec4 b; void main(){a=vec4(P,100); b=vec4(0,0,1,1);}")
        fv = c.vertex_array(floor, [(c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes()), "2f", "q")]); c.enable(moderngl.DEPTH_TEST); floor["M"].write(mat(M)); floor["r"] = s.rad * 6; elev > -5 and cam is None and fv.render(moderngl.TRIANGLE_STRIP)         # looking from below: no floor, or it hides the model
        for p in (s.pg, s.ps): p["R"].write(mat(R)); p["c"].write(s.c.tobytes())
        s.lb.bind_to_storage_buffer(0); s.pg["M"].write(mat(M)); s.vg.render(); fa.use(); fa.clear(); mid = np.array([0, 0, s.h / 2]); full = 0; s.pl["eye"] = tuple(eye); s.pl["px"] = 2 * s.rad / s.sm; s.pl["g0"], s.pl["g1"], s.pl["sh"] = 0, 1, 2
        if flat:                                               # filament number + 1 per pixel (0 nothing, 100 floor), for the self test
            q = np.frombuffer(g0.read(), 'f4').reshape(h, w, 4)[ss // 2::ss, ss // 2::ss, 3]; [x.release() for x in (g0, g1, ac, dp, fb, fa, o, fo)]; return Image.fromarray(np.repeat(np.flipud(q + .5).astype(np.uint8)[..., None], 3, 2))
        for ld, we in (zip(np.array([[-.45, -.75, .48], [.75, -.6, .28], [0, -.2, .98]]) * [1, 1, -1 if elev < -5 else 1], (.62, .34, .22)) if fast else zip(*lights())):   # fast = 3 plain lamps, no shadows (working checks)
            lm = look(mid + ld * 2 * s.rad, -ld, (0, 0, 1) if abs(ld[2]) < .95 else (0, 1, 0)); om = np.diag([1 / s.rad, 1 / s.rad, -1 / (2 * s.rad), 1.]); om[2, 3] = -1; S = om @ lm
            s.df.use(); c.viewport = (0, 0, s.sm, s.sm); s.df.clear(); c.enable(moderngl.DEPTH_TEST); s.ps["M"].write(mat(S)); fast or s.vs.render()
            fa.use(); c.viewport = (0, 0, w, h); c.disable(moderngl.DEPTH_TEST); c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE; g0.use(0); g1.use(1); s.dt.use(2); s.pl["S"].write(mat(S)); s.pl["ld"] = tuple(ld); s.pl["w"] = float(we); s.ql.render(); c.disable(moderngl.BLEND); full += we * max(ld[2], 0)
        fo.use(); c.viewport = (0, 0, W, H); g0.use(0); ac.use(1); s.po["g0"], s.po["acc"], s.po["gold"], s.po["ss"], s.po["full"], s.po["bg"] = 0, 1, s.gold, ss, float(full), (H, s.rad * 1.7, 0, 0); s.qo.render(); im = Image.frombytes("RGBA", (W, H), o.read()).transpose(Image.FLIP_TOP_BOTTOM).convert("RGB")
        if cam is not None: k = np.flipud(np.frombuffer(g0.read(), 'f4').reshape(h, w, 4)[..., 3]).copy()
        for x in (g0, g1, ac, dp, fb, fa, o, fo): x.release()
        return im if cam is None else (im, k)

def palette(x):
    """"#hex,#hex,..." or the path of a JOB.yaml"""
    if not str(x).lower().endswith((".yaml", ".yml")): return str(x).split(",")
    import yaml; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from pipeline import rules as R; q = [v["spool"] if isinstance(v, dict) else v for v in yaml.safe_load(open(x, encoding="utf8"))["palette"].values()]; return [R.PREVIEW_HEX.get(v) or R.SHELF.get(v, "#FF00FF") for v in q]

def load(paths, gold=6):
    V, F, L, n = [], [], [], 0
    for p in paths:
        z = np.load(p); l = z["l"].astype(int).copy()
        if "brush_gold" in z.files: l[z["brush_gold"].astype(bool)] = gold
        V.append(z["v"]); F.append(z["f"].astype(np.int64) + n); L.append(l); n += len(z["v"])
    return np.vstack(V), np.vstack(F), np.concatenate(L)

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("out"); a.add_argument("mesh", nargs="+"); a.add_argument("--pal", required=True); a.add_argument("--shot", action="append"); a.add_argument("--size", default="1600x2000"); a.add_argument("--gold", type=int, default=6); a.add_argument("--clay", action="store_true"); a.add_argument("--shine", type=float, default=1., help="glare of the plastic, .35 = pupils look black"); a.add_argument("--fast", action="store_true"); a.add_argument("--white", action="store_true", help="plain white background (customer pictures, owner 2026-12-17)"); a = a.parse_args()
    if a.white: whiten()
    if a.shine != 1: shine(a.shine)
    t = time.time(); V, F, L = load(a.mesh, a.gold); W, H = map(int, a.size.split("x")); pal = ["#C9C9C6"] * 32 if a.clay else palette(a.pal); S = Studio(V, F, L, pal, -1 if a.clay else a.gold); print(f"{len(F)} faces, {S.gpu}, loaded in {time.time()-t:.1f} s")
    if a.shot:
        for q in a.shot:
            t = time.time(); q = q.split(":"); S.shot(float(q[1]), [float(x) for x in q[2].split(",")] if len(q) > 2 else None, W, H, margin=.04, fast=a.fast).save(f"{a.out}_{q[0]}.png"); print(f"{q[0]} {time.time()-t:.1f} s")
    else:
        lock = None; ims = []; r = [S.shot(y, None, 64, 80, 1) and S.last for y in (0, 90, 180, -90)]; lock = (max(x[0] for x in r), np.mean([x[1] for x in r], 0) * [0, 1, 1])
        for nm, y in (("front", 0), ("right", 90), ("back", 180), ("left", -90)): t = time.time(); ims.append(S.shot(y, None, W, H, lock=lock, fast=a.fast)); ims[-1].save(f"{a.out}_{nm}.png"); print(f"{nm} {time.time()-t:.1f} s")
        sh = Image.new("RGB", (W * 2, H * 2)); [sh.paste(m, ((i % 2) * W, (i // 2) * H)) for i, m in enumerate(ims)]; sh.resize((W, H)).save(f"{a.out}_4sides.jpg", quality=93)
