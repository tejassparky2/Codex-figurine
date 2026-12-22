"""Render the saved mesh with smoothly interpolated lighting normals."""
import json

from smooth_eyes import *
from pipeline.render import _FS, Renderer


def averaged_normals(V, F):
    normals = np.zeros_like(V, dtype=np.float32)
    for start in range(0, len(F), 120_000):
        tri = F[start:start + 120_000]
        points = V[tri]
        side = np.roll(points, -1, axis=1) - points
        area2 = np.cross(side[:, 0], -side[:, 2])
        length = np.maximum(np.linalg.norm(area2, axis=1), 1e-15)
        unit = area2 / length[:, None]
        for k in range(3):
            angle = np.arctan2(length, np.einsum("ij,ij->i", side[:, k], -side[:, (k - 1) % 3]))
            np.add.at(normals, tri[:, k], unit * angle[:, None])
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-15)


def softly_lit(V, F, L, cam, hexes=rv.HEXPV):
    look = rv.Look(V, F, L, hexes)
    r = look.R
    vertex_shader = """#version 330
    uniform mat4 mvp;
    in vec3 pos;
    in vec3 normal;
    out vec3 wp;
    out vec3 vn;
    void main() {
      wp = pos;
      vn = normal;
      gl_Position = mvp * vec4(pos, 1.0);
    }
    """
    frag = _FS.replace("in vec3 wp;", "in vec3 wp; in vec3 vn;")
    blend = """
      vec3 p = wp - vec3(7.61, -13.445, 101.048);
      float fa = dot(p, vec3(0.9702, 0.2399, 0.0327));
      float b = dot(p, vec3(-0.0452, 0.047, 0.9979));
      float depth = dot(p, vec3(0.2379, -0.9697, 0.0565));
      float ld = length(vec2((fa + 8.213) / 8.8, (b - 0.209) / 6.1));
      float rd = length(vec2((fa - 8.198) / 8.8, (b + 0.990) / 6.1));
      float wl = (1.0 - smoothstep(0.86, 1.12, min(ld, rd))) * smoothstep(-4.2, -2.0, depth);
      vec3 nf = normalize(cross(dFdx(wp), dFdy(wp)));
      vec3 ni = normalize(vn);
      vec3 n = normalize(mix(nf, dot(ni,nf) < 0.0 ? -ni : ni, wl));
    """
    frag = frag.replace("vec3 n = normalize(cross(dFdx(wp), dFdy(wp)));", blend)
    frag = frag.replace("40.0) * 0.12", "mix(40.0, 27.0, wl)) * mix(0.12, 0.026, wl)")
    frag = frag.replace("pow(a, vec3(2.2)) * d + s", "pow(max(pow(a, vec3(2.2)) * d + s, vec3(0.0)), vec3(1.0 / 2.2))")
    assert "normalize(vn)" in frag and frag != _FS
    N = averaged_normals(V, F)
    packed = np.column_stack((V, N)).astype(np.float32, copy=False)
    with r.ctx:
        config = {k: r.prog[k].value for k in ("pal", "texw", "lab")}
        prog = r.ctx.program(vertex_shader=vertex_shader, fragment_shader=frag)
        for k, v in config.items():
            prog[k].value = v
        r.vao.release()
        r.prog.release()
        r.vbo.release()
        r.prog = prog
        r.vbo = r.ctx.buffer(packed.tobytes())
        r.vao = r.ctx.vertex_array(r.prog, [(r.vbo, "3f 3f", "pos", "normal")], index_buffer=r.ibo,
                                   index_element_size=4)
        r.tex.use(0)
        im = r._draw(cam, 0, 3)[..., :3].reshape(cam.H, 3, cam.W, 3, 3).mean((1, 3)).round().astype(np.uint8)
    return Image.fromarray(im)


def label_image(z, scale=1):
    look = rv.Look(*(z[k] for k in ("v", "f", "l")))
    h, w = 900, 1100
    cam = rv.cam_at(base.O - 3 * base.B, 17, 0, 0, w * scale, h * scale)
    with look.R.ctx:
        ids = look.R.ids(cam)
    return np.where(ids >= 0, z["l"][np.maximum(ids, 0)], -1)


# Arc measurements use 3x ID rasterization at a fixed camera. Sections with
# hair occlusion and the pointed spike tips are excluded from this smoothness
# score. They are shown separately in the oblique check renders.
ARCS = {
    "left upper lash": (286, 405, 221, 361, BLACK, "top"),
    "left lower sclera": (187, 416, 334, 466, WHITE, "bottom"),
    "right upper lash": (666, 822, 251, 398, BLACK, "top"),
    "right lower sclera": (655, 855, 372, 483, WHITE, "bottom"),
}


def edge_roughness(lab, scale):
    result = {}
    for a, (x1, x2, y1, y2, colour, direction) in ARCS.items():
        hit = lab[y1*scale:y2*scale, x1*scale:x2*scale] == colour
        good = hit.any(axis=0)
        ys = ((hit.argmax(axis=0) if direction == "top" else hit.shape[0] - 1 - hit[::-1].argmax(axis=0))
              .astype(float) / scale)
        assert good.mean() > 0.92, (a, good.mean())
        ys[np.flatnonzero(~good)] = np.interp(np.flatnonzero(~good), np.flatnonzero(good), ys[good])
        # Ignore endpoints so the filter does not round the sampling windows.
        delta = (ys - ndi.gaussian_filter1d(ys, 3.1 * scale))[8*scale:-8*scale]
        result[a] = float(np.sqrt(np.mean(delta**2)))
    return result


def verify_render():
    previous = np.load(PRIOR / "figure_codex.npz")
    original = np.load(WORK / "figure_a10.npz")
    new = np.load(OUT / "figure_codex.npz")
    cls = np.load(DIAG / "classified_regions.npz")
    V, F, L = (new[k] for k in ("v", "f", "l"))
    a = areas(V, F)
    for name in cls.files:
        nums = measure(a, cls[name], L)
        assert all(nums[key] == 0.0 for key in ("skin inside ring", "skin or white inside lash", "off-iris black inside ring"))
    b0, b1 = label_image(original), label_image(new)
    c0, _ = ndi.label(b0 == WHITE)
    c1, _ = ndi.label(b1 == WHITE)
    check = {}
    for name, x, y in (("left", 374, 332), ("right", 793, 352)):
        p, q = c0 == c0[y, x], c1 == c1[y, x]
        assert c0[y, x] > 0 and c1[y, x] > 0
        assert 1200 < p.sum() < 2800 and 1200 < q.sum() < 2800
        check[name + " catchlight pixels"] = [int(p.sum()), int(q.sum()), int(np.count_nonzero(p ^ q))]
    y, x = np.indices(b1.shape)
    for name, cx, cy, r, l in (("left white opening", 210, 326, 6, WHITE),
                                ("right black wing", 910, 354, 3, BLACK),
                                ("left outer white", 210, 376, 7, WHITE),
                                ("right outer white", 847, 383, 5, WHITE),
                                ("left bottom lash", 171, 408, 2, BLACK),
                                ("right bottom lash", 860, 448, 2, BLACK)):
        sel = (x - cx)**2 + (y - cy)**2 <= r*r
        assert np.all(b1[sel] == l), (name, np.unique(b1[sel], return_counts=True))
        check[name] = int(sel.sum())
    prior_r = edge_roughness(label_image(previous, 3), 3)
    new_r = edge_roughness(label_image(new, 3), 3)
    check["front contours, RMS pixels at native framing"] = {a: [prior_r[a], new_r[a]] for a in prior_r}
    check["average RMS pixels"] = [float(np.mean(list(r.values()))) for r in (prior_r, new_r)]
    print(json.dumps(check, indent=2), flush=True)
    (DIAG / "render_checks.json").write_text(json.dumps(check, indent=2), encoding="utf-8")
    staff = np.load(WORK / "staff_a5.npz")
    sl, fl = staff["l"].copy(), L.copy()
    sl[np.isin(staff["kind"], [2, 3])] = 3
    fl[fl == 5] = 3
    v = np.vstack((V, staff["v"]))
    f = np.vstack((F, staff["f"] + len(V)))
    l = np.r_[fl, sl]
    cam = rv.cam_at(base.O - 3 * base.B, 17, 0, 0, 1100, 900)
    softly_lit(v, f, l, cam).save(OUT / "face_front.png")


if __name__ == "__main__":
    verify_render()




