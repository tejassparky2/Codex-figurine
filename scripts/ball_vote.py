"""Bound the memory of the Gaussian surface vote without materializing neighbor lists."""
from __future__ import annotations

from functools import lru_cache
import math
import warnings

import numpy as np

from speed import njit_parallel, prange, xp


def flatten_tree(tree):
    """Copy the public cKDTree node view into compact arrays for the compiled walk."""
    nodes = [tree.tree]
    rows = []
    splits = []
    for node in nodes:
        child = len(nodes) if node.split_dim >= 0 else -1
        if child >= 0:
            nodes.extend((node.lesser, node.greater))
        rows.append((node.split_dim, child, node.start_idx, node.end_idx))
        splits.append(node.split)
    return np.asarray(rows, dtype=np.int32), np.asarray(splits), tree.indices


@njit_parallel
def gaussian_votes(query, query_normals, positions, normals, weights, slots, nslots, radius, nodes, splits, order):
    """One bounded tree walk per query, with only one histogram per query."""
    out = np.full(len(query), -1, dtype=np.int32)
    radius_sq = radius * radius
    scale = -2.0 / radius_sq
    for i in prange(len(query)):
        p = query[i]
        n = query_normals[i]
        votes = np.zeros(nslots, dtype=np.float64)
        todo = np.empty(64, dtype=np.int32)
        todo[0] = 0
        depth = 1
        while depth:
            depth -= 1
            node = todo[depth]
            axis, child, lo, hi = nodes[node]
            if child >= 0:
                delta = p[axis] - splits[node]
                if delta <= radius:
                    todo[depth] = child
                    depth += 1
                if delta >= -radius:
                    todo[depth] = child + 1
                    depth += 1
            else:
                for row in range(lo, hi):
                    j = order[row]
                    slot = slots[j]
                    if slot < 0:
                        continue
                    dx = p[0] - positions[j, 0]
                    dy = p[1] - positions[j, 1]
                    dz = p[2] - positions[j, 2]
                    d2 = dx * dx + dy * dy + dz * dz
                    if d2 > radius_sq:
                        continue
                    dot = n[0] * normals[j, 0] + n[1] * normals[j, 1] + n[2] * normals[j, 2]
                    if dot > 0.2:
                        votes[slot] += weights[j] * math.exp(d2 * scale)
        winner = np.argmax(votes)
        if votes[winner] > 0:
            out[i] = winner
    return out



_gpu_failed = False


def gpu_votes(query, query_normals, positions, normals, weights, slots, nslots, radius, nodes, splits, order):
    """Run the same double-precision tree traversal on the local GPU."""
    global _gpu_failed
    cp = xp()
    if cp is np or _gpu_failed:
        return None
    try:
        kernel = _kernel(nslots)
        args = (*[cp.asarray(q, dtype=cp.float64, order="C") for q in
                  (query, query_normals, positions, normals, weights)],
                cp.asarray(slots, dtype=cp.int64), np.float64(radius),
                cp.asarray(nodes, dtype=cp.int32), cp.asarray(splits, dtype=cp.float64),
                cp.asarray(order, dtype=cp.int64))
        output = cp.empty(len(query), dtype=cp.int32)
        kernel(((len(query) + 127) // 128,), (128,), (np.int32(len(query)), *args, output))
        return output.get()
    except (cp.cuda.runtime.CUDARuntimeError, cp.cuda.memory.OutOfMemoryError, cp.cuda.compiler.CompileException) as error:
        _gpu_failed = True
        warnings.warn(f"CUDA ball vote unavailable; using the compiled CPU vote ({error})", RuntimeWarning)
        return None


@lru_cache(maxsize=10)
def _kernel(colors):
    cp = xp()
    return cp.RawKernel("#define COLORS %d\n" % colors + r"""
extern "C" __global__ void ball_vote(
    int count, const double* queries, const double* qnorm, const double* points,
    const double* normal, const double* weight, const long long* slots, double radius,
    const int* nodes, const double* splits, const long long* order, int* result) {
    int i = blockDim.x * blockIdx.x + threadIdx.x;
    if (i >= count) return;
    const double* p = queries + i * 3;
    const double* n = qnorm + i * 3;
    const double radius_sq = radius * radius;
    const double scale = -2.0 / radius_sq;
    double votes[COLORS] = {};
    int todo[48];
    todo[0] = 0;
    int depth = 1;
    while (depth > 0) {
        int node = todo[--depth];
        const int* entry = nodes + node * 4;
        int axis = entry[0], child = entry[1];
        if (child >= 0) {
            double delta = p[axis] - splits[node];
            if (delta <= radius) todo[depth++] = child;
            if (delta >= -radius) todo[depth++] = child + 1;
        } else {
            for (int row = entry[2]; row < entry[3]; ++row) {
                long long j = order[row];
                int slot = slots[j];
                if (slot < 0) continue;
                const double* position = points + 3 * j;
                const double* v = normal + 3 * j;
                double dx = p[0] - position[0], dy = p[1] - position[1], dz = p[2] - position[2];
                double d2 = dx * dx + dy * dy + dz * dz;
                if (d2 > radius_sq) continue;
                double dot = n[0] * v[0] + n[1] * v[1] + n[2] * v[2];
                if (dot > 0.2) votes[slot] += weight[j] * exp(d2 * scale);
            }
        }
    }
    int best = -1;
    double score = 0;
    for (int color = 0; color < COLORS; ++color) {
        if (votes[color] > score) {
            score = votes[color];
            best = color;
        }
    }
    result[i] = best;
}
""", "ball_vote", options=("--fmad=false",))
