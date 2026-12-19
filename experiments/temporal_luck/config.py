import os
from typing import Optional

from hypercube.temporal_luck.temporal_luck_evaluator import (
    TemporalLuckEvaluator,
)
from hypercube.utils import get_model_class

from experiments.common import CLASSIFIERS, FEATURE_FILES, year_period

DATASETS = {
    "APIGraph": {"folder": "apigraph", "vtt": 15,
                 "date_type": "vt_first_submission_date"},
    "Transcendent": {"folder": "transcendent", "vtt": 4,
                     "date_type": "dex_date"},
}
PERIOD = year_period(2014, 2018)
MODELS_DIR = "trained_models/temporal_luck/motivational"
RESULTS_DIR = "evaluation_results/temporal_luck/motivational"
FAMILIES = "data/all_families_db.json"


def features_path(dataset: str, classifier: str, data_dir: str) -> str:
    """
    :return: the features of a dataset used by a classifier.
    """
    folder = DATASETS[dataset]["folder"]
    return os.path.join(data_dir, "datasets", folder,
                        f"{folder}_{FEATURE_FILES[classifier]}")


def meta_path(dataset: str, data_dir: str) -> str:
    """
    :return: the meta file of a dataset.
    """
    folder = DATASETS[dataset]["folder"]
    return os.path.join(data_dir, "meta_files", f"{folder}_meta.json")


def build_evaluator(
    data_dir: str = "data", classifiers: Optional[list[str]] = None
) -> TemporalLuckEvaluator:
    """
    :return: an evaluator of the two datasets of the paper.
    """
    evaluator = TemporalLuckEvaluator()
    for dataset, settings in DATASETS.items():
        evaluator.register_dataset(dataset)
        evaluator.register_meta_path(dataset, meta_path(dataset, data_dir))
        evaluator.register_vtt(dataset, settings["vtt"])
        evaluator.register_date_type(dataset, settings["date_type"])
    for classifier in classifiers or CLASSIFIERS:
        evaluator.register_classifier_class(
            classifier, get_model_class(classifier))
        for dataset in DATASETS:
            evaluator.register_dataset_for_classifier(
                dataset, classifier,
                features_path(dataset, classifier, data_dir))
    return evaluator
