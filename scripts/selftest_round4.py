"""Source crossing regression tests for the weld used by the print gate."""
from pathlib import Path
import sys
import unittest

import numpy as np

from rebuild_weld_corners import recover
from weld_cluster_optimize import optimize
from weld_safe import MAX_LOCAL_AREA_DRIFT_MM2, _audit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import conforming_cut


class ConformingCutTest(unittest.TestCase):
    faces = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    bed = (270, 270)

    def assert_clean(self, points, triangles):
        report = _audit(points, triangles, self.bed)
        self.assertTrue(all(value == 0 for frame in report.values() for value in frame.values()), report)

    def test_two_crossings_in_one_weld_cell(self):
        points = np.array([[0, 0, 0], [2, 0, 0], [3, 0.00003, 0], [0, 0, 2]], dtype=float)
        field = np.array([1., -1., -2., 1.])
        unsafe_v, unsafe_f, _, _ = conforming_cut.split(points, self.faces, field, [], eps=0, emin=0)
        self.assertGreater(_audit(unsafe_v, unsafe_f, self.bed)["model"]["degenerate"], 0)
        v, f, tags, _, report = conforming_cut.split(points, self.faces, field, [np.arange(4)], return_info=True)
        self.assert_clean(v, f)
        self.assertEqual(report["snapped"], 2)
        self.assertEqual(set(tags[0]), set(range(4)))

    def test_crossing_in_cell_of_existing_vertex(self):
        points = np.array([[0, 0, 0], [2, 0, 0], [1, 0.00001, 0], [0, 0, 2]], dtype=float)
        field = np.array([1., -1., np.nan, 1.])
        unsafe_v, unsafe_f, _, _ = conforming_cut.split(points, self.faces, field, [], eps=0, emin=0)
        self.assertGreater(_audit(unsafe_v, unsafe_f, self.bed)["model"]["degenerate"], 0)
        v, f, _, _, report = conforming_cut.split(points, self.faces, field, [], return_info=True)
        self.assertEqual(report["snapped"], 1)
        self.assert_clean(v, f)

    def test_clear_crossings_keep_face_attributes_and_area(self):
        points = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2]], dtype=float)
        field = np.array([1., -1., -2., 1.])
        labels = np.array([5, 7, 2, 6], dtype=np.uint8)
        parents = np.arange(4)
        v, f, (labels_out, parents_out), cut, report = conforming_cut.split(
            points, self.faces, field, [labels, parents], return_info=True
        )
        self.assertGreater(len(f), len(self.faces))
        self.assertEqual(cut, 4)
        self.assertEqual(report["snapped"], 0)
        np.testing.assert_array_equal(labels_out, labels[parents_out])
        before, after = points[self.faces], v[f]
        old_area = np.linalg.norm(np.cross(before[:, 1] - before[:, 0], before[:, 2] - before[:, 0]), axis=1)
        new_area = np.linalg.norm(np.cross(after[:, 1] - after[:, 0], after[:, 2] - after[:, 0]), axis=1)
        np.testing.assert_allclose(np.bincount(parents_out, weights=new_area), old_area)
        self.assert_clean(v, f)

    def test_archive_contracts_a_same_colour_weld_sliver(self):
        points = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2]], dtype=float)
        field = np.array([0.00001, -1., -1., -1.])
        v, f, arrays, _ = conforming_cut.split(
            points, self.faces, field, [np.full(4, 2)], tmin=0, eps=0, emin=0
        )
        self.assertGreater(_audit(v, f, self.bed)["model"]["degenerate"], 0)
        repaired, report = recover({"v": v, "f": f, "l": arrays[0]}, self.bed)
        self.assertTrue(report["ok"], report)
        self.assert_clean(repaired["v"], repaired["f"])
        self.assertLess(abs(report["area_by_label_mm2"]["2"]), MAX_LOCAL_AREA_DRIFT_MM2)

    def test_solver_separates_a_cluster_with_fixed_neighbours(self):
        points = np.array([[0, 0, 0], [0.00002, 0, 0], [0, 2, 0], [0, 0, 2]], dtype=float)
        moved = optimize(points, np.array([0, 1]), np.array([2, 3]), self.faces, np.zeros(4, dtype=int))
        self.assertIsNotNone(moved)
        self.assertGreater(np.max(np.abs(moved[0] - moved[1])), 0.0001)
        v = points.copy()
        v[:2] = moved
        self.assert_clean(v, self.faces)


if __name__ == "__main__":
    unittest.main(verbosity=2)
