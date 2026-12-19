import datetime
import os
import unittest

from experiments.common import save_json
from experiments.family_overlap.overlap_computer import (
    aggregate,
    family_overlap,
)
from experiments.mock_data import make_apps
from experiments.tests.helpers import TemporaryDirectoryTest
from experiments.timestamps.experiment_1 import figure_3_generator


class OverlapTests(unittest.TestCase):
    def test_unknown_families_count_against_the_overlap(self) -> None:
        families = {"a": "Fam", "b": "other"}

        overlap = family_overlap(["a", "b", "c", "d"], {"fam"}, families)

        self.assertEqual(overlap, 0.25)

    def test_aggregate(self) -> None:
        year = datetime.date(2015, 1, 1)

        mean, std = aggregate([{year: 0.0}, {year: 1.0}])

        self.assertAlmostEqual(mean[year], 0.5)
        self.assertAlmostEqual(std[year], 0.7071, places=4)


class FigureThreeTests(TemporaryDirectoryTest):
    def test_figure_is_written(self) -> None:
        apps = make_apps([2014, 2015], 6)
        for folder in figure_3_generator.GROUPS.values():
            save_json(os.path.join(
                self.root, "timestamps", "experiment_1", folder,
                "meta_1.json"), apps)
        save_json(os.path.join(
            self.root, "meta_files", "transcendent_meta.json"), apps)
        families = os.path.join(self.root, "families.json")
        save_json(families, {a["sha256"]: "f" for a in apps})
        output = os.path.join(self.root, "figure_3.svg")

        figure_3_generator.main([
            "--data-dir", self.root, "--families", families,
            "--output", output])

        self.assertTrue(os.path.exists(output))

    def test_missing_meta_files(self) -> None:
        paths = []

        with self.assertRaises(FileNotFoundError):
            figure_3_generator.overlaps_of(paths, {})


if __name__ == '__main__':
    unittest.main()
