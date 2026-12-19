import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from hypercube.temporal_luck import cli, evaluator, trainer
from hypercube.temporal_luck.temporal_luck_evaluator import (
    TemporalLuckEvaluator,
)
from hypercube.utils import get_model_class

MODULE = "hypercube.temporal_luck.temporal_luck_evaluator"
RESULTS = {date(2022, 1, 1): {"f1": 1.0}, date(2022, 2, 1): {"f1": 0.5}}
PERIOD = (date(2021, 1, 1), date(2022, 12, 31))


class FakeClassifier:
    trained: list = []

    def __init__(self, directory: str) -> None:
        self.directory = directory

    def train(self, *args: object, **kwargs: object) -> None:
        self.trained.append((self.directory, args, kwargs))

    def save(self) -> None:
        with open(os.path.join(self.directory, "model"), "w") as model:
            model.write("model")

    def load(self) -> None:
        pass

    def evaluate_time_aware(self, *args: object) -> dict:
        return RESULTS


def make_evaluator() -> TemporalLuckEvaluator:
    luck = TemporalLuckEvaluator()
    luck.register_dataset("data")
    luck.register_meta_path("data", "meta.json")
    luck.register_vtt("data", 4)
    luck.register_date_type("data", "dex_date")
    luck.register_classifier_class("fake", FakeClassifier)
    luck.register_dataset_for_classifier("data", "fake", "features.json")
    return luck


@patch(f"{MODULE}.get_labels_from_meta", return_value={"a": 1})
@patch(f"{MODULE}.get_shas_in_time_frame", return_value=["a"])
@patch(f"{MODULE}.divide_samples_by_date", return_value={})
class TemporalLuckEvaluatorTests(unittest.TestCase):
    def setUp(self) -> None:
        FakeClassifier.trained = []
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = directory.name

    def test_train_all_trains_each_window_once(self, *mocks: object) -> None:
        luck = make_evaluator()
        arguments = (*PERIOD, 12, 12, "monthly", 1, self.root)

        luck.train_all(*arguments)
        luck.train_all(*arguments)

        expected = os.path.join(
            self.root, "fake", "data", "2021-01-01-2021-12-31")
        self.assertEqual([t[0] for t in FakeClassifier.trained], [expected])

    def test_evaluate_all_returns_split_auts(self, *mocks: object) -> None:
        luck = make_evaluator()

        first = luck.evaluate_all(self.root, *PERIOD, self.root)
        cached = luck.evaluate_all(self.root, *PERIOD, self.root)

        self.assertEqual(first, {("fake", "data"): ([0.75], 0.75, 0.0)})
        self.assertEqual(cached, first)
        mocks[0].assert_called_once()

    def test_registration_errors(self, *mocks: object) -> None:
        luck = make_evaluator()
        cases = [
            (KeyError, lambda: luck.register_vtt("other", 1)),
            (KeyError, lambda: luck.register_dataset_for_classifier(
                "data", "other", "path")),
            (NotImplementedError,
             lambda: luck.register_classifier_class("bad", object)),
        ]
        for error, action in cases:
            with self.subTest(error=error):
                with self.assertRaises(error):
                    action()


class CommandLineTests(unittest.TestCase):
    ARGUMENTS = [
        "DrebinSVM", "--datasets", "data", "--datasets-paths", "f.json",
        "--meta-paths", "m.json", "--vtts", "4", "--date-types", "dex_date",
        "--start-date", "2021-01-01", "--end-date", "2022-12-31",
    ]

    def test_build_evaluator(self) -> None:
        args = cli.make_parser("test").parse_args(self.ARGUMENTS)

        luck = cli.build_evaluator(args)

        self.assertEqual(
            luck.classifier_to_dataset["DrebinSVM"], {"data": "f.json"})

    def test_mismatched_argument_counts(self) -> None:
        cases = [["--datasets-paths", "a", "b"], ["--vtts", "1", "2"]]
        for extra in cases:
            with self.subTest(extra=extra):
                args = cli.make_parser("test").parse_args(
                    self.ARGUMENTS + extra)

                with self.assertRaises(ValueError):
                    cli.build_evaluator(args)

    def test_entry_points(self) -> None:
        cases = [(trainer, "train_all"), (evaluator, "evaluate_all")]
        for module, method in cases:
            with self.subTest(method=method):
                with patch.object(module, "build_evaluator") as build_mock:
                    module.main(self.ARGUMENTS)

                getattr(build_mock.return_value, method).assert_called_once()

    def test_unknown_model(self) -> None:
        name = "unknown"

        with self.assertRaises(NotImplementedError):
            get_model_class(name)


if __name__ == '__main__':
    unittest.main()
