"""Decided faces govern paint edits without suppressing projected findings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import clothes_relief_cut
import crease_cut
import guarded_leaks


class DecidedFacesTest(unittest.TestCase):
    def test_rejects_non_boolean_or_stale_mask(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "decided.npy"
            np.save(file, np.ones(3, dtype=np.int8))
            with self.assertRaises(ValueError):
                crease_cut.load_decided(file, 3)
            np.save(file, np.ones(3, dtype=bool))
            with self.assertRaises(ValueError):
                crease_cut.load_decided(file, 4)

    def test_guarded_leak_still_reports_a_decided_face(self):
        vertices = np.array([[0., 0., 0.], [8., 0., 0.], [0., 8., 0.], [8., 8., 0.]])
        faces = np.array([[0, 1, 2], [2, 1, 3]])
        data = {"v": vertices, "f": faces, "l": np.array([0, 1])}
        finding = {"kind": "strand", "area_mm2": 0.8, "from": 0, "to": 1}

        def mock_analyse(_scene, _camera, _kinds, *, capture):
            capture(finding, np.array([[True, False]]), np.array([[0, 1]]))

        with (patch("guarded_leaks.autocheck.Scene") as scene,
              patch("guarded_leaks.autocheck.SCAN_ANGLES", [0]),
              patch("guarded_leaks.autocheck.tiles", return_value=[None]),
              patch("guarded_leaks.autocheck.analyse", side_effect=mock_analyse)):
            free, _ = guarded_leaks.apply(data, ["#000000", "#FFFFFF"])
            np.testing.assert_array_equal(free, [1, 1])
            output, reports = guarded_leaks.apply(data, ["#000000", "#FFFFFF"], decided=np.array([True, False]))
            np.testing.assert_array_equal(output, data["l"])
            self.assertEqual(reports, [finding])
            self.assertFalse(scene.call_args.args[4].any())

    def test_crease_cli_refuses_a_decided_face_edit(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            source, target, mask = base / "source.npz", base / "out.npz", base / "decided.npy"
            np.savez(source, v=np.array([[0., 0., 0.], [2., 0., 0.], [0., 2., 0.]]),
                     f=np.array([[0, 1, 2]]), l=np.array([0]))
            np.save(mask, np.ones(1, dtype=bool))
            with patch("crease_cut.near_crease", return_value=np.array([1])):
                with self.assertRaisesRegex(RuntimeError, "protected labels changed"):
                    crease_cut.main([str(source), str(target), "--decided", str(mask)])
            self.assertFalse(target.exists())

    def test_garment_keeps_a_decided_accent(self):
        v = np.array([[0., 0., 0.], [2., 0., 0.], [0., 2., 0.], [0., 0., 2.]])
        f = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
        data = {"v": v, "f": f, "l": np.array([3, 4, 4, 4])}
        profile = {"relief_pairs": [[3, 4]]}
        with (patch("clothes_relief_cut.local_fit", return_value=(lambda positions: positions[:, 0] + 0.1, np.eye(3))),
              patch("clothes_relief_cut.round_outline", return_value=(np.zeros(3), np.eye(3)[:, :2], 0.8))):
            _, unlocked = clothes_relief_cut.apply(data, profile, trace_round=True)
            self.assertGreater(unlocked["changed_faces"], 0)
            locked, report = clothes_relief_cut.apply(data, profile, np.array([True, False, False, False]),
                                                      trace_round=True)
        np.testing.assert_array_equal(locked["l"], data["l"])
        self.assertEqual(report["changed_faces"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
