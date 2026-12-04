#!/usr/bin/env python3
"""Face & Replay Benchmark across the 4 real figurine jobs (read-only on main projects/).

Starts from each job's EARLY model (before owner circles) or evaluates any candidate .npz,
reporting:
  1. Owner-circle regression fixtures (`pipeline.fixtures.check`, non-todo & all, face vs body)
  2. Object/boundary checks (`pipeline.objects.check`, e.g. couple bride teeth)
  3. Topology & 3D leak/speck/raggedness metrics (whole model + face zones)
  4. Per-head quantitative face audit (10 real heads across 4 jobs):
       - Eye L/R opening width, height, area, and % asymmetry
       - Iris radius, iris/opening ratio, L/R iris difference
       - Inner & outer sclera white margins (mm) around each iris
       - Catchlight detection, area, and L/R same-side check
       - Upper lash coverage & continuity
       - Teeth component count & area
       - Brow L/R area, continuity, and symmetry
  5. Optional GPU autocheck findings (`--autocheck`)
  6. Multi-yaw inspection sheets (`--render`): yaw 0, +-35, +-60, +-90, 180 side-by-side
     with grey sculpt (identical cameras) and the approved art.

Usage:
  python scripts/face_bench.py --job all --stage early --out projects/bench/early --render
  python scripts/face_bench.py --job couple --model projects/exp/couple_g1.npz --out projects/bench/g1 --render
  python scripts/face_bench.py --compare projects/bench/early/summary.json projects/bench/g1/summary.json
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import meshops  # noqa: E402
from pipeline import boundary as B  # noqa: E402
from pipeline import fixtures as FX  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline import objects as OB  # noqa: E402
from pipeline.camera import Camera  # noqa: E402
from pipeline.render import Renderer  # noqa: E402

DEFAULT_DATA_ROOT = Path(r"C:\Users\tejas\Documents\figurines\projects")
FACE_CORE_WORDS = ("eye", "brow", "lash", "teeth", "mouth", "lip", "moustache", "lens")
HAIR_BEARD_WORDS = ("hair", "beard", "sideburn", "temple", "fringe", "ear", "cheek", "forehead", "chin", "nape")
AUDIT_YAWS = (0, -35, 35, -60, 60, -90, 90, 180)


# ------------------------------------------------------------------ job registry ---
def job_specs(root: Path):
    """Read-only locations of the 4 real jobs (early, mid, reference, fixtures, art)."""
    return {
        "family_70th": {
            "dir": root / "family_70th_birthday",
            "style": "pixar",
            "height_mm": 150.0,
            "palette": root / "family_70th_birthday/color/palette.json",
            "names": ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"],
            "early": {
                "mesh": root / "family_70th_birthday/color/printable.npz",
                "labels": root / "family_70th_birthday/color/labels.npy",
                "person": root / "family_70th_birthday/color/person.npy",
            },
            "art": {
                "mesh": root / "family_70th_birthday/color/printable.npz",
                "labels": root / "family_70th_birthday/color/labels_art.npy",
                "person": root / "family_70th_birthday/color/person.npy",
            },
            "ref": {
                "npz": root / "family_70th_birthday/color_r14/final_r15.npz",
                "person": root / "family_70th_birthday/color/person.npy",
            },
            "circles": root / "family_70th_birthday/color/circles_before_r14.json",
            "circles_all": root / "family_70th_birthday/color/circles.json",
            "objects": None,
            "approved": root / "family_70th_birthday/approved/family70_nobase_v1.png",
            "frame_src": ("eye_frames", root / "family_70th_birthday/color_r14/eye_frames.json"),
            "teeth_people": {"dad", "mom"},
            "glasses_people": {"grandpa", "grandma", "boy"},
            "person_order": ["grandpa", "grandma", "dad", "girl", "mom", "boy"],
        },
        "couple": {
            "dir": root / "couple_gown_sherwani",
            "style": "pixar",
            "height_mm": 150.0,
            "palette": root / "couple_gown_sherwani/color/palette.json",
            "names": ["skin", "black", "white", "gold", "purple"],
            "early": {
                "mesh": root / "couple_gown_sherwani/color/printable.npz",
                "labels": root / "couple_gown_sherwani/color/labels.npy",
                "person": root / "couple_gown_sherwani/color/person.npy",
            },
            "r1": {
                "npz": root / "couple_gown_sherwani/color/whole/final.npz",
                "person": root / "couple_gown_sherwani/color/person.npy",
            },
            "r4g": {
                "npz": root / "couple_gown_sherwani/color/whole/final_r4g.npz",
                "person": root / "couple_gown_sherwani/color/person.npy",
            },
            "ref": {
                "npz": root / "couple_gown_sherwani/color/whole/r5u.npz",
                "person": None,
            },
            "circles": root / "couple_gown_sherwani/circles.json",
            "circles_all": root / "couple_gown_sherwani/circles.json",
            "objects": root / "couple_gown_sherwani/objects.json",
            "approved": root / "couple_gown_sherwani/approved/couple_v2.png",
            # fixtures & objects live in 130 mm part frame: V_130 = V_150 * (130/150) + [0, 0, -0.8667]
            "fixture_scale_from_150": (130.0 / 150.0, -0.8667),
            "frame_src": ("r4_frames", root / "couple_gown_sherwani/color/r4/frames.json"),
            "teeth_people": {"bride"},
            "glasses_people": set(),
            "person_order": ["bride", "groom"],
        },
        "white_tee_jeans": {
            "dir": root / "white_tee_jeans",
            "style": "pixar",
            "height_mm": 120.0,
            "palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B"],
            "names": ["skin", "black", "white", "jeans"],
            "early": {
                "mesh": root / "white_tee_jeans/color/printable.npz",
                "labels": root / "white_tee_jeans/color/materials.npy",
            },
            "r1": {
                "npz": root / "white_tee_jeans/color/r1keep/white_tee_jeans.npz",
            },
            "ref": {
                "npz": root / "white_tee_jeans/color/final/white_tee_jeans.npz",
            },
            "circles": root / "white_tee_jeans/circles_120.json",
            "circles_130": root / "white_tee_jeans/circles.json",
            "circles_all": root / "white_tee_jeans/circles_120.json",
            "objects": root / "white_tee_jeans/objects.json",
            "approved": root / "white_tee_jeans/approved/white_tee_jeans_front.png",
            "frame_src": ("measure", root / "white_tee_jeans/intake/measure.json"),
            "teeth_people": {"person1"},
            "glasses_people": set(),
        },
        "teal_shirt_bust": {
            "dir": root / "teal_shirt_bust",
            "style": "semi_real",
            "height_mm": 120.0,
            "palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#4B5320", "#FFCC33"],
            "names": ["skin", "black", "white", "shirt", "gold"],
            "early": {
                "mesh": root / "teal_shirt_bust/color/printable.npz",
                "labels": root / "teal_shirt_bust/color/materials.npy",
            },
            "clean": {
                "mesh": root / "teal_shirt_bust/color/printable.npz",
                "labels": root / "teal_shirt_bust/color/clean.npy",
            },
            "ref": {
                "npz": root / "teal_shirt_bust/color/final/teal_shirt_bust.npz",
            },
            "circles": root / "teal_shirt_bust/circles.json",
            "circles_all": root / "teal_shirt_bust/circles.json",
            "objects": root / "teal_shirt_bust/objects.json",
            "approved": root / "teal_shirt_bust/approved/teal_shirt_bust_front.png",
            "frame_src": ("measure", root / "teal_shirt_bust/intake/measure.json"),
            "teeth_people": {"person1"},
            "glasses_people": set(),
        },
    }


# ------------------------------------------------------------------ loading ---
def load_job_model(spec, stage="early", model_path=None):
    """Load (MD.Model, protect_mask_or_None, person_or_None) for a job stage or custom .npz."""
    hexes = MD.read_palette(spec["palette"])
    protect = None
    person = None
    if model_path is not None:
        p = Path(model_path)
        z = np.load(p)
        V = np.asarray(z["v"], np.float32)
        F = np.asarray(z["f"], np.int32)
        L = np.asarray(z["l"]).astype(np.int16)
        par = np.asarray(z["parent"]) if "parent" in z.files else None
        for pk in ("protect", "prot"):
            if pk in z.files:
                protect = np.asarray(z[pk], bool)
                break
        if "person" in z.files:
            person = np.asarray(z["person"], np.int8)
        elif par is not None and spec.get("early", {}).get("person") and Path(spec["early"]["person"]).is_file():
            pbase = np.load(spec["early"]["person"])
            if par.max() < len(pbase):
                person = pbase[par].astype(np.int8)
        return MD.Model(V, F, L, hexes, None, par, str(p)), protect, person

    if stage not in spec:
        raise ValueError(f"Unknown stage '{stage}' (available: {[k for k in ('early','art','clean','r1','r4g','ref') if k in spec]})")
    st = spec[stage]
    if "npz" in st:
        p = Path(st["npz"])
        z = np.load(p)
        V = np.asarray(z["v"], np.float32)
        F = np.asarray(z["f"], np.int32)
        L = np.asarray(z["l"]).astype(np.int16)
        par = np.asarray(z["parent"]) if "parent" in z.files else None
        for pk in ("protect", "prot"):
            if pk in z.files:
                protect = np.asarray(z[pk], bool)
                break
        if st.get("person") and par is not None and Path(st["person"]).is_file():
            pbase = np.load(st["person"])
            if par.max() < len(pbase):
                person = pbase[par].astype(np.int8)
        return MD.Model(V, F, L, hexes, None, par, str(p)), protect, person

    z = np.load(st["mesh"])
    V = np.asarray(z["v"], np.float32)
    F = np.asarray(z["f"], np.int32)
    L = np.load(st["labels"]).astype(np.int16)
    if st.get("person") and Path(st["person"]).is_file():
        person = np.load(st["person"]).astype(np.int8)
    return MD.Model(V, F, L, hexes, None, np.arange(len(F), dtype=np.int32), f"{st['mesh'].name}+{st['labels'].name}"), None, person


def load_reference_heads(spec, model_height):
    """Read-only reference head frames -> dict[pid] = {origin, right, up, normal, interocular_mm, eye_l_3d, eye_r_3d}.

    Always scaled to `model_height` relative to the job's working frame.
    """
    kind, path = spec["frame_src"]
    if not Path(path).is_file():
        return {}
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    if kind == "eye_frames":
        # family_70th: pairs <name>_R (screen left) and <name>_L (screen right)
        people = []
        for k in d:
            nm = k.rsplit("_", 1)[0]
            if nm not in people:
                people.append(nm)
        for nm in people:
            eR, eL = d[f"{nm}_R"], d[f"{nm}_L"]
            pL = np.asarray(eR["c"], float)  # viewer's left = person's right
            pR = np.asarray(eL["c"], float)  # viewer's right = person's left
            org = 0.5 * (pL + pR)
            eu = pR - pL
            iod = float(np.linalg.norm(eu))
            eu /= max(iod, 1e-9)
            n_avg = np.asarray(eR["n"], float) + np.asarray(eL["n"], float)
            en = n_avg - (n_avg @ eu) * eu
            en /= max(float(np.linalg.norm(en)), 1e-9)
            ev = np.cross(en, eu)
            if ev[2] < 0:
                ev = -ev
            out[nm] = {
                "origin": org, "right": eu, "up": ev, "normal": en,
                "interocular_mm": iod, "eye_l_3d": pL, "eye_r_3d": pR,
            }
    elif kind == "r4_frames":
        # couple_gown_sherwani: bride & groom frames in 150 mm model coords
        sc = model_height / 150.0
        for nm in ("bride", "groom"):
            if nm not in d:
                continue
            f = d[nm]
            org = np.asarray(f["origin"], float) * sc
            eu = np.asarray(f["right"], float); eu /= np.linalg.norm(eu)
            ev = np.asarray(f["up"], float); ev /= np.linalg.norm(ev)
            en = np.asarray(f["normal"], float); en /= np.linalg.norm(en)
            iod = 14.9 * sc if nm == "groom" else 14.0 * sc
            out[nm] = {
                "origin": org, "right": eu, "up": ev, "normal": en,
                "interocular_mm": iod,
                "eye_l_3d": org - 0.5 * iod * eu, "eye_r_3d": org + 0.5 * iod * eu,
            }
    elif kind == "measure":
        base_h = float(d.get("height_mm", spec["height_mm"]))
        sc = model_height / base_h if base_h > 0 else 1.0
        for pid, hd in (d.get("heads") or {}).items():
            if "origin" not in hd:
                continue
            org = np.asarray(hd["origin"], float) * sc
            eu = np.asarray(hd["right"], float); eu /= np.linalg.norm(eu)
            ev = np.asarray(hd["up"], float); ev /= np.linalg.norm(ev)
            en = np.asarray(hd["normal"], float); en /= np.linalg.norm(en)
            iod = float(hd.get("interocular_mm", 14.0)) * sc
            out[pid] = {
                "origin": org, "right": eu, "up": ev, "normal": en,
                "interocular_mm": iod,
                "eye_l_3d": org - 0.5 * iod * eu, "eye_r_3d": org + 0.5 * iod * eu,
            }
    return out


# ------------------------------------------------------------------ fixture + object checks ---
def fixture_category(fx):
    txt = f"{fx.get('id', '')} {fx.get('note', '')}".lower()
    if any(w in txt for w in FACE_CORE_WORDS):
        return "face_core"
    if any(w in txt for w in HAIR_BEARD_WORDS):
        return "hair_beard"
    return "body"


def model_in_fixture_frame(model: MD.Model, spec):
    """Transform model vertices into the job's circles/objects coordinate frame if needed."""
    h = float(model.V[:, 2].max() - model.V[:, 2].min())
    if "fixture_scale_from_150" in spec and h > 138.0:
        sc, dz = spec["fixture_scale_from_150"]
        V2 = model.V.astype(np.float64) * sc
        V2[:, 2] += dz
        return MD.Model(V2.astype(np.float32), model.F, model.L, model.hexes, model.share, model.parent, model.source), h
    return model, h


def run_fixtures(model: MD.Model, spec):
    m_fx, h = model_in_fixture_frame(model, spec)
    cpath = spec.get("circles")
    if "circles_130" in spec and h > 125.0:
        cpath = spec["circles_130"]
    if not cpath or not Path(cpath).is_file():
        return {"total": 0, "pass": 0, "fail": 0, "non_todo_total": 0, "non_todo_pass": 0}
    c = FX.load(cpath)
    rows, n_fail = FX.check([m_fx], c)
    fx_by_id = {f["id"]: f for f in c["fixtures"]}
    non_todo = [r for r in rows if r["kind"] != "todo"]
    nt_pass = sum(1 for r in non_todo if r["status"] == "PASS")
    by_cat = {}
    by_round = {}
    failed_face = []
    for r in rows:
        fx = fx_by_id.get(r["id"], {})
        cat = fixture_category(fx)
        rnd = str(fx.get("round", "?"))
        for bucket, key in ((by_cat, cat), (by_round, rnd)):
            b = bucket.setdefault(key, {"pass": 0, "fail": 0, "todo": 0})
            if r["kind"] == "todo":
                b["todo"] += 1
            elif r["status"] == "PASS":
                b["pass"] += 1
            else:
                b["fail"] += 1
        if r["status"] == "FAIL" and r["kind"] != "todo" and cat == "face_core":
            failed_face.append({"id": r["id"], "kind": r["kind"], "detail": r["detail"], "note": r.get("note", "")})
    return {
        "file": str(Path(cpath).name),
        "total": len(rows),
        "pass": len(rows) - n_fail,
        "fail": n_fail,
        "non_todo_total": len(non_todo),
        "non_todo_pass": nt_pass,
        "by_category": by_cat,
        "by_round": by_round,
        "failed_face_core": failed_face,
    }


def run_objects(model: MD.Model, spec):
    opath = spec.get("objects")
    if not opath or not Path(opath).is_file():
        return {"total": 0, "pass": 0, "fail": 0, "rows": []}
    d = json.loads(Path(opath).read_text(encoding="utf-8"))
    if not (d.get("objects") or d.get("pairs") or d.get("boundaries")):
        return {"total": 0, "pass": 0, "fail": 0, "rows": []}
    m_fx, _ = model_in_fixture_frame(model, spec)
    rows, n_fail = OB.check([(m_fx, {})], OB.load(opath))
    return {"total": len(rows), "pass": len(rows) - n_fail, "fail": int(n_fail), "rows": rows}


# ------------------------------------------------------------------ 3D topology, islands, raggedness ---
def mesh_metrics(model: MD.Model, protect=None, person=None, heads=None):
    """Topology + 3D islands (<1.5 mm2) + face-zone raggedness."""
    V = model.V.astype(np.float64)
    F = model.F.astype(np.int64)
    L = model.L.astype(np.int64)
    # Single edge sort gives BOTH topology counts and face adjacency (2x faster on 6M+ meshes)
    nv = len(V)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    lo = np.minimum(e[:, 0], e[:, 1])
    hi = np.maximum(e[:, 0], e[:, 1])
    key = lo * nv + hi
    fid = np.tile(np.arange(len(F), dtype=np.int32), 3)
    order = np.argsort(key, kind="mergesort")
    key = key[order]; fid = fid[order]
    del e, lo, hi, order
    chg = np.flatnonzero(np.r_[True, key[1:] != key[:-1], True])
    cnt = np.diff(chg)
    open_e = int((cnt == 1).sum())
    nm_e = int((cnt > 2).sum())
    pair_starts = chg[:-1][cnt == 2]
    fa = fid[pair_starts]
    fb = fid[pair_starts + 1]
    del key, fid, chg, cnt, pair_starts
    _, area = meshops.face_normals_areas(V, F)
    micro = int((area < 1e-8).sum())

    # Whole-model islands (<1.5 mm2)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    same = L[fa] == L[fb]
    if person is not None and len(person) == len(F):
        same &= person[fa] == person[fb]
    n_comp, cc = connected_components(
        coo_matrix((np.ones(int(same.sum()), np.int8), (fa[same], fb[same])), shape=(len(F), len(F))),
        directed=False,
    )
    ca = np.bincount(cc, weights=area, minlength=n_comp)
    small = (ca < 1.5) & (ca > 1e-6)
    isl_all_n = int(small.sum())
    isl_all_mm2 = round(float(ca[small].sum()), 2)
    if protect is not None and len(protect) == len(F):
        prot_comp = np.bincount(cc, weights=protect.astype(np.float64), minlength=n_comp) > 0
        small_u = small & ~prot_comp
        isl_unprot_n = int(small_u.sum())
        isl_unprot_mm2 = round(float(ca[small_u].sum()), 2)
    else:
        isl_unprot_n, isl_unprot_mm2 = isl_all_n, isl_all_mm2

    # Face-zone raggedness & face islands (fast local submesh around every head)
    face_wig_num = face_rms_sq = face_len = 0.0
    face_isl_n = 0
    face_isl_mm2 = 0.0
    if heads:
        cen = V[F].mean(1)
        fmask = np.zeros(len(F), bool)
        for hd in heads.values():
            r_head = max(18.0, 1.8 * hd["interocular_mm"])
            fmask |= np.linalg.norm(cen - hd["origin"][None], axis=1) < r_head
        fids = np.flatnonzero(fmask)
        if len(fids):
            topo = B.Topo(V, F, fids)
            Lf = L[fids]
            pf = person[fids] if (person is not None and len(person) == len(F)) else None
            ccf, caf, _ = B.components(topo, Lf, group=pf)
            nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
            edge_c = np.unique(ccf[nb < 3])
            sf = (caf < 1.5) & (caf > 0.01)
            sf[edge_c] = False
            if protect is not None and len(protect) == len(F):
                pc = np.bincount(ccf, weights=protect[fids].astype(float), minlength=len(caf)) > 0
                sf &= ~pc
            face_isl_n = int(sf.sum())
            face_isl_mm2 = round(float(caf[sf].sum()), 2)
            ulabs = [int(x) for x in np.unique(Lf)]
            for i in range(len(ulabs)):
                for j in range(i + 1, len(ulabs)):
                    rg = B.raggedness(topo, Lf, ulabs[i], ulabs[j])
                    ln = rg["length_mm"] - rg.get("fragment_mm", 0.0)
                    if ln > 0:
                        face_len += ln
                        face_wig_num += rg["wiggle"] * ln
                        face_rms_sq += (rg["rms_mm"] ** 2) * ln

    return {
        "faces": int(len(F)),
        "vertices": int(len(V)),
        "open_edges": open_e,
        "nonmanifold_edges": nm_e,
        "micro_faces": micro,
        "islands_all_n": isl_all_n,
        "islands_all_mm2": isl_all_mm2,
        "islands_unprot_n": isl_unprot_n,
        "islands_unprot_mm2": isl_unprot_mm2,
        "face_islands_unprot_n": face_isl_n,
        "face_islands_unprot_mm2": face_isl_mm2,
        "face_boundary_mm": round(face_len, 1),
        "face_wiggle": round(face_wig_num / face_len, 3) if face_len > 0 else 0.0,
        "face_rms_mm": round(math.sqrt(face_rms_sq / face_len), 4) if face_len > 0 else 0.0,
    }


# ------------------------------------------------------------------ per-head quantitative face audit ---
def _ortho_face_maps(V, F, L, origin, eu, ev, en, half_u, half_v, ppm=40.0):
    """Orthographic face-frame label map + face-ID map + height map via moderngl."""
    import moderngl as gl
    try:
        ctx = gl.create_standalone_context(backend="egl")
    except Exception:
        ctx = gl.create_standalone_context()
    vs = """#version 330
    uniform vec3 O; uniform vec3 EU; uniform vec3 EV; uniform vec3 EN; uniform vec3 half_;
    in vec3 pos; out float vh;
    void main(){ vec3 q = pos - O; vh = dot(q, EN);
      gl_Position = vec4(dot(q, EU)/half_.x, dot(q, EV)/half_.y, -vh/half_.z, 1.0); }"""
    fs = """#version 330
    in float vh; out vec4 o;
    void main(){ o = vec4(vh, float(gl_PrimitiveID + 1), 0.0, 1.0); }"""
    prog = ctx.program(vertex_shader=vs, fragment_shader=fs)
    W = max(int(round(2 * half_u * ppm)), 16)
    H = max(int(round(2 * half_v * ppm)), 16)
    depth = float(np.linalg.norm(np.ptp(V, 0))) + 10.0
    for nm, val in (("O", origin), ("EU", eu), ("EV", ev), ("EN", en)):
        prog[nm].value = tuple(float(x) for x in val)
    prog["half_"].value = (float(half_u), float(half_v), depth)
    vbo = ctx.buffer(np.ascontiguousarray(V, np.float32).tobytes())
    ibo = ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    fb = ctx.framebuffer([ctx.texture((W, H), 4, dtype="f4")], ctx.depth_renderbuffer((W, H)))
    fb.use()
    ctx.enable(gl.DEPTH_TEST)
    ctx.disable(gl.CULL_FACE)
    fb.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
    vao.render()
    a = np.frombuffer(fb.read(components=4, dtype="f4"), np.float32).reshape(H, W, 4)[::-1]
    fb.release(); vao.release(); vbo.release(); ibo.release(); ctx.release()
    ids = np.rint(a[..., 1]).astype(np.int32) - 1
    hm = np.where(ids >= 0, a[..., 0], np.nan)
    lm = np.where(ids >= 0, L[np.clip(ids, 0, len(L) - 1)], -1).astype(np.int16)
    return lm, ids, hm


def _analyse_one_eye(lm, white_idx, black_idx, skin_idx, cx_px, cy_px, iod_px, ppm, style):
    """Measure one eye directly from the unlit face-frame label map (model-agnostic)."""
    H, W = lm.shape
    ru = int(0.42 * iod_px)
    rv = int(0.32 * iod_px)
    x0, x1 = max(0, int(cx_px - ru)), min(W, int(cx_px + ru))
    y0, y1 = max(0, int(cy_px - rv)), min(H, int(cy_px + rv))
    sub = lm[y0:y1, x0:x1]
    if sub.size == 0:
        return {"found": False}
    wh = sub == white_idx
    if not wh.any():
        return {"found": False}
    # Main sclera + eye white region: connect white components within 0.25*iod of window centre
    # (an iris splits sclera into left/right wedges + catchlight!)
    sy, sx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
    mcx, mcy = cx_px - x0, cy_px - y0
    near_eye = ((sx - mcx) / max(0.38 * iod_px, 4)) ** 2 + ((sy - mcy) / max(0.28 * iod_px, 4)) ** 2 <= 1.0
    wh_eye = wh & near_eye
    if not wh_eye.any():
        return {"found": False}
    # Bridge white pieces across the black iris (morphological closing restricted to white|black)
    wb = (sub == white_idx) | (sub == black_idx)
    # Find sclera pieces (excluding tiny noise < 0.08 mm2 unless catchlight)
    wl, wn = ndi.label(wh_eye)
    wsz = np.bincount(wl.ravel())
    min_sclera_px = max(3, int(0.15 * ppm * ppm))
    big_w = np.isin(wl, np.flatnonzero(wsz >= min_sclera_px)[1:])
    if not big_w.any():
        big_w = wh_eye
    # Exclude black outside the eye (glasses rims, brows, hair) by finding the black pixels
    # lying between/adjacent to sclera pieces inside the convex hull of sclera+iris
    # First dilate sclera to touch the iris, keep black connected within the eye core
    ys_w, xs_w = np.nonzero(big_w)
    wx0, wx1 = int(xs_w.min()), int(xs_w.max())
    wy0, wy1 = int(ys_w.min()), int(ys_w.max())
    # Opening = convex hull of sclera pieces intersected with (white|black), plus filled holes
    # Careful: on semi-real eyes where iris touches top/bottom lid, hull of sclera alone can be slightly narrow vertically;
    # include black pixels inside the horizontal span [wx0, wx1] and vertical span [wy0 - 0.08*iod, wy1 + 0.08*iod]
    pad_y = int(0.06 * iod_px)
    eye_box = np.zeros_like(wh)
    eye_box[max(0, wy0 - pad_y):min(sub.shape[0], wy1 + pad_y + 1), wx0:wx1 + 1] = True
    # Sclera + iris pixels: black inside the sclera horizontal span that lies BELOW the upper lash ridge
    # Separate iris from lash cleanly: iris pixels sit strictly inside the sclera's convex-x envelope OR
    # have sclera/catchlight on left & right (or within the fitted circle).
    from skimage.morphology import convex_hull_image
    # Dilate big_w by 1 px to touch iris, then check black columns that span between white left/right
    sclera_hull = convex_hull_image(big_w)
    # Iris candidate: black inside sclera_hull (or within 2 px of it vertically inside [wx0, wx1])
    blk = (sub == black_idx) & near_eye
    iris_cand = blk & ndi.binary_dilation(sclera_hull, iterations=max(1, int(0.15 * ppm))) & eye_box
    # Remove thin horizontal upper lash strip by opening iris_cand with a disk of r = min(0.35mm, 0.05*iod)
    r_open = max(2, int(min(0.45 if style == "pixar" else 0.30, 0.045 * iod_px / ppm) * ppm))
    yy, xx = np.mgrid[-r_open:r_open + 1, -r_open:r_open + 1]
    dk = (xx * xx + yy * yy) <= r_open * r_open
    iris_core = ndi.binary_opening(iris_cand, structure=dk)
    iris_mask = np.zeros_like(wh)
    if iris_core.any():
        il, inum = ndi.label(iris_core)
        isz = np.bincount(il.ravel())[1:]
        # pick largest compact black blob near centre
        best_i = 1 + int(np.argmax(isz))
        # grow back into iris_cand without crossing thin necks
        iris_seed = il == best_i
        # distance from iris centroid to estimate equivalent circle
        iy, ix = ndi.center_of_mass(iris_seed)
        iris_mask = ndi.binary_dilation(iris_seed, structure=dk) & iris_cand
        # Catchlight: white pixels strictly inside convex hull of iris_mask (works even if catchlight sits near upper lid!)
        iris_hull = convex_hull_image(iris_mask)
        iris_filled = ndi.binary_fill_holes(iris_mask | (iris_hull & (sub == white_idx) & ~ndi.binary_dilation(sub == skin_idx, iterations=2)))
        # Catchlight = small white piece inside iris_filled (area < 40% of iris) whose border is predominantly black
        w_in = iris_filled & (sub == white_idx)
        wl_c, wn_c = ndi.label(w_in)
        catch = np.zeros_like(wh)
        if wn_c:
            best_c = None
            for ci in range(1, wn_c + 1):
                cm = wl_c == ci
                ca_px = int(cm.sum())
                ca_mm2 = ca_px / (ppm * ppm)
                if ca_px < 4 or ca_mm2 < 0.06 or ca_px > 0.45 * iris_filled.sum():
                    continue
                cy_t, cx_t = np.nonzero(cm)
                rmax = float(np.hypot(cx_t - cx_t.mean(), cy_t - cy_t.mean()).max()) + 0.5
                compact = ca_px / (math.pi * rmax * rmax)
                if compact < 0.32:
                    continue
                ring = ndi.binary_dilation(cm, iterations=2) & ~cm
                blk_share = float((sub[ring] == black_idx).mean()) if ring.any() else 0.0
                if blk_share >= 0.55 and (best_c is None or ca_px > best_c[0]):
                    best_c = (ca_px, cm)
            if best_c is not None:
                catch = best_c[1]
    else:
        iris_filled = np.zeros_like(wh)
        catch = np.zeros_like(wh)
        ix, iy = float(xs_w.mean()), float(ys_w.mean())

    opening = big_w | iris_filled
    opening = ndi.binary_fill_holes(opening)
    oy, ox = np.nonzero(opening)
    open_w = float((ox.max() - ox.min() + 1) / ppm)
    open_h = float((oy.max() - oy.min() + 1) / ppm)
    open_area = float(opening.sum() / (ppm * ppm))

    # Height at iris column
    col_ok = np.abs(ox - ix) <= max(1, int(0.05 * ppm))
    open_h_iris = float((oy[col_ok].max() - oy[col_ok].min() + 1) / ppm) if col_ok.any() else open_h

    iris_area = float(iris_filled.sum() / (ppm * ppm))
    if iris_filled.any():
        iy_all, ix_all = np.nonzero(iris_filled)
        # horizontal half-width of iris is unaffected by lid clipping -> true radius!
        iris_r_x = 0.5 * (ix_all.max() - ix_all.min() + 1) / ppm
        iris_r_eq = math.sqrt(iris_area / math.pi)
        iris_r = max(iris_r_x, iris_r_eq)
        icx, icy = float(ix_all.mean()), float(iy_all.mean())
        left_white = float((ix_all.min() - ox.min()) / ppm)
        right_white = float((ox.max() - ix_all.max()) / ppm)
    else:
        iris_r, icx, icy = 0.0, float(ox.mean()), float(oy.mean())
        left_white = right_white = 0.0

    # Catchlight check
    catch_area = float(catch.sum() / (ppm * ppm))
    catch_dx = catch_dy = 0.0
    if catch_area >= 0.04:
        cy_c, cx_c = ndi.center_of_mass(catch)
        catch_dx = float((cx_c - icx) / ppm)
        catch_dy = float((icy - cy_c) / ppm)  # + = up

    # Upper lash: black pixels directly above opening (within 1.5 mm above top edge)
    open_dil = ndi.binary_dilation(opening, iterations=max(2, int(1.3 * ppm)))
    # strictly above opening midline
    ymid = float(oy.mean())
    lash = blk & open_dil & ~opening & (sy < ymid)
    # Keep components touching the upper edge of opening
    touch_open = ndi.binary_dilation(opening, iterations=2) & ~opening & (sy < ymid)
    ll, ln = ndi.label(lash)
    keep_l = np.unique(ll[touch_open & (ll > 0)])
    lash = np.isin(ll, keep_l) if len(keep_l) else np.zeros_like(wh)
    lash_area = float(lash.sum() / (ppm * ppm))

    return {
        "found": True,
        "open_w_mm": round(open_w, 2),
        "open_h_mm": round(open_h, 2),
        "open_h_iris_mm": round(open_h_iris, 2),
        "open_area_mm2": round(open_area, 2),
        "iris_r_mm": round(iris_r, 2),
        "iris_ratio": round(iris_r / max(open_h_iris, 0.1), 3),
        "left_white_mm": round(max(0.0, left_white), 2),
        "right_white_mm": round(max(0.0, right_white), 2),
        "catchlight_mm2": round(catch_area, 2),
        "catchlight_dx": round(catch_dx, 2),
        "catchlight_dy": round(catch_dy, 2),
        "lash_area_mm2": round(lash_area, 2),
    }


def _analyse_mouth_brows(lm, white_idx, black_idx, skin_idx, opx, iod_px, ppm, has_teeth):
    """Quick brow & mouth metrics in the face-frame label map."""
    H, W = lm.shape
    ox, oy = opx
    out = {}
    # Brows: search above each eye
    for side, sx in (("brow_l", -0.5), ("brow_r", 0.5)):
        cx = ox + sx * iod_px
        x0, x1 = max(0, int(cx - 0.50 * iod_px)), min(W, int(cx + 0.50 * iod_px))
        y0, y1 = max(0, int(oy - 0.72 * iod_px)), max(1, int(oy - 0.22 * iod_px))
        sub = lm[y0:y1, x0:x1]
        # exclude hair touching top border
        blk = sub == black_idx
        bl, bn = ndi.label(blk)
        top_ids = set(np.unique(bl[0, :])) - {0}
        bmask = blk & ~np.isin(bl, list(top_ids))
        # also keep largest piece if brow touched hair only at one corner? report pieces
        bl2, bn2 = ndi.label(bmask)
        sz = np.bincount(bl2.ravel())[1:] if bn2 else np.array([])
        real = sz[sz >= int(0.3 * ppm * ppm)]
        out[side] = {
            "area_mm2": round(float(bmask.sum() / (ppm * ppm)), 2),
            "pieces": int(len(real)),
            "touched_top": bool(len(top_ids) > 0),
        }

    # Mouth / teeth
    mx0, mx1 = max(0, int(ox - 0.70 * iod_px)), min(W, int(ox + 0.70 * iod_px))
    my0, my1 = max(0, int(oy + 0.55 * iod_px)), min(H, int(oy + 1.35 * iod_px))
    msub = lm[my0:my1, mx0:mx1]
    if msub.size:
        wh = msub == white_idx
        tl, tn = ndi.label(wh)
        tsz = np.bincount(tl.ravel())[1:] if tn else np.array([])
        real_t = tsz[tsz >= max(2, int(0.1 * ppm * ppm))]
        t_area = float(wh.sum() / (ppm * ppm))
        t_w = t_h = 0.0
        if wh.any():
            ty, tx = np.nonzero(wh)
            t_w = float((tx.max() - tx.min() + 1) / ppm)
            t_h = float((ty.max() - ty.min() + 1) / ppm)
        out["mouth"] = {
            "expect_teeth": bool(has_teeth),
            "teeth_pieces": int(len(real_t)),
            "teeth_area_mm2": round(t_area, 2),
            "teeth_w_mm": round(t_w, 2),
            "teeth_h_mm": round(t_h, 2),
        }
    return out


def audit_faces(model: MD.Model, spec, heads, person=None):
    """Measure eye L/R symmetry, inner white gap, catchlight consistency, brows & teeth on every head."""
    names = spec["names"]
    skin_idx = names.index("skin")
    black_idx = names.index("black")
    white_idx = names.index("white")
    ppm = 40.0
    per_head = {}
    summary = {"heads": 0, "eyes_found": 0, "max_open_area_diff_pct": 0.0, "max_iris_r_diff_pct": 0.0,
               "min_inner_white_mm": 99.0, "catchlight_ok": 0, "catchlight_checked": 0}

    for pid, hd in heads.items():
        org, eu, ev, en, iod = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        hu, hv_up, hv_dn = 1.45 * iod, 1.25 * iod, 1.75 * iod
        centre = org + ev * (hv_up - hv_dn) / 2
        hv = (hv_up + hv_dn) / 2
        # Filter mesh to local head sphere for speed & zero occlusion from neighbours
        c_v = model.V
        near_v = np.linalg.norm(c_v - org[None], axis=1) < 2.6 * iod
        f_keep = near_v[model.F].all(1)
        fids = np.flatnonzero(f_keep)
        if not len(fids):
            continue
        Fs = model.F[fids]
        used, inv = np.unique(Fs, return_inverse=True)
        Vs = model.V[used]
        F_loc = inv.reshape(-1, 3).astype(np.int32)
        L_loc = model.L[fids]

        lm, _, _ = _ortho_face_maps(Vs, F_loc, L_loc, centre, eu, ev, en, hu, hv, ppm=ppm)
        opx = (hu * ppm - 0.5, hv_up * ppm - 0.5)
        iod_px = iod * ppm
        eL = _analyse_one_eye(lm, white_idx, black_idx, skin_idx, opx[0] - 0.5 * iod_px, opx[1], iod_px, ppm, spec["style"])
        eR = _analyse_one_eye(lm, white_idx, black_idx, skin_idx, opx[0] + 0.5 * iod_px, opx[1], iod_px, ppm, spec["style"])
        mb = _analyse_mouth_brows(lm, white_idx, black_idx, skin_idx, opx, iod_px, ppm, pid in spec.get("teeth_people", set()))

        sym = {}
        summary["heads"] += 1
        if eL.get("found") and eR.get("found"):
            summary["eyes_found"] += 2
            a_diff = abs(eL["open_area_mm2"] - eR["open_area_mm2"]) / max(eL["open_area_mm2"], eR["open_area_mm2"], 1e-6) * 100.0
            w_diff = abs(eL["open_w_mm"] - eR["open_w_mm"]) / max(eL["open_w_mm"], eR["open_w_mm"], 1e-6) * 100.0
            h_diff = abs(eL["open_h_mm"] - eR["open_h_mm"]) / max(eL["open_h_mm"], eR["open_h_mm"], 1e-6) * 100.0
            r_diff = abs(eL["iris_r_mm"] - eR["iris_r_mm"]) / max(eL["iris_r_mm"], eR["iris_r_mm"], 1e-6) * 100.0
            # Inner corner: right side of viewer-left eye (eL), left side of viewer-right eye (eR)
            in_L, out_L = eL["right_white_mm"], eL["left_white_mm"]
            in_R, out_R = eR["left_white_mm"], eR["right_white_mm"]
            min_in = min(in_L, in_R)
            if spec["style"] == "pixar":
                summary["catchlight_checked"] += 1
                c_both = (eL["catchlight_mm2"] >= 0.08) and (eR["catchlight_mm2"] >= 0.08)
                same_side = c_both and (eL["catchlight_dx"] * eR["catchlight_dx"] > 0) and (eL["catchlight_dy"] > 0) and (eR["catchlight_dy"] > 0)
                if same_side:
                    summary["catchlight_ok"] += 1
            else:
                # semi-real: NO catchlight (RULES 4.10)
                summary["catchlight_checked"] += 1
                same_side = (eL["catchlight_mm2"] < 0.05) and (eR["catchlight_mm2"] < 0.05)
                if same_side:
                    summary["catchlight_ok"] += 1
            sym = {
                "open_area_diff_pct": round(a_diff, 1),
                "open_w_diff_pct": round(w_diff, 1),
                "open_h_diff_pct": round(h_diff, 1),
                "iris_r_diff_pct": round(r_diff, 1),
                "inner_white_L_R_mm": [in_L, in_R],
                "outer_white_L_R_mm": [out_L, out_R],
                "catchlight_rule_ok": bool(same_side),
            }
            summary["max_open_area_diff_pct"] = max(summary["max_open_area_diff_pct"], sym["open_area_diff_pct"])
            summary["max_iris_r_diff_pct"] = max(summary["max_iris_r_diff_pct"], sym["iris_r_diff_pct"])
            summary["min_inner_white_mm"] = min(summary["min_inner_white_mm"], min_in)
        else:
            summary["eyes_found"] += int(bool(eL.get("found"))) + int(bool(eR.get("found")))
        per_head[pid] = {"eye_l": eL, "eye_r": eR, "symmetry": sym, **mb}

    if summary["min_inner_white_mm"] > 90:
        summary["min_inner_white_mm"] = None
    return {"summary": summary, "heads": per_head}


# ------------------------------------------------------------------ multi-yaw renders ---
def _yaw_camera(origin, eu, ev, en, yaw_deg, half_mm, size=480):
    """Long-lens perspective camera rotated `yaw_deg` around head `ev` (up) axis."""
    a = math.radians(yaw_deg)
    # forward = from camera to target = -outward
    out = math.cos(a) * en + math.sin(a) * eu
    f = -out / max(float(np.linalg.norm(out)), 1e-9)
    s = np.cross(f, ev)
    s /= max(float(np.linalg.norm(s)), 1e-9)
    up = np.cross(s, f)
    fov = math.radians(10.0)
    dist = half_mm / math.tan(fov / 2)
    eye = origin - f * dist
    return Camera(eye.tolist(), f.tolist(), s.tolist(), up.tolist(), fov, size, size,
                  near=float(dist * 0.2), far=float(dist * 3.0))


def _make_pal(hexes):
    from pipeline.model import hex_rgb
    pal = [tuple(hex_rgb(h) / 255.0) for h in hexes][:32]
    pal += [(1.0, 0.0, 1.0)] * (32 - len(pal))
    return pal


def _release_renderer(R: Renderer):
    for attr in ("vao", "vbo", "ibo", "tex", "prog", "ctx"):
        obj = getattr(R, attr, None)
        if obj is not None:
            try:
                obj.release()
            except Exception:
                pass


def render_audit_sheets(model: MD.Model, spec, heads, out_dir: Path, tag: str, person=None):
    """Render per-head multi-yaw sheets (0, +-35, +-60, +-90, 180) next to grey sculpt + approved art."""
    out_dir.mkdir(parents=True, exist_ok=True)
    # Preview skin hex (RULES 9.10) for visual inspection
    vis_hex = list(model.hexes)
    for i, h in enumerate(vis_hex):
        if h.upper() == "#E6BAA8":
            vis_hex[i] = "#DEA485"
    pal_col = _make_pal(vis_hex)
    pal_clay = _make_pal(["#BDBDBD"] * max(len(vis_hex), 1))

    art_img = None
    if spec.get("approved") and Path(spec["approved"]).is_file():
        art_img = np.asarray(Image.open(spec["approved"]).convert("RGB"))

    written = []
    # 1. Whole-model turnaround at all 8 yaws (colour over grey sculpt; ONE renderer, swap palette!)
    R = Renderer(model, vis_hex)
    lo, hi = model.V.min(0).astype(float), model.V.max(0).astype(float)
    cen = 0.5 * (lo + hi)
    half_m = 0.55 * float(max(hi[2] - lo[2], np.linalg.norm((hi - lo)[:2])))
    row_c, row_g = [], []
    for yaw in AUDIT_YAWS:
        cam = _yaw_camera(cen, np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0]), yaw, half_m, size=380)
        R.prog["pal"].value = pal_col
        ic = R.colour(cam, lit=True, ss=2)
        R.prog["pal"].value = pal_clay
        ig = R.colour(cam, lit=True, ss=2)
        cv2.putText(ic, f"yaw {yaw:+d}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 20, 20), 2)
        row_c.append(ic); row_g.append(ig)
    sheet = np.concatenate([np.concatenate(row_c, 1), np.concatenate(row_g, 1)], 0)
    if art_img is not None:
        ah = sheet.shape[0]
        aw = int(round(art_img.shape[1] * ah / art_img.shape[0]))
        art_r = cv2.resize(art_img, (aw, ah), interpolation=cv2.INTER_AREA)
        sheet = np.concatenate([art_r, sheet], 1)
    p_all = out_dir / f"{tag}_turnaround_all.jpg"
    Image.fromarray(sheet).save(p_all, quality=92)
    written.append(str(p_all))

    # 2. Per-head close-up sheets at all 8 yaws (isolate person when multi-person so side views are unobstructed!)
    person_order = spec.get("person_order")
    if person is None or person_order is None or len(person) != len(model.F):
        for pid, hd in heads.items():
            org, eu, ev, en, iod = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
            tgt = org - 0.15 * iod * ev
            half_h = 1.45 * iod
            rc, rg = [], []
            for yaw in AUDIT_YAWS:
                cam = _yaw_camera(tgt, eu, ev, en, yaw, half_h, size=360)
                R.prog["pal"].value = pal_col
                ic = R.colour(cam, lit=True, ss=2)
                R.prog["pal"].value = pal_clay
                ig = R.colour(cam, lit=True, ss=2)
                cv2.putText(ic, f"{pid} {yaw:+d}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (20, 20, 20), 2)
                rc.append(ic); rg.append(ig)
            hs = np.concatenate([np.concatenate(rc, 1), np.concatenate(rg, 1)], 0)
            p_h = out_dir / f"{tag}_head_{pid}.jpg"
            Image.fromarray(hs).save(p_h, quality=92)
            written.append(str(p_h))
        _release_renderer(R)
    else:
        _release_renderer(R)
        for pid, hd in heads.items():
            org, eu, ev, en, iod = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
            if pid in person_order:
                pidx = person_order.index(pid)
                fids = np.flatnonzero(person == pidx)
            else:
                near_v = np.linalg.norm(model.V - org[None], axis=1) < 3.0 * iod
                fids = np.flatnonzero(near_v[model.F].all(1))
            if not len(fids):
                continue
            Fs = model.F[fids]
            used, inv = np.unique(Fs, return_inverse=True)
            sub_m = MD.Model(model.V[used], inv.reshape(-1, 3).astype(np.int32), model.L[fids], vis_hex, None, None, "")
            Rh = Renderer(sub_m, vis_hex)
            tgt = org - 0.15 * iod * ev
            half_h = 1.45 * iod
            rc, rg = [], []
            for yaw in AUDIT_YAWS:
                cam = _yaw_camera(tgt, eu, ev, en, yaw, half_h, size=360)
                Rh.prog["pal"].value = pal_col
                ic = Rh.colour(cam, lit=True, ss=2)
                Rh.prog["pal"].value = pal_clay
                ig = Rh.colour(cam, lit=True, ss=2)
                cv2.putText(ic, f"{pid} {yaw:+d}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (20, 20, 20), 2)
                rc.append(ic); rg.append(ig)
            _release_renderer(Rh)
            hs = np.concatenate([np.concatenate(rc, 1), np.concatenate(rg, 1)], 0)
            p_h = out_dir / f"{tag}_head_{pid}.jpg"
            Image.fromarray(hs).save(p_h, quality=92)
            written.append(str(p_h))
    return written


# ------------------------------------------------------------------ optional autocheck ---
def run_autocheck_score(model: MD.Model, protect=None, angles=(0, -40, 40, -90, 90, 180)):
    import autocheck as AC
    sc = AC.Scene(model.V, model.F, model.L, model.hexes, protect)
    allf = AC.run(sc, angles, fix=False, rounds=1, kinds=("island", "strand", "jaggy", "contact"), log=lambda *_: None)
    found = allf[0]
    by = {}
    leaks_05 = 0
    for f in found:
        by[f["kind"]] = by.get(f["kind"], 0) + 1
        if f["area_mm2"] >= 0.5:
            leaks_05 += 1
    return {"total": len(found), "leaks_ge_05mm2": leaks_05, "by_kind": by}


# ------------------------------------------------------------------ single-job eval ---
def evaluate_job(job_name, spec, stage="early", model_path=None, out_dir: Path | None = None,
                 do_autocheck=False, do_render=False):
    t0 = time.time()
    model, protect, person = load_job_model(spec, stage=stage, model_path=model_path)
    h = float(model.V[:, 2].max() - model.V[:, 2].min())
    heads = load_reference_heads(spec, h)
    fx = run_fixtures(model, spec)
    ob = run_objects(model, spec)
    mm = mesh_metrics(model, protect=protect, person=person, heads=heads)
    fa = audit_faces(model, spec, heads, person=person)
    ac = run_autocheck_score(model, protect=protect) if do_autocheck else None
    renders = []
    if do_render and out_dir is not None:
        r_tag = f"{job_name}_{Path(model_path).stem}" if model_path is not None else f"{job_name}_{stage}"
        renders = render_audit_sheets(model, spec, heads, out_dir / "renders", r_tag, person=person)

    res = {
        "job": job_name,
        "stage": stage if model_path is None else Path(model_path).name,
        "source": model.source,
        "height_mm": round(h, 2),
        "elapsed_s": round(time.time() - t0, 1),
        "fixtures": fx,
        "objects": ob,
        "mesh": mm,
        "faces": fa,
        "autocheck": ac,
        "renders": renders,
    }
    del model, protect, person
    gc.collect()
    return res


def print_table(results):
    hdr = f"{'job':16s} {'stage':10s} {'fx_pass':>10s} {'face_fx':>9s} {'obj':>6s} {'isl_u':>6s} {'f_wig':>6s} {'eye_A%':>7s} {'iris_r%':>7s} {'in_wh':>6s} {'catch':>6s} {'ac>=.5':>7s}"
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        fx = r["fixtures"]
        fc = fx.get("by_category", {}).get("face_core", {"pass": 0, "fail": 0})
        fc_tot = fc["pass"] + fc["fail"]
        ob = r["objects"]
        mm = r["mesh"]
        fs = r["faces"]["summary"]
        ac = r.get("autocheck")
        in_wh = f"{fs['min_inner_white_mm']:.2f}" if fs["min_inner_white_mm"] is not None else "-"
        ac_s = str(ac["leaks_ge_05mm2"]) if ac else "-"
        print(
            f"{r['job']:16s} {r['stage'][:10]:10s} "
            f"{fx['non_todo_pass']:>4d}/{fx['non_todo_total']:<5d} "
            f"{fc['pass']:>4d}/{fc_tot:<4d} "
            f"{ob['pass']:>2d}/{ob['total']:<3d} "
            f"{mm['islands_unprot_n']:>6d} "
            f"{mm['face_wiggle']:>6.3f} "
            f"{fs['max_open_area_diff_pct']:>6.1f}% "
            f"{fs['max_iris_r_diff_pct']:>6.1f}% "
            f"{in_wh:>6s} "
            f"{fs['catchlight_ok']:>2d}/{fs['catchlight_checked']:<3d} "
            f"{ac_s:>7s}"
        )


def compare_reports(p_base: Path, p_new: Path):
    a = {r["job"]: r for r in json.loads(p_base.read_text())["results"]}
    b = {r["job"]: r for r in json.loads(p_new.read_text())["results"]}
    print(f"Compare: {p_base}  ->  {p_new}")
    for j in sorted(set(a) & set(b)):
        ra, rb = a[j], b[j]
        fa, fb = ra["fixtures"], rb["fixtures"]
        sa, sb = ra["faces"]["summary"], rb["faces"]["summary"]
        print(
            f"  {j:16s} fx: {fa['non_todo_pass']}/{fa['non_todo_total']} -> {fb['non_todo_pass']}/{fb['non_todo_total']} | "
            f"isl_u: {ra['mesh']['islands_unprot_n']} -> {rb['mesh']['islands_unprot_n']} | "
            f"f_wig: {ra['mesh']['face_wiggle']:.3f} -> {rb['mesh']['face_wiggle']:.3f} | "
            f"eyeA%: {sa['max_open_area_diff_pct']:.1f} -> {sb['max_open_area_diff_pct']:.1f} | "
            f"irisR%: {sa['max_iris_r_diff_pct']:.1f} -> {sb['max_iris_r_diff_pct']:.1f} | "
            f"catch: {sa['catchlight_ok']}/{sa['catchlight_checked']} -> {sb['catchlight_ok']}/{sb['catchlight_checked']}"
        )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    ap.add_argument("--job", default="all", help="family_70th | couple | white_tee_jeans | teal_shirt_bust | all (or comma list)")
    ap.add_argument("--stage", default="early", help="early | art | clean | r1 | r4g | ref")
    ap.add_argument("--model", type=Path, help="evaluate a custom candidate .npz (requires a single --job)")
    ap.add_argument("--out", type=Path, help="directory for summary.json and optional renders")
    ap.add_argument("--autocheck", action="store_true", help="also run 6-view GPU autocheck")
    ap.add_argument("--render", action="store_true", help="save 8-yaw colour vs grey sculpt + art sheets")
    ap.add_argument("--compare", nargs=2, type=Path, metavar=("BASE_JSON", "NEW_JSON"))
    args = ap.parse_args(argv)

    if args.compare:
        compare_reports(args.compare[0], args.compare[1])
        return 0

    specs = job_specs(args.data_root)
    jobs = list(specs.keys()) if args.job == "all" else [x.strip() for x in args.job.split(",")]
    if args.model and len(jobs) != 1:
        raise SystemExit("--model requires a single --job")

    results = []
    for j in jobs:
        if j not in specs:
            raise SystemExit(f"Unknown job '{j}'; choices: {list(specs)}")
        print(f"=== evaluating {j} ({args.model.name if args.model else args.stage}) ===", flush=True)
        r = evaluate_job(j, specs[j], stage=args.stage, model_path=args.model,
                         out_dir=args.out, do_autocheck=args.autocheck, do_render=args.render)
        results.append(r)

    print()
    print_table(results)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        out_json = args.out / "summary.json"
        out_json.write_text(json.dumps({"results": results}, indent=1), encoding="utf-8")
        print(f"\nwrote {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
