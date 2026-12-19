import argparse
import json
from typing import Optional

from experiments.common import load_meta, plot_series
from experiments.family_overlap.overlap_computer import (
    overlaps_with_training,
)
from experiments.temporal_luck import config
from experiments.temporal_luck.motivational.motivational_plots import LABELS


def main(argv: Optional[list[str]] = None) -> None:
    """
    Plot Figure 2: the monthly family overlap with the 2014 training set.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--families", default=config.FAMILIES)
    parser.add_argument(
        "--output",
        default="experiment_outputs/family_overlap/figure_2.svg")
    args = parser.parse_args(argv)
    with open(args.families) as families_file:
        families = json.load(families_file)
    lines = {}
    for dataset, settings in config.DATASETS.items():
        overlaps = overlaps_with_training(
            load_meta(config.meta_path(dataset, args.data_dir)), families,
            settings["date_type"], settings["vtt"],
            config.PERIOD[0].year, lambda month: month)
        values = list(overlaps.values())
        lines[LABELS[dataset]] = (values, [0.0] * len(values))
    plot_series(lines, "% Family Overlap w/ Training", args.output)


if __name__ == '__main__':
    main()
