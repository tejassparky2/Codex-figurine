"""Regression for a painted short edge whose endpoints share a slicer weld cell."""
from pathlib import Path
import tempfile
import sys

import numpy as np

import export_paint
import meshops
import weld_safe
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import model


def main():
    vertices = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2], [0.00002, 0, 0]], float)
    faces = np.array([[0, 2, 4], [4, 2, 1], [0, 4, 3], [4, 1, 3], [1, 2, 3], [2, 0, 3]])
    labels = np.array([0, 0, 1, 1, 1, 0], np.int16)
    original = {"v": vertices, "f": faces, "l": labels, "parent": np.arange(len(faces)),
                "protect": np.array([True, True, False, False, False, False])}
    _, degenerate = meshops.slicer_weld(vertices, faces)
    assert degenerate.sum() == 2 and meshops.open_edge_count(faces, len(vertices)) == 0

    final, report = weld_safe.repair(original)
    assert report["ok"] and report["collapses"] == 1
    assert report["after"]["plate"] == {"degenerate": 0, "open": 0, "nonmanifold": 0}

    for name in ("l", "parent", "protect"):
        assert np.array_equal(final[name], original[name])
    assert max(abs(x["net"]) for x in report["area_by_label_mm2"].values()) < 1e-9

    with tempfile.TemporaryDirectory() as td:
        target = Path(td) / "fixed.npz"
        printed = Path(td) / "test.3mf"
        np.savez(target, **final)
        assert export_paint.main([str(target), str(printed), "--palette", "#000000,#FFFFFF", "--no-gate"]) == 0
        loaded = model.load(printed)
        assert model.readback(loaded, target)["ok"]

    print("4/4 checks passed")


if __name__ == "__main__":
    main()
