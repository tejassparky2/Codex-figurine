"""Run the legacy approved-art matcher with the target-only edge tolerance.

Pass the existing approved_match.py from the separate Codex-figurine clone with
--checker. The clone stays read-only. All other options belong to that matcher.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import moderngl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pipeline.art_agreement import compare_bands, edge_band  # noqa: E402


def context():
    if sys.platform == "win32":
        return moderngl.create_standalone_context()
    return moderngl.create_standalone_context(backend="egl")


def report_bands(target, paint, differs, ids, px_per_mm, args, outdir, centers):
    from PIL import Image
    import numpy as np

    fixed, legacy, rep = compare_bands(target, paint, differs, px_per_mm, args.edge_tol_mm,
                                       args.max_blob_mm2, args.min_blob_px)
    delta = fixed & ~legacy
    for row in rep["new_failures"]:
        x, y, w, h = row["box_xywh"]
        sub = delta[y:y+h, x:x+w]
        pixels = ids[y:y+h, x:x+w][sub]
        if len(pixels):
            row["model_centre_mm"] = centers[pixels].mean(axis=0).round(3).tolist()
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "edge_audit.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    view = np.full((*delta.shape, 3), 255, np.uint8)
    view[legacy] = (135, 135, 135)
    view[delta] = (190, 35, 40)
    Image.fromarray(view).save(outdir / "edge_audit.png")


def patched_source(source):
    """Patch one known checker version, failing clearly if the upstream code has changed."""
    edits = {
        "band = cv2.dilate((edges(target) | edges(model)).astype('u1'), kernel) > 0":
            "band = _target_edge_band(target, cam['s'], args.edge_tol_mm)",
        "hard = differ & ~band": (
            "hard = differ & ~band\n"
            "    _report_bands(target, model, differ, ids, cam['s'], args, outdir, faces_xyz)"
        ),
        "gl.create_standalone_context(backend='egl')": "_approval_context()",
    }
    for old, new in edits.items():
        if source.count(old) != 1:
            raise ValueError(f"unrecognised checker source near {old!r}")
        source = source.replace(old, new)
    return source


def main():
    p = argparse.ArgumentParser(description=__doc__, add_help=False)
    p.add_argument("--checker", type=Path, required=True)
    args, remaining = p.parse_known_args()
    path = args.checker.resolve()
    if path == Path(__file__).resolve():
        p.error("--checker must point to the legacy matcher")
    code = patched_source(path.read_text(encoding="utf-8"))
    sys.argv = [str(path), *remaining]
    sys.path.insert(0, str(path.parent))
    namespace = {"__file__": str(path), "__name__": "__main__", "_target_edge_band": edge_band,
                 "_report_bands": report_bands, "_approval_context": context}
    exec(compile(code, str(path), "exec"), namespace)


if __name__ == "__main__":
    main()
