"""Regression checks for fast cleanup, lossless triangle reduction, and restored paint."""
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from compact_paint import compact
from fig import matches_autocheck_declaration
from regularize_labels import smooth_mm
from replay_colouring import restored_inputs, file_hash
from pipeline.replay_equivalence import compare, directional
from weld_safe import repair


def tetra():
    v = np.array([[0., 0., 0.], [2., 0., 0.], [0., 2., 0.], [0., 0., 2.]])
    f = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
    l = np.array([0, 1, 1, 0], np.uint8)
    return v, f, l


def main():
    v, f, paint = tetra()
    kwargs = {"labels_only": [0, 1], "rounds": 2, "log": lambda *_: None}
    expected = smooth_mm(v, f, paint, 1.5, **kwargs)
    fast = smooth_mm(v, f, paint, 1.5, **kwargs, compiled=True)
    assert np.array_equal(expected, fast)
    print("fast vote equals the established area-weighted vote")

    v2 = np.vstack((v, v[f[0]].mean(0)))
    f2 = np.vstack(([[0, 2, 4], [2, 1, 4], [1, 0, 4]], f[1:]))
    l2 = np.r_[np.repeat(paint[:1], 3), paint[1:]]
    parent = np.r_[np.zeros(3, np.int32), np.arange(1, 4, dtype=np.int32)]
    refined = {"v": v2, "f": f2, "l": l2, "parent": parent}
    uniform = compact(refined)
    assert len(uniform["f"]) == 4 and np.array_equal(uniform["l"], paint)
    print("uniform painted star collapses to one original triangle")

    mixed = {**refined, "l": l2.copy()}
    mixed["l"][1] = 1
    assert np.array_equal(compact(mixed)["f"], f2)
    print("mixed-paint star is preserved")

    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        old = base / "old"
        new = base / "new"
        old.mkdir()
        new.mkdir()
        a = old / "part.input.npz"
        b = new / "part.input.npz"
        np.savez(a, v=v, f=f, l=paint)
        np.savez(b, **refined)
        assert compare(a, b)["accepted"]
        print("retessellated paint matches in both directions")
        p = {"inputs": {"part": {"mesh": "part.npz"}}, "source_hashes": {"part.npz": "before"},
             "prepared_hashes": {"part": file_hash(a)}}
        q = {"inputs": p["inputs"], "source_hashes": {"part.npz": "after"}}
        report = restored_inputs(p, q, old, new, base)["part"]
        assert report["accepted"] and report["old_source_sha256"] == {"mesh": "before"}
        assert report["new_source_sha256"] == {"mesh": "after"} and report["old_prepared_hash_verified"]
        print("restored paint comparison records both checksums")
        np.savez(b, **mixed)
        assert not compare(a, b)["accepted"]
        print("a materially recoloured restored triangle fails")
    # Two closed tetrahedra have a near-coincident edge. The edges are
    # distinct by index, and welding either endpoint alone cannot fix the pair.
    a = np.array([[0., 0., 0.], [0., .25, 0.], [.20, 0., 0.], [0., 0., .20]])
    b = np.array([[.00002, 0., 0.], [.00002, .25, 0.], [-.20, 0., 0.], [.00002, 0., -.20]])
    two = {"v": np.vstack((a, b)), "f": np.vstack((f, f + 4)), "l": np.repeat([0, 1], 4)}
    mesh, report = repair(two, clusters=True)
    assert report["before"]["model"]["nonmanifold"] == 1
    assert report["ok"] and np.array_equal(mesh["l"], two["l"]) and np.array_equal(mesh["f"], two["f"])
    print("interacting weld groups preserve both paint rows and both closed surfaces")
    observed = {"kind": "strand", "at": [0., 0., 0.], "from": 3, "to": 0, "area_mm2": .6}
    scoped = {**observed, "radius": .45, "kinds": ["strand"], "area_max_mm2": .9}
    assert matches_autocheck_declaration(observed, scoped)
    assert not matches_autocheck_declaration({**observed, "from": 1}, scoped)
    assert not matches_autocheck_declaration({**observed, "area_mm2": 1.0}, scoped)
    print("a projection declaration leaves wrong materials and larger findings visible")
    plate = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    layers = {"v": np.vstack([plate, plate + [0., 0., .01]]), "f": np.array([[0, 1, 2], [3, 5, 4]]),
              "l": np.array([0, 1])}
    both = directional(layers, layers)
    assert both["unmatched_mm2"] == 0 and both["different_paint_mm2"] == 0
    print("short paired probes match both surfaces of a thin shell")
    print("9/9 checks passed")


if __name__ == "__main__":
    main()
