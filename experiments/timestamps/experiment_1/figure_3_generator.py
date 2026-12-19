import argparse
import glob
import json
import os
from typing import Optional

from experiments.common import load_meta
from experiments.family_overlap.overlap_computer import (
    aggregate,
    overlaps_with_training,
)
from experiments.family_overlap.plot_family_overlap import (
    plot_family_overlaps,
)

GROUPS = {
    r"$\mathcal{D}_{T}^{2025}$": "transcend_sampled_today",
    r"$\mathcal{D}_{T}^{2019}$": "transcend_emulation",
}


def overlaps_of(paths: list[str], families: dict) -> tuple:
    """
    :return: the mean and deviation of the yearly overlap of several metas.
    """
    if not paths:
        raise FileNotFoundError("No meta file found")
    return aggregate([
        overlaps_with_training(
            load_meta(path), families, "dex_date", 1, 2014,
            lambda month: month.replace(month=1))
        for path in paths
    ])


def main(argv: Optional[list[str]] = None) -> None:
    """
    Plot Figure 3: family overlap of the resampled Transcendent datasets.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--families", default="data/all_families_db.json")
    parser.add_argument("--output",
                        default="experiment_outputs/timestamps/figure_3.svg")
    args = parser.parse_args(argv)
    with open(args.families) as families_file:
        families = json.load(families_file)
    groups = {}
    for label, folder in GROUPS.items():
        pattern = os.path.join(
            args.data_dir, "timestamps", "experiment_1", folder,
            "meta_*.json")
        groups[label] = overlaps_of(sorted(glob.glob(pattern)), families)
    groups[r"$\mathcal{D}_{T}$"] = overlaps_of(
        [os.path.join(args.data_dir, "meta_files",
                      "transcendent_meta.json")], families)
    plot_family_overlaps(groups, args.output,
                         ["#135a94", "#3182c4", "#1999FF"], ["/", "/", None])


if __name__ == '__main__':
    main()
