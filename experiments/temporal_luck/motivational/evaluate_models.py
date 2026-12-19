import argparse
import os
from typing import Optional

from android_malware_detectors.datasets_utils import (
    divide_samples_by_date,
    get_labels_from_meta,
)
from android_malware_detectors.utils import dump_pickle

from hypercube.temporal_luck.utils import make_file_path
from hypercube.utils import get_model_class

from experiments.common import CLASSIFIERS, year_period
from experiments.temporal_luck import config

RESULTS_FILE = "time_aware_evaluations.pickle"


def evaluate_model(
    classifier: str,
    dataset: str,
    year: int,
    data_dir: str,
    models_dir: str,
    results_dir: str,
) -> None:
    """
    Evaluate the model trained on one year on all the following years.
    """
    output_dir = os.path.join(results_dir, classifier, dataset, str(year))
    save_path = os.path.join(output_dir, RESULTS_FILE)
    if os.path.exists(save_path):
        return
    settings = config.DATASETS[dataset]
    features = config.features_path(dataset, classifier, data_dir)
    meta = config.meta_path(dataset, data_dir)
    period = year_period(year + 1, config.PERIOD[1].year)
    labels = get_labels_from_meta(features, settings["vtt"], *period,
                                  settings["date_type"], meta)
    samples = divide_samples_by_date(
        features, *period, settings["date_type"], "monthly", 1, meta)
    model_dir = make_file_path(
        os.path.join(models_dir, classifier, dataset), *year_period(year))
    model = get_model_class(classifier)(model_dir)
    model.load()
    results = model.evaluate_time_aware(
        features, labels, samples, other_metrics=["fpr"])
    os.makedirs(output_dir, exist_ok=True)
    dump_pickle(save_path, results)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Evaluate the model of every training year, classifier and dataset.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--classifiers", nargs="+", default=CLASSIFIERS)
    parser.add_argument("--datasets", nargs="+",
                        default=list(config.DATASETS))
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--models-dir", default=config.MODELS_DIR)
    parser.add_argument("--results-dir", default=config.RESULTS_DIR)
    args = parser.parse_args(argv)
    for classifier in args.classifiers:
        for dataset in args.datasets:
            for year in range(config.PERIOD[0].year, config.PERIOD[1].year):
                evaluate_model(classifier, dataset, year, args.data_dir,
                               args.models_dir, args.results_dir)


if __name__ == '__main__':
    main()
