"""Apply only autocheck leak pixels that agree with the 3D paint neighborhood."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B, model  # noqa: E402
import autocheck  # noqa: E402
from edge_cleanup_trial import has_matching_rim  # noqa: E402
from crease_cut import load_decided, read_mask  # noqa: E402
from fig import AUTOCHECK_FAIL_KINDS, AUTOCHECK_FAIL_MM2, matches_autocheck_declaration  # noqa: E402


def edit_mask(topo, labels, lock, claims):
    """Use a matching on-surface neighbor and protect designed relief and matching rims."""
    cm, area, colour = B.components(topo, labels)
    a, b = topo.fa, topo.fb
    ca, cb = cm[a], cm[b]
    border = ca != cb
    aa, bb = a[border], b[border]
    sa, sb = ca[border], cb[border]
    normal_dot = np.einsum("ij,ij->i", topo.normal[aa], topo.normal[bb])
    mid = topo.V[topo.ev[border]].mean(axis=1)
    boundary_lengths = topo.elen[border]
    output = labels.copy()
    for target, raw in claims.items():
        faces = np.unique(np.concatenate(raw))
        faces = faces[(labels[faces] != target) & ~lock[faces]]
        if not len(faces):
            continue
        candidate = np.zeros(len(labels), dtype=bool)
        candidate[faces] = True
        # A projected neighbour on a different surface cannot author a correction.
        safe = normal_dot > np.cos(np.deg2rad(35.0))
        direct = np.r_[aa[candidate[aa] & safe & (labels[bb] == target)],
                       bb[candidate[bb] & safe & (labels[aa] == target)]]
        if not len(direct):
            continue
        e = candidate[a] & candidate[b] & (labels[a] == labels[b])
        edges = coo_matrix((np.ones(e.sum()), (np.searchsorted(faces, a[e]), np.searchsorted(faces, b[e]))),
                           shape=(len(faces), len(faces)))
        _, groups = connected_components(edges, directed=False)
        faces = faces[np.isin(groups, groups[np.searchsorted(faces, direct)])]
        keep = []
        for patch in np.unique(cm[faces]):
            edge = (sa == patch) | (sb == patch)
            around = np.unique(np.r_[sa[edge], sb[edge]])
            around = around[(around != patch) & (colour[around] == target)]
            if any(has_matching_rim(topo, cm, colour, area, patch, other, sa, sb, mid) for other in around):
                keep.append(patch)
                continue
            # Compact, raised small pieces can read as strands at grazing angles.
            if area[patch] < 15.0:
                perimeter = boundary_lengths[edge].sum()
                relief = np.dot(boundary_lengths[edge], normal_dot[edge] < np.cos(np.deg2rad(35.0)))
                if relief > 0.20 * perimeter or 4 * np.pi * area[patch] > 0.55 * perimeter**2:
                    keep.append(patch)
        faces = faces[~np.isin(cm[faces], keep)]
        faces = faces[output[faces] == labels[faces]]
        output[faces] = target
    return output


def apply(arrays, hexes, declared=(), threshold=AUTOCHECK_FAIL_MM2, *, decided=None):
    v, f, labels = (arrays[k] for k in ("v", "f", "l"))
    design = np.asarray(arrays.get("protect", np.zeros(len(f), dtype=bool)), dtype=bool)
    lock = design | np.asarray(arrays.get("cap", False), dtype=bool)
    if decided is not None:
        lock |= read_mask(decided, len(f))
    scene = autocheck.Scene(v, f, labels, hexes, design)
    claims = defaultdict(list)
    findings = []
    for yaw in autocheck.SCAN_ANGLES:
        for camera in autocheck.tiles(v, yaw):
            def capture(finding, pixels, ids):
                if finding["area_mm2"] < threshold:
                    return
                if any(matches_autocheck_declaration(finding, region) for region in declared):
                    return
                findings.append(finding)
                hits, count = np.unique(ids[pixels], return_counts=True)
                eligible = (hits >= 0) & (labels[hits.clip(0)] == finding["from"])
                hits, count = hits[eligible], count[eligible]
                if not len(hits):
                    return
                visible, visits = np.unique(ids[ids >= 0], return_counts=True)
                claims[finding["to"]].append(hits[2 * count >= visits[np.searchsorted(visible, hits)]])
            autocheck.analyse(scene, camera, AUTOCHECK_FAIL_KINDS, capture=capture)
    if not claims:
        return labels, findings
    topo = B.Topo(v, f)
    updated = edit_mask(topo, labels, lock, claims)
    if not np.array_equal(updated[lock], labels[lock]):
        raise RuntimeError("guarded cleanup tried to edit a locked face")
    return updated, findings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--palette", type=Path, required=True)
    p.add_argument("--declared", type=Path)
    p.add_argument("--decided", type=Path, help="per-face boolean NPY for decisions by earlier stages")
    p.add_argument("--report", type=Path)
    a = p.parse_args()
    with np.load(a.source) as z:
        arrays = {key: z[key] for key in z.files}
    regions = json.loads(a.declared.read_text(encoding="utf-8")).get("designed", []) if a.declared else []
    labels, findings = apply(arrays, model.read_palette(a.palette), regions,
                             decided=load_decided(a.decided, len(arrays["l"])))
    changed = int(np.count_nonzero(labels != arrays["l"]))
    report = {"candidate_findings": findings, "changed_faces": changed}
    print(f"{a.source.name}: {len(findings)} undeclared findings, {changed} supported face changes")
    with a.target.open("xb") as stream:
        np.savez(stream, **{**arrays, "l": labels})
    if a.report:
        a.report.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
