"""r8 pot: ONE insertion path over its WHOLE length.  Sub-assembly: the pot is glued into the saint's hand first (part 1
is not in the way), then saint+pot slide into part 1 along +y.  For direction d: t_clear = travel after which the
uncarved pot never meets the saint again (sampled every 0.25 mm up to 40 mm); pot' = pot - U_{t=0..t_clear}(saint - t d)
(saint cropped to the swept box).  Reports removed mm3 / %, and the full-path check (pot' + t d vs saint, every 0.25 mm).
usage: r8_pot.py POT SAINT OUT dx,dy,dz"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]; import meshops
t0 = time.time()
pot, sa, out = sys.argv[1:4]; d = np.array([float(x) for x in sys.argv[4].split(",")]); d /= np.linalg.norm(d)
def mk(z, fid=None):
    f = z["f"].astype(np.uint32); fid = np.arange(len(f), dtype=np.uint32) if fid is None else fid
    return m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C", copy=True), tri_verts=np.array(f, order="C", copy=True), face_id=fid))
P = np.load(pot); Mp = mk(P); PID = int(np.asarray(Mp.to_mesh().run_original_id)[0])
lo = P["v"].min(0); hi = P["v"].max(0); TMAX = 40.0
blo = np.minimum(lo, lo + TMAX * d) - 1.5; bhi = np.maximum(hi, hi + TMAX * d) + 1.5
Ms = mk(np.load(sa)) ^ m3.Manifold.cube(tuple((bhi - blo).tolist())).translate(tuple(blo.tolist()))
ts = np.arange(0.0, TMAX + 1e-9, 0.25)
hit = np.array([(Mp.translate(tuple((t * d).tolist())) ^ Ms).volume() for t in ts])
t_clear = float(ts[np.flatnonzero(hit > 1e-3)[-1]] + 0.5) if (hit > 1e-3).any() else 0.0
sweep = [Ms.translate(tuple((-t * d).tolist())) for t in np.arange(0.0, t_clear + 1e-9, 0.25)]
C = Mp - m3.Manifold.batch_boolean(sweep, m3.OpType.Add) if sweep else Mp
parts = sorted(C.decompose(), key=lambda p: -p.volume()); C = parts[0]
chk = np.array([(C.translate(tuple((t * d).tolist())) ^ Ms).volume() for t in np.arange(0.0, t_clear + 2.0, 0.1)])
o = C.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
orig = np.repeat(ro, np.diff(ri) // 3); isp = orig == PID
l = np.full(len(f), -1, np.int64); l[isp] = P["l"][np.clip(fid[isp], 0, len(P["f"]) - 1)]
cap = np.zeros(len(f), bool); cap[isp] = P["cap"][np.clip(fid[isp], 0, len(P["f"]) - 1)].astype(bool)
cc = v[f].mean(1)
if (~isp).any(): l[~isp] = l[isp][cKDTree(cc[isp]).query(cc[~isp], workers=-1)[1]]
np.savez(out, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap, carved=~isp)
ar = meshops.face_areas(v, f)
rep = {"dir": np.round(d, 4).tolist(), "t_clear_mm": t_clear, "pot_mm3": round(Mp.volume(), 1), "removed_mm3": round(Mp.volume() - C.volume(), 1),
       "removed_pct": round(100 * (Mp.volume() - C.volume()) / Mp.volume(), 2), "carved_mm2": round(float(ar[~isp].sum()), 1),
       "dropped_bodies_mm3": [round(p.volume(), 3) for p in parts[1:4]], "full_path_max_overlap_mm3": round(float(chk.max()), 4), "sec": round(time.time() - t0, 1)}
print(json.dumps(rep)); json.dump(rep, open(out.replace(".npz", ".json"), "w"), indent=1)
