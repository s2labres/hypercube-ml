import json
import os
import unittest
from unittest.mock import patch

from experiments.family_overlap import figure_2_generator
from experiments.mock_data import main as make_mock
from experiments.temporal_luck import config
from experiments.temporal_luck.aut import compute_all_auts
from experiments.temporal_luck.motivational import (
    comparison_plots,
    evaluate_models,
    motivational_plots,
    train_all,
)
from experiments.tests.helpers import TemporaryDirectoryTest


class TemporalLuckPipelineTests(TemporaryDirectoryTest):
    def run_pipeline(
        self, common: list[str], results: str, outputs: str
    ) -> None:
        data = os.path.join(self.root, "data")
        table = os.path.join(outputs, "table_4.json")
        with patch.object(config, "FAMILIES", None):
            train_all.main(common)
        evaluate_models.main(common + ["--results-dir", results])
        evaluate_models.main(common + ["--results-dir", results])
        compute_all_auts.main(common + ["--results-dir", results + "_aut",
                                        "--output", table])
        motivational_plots.main(["DrebinSVM", "APIGraph", "--results-dir",
                                 results, "--output-dir", outputs])
        comparison_plots.main(["--classifiers", "DrebinSVM", "--results-dir",
                               results, "--output-dir", outputs])
        figure_2_generator.main([
            "--data-dir", data,
            "--families", os.path.join(data, "all_families_db.json"),
            "--output", os.path.join(outputs, "figure_2.svg")])

    def test_models_are_trained_evaluated_and_plotted(self) -> None:
        data = os.path.join(self.root, "data")
        models = os.path.join(self.root, "models")
        results = os.path.join(self.root, "results")
        outputs = os.path.join(self.root, "outputs")
        make_mock([data, "--per-month", "9"])
        common = ["--classifiers", "DrebinSVM", "--data-dir", data,
                  "--models-dir", models]

        self.run_pipeline(common, results, outputs)

        with open(os.path.join(outputs, "table_4.json")) as table_file:
            entry = json.load(table_file)["APIGraph"]["DrebinSVM"]
        self.assertEqual(len(entry["aut"]), 4)
        self.assertGreater(entry["mean"], 0.9)
        self.assertEqual(sorted(os.listdir(outputs)), [
            "figure_1_DrebinSVM.svg", "figure_2.svg",
            "figure_5_APIGraph.svg", "figure_5_Transcendent.svg",
            "motivational_DrebinSVM_APIGraph_plot.svg", "table_4.json"])


if __name__ == '__main__':
    unittest.main()
