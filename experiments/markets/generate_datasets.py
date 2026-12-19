import argparse
import os
import random
from typing import Optional

from experiments.common import detections, iter_androzoo, save_json
from experiments.markets.dataset_configurations import (
    DATASET_CONFIGURATION,
    get_amounts_to_sample,
)

GOOGLE_PLAY = "play.google.com"
THIRD_PARTY = {"anzhi", "appchina"}

Pools = dict[str, list[str]]


def get_pools(azoo_csv: str, vtt: int, allow_multi_market: bool) -> Pools:
    """
    :param allow_multi_market: keep apps published both on GooglePlay and on
        a third-party market, in both pools.
    :return: the goodware and malware hashes of each market group.
    """
    pools: Pools = {
        "goodware_gp": [], "goodware_aa": [],
        "malware_gp": [], "malware_aa": [],
    }
    for row in iter_androzoo(azoo_csv):
        count = detections(row)
        if count is None or 0 < count < vtt:
            continue
        markets = set(row["markets"].split("|"))
        groups = [group for group, present in
                  (("gp", GOOGLE_PLAY in markets),
                   ("aa", bool(markets & THIRD_PARTY))) if present]
        if len(groups) > 1 and not allow_multi_market:
            continue
        label = "malware" if count else "goodware"
        for group in groups:
            pools[f"{label}_{group}"].append(row["sha256"])
    return pools


def create_dataset(
    configuration: str, pools: Pools, generator: random.Random
) -> tuple[list[str], list[str]]:
    """
    :return: disjoint training and test hashes of a configuration.
    """
    amounts = get_amounts_to_sample(configuration)
    names = ["goodware_gp", "goodware_aa", "malware_gp", "malware_aa"]
    used: set = set()
    splits = []
    for split in (amounts[:4], amounts[4:]):
        hashes: list = []
        for name, amount in zip(names, split):
            available = [sha for sha in pools[name] if sha not in used]
            selected = generator.sample(available, amount)
            used.update(selected)
            hashes += selected
        splits.append(hashes)
    return splits[0], splits[1]


def generate_all_datasets(
    azoo_csv: str, output_dir: str, vtt: int, published: bool, runs: int
) -> None:
    """
    Sample every configuration of the app market experiment.
    """
    pools = get_pools(azoo_csv, vtt, published)
    for configuration in DATASET_CONFIGURATION:
        for run in range(1, runs + 1):
            train, test = create_dataset(
                configuration, pools, random.Random(run))
            directory = os.path.join(output_dir, configuration)
            save_json(os.path.join(directory, f"train_{run}.json"), train)
            save_json(os.path.join(directory, f"test_{run}.json"), test)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Sample the hashes of the app market experiment (Section VI).
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("azoo_csv_path")
    parser.add_argument("--output-dir", default="data/app_markets/shas")
    parser.add_argument("--vtt", type=int, default=2)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument(
        "--published", action="store_true",
        help="Keep apps listed in both market groups, as in the paper.")
    args = parser.parse_args(argv)
    generate_all_datasets(args.azoo_csv_path, args.output_dir, args.vtt,
                          args.published, args.runs)


if __name__ == '__main__':
    main()
