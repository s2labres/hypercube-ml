import json
import os
import unittest
from unittest.mock import patch

from experiments import make_meta, sets_evaluation
from experiments.common import load_meta, save_json
from experiments.mock_data import (
    make_apps,
    write_azoo_csv,
    write_features,
)
from experiments.sampling import evaluate as sampling_evaluate
from experiments.tests.helpers import TemporaryDirectoryTest
from experiments.vtt import evaluate as vtt_evaluate


class SetEvaluationTests(TemporaryDirectoryTest):
    def write_set(self, years: list[int]) -> list[str]:
        apps = make_apps(years, 9)
        write_features(self.root, "compressed_", apps)
        meta = os.path.join(self.root, "meta.json")
        save_json(meta, apps)
        return [self.root, meta]

    def write_manifest(self, content: dict) -> list[str]:
        path = os.path.join(self.root, "manifest.json")
        save_json(path, content)
        return [path, "--classifiers", "DrebinSVM", "--results-dir",
                os.path.join(self.root, "results"), "--output-dir",
                os.path.join(self.root, "outputs")]

    def read_output(self, name: str) -> dict:
        with open(os.path.join(self.root, "outputs", name)) as output:
            return json.load(output)

    def test_table_vii_and_figure_7(self) -> None:
        sampled = self.write_set([2021, 2022, 2023])
        arguments = self.write_manifest({"stas": [sampled, sampled]})

        sampling_evaluate.main(arguments + ["--published"])
        sampling_evaluate.main(arguments)

        entry = self.read_output("table_7.json")["DrebinSVM"]["stas"]
        self.assertEqual((entry["malware"], entry["goodware"]), (108, 216))
        self.assertGreater(entry["a_aut"], 0.9)
        self.assertIn("figure_7_DrebinSVM.svg",
                      os.listdir(os.path.join(self.root, "outputs")))

    def test_vtt_experiment(self) -> None:
        sampled = self.write_set([2014, 2015])
        arguments = self.write_manifest({"transcendent/2": [sampled]})

        with patch.object(vtt_evaluate, "evaluate_set",
                          wraps=vtt_evaluate.evaluate_set) as evaluate_mock:
            vtt_evaluate.main(arguments + ["--published"])

        self.assertEqual(evaluate_mock.call_args.args[-1]["hcc_epochs"], 20)
        entry = self.read_output("aut_DrebinSVM.json")["transcendent/2"]
        self.assertEqual(len(entry["f1"]), 12)
        self.assertGreater(entry["aut"], 0.9)

    def test_vtt_date_key(self) -> None:
        path = os.path.join(self.root, "meta.json")
        cases = [({"comb_date": "2014-01-01"}, "comb_date"),
                 ({"dex_date": "2014-01-01"}, "dex_date")]
        for entry, expected in cases:
            with self.subTest(expected=expected):
                save_json(path, {"a": entry})

                date_type = vtt_evaluate.date_type_of(path, "transcendent")

                self.assertEqual(date_type, expected)

    def test_hcc_training_arguments(self) -> None:
        classifier, families = "HCC", "families.json"

        default = sets_evaluation.train_arguments(classifier, families, None)
        published = sets_evaluation.train_arguments(classifier, families, 5)

        self.assertEqual(default, {"family_dict_path": families})
        self.assertEqual(published["epochs"], 5)

    def test_make_meta_from_features(self) -> None:
        apps = make_apps([2021], 3)
        write_features(self.root, "compressed_", apps[:4])
        azoo = os.path.join(self.root, "azoo.csv")
        output = os.path.join(self.root, "meta.json")
        write_azoo_csv(azoo, apps)

        make_meta.main([os.path.join(self.root, "compressed_drebin.json"),
                        azoo, output])

        self.assertEqual(set(load_meta(output)),
                         {app["sha256"] for app in apps[:4]})


if __name__ == '__main__':
    unittest.main()
