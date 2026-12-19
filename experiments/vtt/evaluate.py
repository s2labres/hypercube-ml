import os
from typing import Optional

import numpy as np

from hypercube.temporal_luck.aut import aut

from experiments.common import plot_series, save_json, year_period
from experiments.sets_evaluation import (
    evaluate_set,
    load_manifest,
    make_parser,
)

PERIODS = (year_period(2014), year_period(2015, 2018))
SETTINGS = {"apigraph": "vt_first_submission_date",
            "transcendent": "dex_date"}


def summarise(runs: list[dict]) -> dict:
    """
    :return: the monthly mean and deviation of F1 and of the AUT of the runs.
    """
    scores = np.array(
        [[run[month]["f1"] for month in sorted(run)] for run in runs])
    auts = [aut(run, "f1") for run in runs]
    return {
        "f1": scores.mean(axis=0).tolist(),
        "f1_std": scores.std(axis=0).tolist(),
        "aut": float(np.mean(auts)),
        "aut_std": float(np.std(auts)),
    }


def main(argv: Optional[list[str]] = None) -> None:
    """
    Evaluate the VTT experiment and plot Figure 6.

    Manifest labels are dataset/VTT, e.g. "apigraph/2". Sampled datasets are
    labelled with vtt detections of at least the VTT of their label.
    """
    parser = make_parser("evaluation_results/vtt")
    parser.add_argument("--date-type",
                        help="Overrides the date key of every meta.")
    parser.add_argument("--output-dir", default="experiment_outputs/vtt")
    args = parser.parse_args(argv)
    manifest = load_manifest(args.manifest)
    for classifier in args.classifiers:
        figures: dict = {}
        summaries = {}
        for label, sets in manifest.items():
            dataset, vtt = label.split("/")
            settings = {"vtt": int(vtt), "hcc_epochs": None,
                        "date_type": args.date_type or SETTINGS[dataset]}
            runs = [
                evaluate_set(args, classifier, sampled,
                             f"{dataset}_vtt{vtt}_{index}", PERIODS, settings)
                for index, sampled in enumerate(sets)
            ]
            summaries[label] = summarise(runs)
            figures.setdefault(dataset, {})[f"VTT={vtt}"] = (
                summaries[label]["f1"], summaries[label]["f1_std"])
        for dataset, lines in figures.items():
            plot_series(lines, "$F_1$-Score", os.path.join(
                args.output_dir, f"figure_6_{classifier}_{dataset}.svg"))
        save_json(os.path.join(args.output_dir, f"aut_{classifier}.json"),
                  summaries)


if __name__ == '__main__':
    main()
