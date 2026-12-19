import csv
import os
import unittest
from unittest.mock import patch

from experiments.common import save_json
from experiments.markets import (
    evaluate_all_scenarios,
    generate_datasets,
    table_5_generator,
    table_6_generator,
)
from experiments.markets.dataset_configurations import (
    AMOUNTS,
    CONFIGURATION_KEYS,
    DATASET_CONFIGURATION,
    get_amounts_to_sample,
)
from experiments.mock_data import (
    make_apps,
    write_azoo_csv,
    write_features,
)
from experiments.tests.helpers import TemporaryDirectoryTest

SMALL = dict(zip(CONFIGURATION_KEYS, [40, 0, 30, 0, 10, 0, 5, 0]))


def read_csv(path: str) -> list[list[str]]:
    with open(path, newline="") as table:
        return list(csv.reader(table))


class ConfigurationTests(unittest.TestCase):
    def test_every_configuration_has_table_viii_sizes(self) -> None:
        for name in AMOUNTS:
            with self.subTest(name=name):
                amounts = get_amounts_to_sample(name)

                self.assertEqual(
                    (sum(amounts[:4]), sum(amounts[4:])), (20000, 5000))


class MarketPipelineTests(TemporaryDirectoryTest):
    def setUp(self) -> None:
        super().setUp()
        self.apps = make_apps([2021], 30)
        self.apps[0]["markets"] = "play.google.com|anzhi"
        self.azoo = os.path.join(self.root, "azoo.csv")
        write_azoo_csv(self.azoo, self.apps)

    def test_multi_market_apps_are_only_kept_when_published(self) -> None:
        sha = self.apps[0]["sha256"]

        fixed = generate_datasets.get_pools(self.azoo, 2, False)
        published = generate_datasets.get_pools(self.azoo, 2, True)

        self.assertNotIn(sha, fixed["malware_gp"] + fixed["malware_aa"])
        self.assertIn(sha, published["malware_gp"])
        self.assertIn(sha, published["malware_aa"])

    def test_sample_train_evaluate_and_tabulate(self) -> None:
        shas = os.path.join(self.root, "shas")
        features = os.path.join(self.root, "features")
        output = os.path.join(self.root, "results")
        table = os.path.join(self.root, "table_6.csv")
        for split in ("train", "test"):
            write_features(os.path.join(features, "gp"),
                           f"{split}_compressed_", self.apps)
        arguments = ["DrebinSVM", "--azoo-csv", self.azoo, "--shas-dir", shas,
                     "--features-dir", features, "--output-dir", output,
                     "--runs", "1"]

        with (patch.dict(DATASET_CONFIGURATION, {"gp": SMALL}, clear=True),
              patch.object(evaluate_all_scenarios, "EXPERIMENTS", ["gp_gp"])):
            generate_datasets.main(
                [self.azoo, "--output-dir", shas, "--runs", "1"])
            evaluate_all_scenarios.main(arguments)
        table_6_generator.main(
            ["--results-dir", output, "--runs", "1", "--output", table])

        rows = read_csv(table)
        self.assertEqual(rows[1][:3], ["gp", "gp", "1.000±0.000"])
        self.assertEqual(rows[2][2], "-")

    def test_missing_apps_are_dropped(self) -> None:
        write_features(self.root, "", self.apps[:2])
        hashes = [a["sha256"] for a in self.apps[:3]]

        selected = evaluate_all_scenarios.usable(
            hashes, os.path.join(self.root, "drebin.json"),
            dict.fromkeys(hashes, 0))

        self.assertEqual(selected, hashes[:2])

    def test_published_labels_use_vtt_4(self) -> None:
        cases = [([], 2), (["--published"], 4), (["--vtt", "7"], 7)]
        for extra, vtt in cases:
            with self.subTest(extra=extra):
                args = evaluate_all_scenarios.parse_arguments(
                    ["DrebinSVM", *extra])

                self.assertEqual(args.vtt, vtt)

    def test_table_v(self) -> None:
        for name in ("apigraph", "transcendent"):
            save_json(os.path.join(self.root, f"{name}_meta.json"),
                      self.apps[:6])
        output = os.path.join(self.root, "table_5.csv")

        table_5_generator.main([
            "--azoo-csv", self.azoo, "--meta-dir", self.root,
            "--output", output])

        rows = {row[0]: row[1:] for row in read_csv(output)}
        self.assertEqual(rows["play.google.com"][2], "50.00")


if __name__ == '__main__':
    unittest.main()
