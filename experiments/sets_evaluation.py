import argparse
import json
import os
import pickle
from typing import Optional

from experiments.common import (
    CLASSIFIERS,
    FEATURE_FILES,
    Period,
    load_meta,
    train_and_evaluate,
)

Manifest = dict[str, list[list[str]]]


def make_parser(results_dir: str) -> argparse.ArgumentParser:
    """
    :return: the arguments shared by the evaluations of sampled datasets.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "manifest",
        help='JSON {label: [[features_dir, meta_path], ...]}, one pair per '
             'sampled dataset.')
    parser.add_argument("--classifiers", nargs="+", default=CLASSIFIERS)
    parser.add_argument("--results-dir", default=results_dir)
    parser.add_argument("--families", default="data/all_families_db.json")
    parser.add_argument("--feature-prefix", default="compressed_")
    return parser


def load_manifest(path: str) -> Manifest:
    """
    :return: the sampled datasets of each label.
    """
    with open(path) as manifest_file:
        return json.load(manifest_file)


def train_arguments(
    classifier: str, families: str, hcc_epochs: Optional[int]
) -> dict:
    """
    :return: the extra training arguments of a classifier.
    """
    if classifier != "HCC":
        return {}
    arguments: dict = {"family_dict_path": families}
    if hcc_epochs is not None:
        arguments["epochs"] = hcc_epochs
    return arguments


def evaluate_set(
    args: argparse.Namespace,
    classifier: str,
    sampled: list[str],
    name: str,
    periods: tuple[Period, Period],
    settings: dict,
) -> dict:
    """
    Train and evaluate one classifier on one sampled dataset, reusing the
    saved results if present.

    :param sampled: features directory and meta path of the dataset.
    :param periods: training and test periods.
    :param settings: vtt, date_type and hcc_epochs.
    :return: the monthly results.
    """
    train_period, test_period = periods
    directory = os.path.join(
        args.results_dir, classifier, name,
        f"{train_period[0].year}-{test_period[0].year}-{test_period[1].year}")
    path = os.path.join(directory, "results.pickle")
    if os.path.exists(path):
        with open(path, "rb") as results_file:
            return pickle.load(results_file)
    features_dir, meta_path = sampled
    features = os.path.join(
        features_dir, args.feature_prefix + FEATURE_FILES[classifier])
    results = train_and_evaluate(
        classifier, features, load_meta(meta_path), settings["vtt"],
        settings["date_type"], train_period, test_period, directory,
        train_arguments(classifier, args.families, settings["hcc_epochs"]))
    with open(path, "wb") as results_file:
        pickle.dump(results, results_file)
    return results
