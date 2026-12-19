import argparse
import os
from typing import Optional

from experiments.common import CLASSIFIERS, plot_series
from experiments.temporal_luck import config
from experiments.temporal_luck.motivational.motivational_plots import (
    LABELS,
    load_year,
)


def series(results: dict, metric: str) -> tuple[list, list]:
    """
    :return: the monthly values of a metric and null deviations.
    """
    values = [results[date][metric] for date in sorted(results)]
    return values, [0.0] * len(values)


def plot_figure_1(
    results_dir: str, classifier: str, year: int, output_dir: str
) -> None:
    """
    Compare the monthly F1 on both datasets of one classifier.
    """
    lines = {
        LABELS[dataset]: series(
            load_year(results_dir, classifier, dataset, year), "f1")
        for dataset in config.DATASETS
    }
    plot_series(lines, "$F_1$-Score",
                os.path.join(output_dir, f"figure_1_{classifier}.svg"))


def plot_figure_5(
    results_dir: str,
    classifiers: list[str],
    dataset: str,
    year: int,
    output_dir: str,
) -> None:
    """
    Compare the monthly false positive rate of the classifiers on a dataset.
    """
    lines = {
        classifier: series(
            load_year(results_dir, classifier, dataset, year), "fpr")
        for classifier in classifiers
    }
    plot_series(lines, "FPR",
                os.path.join(output_dir, f"figure_5_{dataset}.svg"))


def main(argv: Optional[list[str]] = None) -> None:
    """
    Plot Figures 1 and 5 from the results of the models of one year.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--classifiers", nargs="+", default=CLASSIFIERS)
    parser.add_argument("--year", type=int, default=2014)
    parser.add_argument("--results-dir", default=config.RESULTS_DIR)
    parser.add_argument("--output-dir",
                        default="experiment_outputs/temporal_luck")
    args = parser.parse_args(argv)
    for classifier in args.classifiers:
        plot_figure_1(args.results_dir, classifier, args.year,
                      args.output_dir)
    for dataset in config.DATASETS:
        plot_figure_5(args.results_dir, args.classifiers, dataset,
                      args.year, args.output_dir)


if __name__ == '__main__':
    main()
