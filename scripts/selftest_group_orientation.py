"""One-piece topology, orientation, and native-coordinate readback."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import export_paint
import group_orientation
import meshops
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import model
from rejoin_cut import rejoin


class GroupTest(unittest.TestCase):
    def group(self):
        v = np.array([[0., 0., 0.], [4., 0., 0.], [0., 4., 0.], [0., 0., 4.]])
        lower = v.copy()
        lower[3, 2] = -4
        upper = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
        return {"v": np.vstack([v, lower]), "f": np.vstack([upper, upper[:, ::-1] + 4]),
                "cap": np.tile([True, False, False, False], 2), "person": np.repeat([0, 1], 4),
                "l": np.repeat([0, 1], 4)}

    def test_legacy_glue_loop_rejoins_to_one_closed_body(self):
        joined = rejoin(self.group())
        self.assertEqual(len(joined["f"]), 6)
        self.assertEqual(meshops.open_edge_count(joined["f"], len(joined["v"])), 0)
        self.assertEqual(meshops.body_count(joined["f"], len(joined["v"])), 1)
        np.testing.assert_array_equal(joined["l"], [0, 0, 0, 1, 1, 1])
        unrelated = self.group()
        unrelated["v"][4:, 0] += 1
        with self.assertRaises(ValueError):
            rejoin(unrelated)

    def test_scan_prioritises_more_upward_face_with_equal_stops(self):
        joined = rejoin(self.group())
        best, _ = group_orientation.scan(joined["v"], joined["f"], joined["l"] + 1,
                                         turns=(-20, 0, 20), tilts=(-30, -45, -60))
        self.assertEqual((best["stops"], best["turn"], best["tilt"]), (0, 0, -60))

    def test_baked_turn_keeps_native_readback(self):
        with TemporaryDirectory() as scratch:
            source, out = Path(scratch) / "whole.npz", Path(scratch) / "whole.3mf"
            np.savez(source, **rejoin(self.group()))
            self.assertEqual(export_paint.main([str(source), str(out), "--turn", "20", "--no-gate",
                                                "--palette", "#000000,#FFFFFF"]), 0)
            self.assertEqual(model.placement(out)["turn_deg"], 20)
            self.assertTrue(model.readback(model.load(out), source)["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
