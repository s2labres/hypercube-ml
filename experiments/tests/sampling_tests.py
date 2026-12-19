import datetime
import os
import random
import unittest

from experiments.common import load_meta, month_of, save_json
from experiments.imitation import (
    existed_for_transcend,
    on_or_before,
    sample_matching,
)
from experiments.mock_data import make_apps, write_azoo_csv
from experiments.sampling import dataset_sampler as size_sampler
from experiments.tests.helpers import TemporaryDirectoryTest
from experiments.timestamps.experiment_1 import (
    dataset_sampler as timestamp_sampler,
)
from experiments.vtt import dataset_sampler as vtt_sampler


class ImitationTests(unittest.TestCase):
    def test_missing_or_invalid_timestamps_do_not_exist(self) -> None:
        cutoff = datetime.date(2020, 1, 1)
        for value in ("", None, "unknown"):
            with self.subTest(value=value):
                result = on_or_before(value, cutoff)

                self.assertFalse(result)

    def test_transcend_cutoff_depends_on_the_dex_year(self) -> None:
        cases = [("2016-01-01", "2018-01-01", False),
                 ("2017-01-01", "2018-01-01", True),
                 ("2013-01-01", "2014-01-01", False),
                 ("", "2014-01-01", False)]
        for dex_date, added, expected in cases:
            with self.subTest(dex_date=dex_date):
                row = {"dex_date": dex_date, "added": added,
                       "vt_scan_date": added}

                self.assertEqual(existed_for_transcend(row), expected)

    def test_shortfalls_take_everything_available(self) -> None:
        month = datetime.date(2014, 1, 1)

        with self.assertLogs("experiments.imitation", "WARNING"):
            sample = sample_matching(
                {month: 3}, {month: [{"sha256": "a"}]}, random.Random(0))

        self.assertEqual(sample, [{"sha256": "a"}])

    def test_unparsable_month(self) -> None:
        value = "not a date"

        self.assertIsNone(month_of(value))


class DatasetSamplerTests(TemporaryDirectoryTest):
    def write_inputs(self, years: list[int]) -> tuple[str, list[dict]]:
        apps = make_apps(years, 24)
        azoo = os.path.join(self.root, "azoo.csv")
        write_azoo_csv(azoo, apps)
        for name in ("transcendent", "apigraph"):
            save_json(os.path.join(self.root, f"{name}_meta.json"), apps)
        return azoo, apps

    def test_timestamp_datasets_contain_malware_only(self) -> None:
        azoo, apps = self.write_inputs([2014])

        timestamp_sampler.main([
            "--azoo-csv", azoo, "--output-dir", self.root,
            "--reference-meta",
            os.path.join(self.root, "transcendent_meta.json")])

        meta = load_meta(os.path.join(
            self.root, "transcend_sampled_today", "meta_3.json"))
        self.assertEqual(len(meta), 96)
        self.assertEqual({e["vt_detection"] for e in meta.values()}, {20})

    def test_vtt_datasets_keep_monthly_counts(self) -> None:
        azoo, apps = self.write_inputs([2014])

        vtt_sampler.main([
            "--azoo-csv", azoo, "--meta-dir", self.root, "--output-dir",
            self.root, "--vtts", "2", "--runs", "1",
            "--malware-sources", "VirusShare", "play.google.com"])

        sample = load_meta(os.path.join(
            self.root, "transcendent_vtt2_v1_meta.json"))
        malware = [e for e in sample.values() if e["vt_detection"]]
        self.assertEqual((len(malware), len(sample)), (96, 288))

    def test_apigraph_sources(self) -> None:
        row = {"added": "2019-01-01", "markets": "play.google.com|anzhi"}

        results = [vtt_sampler.existed_for_apigraph(row, malware, ["x"])
                   for malware in (True, False)]

        self.assertEqual(results, [False, True])

    def test_size_experiment_datasets(self) -> None:
        apps = make_apps([2021], 9)
        population = os.path.join(self.root, "population.json")
        save_json(population, {a["sha256"]: a for a in apps})

        size_sampler.main([population, "--output-dir", self.root,
                           "--runs", "1"])

        sizes = [len(load_meta(os.path.join(
            self.root, f"{method}_v1_meta.json")))
            for method in size_sampler.METHODS]
        self.assertEqual(sizes, [108, 108, 108])

    def test_population_list_and_unknown_method(self) -> None:
        path = os.path.join(self.root, "population.json")
        save_json(path, make_apps([2021, 2024], 1)
                  + [{"sha256": "a", "gp_date": "2021-01-01"}])

        population = size_sampler.load_population(
            path, "gp_date", (2021, 2023))

        self.assertEqual(len(population), 12)
        with self.assertRaises(ValueError):
            size_sampler.sample_hashes(
                "other", population, "gp_date", (2021, 2023), 2, 0)


if __name__ == '__main__':
    unittest.main()
