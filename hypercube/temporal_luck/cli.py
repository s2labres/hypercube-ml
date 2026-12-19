import argparse

from hypercube.temporal_luck.temporal_luck_evaluator import (
    TemporalLuckEvaluator,
)
from hypercube.utils import get_model_class

CLASSIFIERS = ["DrebinSVM", "DeepDrebin", "RAMDA", "MalScan", "HCC"]
DATE_TYPES = ["dex_date", "vt_first_submission_date", "gp_date"]


def make_parser(description: str) -> argparse.ArgumentParser:
    """
    :return: the arguments shared by the trainer and the evaluator.
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("classifiers_list", nargs="+", choices=CLASSIFIERS)
    parser.add_argument("--datasets", nargs="+", required=True,
                        help="Dataset names.")
    parser.add_argument(
        "--datasets-paths", nargs="+", required=True,
        help="Features of each dataset for each classifier, ordered by "
             "classifier and then by dataset.",
    )
    parser.add_argument("--meta-paths", nargs="+", required=True)
    parser.add_argument("--vtts", type=int, nargs="+", required=True)
    parser.add_argument("--date-types", nargs="+", required=True,
                        choices=DATE_TYPES)
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    _add_window_arguments(parser)
    return parser


def _add_window_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--training-window", type=int, default=12)
    parser.add_argument("--test-window", type=int, default=12)
    parser.add_argument("--time-granularity", default="monthly",
                        choices=["daily", "weekly", "monthly", "yearly"])
    parser.add_argument("--time-granularity-value", type=int, default=1)


def build_evaluator(args: argparse.Namespace) -> TemporalLuckEvaluator:
    """
    :param args: arguments parsed by a parser from make_parser.
    :return: an evaluator with every classifier and dataset registered.
    """
    count = len(args.datasets)
    if count * len(args.classifiers_list) != len(args.datasets_paths):
        raise ValueError("Need one path per classifier and dataset")
    per_dataset = (args.meta_paths, args.vtts, args.date_types)
    if any(len(values) != count for values in per_dataset):
        raise ValueError("Need one meta path, VTT and date type per dataset")
    evaluator = TemporalLuckEvaluator()
    for name, meta_path, vtt, date_type in zip(args.datasets, *per_dataset):
        evaluator.register_dataset(name)
        evaluator.register_meta_path(name, meta_path)
        evaluator.register_vtt(name, vtt)
        evaluator.register_date_type(name, date_type)
    paths = iter(args.datasets_paths)
    for classifier in args.classifiers_list:
        evaluator.register_classifier_class(
            classifier, get_model_class(classifier)
        )
        for name in args.datasets:
            evaluator.register_dataset_for_classifier(
                name, classifier, next(paths)
            )
    return evaluator
