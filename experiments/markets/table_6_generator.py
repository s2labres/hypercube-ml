import argparse
import csv
import os
import pickle
from typing import Optional

import numpy as np

from experiments.common import CLASSIFIERS

ROWS = [
    "gp_gp", "aa_aa", "gp_aa", "aa_gp", "gp_even", "aa_even",
    "even_gp", "even_aa", "even_even", "prop_gp", "prop_aa", "prop_prop",
    "gpaa_gpaa", "gpaa_aagp", "aagp_gpaa", "aagp_aagp",
]


def f1_of_runs(
    results_dir: str, experiment: str, classifier: str, runs: int
) -> list[float]:
    """
    :return: the F1 of the runs with saved results.
    """
    scores = []
    for run in range(1, runs + 1):
        path = os.path.join(
            results_dir, "exp", experiment, str(run), classifier.lower(),
            f"performance_{run}.pkl")
        if os.path.exists(path):
            with open(path, "rb") as results_file:
                scores.append(pickle.load(results_file)["f1"])
    return scores


def make_row(results_dir: str, experiment: str, runs: int) -> list[str]:
    """
    :return: the train set, test set and mean±std F1 of each classifier.
    """
    row = experiment.split("_")
    for classifier in CLASSIFIERS:
        scores = f1_of_runs(results_dir, experiment, classifier, runs)
        row.append(f"{np.mean(scores):.3f}±{np.std(scores):.3f}"
                   if scores else "-")
    return row


def main(argv: Optional[list[str]] = None) -> None:
    """
    Aggregate the runs of the app market experiment into Table VI.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir",
                        default="evaluation_results/app_markets")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output",
                        default="experiment_outputs/markets/table_6.csv")
    args = parser.parse_args(argv)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", newline="") as table:
        writer = csv.writer(table)
        writer.writerow(["train", "test", *CLASSIFIERS])
        writer.writerows(
            make_row(args.results_dir, experiment, args.runs)
            for experiment in ROWS)


if __name__ == '__main__':
    main()
