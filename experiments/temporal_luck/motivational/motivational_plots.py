import argparse
import datetime
import os
import pickle
from typing import Optional

import matplotlib.pyplot as plt

from experiments.common import CLASSIFIERS, save_figure
from experiments.temporal_luck import config

COLORS = {
    "Transcendent": ["#011f4b", "#005b96", "#6497b1", "#b3cde0"],
    "APIGraph": ["#a70000", "#ff0000", "#ff7b7b", "#ffbaba"],
}
LABELS = {"APIGraph": r"$\mathcal{D}_{A}$",
          "Transcendent": r"$\mathcal{D}_{T}$"}
RESULTS_FILE = "time_aware_evaluations.pickle"

Results = dict[datetime.date, dict[str, float]]


def load_year(results_dir: str, model: str, dataset: str,
              year: int) -> Results:
    """
    :return: the monthly results of the model trained on a year.
    """
    path = os.path.join(results_dir, model, dataset, str(year), RESULTS_FILE)
    with open(path, "rb") as results_file:
        return pickle.load(results_file)


def load_results(
    results_dir: str, model: str, dataset: str
) -> dict[int, Results]:
    """
    :return: the results of every training year, keyed by year.
    """
    directory = os.path.join(results_dir, model, dataset)
    years = sorted(int(name) for name in os.listdir(directory)
                   if name.isdigit())
    return {year: load_year(results_dir, model, dataset, year)
            for year in years}


def plot_f1s(
    results_dir: str, model: str, dataset: str, save_path: str
) -> None:
    """
    Plot the monthly F1 of the models trained on each year (Figures 4 and 9).
    """
    results_by_year = load_results(results_dir, model, dataset)
    figure, axis = plt.subplots()
    for (year, results), color in zip(results_by_year.items(),
                                      COLORS[dataset]):
        dates = sorted(results)
        axis.plot(dates, [results[date]["f1"] for date in dates],
                  color=color, marker="o", label=f"{LABELS[dataset]} [{year}]")
        axis.axvline(dates[0], color=color, linestyle="--")
    axis.set_ylabel("$F_1$-Score")
    axis.set_ylim(0.0, 1.0)
    axis.tick_params(axis="x", rotation=45)
    axis.grid()
    axis.legend(loc="lower left")
    save_figure(figure, save_path)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Plot the temporal luck of one classifier on one dataset.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("model_name", choices=CLASSIFIERS)
    parser.add_argument("dataset_name", choices=list(config.DATASETS))
    parser.add_argument("--results-dir", default=config.RESULTS_DIR)
    parser.add_argument("--output-dir",
                        default="experiment_outputs/temporal_luck")
    args = parser.parse_args(argv)
    name = f"motivational_{args.model_name}_{args.dataset_name}_plot.svg"
    plot_f1s(args.results_dir, args.model_name, args.dataset_name,
             os.path.join(args.output_dir, name))


if __name__ == '__main__':
    main()
