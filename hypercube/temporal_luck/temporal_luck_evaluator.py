import datetime
import os
from collections import defaultdict
from typing import Optional

from android_malware_detectors.datasets_utils import (
    divide_samples_by_date,
    get_labels_from_meta,
    get_shas_in_time_frame,
)
from android_malware_detectors.utils import (
    LoggerManager,
    dump_pickle,
    load_pickle,
)

from hypercube.temporal_luck.aut import Results, aut, average_aut
from hypercube.temporal_luck.temporal_windows import (
    Window,
    test_slice_iterator,
    training_slice_iterator,
)
from hypercube.temporal_luck.utils import make_file_path

Summary = dict[tuple[str, str], tuple[list[float], float, float]]


class TemporalLuckEvaluator:
    """
    Rolling time window training and evaluation of malware classifiers.
    """

    def __init__(self) -> None:
        self.classifiers_classes: dict[str, type] = {}
        self.datasets: set[str] = set()
        self.datasets_meta_path: dict[str, str] = {}
        self.datasets_vtt: dict[str, int] = {}
        self.datasets_date_type: dict[str, str] = {}
        self.classifier_to_dataset: dict = defaultdict(dict)

    def register_dataset(self, dataset_name: str) -> None:
        """
        :param dataset_name: the name of the dataset.
        """
        self.datasets.add(dataset_name)

    def register_meta_path(self, dataset_name: str, meta_path: str) -> None:
        """
        :param dataset_name: a registered dataset.
        :param meta_path: path of its meta file.
        """
        self._check_dataset(dataset_name)
        self.datasets_meta_path[dataset_name] = meta_path

    def register_vtt(self, dataset_name: str, vtt: int) -> None:
        """
        :param dataset_name: a registered dataset.
        :param vtt: minimum number of detections of its malware.
        """
        self._check_dataset(dataset_name)
        self.datasets_vtt[dataset_name] = vtt

    def register_date_type(self, dataset_name: str, date_type: str) -> None:
        """
        :param dataset_name: a registered dataset.
        :param date_type: key of the timestamps in its meta file.
        """
        self._check_dataset(dataset_name)
        self.datasets_date_type[dataset_name] = date_type

    def register_classifier_class(
        self, classifier_name: str, classifier_class: type
    ) -> None:
        """
        :param classifier_name: the name of the classifier.
        :param classifier_class: a BaseDetector subclass, or a class with a
            similar interface.
        """
        for method in ("train", "evaluate_time_aware"):
            if not hasattr(classifier_class, method):
                raise NotImplementedError(
                    f"Classifier {classifier_name} has no {method} method"
                )
        self.classifiers_classes[classifier_name] = classifier_class

    def register_dataset_for_classifier(
        self, dataset_name: str, classifier_name: str, dataset_path: str
    ) -> None:
        """
        :param dataset_name: a registered dataset.
        :param classifier_name: a registered classifier.
        :param dataset_path: path of the features used by the classifier.
        """
        self._check_dataset(dataset_name)
        if classifier_name not in self.classifiers_classes:
            raise KeyError(f"Classifier {classifier_name} not registered")
        self.classifier_to_dataset[classifier_name][dataset_name] = (
            dataset_path
        )

    def train_all(
        self,
        dataset_min_date: datetime.date,
        dataset_max_date: datetime.date,
        training_window_length: int,
        test_window_length: int,
        time_granularity: str,
        time_granularity_value: int,
        save_dir: str,
        families: Optional[str] = None,
        compact_data: bool = False,
    ) -> str:
        """
        Train every classifier on every training window of its datasets.
        Models are saved in save_dir/classifier/dataset/window.

        :param dataset_min_date: first date of the evaluation.
        :param dataset_max_date: last date of the evaluation, test included.
        :param training_window_length: time units in each training window.
        :param test_window_length: time units in each test window.
        :param time_granularity: "daily", "weekly", "monthly" or "yearly".
        :param time_granularity_value: days, weeks, months or years per unit.
        :param save_dir: directory of the trained models.
        :param families: path of a JSON with the family of each malware,
            used by classifiers such as HCC.
        :param compact_data: whether features are provided in sparse form.
        :return: save_dir.
        """
        windows = list(training_slice_iterator(
            dataset_min_date, dataset_max_date, training_window_length,
            test_window_length, time_granularity, time_granularity_value,
        ))
        for classifier_name, dataset_name in self._registered_pairs():
            for window in windows:
                self._train_window(
                    classifier_name, dataset_name, window, save_dir,
                    families=families, compact_data=compact_data,
                )
        return save_dir

    def _train_window(
        self,
        classifier_name: str,
        dataset_name: str,
        window: Window,
        save_dir: str,
        families: Optional[str],
        compact_data: bool,
    ) -> None:
        model_path = make_file_path(
            os.path.join(save_dir, classifier_name, dataset_name), *window
        )
        os.makedirs(model_path, exist_ok=True)
        if os.listdir(model_path):
            LoggerManager.get_logger(__name__).info("already trained")
            return
        model = self.classifiers_classes[classifier_name](model_path)
        path = self.classifier_to_dataset[classifier_name][dataset_name]
        date_type = self.datasets_date_type[dataset_name]
        meta_path = self.datasets_meta_path[dataset_name]
        labels = get_labels_from_meta(
            path, self.datasets_vtt[dataset_name], *window,
            date_type, meta_path,
        )
        hashes = get_shas_in_time_frame(path, *window, date_type, meta_path)
        model.train(
            path, labels, samples_hashes_list=hashes,
            family_dict_path=families, compact_data=compact_data,
        )
        model.save()

    def evaluate_all(
        self,
        classifiers_dir_path: str,
        start_date: datetime.date,
        end_date: datetime.date,
        results_save_dir: str,
        time_granularity: str = "monthly",
        time_granularity_value: int = 1,
        training_window: int = 12,
        test_window: int = 12,
    ) -> Summary:
        """
        Evaluate every trained model on its test window and compute the A-AUT.
        The time arguments must be those used in train_all.

        :param classifiers_dir_path: save_dir given to train_all.
        :param results_save_dir: directory of the results.
        :return: {(classifier, dataset): (AUT of each split, mean, std)}.
        """
        summary = {}
        for classifier_name, dataset_name in self._registered_pairs():
            splits = self.evaluate_classifier(
                classifier_name, classifiers_dir_path, dataset_name,
                start_date, end_date, time_granularity,
                time_granularity_value, training_window, test_window,
                os.path.join(results_save_dir, classifier_name),
            )
            auts = [aut(results, "f1") for results in splits]
            mean, std = average_aut(splits, "f1")
            print(f"Classifier: {classifier_name} - Dataset: {dataset_name}"
                  f" - [{start_date}-{end_date}] A-AUT {mean} ({std})")
            summary[classifier_name, dataset_name] = (auts, mean, std)
        return summary

    def evaluate_classifier(
        self,
        classifier_name: str, classifier_dir_path: str, dataset_name: str,
        start_date: datetime.date, end_date: datetime.date,
        time_granularity: str, time_granularity_value: int,
        train_window_length: int, test_window_length: int,
        output_dir: str, skip_if_non_empty: bool = True,
    ) -> list[Results]:
        """
        Evaluate the models of one classifier and dataset.

        :return: the results of each train/test split.
        """
        arguments = (
            start_date, end_date, train_window_length, test_window_length,
            time_granularity, time_granularity_value,
        )
        model_root = os.path.join(
            classifier_dir_path, classifier_name, dataset_name
        )
        splits = []
        for train, test in zip(training_slice_iterator(*arguments),
                               test_slice_iterator(*arguments)):
            save_dir = make_file_path(
                os.path.join(output_dir, dataset_name), *test
            )
            splits.append(self._load_or_evaluate(
                classifier_name, dataset_name,
                make_file_path(model_root, *train), test,
                (time_granularity, time_granularity_value),
                save_dir, skip_if_non_empty,
            ))
        return splits

    def _load_or_evaluate(
        self,
        classifier_name: str,
        dataset_name: str,
        model_dir: str,
        window: Window,
        granularity: tuple[str, int],
        save_dir: str,
        skip_if_non_empty: bool,
    ) -> Results:
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, "time_aware_evaluations.pickle")
        if skip_if_non_empty and os.path.exists(save_path):
            return load_pickle(save_path)
        results = self._evaluate_window(
            classifier_name, dataset_name, model_dir, window, granularity
        )
        dump_pickle(save_path, results)
        return results

    def _evaluate_window(
        self,
        classifier_name: str,
        dataset_name: str,
        model_dir: str,
        window: Window,
        granularity: tuple[str, int],
    ) -> Results:
        path = self.classifier_to_dataset[classifier_name][dataset_name]
        date_type = self.datasets_date_type[dataset_name]
        meta_path = self.datasets_meta_path[dataset_name]
        labels = get_labels_from_meta(
            path, self.datasets_vtt[dataset_name], *window,
            date_type, meta_path, is_azoo_meta=False,
        )
        samples = divide_samples_by_date(
            path, *window, date_type, *granularity, meta_path
        )
        classifier = self.classifiers_classes[classifier_name](model_dir)
        classifier.load()
        return classifier.evaluate_time_aware(path, labels, samples)

    def _registered_pairs(self) -> list[tuple[str, str]]:
        return [
            (classifier, dataset)
            for classifier in sorted(self.classifiers_classes)
            for dataset in sorted(self.classifier_to_dataset[classifier])
        ]

    def _check_dataset(self, dataset_name: str) -> None:
        if dataset_name not in self.datasets:
            raise KeyError(
                f"Dataset {dataset_name} not registered, "
                "call register_dataset first"
            )
