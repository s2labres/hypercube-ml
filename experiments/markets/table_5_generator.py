import argparse
import csv
import os
from collections import Counter
from typing import Optional

from experiments.common import detections, iter_androzoo, load_meta

DATASETS = {"D_A": ("apigraph_meta.json", 15),
            "D_T": ("transcendent_meta.json", 4)}


def count_markets(
    azoo_csv: str, metas: dict[str, tuple[dict, int]], azoo_vtt: int
) -> tuple[dict, Counter]:
    """
    :param metas: {dataset: (meta, vtt)}.
    :return: apps per market and number of apps, both keyed by
        (source, label).
    """
    markets: dict = {}
    totals: Counter = Counter()
    for row in iter_androzoo(azoo_csv):
        sources = [("AndroZoo", detections(row), azoo_vtt)]
        sources += [
            (name, detections(meta[row["sha256"]]), vtt)
            for name, (meta, vtt) in metas.items() if row["sha256"] in meta
        ]
        for source, count, vtt in sources:
            if count is None or 0 < count < vtt:
                continue
            key = (source, "Malware" if count else "Goodware")
            totals[key] += 1
            markets.setdefault(key, Counter()).update(
                row["markets"].split("|"))
    return markets, totals


def write_table(markets: dict, totals: Counter, output: str) -> None:
    """
    Write the percentage of apps of each source found in each market.
    """
    columns = [(source, label) for source in ("AndroZoo", *DATASETS)
               for label in ("Goodware", "Malware")]
    names = sorted(set().union(*markets.values()) if markets else [])
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    with open(output, "w", newline="") as table:
        writer = csv.writer(table)
        writer.writerow(["market", *[" ".join(c) for c in columns]])
        for name in names:
            writer.writerow([name, *[
                f"{100 * markets[c][name] / totals[c]:.2f}"
                if totals[c] else "-" for c in columns]])


def main(argv: Optional[list[str]] = None) -> None:
    """
    Compute Table V: the market sources of AndroZoo and of both datasets.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--azoo-csv",
                        default="data/latest_with-added-date.csv")
    parser.add_argument("--meta-dir", default="data/meta_files")
    parser.add_argument("--azoo-vtt", type=int, default=4)
    parser.add_argument("--output",
                        default="experiment_outputs/markets/table_5.csv")
    args = parser.parse_args(argv)
    metas = {
        name: (load_meta(os.path.join(args.meta_dir, file_name)), vtt)
        for name, (file_name, vtt) in DATASETS.items()
    }
    markets, totals = count_markets(args.azoo_csv, metas, args.azoo_vtt)
    write_table(markets, totals, args.output)


if __name__ == '__main__':
    main()
