"""change_reduce.py: cut useless filament changes in a READY 3MF by repainting HIDDEN faces only (colour-only, in place).

Owner 2026-12-15: "the next colors some inside hidden face before it begins which costs more color changes and it has
no value because the real front color comes after many layers". A head that prints, on some layer, only faces nobody
can see (inside folds, undersides resting on other parts, gaps between beads and body, coil backs) costs a tool change
and a prime-tower block on that layer for nothing. This tool repaints those hidden faces to a head that already prints
on every layer they touch, so the per-layer head count drops. Geometry, support paint and every other zip entry stay
byte-identical; only `paint_color` of hidden triangles changes.

Steps
  1 read the 3MF with mesh3mf.py (paint_color per triangle; Bambu/Orca TriangleSelector codes are decoded, split
    triangles are never touched); vertices go to plate coordinates (build transform, object dropped to z = 0)
  2 visibility: orthographic GPU id-buffer renders (moderngl, RTX 3050 through the e3d sitecustomize) from ~100
    Fibonacci directions on the upper hemisphere of the DISPLAY frame + a horizon ring (a figure on a shelf is never
    seen from below its plate). A face is VISIBLE if it wins a pixel in any view with |n.d| > sin(grazing). At 4096 px
    a 0.1 mm2 face facing the camera covers ~45 px. HIDDEN = never visible, then eroded by one vertex ring (a face
    that shares a vertex with a visible face is kept: sub-pixel slivers on the surface are never repainted).
    Tilted files: the display frame is the untilt (--tilt-x, read from the file name "tilt45" -> -45, or --display-up).
  3 layers: tops from the project settings (first layer + layer_height). A face's raw span = the slabs its z range
    overlaps. Orca also projects painted up-facing area down through the top shell (top_shell_layers / thickness)
    and down-facing area up through the bottom shell, so a repainted face must find its new head on that EXTENDED
    span (conservative), while a head counts as present only where a kept face spans it raw (also conservative).
    Iterate: hidden faces whose head is already present on their whole extended span stay; hidden faces with no
    possible head stay (and pin their head); the rest are repainted by neighbour majority among the heads allowed
    on their span (flood from the kept faces inward). A head is never added to a layer, so every pause window stays
    valid (checked explicitly against Metadata/custom_gcode_per_layer.xml).
  4 write (unless --report-only): byte-level rewrite of the paint_color attributes in the object model, every other
    zip entry copied unchanged.  Then run check_ready.py on the result (one slice).
  5 proof (--renders DIR): lit renders before/after at yaw 0, +-35, +-60, 180 and from above 45 deg in the printed
    filament colours (head + pause swaps, --swap): pixel difference + id check (no repainted face wins a pixel), plus
    a second visibility pass from 60 random directions on the repainted faces.

usage
  change_reduce.py READY.3mf -o OUT.3mf [--renders DIR --swap 3=0E0E10 4=FFFFFF,00B51B] [--json R.json]
  change_reduce.py READY.3mf --report-only [--json R.json]
  change_reduce.py --gcode A.gcode [B.gcode]      # G-code stats (changes, per-layer histogram, time, grams, prime tower)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mesh3mf  # noqa: E402

CODES = mesh3mf.PAINT_CODES          # slot 1..16 -> "4", "8", "0C", ...
STATE_OF = {c: i + 1 for i, c in enumerate(CODES)}


# ----------------------------------------------------------------------------------------------------------------
# paint codes
# ----------------------------------------------------------------------------------------------------------------
def decode_paint(code: str) -> tuple:
    """Orca/Bambu TriangleSelector string -> sorted tuple of leaf states (0 = unpainted). Nibbles are stored in reverse
    order, bit j of a nibble is stream bit 4i+j. Node: 2 bits split (0 = leaf); leaf: 2 bits state, 3 -> 4 more bits
    + 3; split: 2 bits special side, then split+1 children."""
    if not code:
        return (0,)
    if code in STATE_OF:
        return (STATE_OF[code],)
    bits = []
    for ch in reversed(code):
        v = int(ch, 16)
        bits += [(v >> j) & 1 for j in range(4)]
    pos = 0
    out = set()

    def take(n):
        nonlocal pos
        v = 0
        for j in range(n):
            v |= bits[pos + j] << j
        pos += n
        return v

    def node():
        split = take(2)
        if split == 0:
            s = take(2)
            if s == 3:
                s = take(4) + 3
            out.add(s)
        else:
            take(2)
            for _ in range(split + 1):
                node()
    try:
        node()
    except IndexError:
        return (-1,)
    return tuple(sorted(out))


# ----------------------------------------------------------------------------------------------------------------
# reading
# ----------------------------------------------------------------------------------------------------------------
def _xform(s):
    m = [float(x) for x in s.split()]
    return np.array(m[:9]).reshape(3, 3), np.array(m[9:12])


def load(path):
    tm = mesh3mf.read_3mf(path)
    if len(tm.meshes) != 1:
        raise SystemExit(f"{path}: {len(tm.meshes)} meshes; only single-object READY files are handled")
    me = tm.mesh
    V = me.vertices.astype(np.float64)
    with zipfile.ZipFile(path) as z:
        root = z.read(tm.build_entry).decode("utf-8", "replace")
        cfg = json.loads(z.read("Metadata/project_settings.config")) if "Metadata/project_settings.config" in z.namelist() else {}
        ms = z.read("Metadata/model_settings.config").decode() if "Metadata/model_settings.config" in z.namelist() else ""
        cg = z.read("Metadata/custom_gcode_per_layer.xml").decode() if "Metadata/custom_gcode_per_layer.xml" in z.namelist() else ""
    for t in re.findall(r'<component [^>]*transform="([^"]+)"', root):
        R, tr = _xform(t); V = V @ R + tr
    if tm.build_items:
        R, tr = _xform(tm.build_items[0]["transform"]); V = V @ R + tr
    V[:, 2] -= V[:, 2].min()
    m = re.search(r'<object id="\d+">\s*<metadata key="name"[^>]*/>\s*<metadata key="extruder" value="(\d+)"', ms)
    default_ext = int(m.group(1)) if m else 1
    codes = me.paint_codes or [""] * len(me.triangles)
    uniq = {c: decode_paint(c) for c in set(codes)}
    states = [uniq[c] for c in codes]
    lab = np.array([s[0] if len(s) == 1 else 0 for s in states], np.int16)
    lab[lab == 0] = np.where(np.array([len(s) == 1 for s in states])[lab == 0], default_ext, 0)
    mixed = np.array([len(s) != 1 or s[0] < 0 for s in states])
    lab[mixed] = 0
    mixed_states = {i: tuple(x if x > 0 else default_ext for x in states[i]) for i in np.flatnonzero(mixed)}
    pauses = [(float(z_), int(h)) for z_, h in re.findall(r'<layer top_z="([^"]+)" type="1" extruder="(\d+)"', cg)]
    nhead = max(4, len(cfg.get("filament_colour", [])))
    return dict(tm=tm, V=V, F=me.triangles.astype(np.int64), lab=lab, mixed=mixed, mixed_states=mixed_states,
                cfg=cfg, default_ext=default_ext, pauses=pauses, codes=Counter(codes), nhead=nhead,
                hexes=[h.lstrip("#").upper()[:6] for h in cfg.get("filament_colour", [])])


def layer_tops(cfg, zmax, layer=None):
    lh = float(layer or cfg.get("layer_height", 0.16))
    h0 = float(cfg.get("initial_layer_print_height", lh))
    n = int(math.ceil((zmax - h0) / lh + 1e-9)) + 1
    return h0 + lh * np.arange(n), lh


def shell_layers(cfg, lh):
    top = max(int(cfg.get("top_shell_layers", 0) or 0), int(math.ceil(float(cfg.get("top_shell_thickness", 0) or 0) / lh - 1e-9)))
    bot = max(int(cfg.get("bottom_shell_layers", 0) or 0), int(math.ceil(float(cfg.get("bottom_shell_thickness", 0) or 0) / lh - 1e-9)))
    return top, bot


# ----------------------------------------------------------------------------------------------------------------
# geometry helpers
# ----------------------------------------------------------------------------------------------------------------
def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-30)[:, None], a / 2


def edge_neighbours(F):
    """(M,3) edge-adjacent face per edge (-1 = none; non-manifold edges pair consecutive faces)."""
    M = len(F)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e.sort(1)
    key = e[:, 0] * (int(F.max()) + 1) + e[:, 1]
    o = np.argsort(key, kind="stable")
    ks = key[o]
    same = np.flatnonzero(ks[1:] == ks[:-1])
    nb = np.full(3 * M, -1, np.int64)
    a, b = o[same], o[same + 1]
    nb[a] = b % M
    nb[b] = a % M
    return nb.reshape(3, M).T


def display_up(args, path):
    if args.display_up:
        u = np.array([float(x) for x in args.display_up.split(",")]); return u / np.linalg.norm(u), "given"
    t = args.tilt_x
    src = "given"
    if t is None:
        m = re.search(r"tilt-?(\d+)", Path(path).name, re.I)
        t, src = (-float(m.group(1)), "file name") if m else (0.0, "straight (no tilt in the name)")
    a = math.radians(t)
    return np.array([0.0, -math.sin(a), math.cos(a)]), f"tilt-x {t:g} ({src})"


def directions(up, n_hemi=100, n_ring=24, seed=None):
    """Unit view directions (from the model towards the viewer): Fibonacci on the upper hemisphere + horizon ring."""
    if seed is not None:
        rng = np.random.default_rng(seed)
        d = rng.normal(size=(n_hemi * 3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        loc = d[(d[:, 2] >= 0)][:n_hemi]
    else:
        i = np.arange(n_hemi) + 0.5
        zz = i / n_hemi                      # uniform in z on the hemisphere
        phi = i * math.pi * (3 - math.sqrt(5))
        r = np.sqrt(1 - zz ** 2)
        loc = np.stack([r * np.cos(phi), r * np.sin(phi), zz], 1)
    ring = np.stack([np.cos(np.linspace(0, 2 * math.pi, n_ring, endpoint=False)),
                     np.sin(np.linspace(0, 2 * math.pi, n_ring, endpoint=False)), np.zeros(n_ring)], 1)
    loc = np.concatenate([loc, ring]) if n_ring else loc
    # local frame (z = display up) -> print frame
    z = up / np.linalg.norm(up)
    x = np.cross([0, 1.0, 0], z) if abs(z[1]) < 0.9 else np.cross([1.0, 0, 0], z)
    x /= np.linalg.norm(x); y = np.cross(z, x)
    return loc[:, :1] * x + loc[:, 1:2] * y + loc[:, 2:3] * z


class IdRenderer:
    """Orthographic face-id buffer, depth tested, no culling."""
    VS = "#version 330\nuniform mat4 mvp; in vec3 pos; void main(){ gl_Position = mvp * vec4(pos, 1.0); }"
    FS = ("#version 330\nout vec4 o; void main(){ int id = gl_PrimitiveID + 1; o = vec4(float(id & 255), "
          "float((id >> 8) & 255), float((id >> 16) & 255), float((id >> 24) & 255)) / 255.0; }")

    def __init__(self, V, F, res):
        from pipeline.render import _ctx
        self.ctx = _ctx()
        self.res = res
        self.c = (V.min(0) + V.max(0)) / 2
        self.R = float(np.linalg.norm(V - self.c, axis=1).max()) * 1.01
        self.prog = self.ctx.program(vertex_shader=self.VS, fragment_shader=self.FS)
        vbo = self.ctx.buffer(np.ascontiguousarray(V - self.c, np.float32).tobytes())
        ibo = self.ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
        self.fb = self.ctx.framebuffer(color_attachments=[self.ctx.renderbuffer((res, res), 4)],
                                       depth_attachment=self.ctx.depth_renderbuffer((res, res)))
        self.renderer = self.ctx.info.get("GL_RENDERER", "?")

    def ids(self, d):
        import moderngl
        f = -d / np.linalg.norm(d)
        s = np.cross(f, [0, 0, 1.0]) if abs(f[2]) < 0.99 else np.cross(f, [0, 1.0, 0])
        s /= np.linalg.norm(s); u = np.cross(s, f)
        m = np.eye(4)
        m[0, :3], m[1, :3], m[2, :3] = s / self.R, u / self.R, f / self.R
        self.prog["mvp"].write(m.T.astype("f4").tobytes())
        self.fb.use()
        self.ctx.enable(moderngl.DEPTH_TEST); self.ctx.disable(moderngl.CULL_FACE)
        self.fb.clear(0, 0, 0, 0, depth=1.0)
        self.vao.render()
        u = np.frombuffer(self.fb.read(components=4), "<u4")       # RGBA8 little-endian = id + 1
        return u[u > 0].astype(np.int64) - 1                          # face ids of the covered pixels

    @property
    def mm_per_px(self):
        return 2 * self.R / self.res


def visibility(V, F, N, dirs, res, grazing_deg, log=print):
    rd = IdRenderer(V, F, res)
    cmin = math.sin(math.radians(grazing_deg))
    seen = np.zeros(len(F), bool)
    t0 = time.time()
    for i, d in enumerate(dirs):
        mk = np.zeros(len(F), bool); mk[rd.ids(d)] = True
        ids = np.flatnonzero(mk)
        ok = np.abs(N[ids] @ d) > cmin
        seen[ids[ok]] = True
    log(f"  visibility: {len(dirs)} views at {res} px ({rd.mm_per_px:.3f} mm/px, {rd.renderer}), "
        f"{time.time() - t0:.0f} s; seen {seen.mean() * 100:.1f} % of faces")
    return seen, rd


# ----------------------------------------------------------------------------------------------------------------
# the plan
# ----------------------------------------------------------------------------------------------------------------
def spans(V, F, N, tops, top_sh, bot_sh, nz_shell=0.05):
    zf = V[F][:, :, 2]
    zlo, zhi = zf.min(1), zf.max(1)
    K = len(tops)
    lo = np.clip(np.searchsorted(tops, zlo - 1e-6, side="right"), 0, K - 1)
    hi = np.clip(np.searchsorted(tops, zhi + 1e-6, side="left"), 0, K - 1)
    hi = np.maximum(hi, lo)
    elo = np.where(N[:, 2] > nz_shell, np.maximum(lo - top_sh, 0), lo)
    ehi = np.where(N[:, 2] < -nz_shell, np.minimum(hi + bot_sh, K - 1), hi)
    return lo, hi, elo, ehi


def presence(lab, lo, hi, sel, K, nh, mixed_states=None):
    """(K, nh+1) bool: head h prints on layer k because a selected face spans it."""
    P = np.zeros((K + 1, nh + 1), np.int32)
    idx = np.flatnonzero(sel & (lab > 0))
    np.add.at(P, (lo[idx], lab[idx]), 1)
    np.add.at(P, (hi[idx] + 1, lab[idx]), -1)
    for i, st in (mixed_states or {}).items():
        if sel[i]:
            for s in st:
                if 0 < s <= nh:
                    P[lo[i], s] += 1; P[hi[i] + 1, s] -= 1
    return np.cumsum(P, 0)[:K] > 0


def span_and(mask, lo, hi):
    """bitwise AND of per-layer head masks over [lo, hi] per face."""
    out = np.full(len(lo), 0xFFFF, np.int64)
    span = int((hi - lo).max()) if len(lo) else 0
    for j in range(span + 1):
        k = np.minimum(lo + j, hi)
        out &= mask[k]
    return out


def bits(P):
    return (P.astype(np.int64) << np.arange(P.shape[1])[None]).sum(1)


def plan(D, hidden, lo, hi, elo, ehi, nb, log=print):
    lab, K, nh = D["lab"], D["K"], D["nhead"]
    cand = hidden & ~D["mixed"]
    keep = ~cand
    for it in range(50):
        P = presence(lab, lo, hi, keep, K, nh, D["mixed_states"])
        A = span_and(bits(P), elo, ehi)
        own_ok = ((A >> lab) & 1).astype(bool)
        forced = cand & ~keep & (own_ok | (A == 0))
        if not forced.any():
            break
        keep |= forced
    move = cand & ~keep
    new = lab.copy()
    un = np.zeros(len(lab), bool); un[move] = True
    idx = np.flatnonzero(move)
    for it in range(2000):
        if not len(idx):
            break
        nbi = nb[idx]
        nl = np.where(nbi >= 0, new[np.maximum(nbi, 0)], 0)
        valid = (nbi >= 0) & ~un[np.maximum(nbi, 0)] & (((A[idx, None] >> nl) & 1) == 1) & (nl > 0)
        votes = np.stack([((nl == h) & valid).sum(1) for h in range(nh + 1)], 1)
        best = votes.argmax(1)
        got = votes.max(1) > 0
        if not got.any():
            break
        new[idx[got]] = best[got]
        un[idx[got]] = False
        idx = idx[~got]
    if len(idx):     # no allowed neighbour reachable: the allowed head with the most kept faces on its layers
        cnt = np.bincount(lab[keep], minlength=nh + 1)
        for i in idx:
            opts = [h for h in range(1, nh + 1) if (A[i] >> h) & 1]
            new[i] = max(opts, key=lambda h: cnt[h])
    changed = new != lab
    log(f"  plan: {cand.sum():,} hidden faces, {keep[cand].sum():,} stay (head already printing there or no other "
        f"head possible), {changed.sum():,} repainted ({len(idx)} without an allowed neighbour)")
    return new, changed, P


def slot_report(D, lab_, seen, area, lo, hi):
    """visible area of every (layer, head) slot: face area split evenly over the layers the face spans."""
    K, nh = D["K"], D["nhead"]
    span = hi - lo + 1
    va = np.zeros((K, nh + 1)); ta = np.zeros((K, nh + 1))
    for j in range(int(span.max())):
        s_ = (span > j) & (lab_ > 0)
        k = lo[s_] + j
        np.add.at(ta, (k, lab_[s_]), area[s_] / span[s_])
        np.add.at(va, (k, lab_[s_]), np.where(seen[s_], area[s_] / span[s_], 0))
    pres = presence(lab_, lo, hi, np.ones(len(lab_), bool), K, nh)
    pres[:, 0] = False
    vis = va[pres]
    return {"slots": int(pres.sum()), "hidden_only": int((pres & (va <= 0)).sum()),
            "visible_lt": {str(t): int((pres & (va < t)).sum()) for t in (0.05, 0.2, 1.0)},
            "visible_mm2_percentiles_1_5_50": np.percentile(vis, [1, 5, 50]).round(3).tolist() if len(vis) else [],
            "_va": va, "_present": pres}


def est_changes(Pk):
    """Tool changes for per-layer head sets, Orca-like: start each layer with the head that ended the last one."""
    n, last = 0, None
    per = []
    for row in Pk:
        hs = [h for h in range(1, len(row)) if row[h]]
        c = len(hs) - 1 if hs else 0
        if last is not None and hs and last not in hs:
            c += 1
        if hs:
            last = hs[-1] if last not in hs else ([h for h in hs if h != last] or [last])[-1]
        per.append(max(c, 0))
    return sum(per), per


def pause_check(D, Pb, Pa, tops):
    out = []
    for z, h in D["pauses"]:
        k = int(np.searchsorted(tops, z - 1e-6))
        ok_b = not Pb[min(k, len(Pb) - 1), h]
        new_layers = int((Pa[:, h] & ~Pb[:, h]).sum())
        out.append({"z": z, "head": h, "layer": k, "head_absent_at_pause_before": bool(ok_b),
                    "head_absent_at_pause_after": bool(not Pa[min(k, len(Pa) - 1), h]), "layers_added": new_layers})
    return out


# ----------------------------------------------------------------------------------------------------------------
# writing
# ----------------------------------------------------------------------------------------------------------------
_TRI = re.compile(rb"<triangle\b[^>]*>")
_PC = re.compile(rb' paint_color="[^"]*"')
_V3 = re.compile(rb'v3="\d+"')


def write(src, dst, obj_entry, new, changed, default_ext, codes):
    t0 = time.time()
    with zipfile.ZipFile(src) as z:
        infos = z.infolist()
        body = z.read(obj_entry)
    drop_default = codes.get(CODES[default_ext - 1], 0) == 0 and codes.get("", 0) > 0
    want = {int(i): int(new[i]) for i in np.flatnonzero(changed)}
    parts, prev = [], 0
    for i, m in enumerate(_TRI.finditer(body)):
        if i in want:
            tag = m.group(0)
            st = want[i]
            tag = _PC.sub(b"", tag)
            if not (drop_default and st == default_ext):
                v3 = _V3.search(tag)
                tag = tag[:v3.end()] + b' paint_color="' + CODES[st - 1].encode() + b'"' + tag[v3.end():]
            parts += [body[prev:m.start()], tag]
            prev = m.end()
    n_tri = i + 1
    parts.append(body[prev:])
    out = b"".join(parts)
    with zipfile.ZipFile(dst, "w") as zo, zipfile.ZipFile(src) as zi:
        for inf in infos:
            data = out if inf.filename == obj_entry else zi.read(inf.filename)
            ni = zipfile.ZipInfo(inf.filename, inf.date_time)
            ni.compress_type, ni.external_attr, ni.create_system = inf.compress_type, inf.external_attr, inf.create_system
            zo.writestr(ni, data)
    print(f"  wrote {dst} ({n_tri:,} triangles, {len(want):,} repainted, {time.time() - t0:.0f} s)")
    return n_tri


# ----------------------------------------------------------------------------------------------------------------
# G-code stats
# ----------------------------------------------------------------------------------------------------------------
def gcode_stats(path):
    st = {"file": str(path)}
    per_layer = Counter()
    e_tool, e_tower = Counter(), Counter()
    heads_layer = {}
    tool, typ, layer = None, "", -1
    rx_ch = re.compile(r"; Change Tool(\d+) -> Tool(\d+) \(layer (-?\d+)\)")
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            c0 = ln[0]
            if c0 == "G":
                if (ln.startswith("G1 ") or ln.startswith("G2 ") or ln.startswith("G3 ")) and " E" in ln and (" X" in ln or " Y" in ln):
                    m = re.search(r" E(-?[0-9.]+)", ln)
                    if m:
                        e = float(m.group(1))
                        if e > 0 and tool is not None:
                            e_tool[tool] += e
                            if typ == "Prime tower":
                                e_tower[tool] += e
                            else:
                                heads_layer.setdefault(layer, set()).add(tool)
            elif c0 == "T" and ln[1:2].isdigit():
                tool = int(ln[1:].split()[0])
            elif c0 == ";":
                if ln.startswith(";TYPE:"):
                    typ = ln[6:].strip()
                elif ln.startswith(";LAYER_CHANGE"):
                    layer += 1
                elif ln.startswith("; Change Tool"):
                    m = rx_ch.match(ln)
                    if m and m.group(1) != m.group(2):
                        per_layer[int(m.group(3))] += 1
                elif ln.startswith("; total filament change"):
                    st["total_filament_change"] = int(ln.split("=")[1])
                elif ln.startswith("; estimated printing time (normal mode)"):
                    st["time"] = ln.split("=")[1].strip()
                elif ln.startswith("; filament used [g]"):
                    st["grams"] = [float(x) for x in ln.split("=")[1].split(",")]
                elif ln.startswith("; total filament used [g]"):
                    st["grams_total"] = float(ln.split("=")[1])
                elif ln.startswith("; total layers count"):
                    st["layers"] = int(ln.split("=")[1])
    st["changes_counted"] = sum(per_layer.values())
    hist = Counter(per_layer.get(k, 0) for k in range(max(per_layer) + 1 if per_layer else 0))
    st["changes_per_layer_hist"] = {str(k): v for k, v in sorted(hist.items())}
    st["layers_with_change"] = sum(1 for v in per_layer.values() if v)
    tot = sum(e_tool.values())
    st["extruded_mm"] = round(tot, 1)
    st["prime_tower_mm"] = round(sum(e_tower.values()), 1)
    st["prime_tower_share"] = round(sum(e_tower.values()) / tot, 4) if tot else 0
    st["heads_per_layer_hist"] = {str(k): v for k, v in sorted(Counter(len(s) for s in heads_layer.values()).items())}
    st["per_layer_changes"] = [per_layer.get(k, 0) for k in range(st.get("layers", 0))]
    st["_heads_layer"] = heads_layer
    return st


def secs(t):
    h = re.search(r"(\d+)h", t or ""); m = re.search(r"(\d+)m", t or ""); s = re.search(r"(\d+)s", t or "")
    d = re.search(r"(\d+)d", t or "")
    return sum(int(x.group(1)) * k for x, k in ((d, 86400), (h, 3600), (m, 60), (s, 1)) if x)


def compare(a, b):
    A, B = gcode_stats(a), gcode_stats(b)
    rows = [("filament changes (header)", A.get("total_filament_change"), B.get("total_filament_change")),
            ("layers with >= 1 change", A["layers_with_change"], B["layers_with_change"]),
            ("estimated time", A.get("time"), B.get("time")),
            ("grams per head", A.get("grams"), B.get("grams")),
            ("grams total", A.get("grams_total"), B.get("grams_total")),
            ("prime tower share of extrusion", A["prime_tower_share"], B["prime_tower_share"]),
            ("changes per layer histogram", A["changes_per_layer_hist"], B["changes_per_layer_hist"]),
            ("heads per layer histogram", A["heads_per_layer_hist"], B["heads_per_layer_hist"])]
    for r in rows:
        print(f"  {r[0]:34s} {str(r[1]):40s} -> {r[2]}")
    d = secs(B.get("time")) - secs(A.get("time"))
    print(f"  time saved {-d // 60} min; changes saved {A.get('total_filament_change', 0) - B.get('total_filament_change', 0)}")
    for X in (A, B):
        X.pop("per_layer_changes"); X.pop("_heads_layer")
    return {"before": A, "after": B, "time_saved_s": -d}


# ----------------------------------------------------------------------------------------------------------------
# proof renders
# ----------------------------------------------------------------------------------------------------------------
def phys_labels(D, lab, swap, V, F):
    """per-face index into a physical palette: head + which pause segment the face centroid is in."""
    zc = V[F][:, :, 2].mean(1)
    hexes = list(D["hexes"])
    key = {}
    pal = []
    out = np.zeros(len(lab), np.int16)
    for h in range(1, D["nhead"] + 1):
        ps = sorted(z for z, hh in D["pauses"] if hh == h)
        seq = [hexes[h - 1] if h - 1 < len(hexes) else "FF00FF"] + list(swap.get(h, []))
        while len(seq) < len(ps) + 1:
            seq.append("FF00FF")
        seg = np.searchsorted(np.array(ps), zc, side="right") if ps else np.zeros(len(zc), int)
        for s in range(len(ps) + 1):
            k = (h, s)
            key[k] = len(pal); pal.append("#" + seq[s])
        sel = lab == h
        out[sel] = np.array([key[(h, s)] for s in range(len(ps) + 1)])[seg[sel]]
    return out, pal, key


def cam_at(V, yaw, elev, W=900, H=1100, fov_deg=18.0):
    from pipeline.camera import Camera
    a, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])   # look direction
    lo, hi = V.min(0), V.max(0)
    tgt = (lo + hi) / 2
    rad = float(np.linalg.norm(hi - lo)) / 2
    dist = rad * 1.05 / math.tan(math.radians(fov_deg) / 2) / min(1.0, W / H)
    eye = tgt - d * dist
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), math.radians(fov_deg), W, H,
                  near=float(dist - rad * 1.2), far=float(dist + rad * 1.2))


def proof(D, new, changed, outdir, swap, log=print):
    from types import SimpleNamespace
    from PIL import Image, ImageDraw
    from pipeline.render import Renderer
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    V, F = D["V"].astype(np.float32), D["F"].astype(np.int32)
    la, pal, _ = phys_labels(D, np.where(D["lab"] > 0, D["lab"], D["default_ext"]), swap, V, F)
    lb, _, _ = phys_labels(D, np.where(new > 0, new, D["default_ext"]), swap, V, F)
    ra = Renderer(SimpleNamespace(V=V, F=F, L=la, hexes=pal, nf=len(F)), hexes=pal)
    rb = Renderer(SimpleNamespace(V=V, F=F, L=lb, hexes=pal, nf=len(F)), hexes=pal)
    res, tiles = {}, []
    for name, yaw, el in (("front", 0, 0), ("yaw+35", 35, 0), ("yaw-35", -35, 0), ("yaw+60", 60, 0),
                          ("yaw-60", -60, 0), ("back", 180, 0), ("above45", 0, 45)):
        cam = cam_at(V, yaw, el)
        ia, ib = ra.colour(cam, lit=True), rb.colour(cam, lit=True)
        dif = np.abs(ia.astype(int) - ib.astype(int)).max(2)
        ids = ra.ids(cam)
        hit = int(changed[ids[ids >= 0]].sum())
        res[name] = {"px_differ": int((dif > 0).sum()), "px_differ_gt24": int((dif > 24).sum()),
                     "repainted_faces_winning_a_pixel": hit}
        a_, b_ = Image.fromarray(ia), Image.fromarray(ib)
        for im, t in ((a_, f"{name} before"), (b_, f"{name} after: {res[name]['px_differ']} px differ")):
            ImageDraw.Draw(im).text((10, 10), t, fill=(0, 0, 0))
        tiles.append((a_, b_))
    w, h = tiles[0][0].size
    sheet = Image.new("RGB", (w * len(tiles), h * 2), "white")
    for i, (a_, b_) in enumerate(tiles):
        sheet.paste(a_, (i * w, 0)); sheet.paste(b_, (i * w, h))
    sheet = sheet.resize((sheet.width // 2, sheet.height // 2))
    sheet.save(outdir / "change_reduce_before_after.jpg", quality=88)
    log(f"  proof renders: {res}")
    return res


# ----------------------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ready", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--res", type=int, default=4096)
    ap.add_argument("--views", type=int, default=100, help="Fibonacci directions on the upper hemisphere")
    ap.add_argument("--ring", type=int, default=24, help="directions on the horizon")
    ap.add_argument("--grazing", type=float, default=10.0, help="deg: a face seen only flatter than this is not seen")
    ap.add_argument("--tilt-x", type=float, default=None)
    ap.add_argument("--display-up")
    ap.add_argument("--no-erode", action="store_true")
    ap.add_argument("--renders", help="folder for the before/after proof sheet")
    ap.add_argument("--swap", nargs="*", default=[], help="HEAD=HEX[,HEX] filament loaded at each pause, for renders")
    ap.add_argument("--verify-views", type=int, default=60)
    ap.add_argument("--gcode", nargs="+", help="stats of one G-code, or compare two")
    ap.add_argument("--gcode-before", help="a slice of the input: cross-check printed (head, layer) slots vs the paint")
    ap.add_argument("--sliver", type=float, default=0.0,
                    help="mm2: ALSO repaint visible faces of a head showing less than this on each layer they touch "
                         "(changes visible faces; off by default; one line x one layer = 0.42 x 0.16 = 0.067 mm2)")
    a = ap.parse_args(argv)
    if a.gcode:
        r = compare(*a.gcode) if len(a.gcode) == 2 else gcode_stats(a.gcode[0])
        if len(a.gcode) == 1:
            r.pop("per_layer_changes"); r.pop("_heads_layer"); print(json.dumps(r, indent=1))
        if a.json:
            Path(a.json).write_text(json.dumps(r, indent=1))
        return 0
    if not a.ready or (not a.out and not a.report_only):
        ap.error("READY.3mf and -o OUT.3mf (or --report-only)")
    t0 = time.time()
    D = load(a.ready)
    V, F = D["V"], D["F"]
    N, area = face_normals(V, F)
    tops, lh = layer_tops(D["cfg"], V[:, 2].max())
    D["K"] = len(tops)
    top_sh, bot_sh = shell_layers(D["cfg"], lh)
    up, upsrc = display_up(a, a.ready)
    print(f"{Path(a.ready).name}: {len(F):,} faces, {len(tops)} layers of {lh} mm, heads {D['nhead']}, default head "
          f"{D['default_ext']}, split (mixed) faces {D['mixed'].sum():,}, pauses {D['pauses']}, display up {np.round(up, 3)} "
          f"[{upsrc}], shells top {top_sh} / bottom {bot_sh} layers ({time.time() - t0:.0f} s)")
    dirs = directions(up, a.views, a.ring)
    seen, rd = visibility(V, F, N, dirs, a.res, a.grazing)
    hidden = ~seen
    if not a.no_erode:
        sv = np.zeros(len(V), bool); sv[F[seen].ravel()] = True
        hidden &= ~sv[F].any(1)
    print(f"  hidden faces {hidden.sum():,} ({area[hidden].sum():.0f} mm2 of {area.sum():.0f} mm2)")
    lo, hi, elo, ehi = spans(V, F, N, tops, top_sh, bot_sh)
    slots = slot_report(D, lab_=D["lab"], seen=~hidden, area=area, lo=lo, hi=hi)
    print(f"  (head, layer) slots {slots['slots']}: only hidden faces {slots['hidden_only']}; visible area < 0.05 mm2 "
          f"{slots['visible_lt'][ '0.05']}, < 0.2 mm2 {slots['visible_lt']['0.2']}, < 1 mm2 {slots['visible_lt']['1.0']}")
    if a.gcode_before:
        G = gcode_stats(a.gcode_before)["_heads_layer"]
        Pr = presence(D["lab"], lo, hi, np.ones(len(F), bool), D["K"], D["nhead"], D["mixed_states"])
        g_slots = {(k, t + 1) for k, ts in G.items() for t in ts if k >= 0}
        m_slots = {(k, h) for k, h in zip(*np.nonzero(Pr)) if h > 0}
        slots["gcode_slots"] = len(g_slots); slots["gcode_not_in_paint"] = len(g_slots - m_slots)
        slots["paint_not_in_gcode"] = len(m_slots - g_slots)
        print(f"  G-code cross-check: {len(g_slots)} slots printed vs {len(m_slots)} painted; printed but not painted "
              f"{slots['gcode_not_in_paint']} (support / shell projection), painted but dropped by Orca {slots['paint_not_in_gcode']}")
    if a.sliver > 0:     # opt-in: also repaint faces whose head shows < SLIVER mm2 on every layer they touch
        va = slots["_va"]
        sl = (va > -1) & (va < a.sliver) & slots["_present"]
        ok = np.ones(len(F), bool)
        for j in range(int((hi - lo).max()) + 1):
            k = np.minimum(lo + j, hi)
            ok &= sl[k, np.maximum(D["lab"], 0)]
        add = ok & ~hidden & ~D["mixed"]
        print(f"  --sliver {a.sliver}: {add.sum():,} visible faces ({area[add].sum():.2f} mm2) on sliver slots become repaintable")
        hidden |= add
    slots.pop("_va"); slots.pop("_present")
    nb = edge_neighbours(F)
    new, changed, _ = plan(D, hidden, lo, hi, elo, ehi, nb)
    allf = np.ones(len(F), bool)
    Pb = presence(D["lab"], lo, hi, allf, D["K"], D["nhead"], D["mixed_states"])
    Pa = presence(new, lo, hi, allf, D["K"], D["nhead"], D["mixed_states"])
    Pbe = presence(D["lab"], elo, ehi, allf, D["K"], D["nhead"], D["mixed_states"])
    Pae = presence(new, elo, ehi, allf, D["K"], D["nhead"], D["mixed_states"])
    added = int((Pa & ~Pb).sum()) + int((Pae & ~Pbe).sum())
    cb, _ = est_changes(Pbe); ca, _ = est_changes(Pae)
    hb = Counter(Pbe[:, 1:].sum(1)); ha = Counter(Pae[:, 1:].sum(1))
    pc = pause_check(D, Pbe, Pae, tops)
    zc = V[F][:, :, 2].mean(1)
    moves = []
    for (f_, t_), n in Counter(zip(D["lab"][changed].tolist(), new[changed].tolist())).most_common():
        sel = changed & (D["lab"] == f_) & (new == t_)
        moves.append({"from_head": f_, "to_head": t_, "faces": int(n), "mm2": round(float(area[sel].sum()), 2),
                      "z_mm": [round(float(zc[sel].min()), 2), round(float(zc[sel].max()), 2)]})
    rep = {"slots": slots, "file": str(a.ready), "faces": int(len(F)), "layers": int(D["K"]), "display_up": up.round(4).tolist(),
           "display_up_source": upsrc, "views": len(dirs), "res": a.res, "mm_per_px": round(rd.mm_per_px, 4),
           "grazing_deg": a.grazing, "hidden_faces": int(hidden.sum()), "hidden_mm2": round(float(area[hidden].sum()), 1),
           "repainted_faces": int(changed.sum()), "repainted_mm2": round(float(area[changed].sum()), 2),
           "moves": moves, "head_layer_slots_added": added,
           "est_changes_before": cb, "est_changes_after": ca,
           "heads_per_layer_before": {str(k): v for k, v in sorted(hb.items())},
           "heads_per_layer_after": {str(k): v for k, v in sorted(ha.items())},
           "head_layers_before": [int(x) for x in Pbe[:, 1:].sum(0)], "head_layers_after": [int(x) for x in Pae[:, 1:].sum(0)],
           "pauses": pc, "shell_layers": [top_sh, bot_sh]}
    print(f"  estimated tool changes (head sets per layer, shell-extended) {cb} -> {ca}; head-layer slots added {added}")
    print(f"  heads per layer before {rep['heads_per_layer_before']} after {rep['heads_per_layer_after']}")
    for m_ in moves[:12]:
        print(f"    T{m_['from_head']} -> T{m_['to_head']}: {m_['faces']:,} faces, {m_['mm2']} mm2, z {m_['z_mm']}")
    for p in pc:
        print(f"    pause {p['z']} T{p['head']}: head absent before {p['head_absent_at_pause_before']} after "
              f"{p['head_absent_at_pause_after']}, layers added {p['layers_added']}")
    # a pause the paint model already sees inside a head's run (shell-extended spans are conservative) is reported,
    # never blamed on the repaint: fail only when the repaint makes a pause worse
    if added or any(p["layers_added"] or (p["head_absent_at_pause_before"] and not p["head_absent_at_pause_after"])
                    for p in pc):
        print("FAIL: a head was added to a layer or a pause window broke; nothing written")
        if a.json:
            Path(a.json).write_text(json.dumps(rep, indent=1))
        return 1
    if changed.any() and a.verify_views:
        vd = directions(up, a.verify_views, 12, seed=7)
        cmin = math.sin(math.radians(a.grazing))
        hit_any, hit_ok = 0, 0
        cidx = changed
        for d in vd:
            mk = np.zeros(len(F), bool); mk[rd.ids(d)] = True
            c = np.flatnonzero(mk & cidx)
            hit_any += len(c); hit_ok += int((np.abs(N[c] @ d) > cmin).sum())
        rep["verify"] = {"views": len(vd), "repainted_faces_winning_a_pixel": hit_any, "of_which_not_grazing": hit_ok}
        print(f"  cross-check from {len(vd)} other directions: repainted faces winning a pixel {hit_any} "
              f"(not grazing {hit_ok})")
    swap = {}
    for s in a.swap:
        h, v = s.split("="); swap[int(h)] = [x.strip().lstrip("#").upper() for x in v.split(",")]
    if a.renders and changed.any():
        rep["proof"] = proof(D, new, changed, a.renders, swap)
    if not a.report_only and changed.any():
        rep["out"] = str(a.out)
        write(a.ready, a.out, D["tm"].obj_entry, new, changed, D["default_ext"], D["codes"])
        # read back: geometry and support paint identical, only the planned faces changed
        E = load(a.out)
        same_geo = np.array_equal(E["F"], D["F"]) and np.allclose(E["V"], D["V"])
        diff = E["lab"] != D["lab"]
        rep["readback"] = {"geometry_identical": bool(same_geo), "faces_differ": int(diff.sum()),
                           "only_planned": bool(np.array_equal(diff, changed)),
                           "labels_match_plan": bool(np.array_equal(E["lab"], new))}
        print(f"  read back: {rep['readback']}")
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    print(f"done in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
