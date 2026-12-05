"""A thin blue paint streak inside a designed clear glasses opening."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.art_agreement import compare_bands  # noqa: E402


def archived_boy(job):
    import json

    import cv2
    from pipeline import intake, model
    from pipeline.art_agreement import edge_band

    frame = json.loads((job / "color_r14" / "eye_frames.json").read_text())["boy_R"]
    mesh = model.load(job / "color_r14" / "final_r15.npz", job / "color" / "palette.json")
    names = model.read_names(job / "color" / "circles.json")
    black = model.colour_index(mesh, names, "black")
    blue = model.colour_index(mesh, names, "lblue")
    ppm = 60
    renderer = intake.Ortho(mesh.V, mesh.F, np.zeros_like(mesh.V, dtype=np.uint8))
    ids = renderer.maps(frame["c"], frame["r"], frame["u"], frame["n"], 5, 4, ppm, ("ids",))["ids"]
    renderer.ctx.release()
    target = np.where(ids >= 0, mesh.L[ids.clip(0)], -1)
    yy, xx = np.indices(ids.shape)
    lens = (((xx - ids.shape[1] / 2) / (3.8 * ppm)) ** 2
            + ((yy - ids.shape[0] / 2) / (2.9 * ppm)) ** 2) < 1
    width, height = 165, 17
    eligible = lens & (target == black) & ~edge_band(target, ppm)
    fit = cv2.erode(eligible.astype(np.uint8), np.ones((height, width), np.uint8),
                    borderType=cv2.BORDER_CONSTANT)
    y, x = np.nonzero(fit)
    assert len(x), "the archived right lens no longer has the recorded streak space"
    i = np.argmin((x - ids.shape[1] / 2) ** 2 + (y - ids.shape[0] / 2) ** 2)
    a, b = y[i] - height // 2, x[i] - width // 2
    streaked = target.copy()
    streaked[a:a + height, b:b + width] = blue
    clean, old_clean, _ = compare_bands(target, target, target != target, ppm)
    assert not clean.any() and not old_clean.any()
    fixed, old, report = compare_bands(target, streaked, target != streaked, ppm)
    assert not old.any() and fixed.sum() == width * height and len(report["new_failures"]) == 1
    print(f"Family boy: clean PASS, legacy streak PASS, target-only streak FAIL "
          f"({fixed.sum() / ppm**2:.4f} mm2)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", type=Path, help="read-only archived family job for the real lens replay")
    args = parser.parse_args()
    ppm = 40
    skin, blue = 0, 3
    target = np.full((190, 220), skin, dtype=np.int16)
    # The frame is drawn in the target. The lens opening reveals skin.
    target[22:168, 20:200] = blue
    target[32:158, 30:190] = skin
    clean, clean_old, base = compare_bands(target, target, target != target, ppm)
    assert not clean.any() and not clean_old.any() and not base["new_failures"]

    paint = target.copy()
    paint[85:95, 54:166] = blue
    fixed, old, report = compare_bands(target, paint, target != paint, ppm)
    assert not old.any()
    assert np.array_equal(fixed, target != paint)
    assert len(report["new_failures"]) == 1 and report["new_failures"][0]["target_only_mm2"] == 0.7
    if args.family:
        archived_boy(args.family)
    print("6/6 checks passed" if args.family else "4/4 checks passed")


if __name__ == "__main__":
    main()
