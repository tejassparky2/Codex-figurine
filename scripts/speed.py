#!/usr/bin/env python3
"""Speed helpers: use the GPU (CuPy, RTX 3050) and all CPU threads (Numba, process pools) from any job script.

Owner 2026-12-05: "You can install on gpu just use both cpu and gpu effectively always to speedup".
Measured on the couple groom part (3.37 M faces, e3d venv):
    face centroids/normals/areas   numpy 0.683 s   CuPy 0.014 s   (x49)
    colour-boundary faces          numpy 0.258 s   Numba 12 threads 0.028 s   (x9)
    renders (moderngl)             Intel UHD -> RTX 3050 via sitecustomize.py SHIM_MCCOMPAT (memory gpu-render-nvidia)

Rules of thumb (docs/RULES.md 8.6):
  - Big array math over all faces/vertices (cross products, norms, gathers, masks, distance to a point set):
    `xp = speed.xp()` and write it once for numpy/cupy, or call face_geometry().
  - Per-element loops (adjacency walks, flood fills, histograms): Numba @njit(parallel=True) with prange.
  - Independent jobs (views, parts, circles, slices): pmap() over processes, one per core.
  - Geometry edits on a 3 M-face part: crop() the faces near the spot, work on the small mesh, splice() it back.
  - KD-trees: scipy cKDTree(...).query(..., workers=-1) uses every thread.
  - Falls back to numpy / serial when CuPy or Numba is missing, so scripts never depend on the GPU being there.

    python scripts/speed.py            # self-test + device info
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

try:
    import cupy as _cp
    _cp.cuda.runtime.getDeviceCount()
    HAVE_GPU = True
except Exception:  # no CuPy, no driver, no device
    _cp = None
    HAVE_GPU = False

try:
    import numba as _nb
    HAVE_NUMBA = True
except Exception:
    _nb = None
    HAVE_NUMBA = False

CORES = os.cpu_count() or 1


def xp(gpu: bool = True):
    """The array module to use: cupy when a GPU is there (and gpu=True), else numpy."""
    return _cp if (gpu and HAVE_GPU) else np


def to_dev(a, gpu: bool = True):
    return _cp.asarray(a) if (gpu and HAVE_GPU) else np.asarray(a)


def to_host(a):
    return _cp.asnumpy(a) if (HAVE_GPU and isinstance(a, _cp.ndarray)) else np.asarray(a)


def face_geometry(V, F, gpu: bool = True):
    """-> (centroids (M,3), unit normals (M,3), areas (M,)) as numpy float64, computed on the GPU when there is one."""
    m = xp(gpu)
    Vd = to_dev(np.asarray(V, np.float64), gpu)
    Fd = to_dev(np.asarray(F, np.int64), gpu)
    T = Vd[Fd]
    n = m.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    a2 = m.linalg.norm(n, axis=1)
    nn = n / m.maximum(a2, 1e-20)[:, None]
    return to_host(T.mean(1)), to_host(nn), to_host(0.5 * a2)


def solve_spd(M, B, x0=None, maxiter=60, rtol=1e-4, gpu: bool = True):
    """Solve M X = B (M sparse symmetric positive definite, B (n,) or (n, k)) by conjugate gradients.
    On the GPU (CuPy) when there is one and it has room, else scipy on the CPU.  Used for heat smoothing of
    per-face fields: (area + t * Laplacian) x = area * field."""
    B2 = B[:, None] if B.ndim == 1 else B
    X0 = None if x0 is None else (x0[:, None] if x0.ndim == 1 else x0)
    if gpu and HAVE_GPU:
        try:
            import cupyx.scipy.sparse as csp
            import cupyx.scipy.sparse.linalg as cla
            Mg = csp.csr_matrix(M.tocsr())
            out = np.empty(B2.shape, np.float64)
            for k in range(B2.shape[1]):
                x, _ = cla.cg(Mg, _cp.asarray(B2[:, k]), x0=None if X0 is None else _cp.asarray(X0[:, k]),
                              maxiter=maxiter, rtol=rtol)
                out[:, k] = _cp.asnumpy(x)
            del Mg
            _cp.get_default_memory_pool().free_all_blocks()
            return out[:, 0] if B.ndim == 1 else out
        except Exception:                                  # out of GPU memory, driver trouble: CPU below
            try:
                _cp.get_default_memory_pool().free_all_blocks()
            except Exception:
                pass
    from scipy.sparse.linalg import cg
    out = np.stack([cg(M, B2[:, k], x0=None if X0 is None else X0[:, k], maxiter=maxiter, rtol=rtol)[0]
                    for k in range(B2.shape[1])], 1)
    return out[:, 0] if B.ndim == 1 else out


def crop(V, F, centre, radius_mm, centroids=None):
    """Faces whose centroid is within radius of centre -> (Vs, Fs, face_ids, vert_ids): a small mesh to work on.
    face_ids index the full F; vert_ids map local vertex -> full vertex."""
    c = face_geometry(V, F)[0] if centroids is None else centroids
    fid = np.flatnonzero(np.linalg.norm(c - np.asarray(centre, float)[None], axis=1) <= radius_mm)
    vid, inv = np.unique(np.asarray(F)[fid].ravel(), return_inverse=True)
    return np.asarray(V)[vid], inv.reshape(-1, 3), fid, vid


def splice(V, F, per_face, fid, vid, Vs_new, Fs_new, per_face_new):
    """Put an edited crop back: drop faces fid, append the crop's faces.  Vertices of the crop that already existed
    (local index < len(vid)) keep their full index; new local vertices (from triangle cuts) are appended.
    The crop's border vertices must not have moved (keep the cut away from the crop edge).
    per_face / per_face_new: dict name -> per-face array (l, cap, src, protect ...).
    -> (V2, F2, per_face2)"""
    V = np.asarray(V); F = np.asarray(F); n_old = len(vid)
    extra = np.asarray(Vs_new)[n_old:]
    remap = np.concatenate([vid, len(V) + np.arange(len(extra))])
    keep = np.ones(len(F), bool); keep[fid] = False
    V2 = np.vstack([V, extra]) if len(extra) else V
    F2 = np.vstack([F[keep], remap[np.asarray(Fs_new)]])
    out = {k: np.concatenate([np.asarray(per_face[k])[keep], np.asarray(per_face_new[k])]) for k in per_face}
    return V2, F2, out


def pmap(fn, items, processes: bool = True, workers: int | None = None):
    """Map fn over independent items on all cores (processes for CPU-heavy work; fn must be importable/picklable).
    GPU renders inside fn: keep workers small (2-3) so the 4 GB card is not overfilled."""
    items = list(items)
    if len(items) <= 1:
        return [fn(i) for i in items]
    pool = ProcessPoolExecutor if processes else ThreadPoolExecutor
    with pool(max_workers=min(workers or CORES, len(items))) as ex:
        return list(ex.map(fn, items))


def njit_parallel(fn):
    """@njit(parallel=True, cache=True) when Numba is there, else the plain Python function (slow but correct)."""
    if not HAVE_NUMBA:
        return fn
    return _nb.njit(parallel=True, cache=True)(fn)


prange = _nb.prange if HAVE_NUMBA else range


def info() -> str:
    gpu = "none"
    if HAVE_GPU:
        p = _cp.cuda.runtime.getDeviceProperties(0)
        gpu = f"{p['name'].decode()} ({p['totalGlobalMem'] / 2**30:.1f} GB), CuPy {_cp.__version__}"
    gl = "?"
    try:
        import moderngl
        gl = moderngl.create_standalone_context().info["GL_RENDERER"]
    except Exception as e:  # noqa: BLE001
        gl = f"unavailable ({e.__class__.__name__})"
    nbv = f"Numba {_nb.__version__}, {_nb.get_num_threads()} threads" if HAVE_NUMBA else "no Numba"
    return f"GPU: {gpu} | OpenGL: {gl} | CPU: {CORES} threads, {nbv}"


def _selftest():
    rng = np.random.default_rng(0)
    V = rng.random((2000, 3)) * 10
    F = rng.integers(0, 2000, (4000, 3))
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    c1, n1, a1 = face_geometry(V, F, gpu=True)
    c0, n0, a0 = face_geometry(V, F, gpu=False)
    assert np.allclose(c0, c1) and np.allclose(a0, a1) and np.allclose(n0, n1, atol=1e-9), "GPU != CPU geometry"
    Vs, Fs, fid, vid = crop(V, F, [5, 5, 5], 3.0, c0)
    assert np.allclose(Vs[Fs], V[F[fid]]), "crop does not reproduce the faces"
    lab = {"l": np.arange(len(F)) % 5}
    V2, F2, p2 = splice(V, F, lab, fid, vid, Vs, Fs, {"l": lab["l"][fid]})
    assert len(F2) == len(F) and np.array_equal(np.sort(p2["l"]), np.sort(lab["l"])), "splice changed the face set"
    assert sorted(map(tuple, np.sort(V2[F2].reshape(-1, 9), 1))) == sorted(map(tuple, np.sort(V[F].reshape(-1, 9), 1)))
    assert pmap(abs, [-1, -2, -3], processes=False) == [1, 2, 3]
    print("speed selftest: 5 checks PASS")
    print(info())


if __name__ == "__main__":
    _selftest()
