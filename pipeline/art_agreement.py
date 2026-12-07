"""Target-only edge tolerance for registered material label images."""
from __future__ import annotations

import cv2
import numpy as np


def label_edges(labels):
    edges = np.zeros(labels.shape, dtype=bool)
    edges[:, 1:] |= labels[:, 1:] != labels[:, :-1]
    edges[1:, :] |= labels[1:, :] != labels[:-1, :]
    return edges


def edge_band(target, px_per_mm, edge_tol_mm=0.35):
    """Tolerance covers target material boundaries, including the target silhouette."""
    r = max(1, int(round(edge_tol_mm * px_per_mm)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    return cv2.dilate(label_edges(target).astype(np.uint8), kernel) > 0


def compare_bands(target, paint, differs, px_per_mm, edge_tol_mm=0.35, patch_limit_mm2=0.6, min_blob_px=4):
    """Measure both masks with registration, palette and uncertainty decisions held fixed."""
    fixed = differs & ~edge_band(target, px_per_mm, edge_tol_mm)
    legacy = fixed & ~edge_band(paint, px_per_mm, edge_tol_mm)
    n, groups, stats, centroids = cv2.connectedComponentsWithStats(fixed.astype(np.uint8), connectivity=8)
    legacy_counts = np.bincount(groups[legacy], minlength=n)
    scale = px_per_mm**2
    new = []
    for k in range(1, n):
        area = int(stats[k, cv2.CC_STAT_AREA])
        old_area = int(legacy_counts[k])
        if area < min_blob_px or area / scale <= patch_limit_mm2 or old_area / scale > patch_limit_mm2:
            continue
        mask = groups == k
        new.append({
            "xy": centroids[k].round(2).tolist(),
            "box_xywh": stats[k, :4].tolist(),
            "target": int(np.bincount(target[mask]).argmax()),
            "paint": int(np.bincount(paint[mask]).argmax()),
            "old_mm2": round(old_area / scale, 4),
            "target_only_mm2": round(area / scale, 4),
        })
    summary = {
        "legacy_hard_pixels": int(legacy.sum()),
        "target_only_hard_pixels": int(fixed.sum()),
        "newly_hard_pixels": int(fixed.sum() - legacy.sum()),
        "new_failures": sorted(new, key=lambda f: -f["target_only_mm2"]),
    }
    return fixed, legacy, summary
