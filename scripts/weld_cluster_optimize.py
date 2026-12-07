"""Solve small unresolved weld clusters in three dimensions under winding constraints."""
from __future__ import annotations

import heapq
from itertools import count

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, NonlinearConstraint, linprog, minimize

CELL = 1e-4
MAX_STEP = 4.0  # measured in weld cells
CLEARANCE = 1.025
MAX_PAINT_DELTA_MM2 = 0.0002


def optimize(v, changed, nearby, triangles, labels, *, max_step=MAX_STEP):
    others = np.setdiff1d(np.union1d(nearby, triangles.ravel()), changed)
    ids = np.r_[changed, others]
    local = {int(key): i for i, key in enumerate(ids)}
    f = np.array([[local[int(j)] for j in row] for row in triangles])
    p = (v[ids] - v[changed].mean(0)) / CELL
    n = len(changed)
    width = 3 * n
    old = p[f]
    old_cross = np.cross(old[:, 1] - old[:, 0], old[:, 2] - old[:, 0])
    norm = np.linalg.norm(old_cross, axis=1)
    normals = old_cross / np.maximum(norm, 1e-30)[:, None]
    missing = norm <= 1e-12
    for row in np.flatnonzero(missing):
        contact = np.isin(f, f[row]).any(axis=1)
        avg = old_cross[contact].sum(0)
        length = np.linalg.norm(avg)
        if length <= 1e-12:
            return None
        normals[row] = avg / length
    min_face = np.maximum(norm * 0.005, 1e-5)
    old_area = norm * (0.5 * CELL**2)

    def points(x):
        q = p.copy()
        q[:n] += x.reshape(n, 3)
        return q

    def cross(x):
        q = points(x)[f]
        return np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])

    def orient(x):
        return np.einsum("ij,ij->i", cross(x), normals)

    def jac(x):
        q = points(x)[f]
        gb = np.cross(q[:, 2] - q[:, 0], normals)
        gc = np.cross(normals, q[:, 1] - q[:, 0])
        result = np.zeros((len(f), n, 3))
        for col, gradient in enumerate((-gb - gc, gb, gc)):
            mask = f[:, col] < n
            result[np.flatnonzero(mask), f[mask, col]] += gradient[mask]
        return result.reshape(len(f), width)

    baseline = np.zeros(width)
    jac0 = jac(baseline)
    slope = np.linalg.norm(jac0, axis=1)
    linear = slope >= 1e-7
    lengths = np.maximum(slope, 1e-5)
    constraints = -jac0[linear] / lengths[linear, None]
    bounds_orient = ((orient(baseline) - min_face) / lengths)[linear]
    diff = p[None] - p[:n, None]
    ij = np.argwhere(np.max(np.abs(diff), axis=2) <= 2 * max_step + CLEARANCE)
    ij = ij[ij[:, 0] < ij[:, 1]]
    if not len(ij):
        return None
    deltas = p[ij[:, 1]] - p[ij[:, 0]]
    # The last variable bounds the maximum coordinate displacement.
    limit = np.c_[np.r_[np.eye(width), -np.eye(width)], -np.ones(2 * width)]
    lp_base = np.r_[np.c_[constraints, np.zeros(len(constraints))], limit]
    lp_rhs = np.r_[bounds_orient, np.zeros(2 * width)]
    objective = np.r_[np.zeros(width), 1.]
    box = [(-max_step, max_step)] * width + [(0, max_step)]

    def separation(indices, axes, signs):
        left, right = ij[indices].T
        rows = np.arange(len(indices))
        matrix = np.zeros((len(rows), width))
        matrix[rows, 3 * left + axes] = signs
        moving = right < n
        matrix[rows[moving], 3 * right[moving] + axes[moving]] = -signs[moving]
        return matrix, signs * deltas[indices, axes] - CLEARANCE

    def solve(sep, bound):
        return linprog(objective, A_ub=np.r_[lp_base, np.c_[sep, np.zeros(len(sep))]],
                       b_ub=np.r_[lp_rhs, bound], bounds=box, method="highs")

    def certify(x, sep, bound):
        if np.any(orient(x) < min_face * 0.9):
            lim = Bounds(-max_step, max_step)
            fold = NonlinearConstraint(lambda u: orient(u) / lengths, min_face / lengths, np.inf,
                                       jac=lambda u: jac(u) / lengths[:, None])
            q = points(x)
            distances = q[ij[:, 1]] - q[ij[:, 0]]
            indices = np.arange(len(ij))
            axes = np.abs(distances).argmax(axis=1)
            all_sep, all_bound = separation(indices, axes, np.sign(distances[indices, axes]))
            keep = LinearConstraint(np.r_[sep, all_sep], -np.inf, np.r_[bound, all_bound])
            fit = minimize(lambda u: 0.5 * u @ u, x, jac=lambda u: u, bounds=lim,
                           constraints=(keep, fold), method="SLSQP",
                           options={"maxiter": 42, "ftol": 1e-9})
            x = fit.x
        q = points(x)
        if (np.any(orient(x) < min_face * 0.9) or
                np.any(np.max(np.abs(q[ij[:, 0]] - q[ij[:, 1]]), axis=1) < CLEARANCE - 1e-5)):
            return None
        new_area = np.linalg.norm(cross(x), axis=1) * (0.5 * CELL**2)
        drift = np.bincount(labels, weights=new_area - old_area)
        if np.abs(drift).sum() <= MAX_PAINT_DELTA_MM2:
            return v[changed] + x.reshape(n, 3) * CELL
        return None

    indices = np.arange(len(ij))
    preference = np.argsort(-np.abs(deltas), axis=1)
    for axes in preference.T:
        sep, bound = separation(indices, axes, np.where(deltas[indices, axes] >= 0, 1., -1.))
        best = solve(sep, bound)
        if best.success:
            valid = certify(best.x[:width], sep, bound)
            if valid is not None:
                return valid

    # Different pairs in a pinch can need different separation axes. Branch only
    # at the first unresolved pair in each candidate, and cap per-patch work.
    serial = count()
    queue = [(0., next(serial), baseline, np.empty((0, width)), np.empty(0))]
    for _ in range(96):
        if not queue:
            break
        _, _, x, sep, bound = heapq.heappop(queue)
        q = points(x)
        gap = np.max(np.abs(q[ij[:, 0]] - q[ij[:, 1]]), axis=1)
        pair = int(gap.argmin())
        if gap[pair] >= CLEARANCE - 1e-5:
            valid = certify(x, sep, bound)
            if valid is not None:
                return valid
            continue
        for axis in preference[pair]:
            first = 1. if deltas[pair, axis] >= 0 else -1.
            for sign in (first, -first):
                row, limit_value = separation(np.array([pair]), np.array([axis]), np.array([sign]))
                next_sep, next_bound = np.r_[sep, row], np.r_[bound, limit_value]
                best = solve(next_sep, next_bound)
                if best.success:
                    heapq.heappush(queue, (best.fun, next(serial), best.x[:width], next_sep, next_bound))
    return None
