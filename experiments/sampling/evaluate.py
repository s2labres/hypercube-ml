import os
from typing import Optional

import numpy as np

from hypercube.temporal_luck.aut import aut

from experiments.common import (
    detections,
    load_meta,
    plot_series,
    save_json,
    year_period,
)
from experiments.sets_evaluation import (
    evaluate_set,
    load_manifest,
    make_parser,
)

TABLE_SPLITS = [(year_period(2021), year_period(2022)),
                (year_period(2022), year_period(2023))]
FIGURE_SPLIT = (year_period(2021), year_period(2022, 2023))


def dataset_sizes(meta_path: str, vtt: int) -> tuple[int, int]:
    """
    :return: the number of malware and goodware of a sampled dataset.
    """
    counts = [detections(entry) for entry in load_meta(meta_path).values()]
    return (sum(c is not None and c >= vtt for c in counts),
            sum(c == 0 for c in counts))


def evaluate_method(
    args: object, classifier: str, method: str, sets: list, settings: dict
) -> tuple[dict, tuple[list, list]]:
    """
    :return: the Table VII entry and the Figure 7 line of a sampling method.
    """
    a_auts, curves = [], []
    for index, sampled in enumerate(sets):
        name = f"{method}_{index}"
        a_auts.append(np.mean([
            aut(evaluate_set(args, classifier, sampled, name, split,
                             settings), "f1")
            for split in TABLE_SPLITS
        ]))
        results = evaluate_set(args, classifier, sampled, name, FIGURE_SPLIT,
                               settings)
        curves.append([results[month]["f1"] for month in sorted(results)])
    sizes = [dataset_sizes(meta, settings["vtt"]) for _, meta in sets]
    entry = {
        "a_aut": float(np.mean(a_auts)), "std": float(np.std(a_auts)),
        "malware": float(np.mean([m for m, _ in sizes])),
        "goodware": float(np.mean([g for _, g in sizes])),
    }
    curves_array = np.array(curves)
    return entry, (curves_array.mean(axis=0).tolist(),
                   curves_array.std(axis=0).tolist())


def main(argv: Optional[list[str]] = None) -> None:
    """
    Compute Table VII and plot Figure 7. Manifest labels are the methods.
    """
    parser = make_parser("evaluation_results/sampling")
    parser.add_argument("--date-type", default="gp_date",
                        help='Use "added" for data not only from GooglePlay.')
    parser.add_argument("--vtt", type=int, default=2)
    parser.add_argument("--published", action="store_true",
                        help="Train HCC for 20 epochs as in the paper run.")
    parser.add_argument("--output-dir", default="experiment_outputs/sampling")
    args = parser.parse_args(argv)
    settings = {"vtt": args.vtt, "date_type": args.date_type,
                "hcc_epochs": 20 if args.published else None}
    table: dict = {}
    for classifier in args.classifiers:
        lines = {}
        for method, sets in load_manifest(args.manifest).items():
            entry, lines[method] = evaluate_method(
                args, classifier, method, sets, settings)
            table.setdefault(classifier, {})[method] = entry
        plot_series(lines, "$F_1$-Score", os.path.join(
            args.output_dir, f"figure_7_{classifier}.svg"))
    save_json(os.path.join(args.output_dir, "table_7.json"), table)


if __name__ == '__main__':
    main()
