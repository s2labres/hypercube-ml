import argparse
import os
import random
from typing import Optional

from experiments.common import iter_androzoo, load_meta, save_json
from experiments.imitation import (
    build_pool,
    existed_for_transcend,
    monthly_counts,
    sample_matching,
)

OUTPUTS = {"transcend_emulation": True, "transcend_sampled_today": False}


def sample_datasets(
    reference_meta: str,
    azoo_csv: str,
    output_dir: str,
    num_datasets: int,
    vtt: int,
    emulate_transcendent: bool,
) -> None:
    """
    Resample the malware of Transcendent, keeping its monthly counts.

    :param emulate_transcendent: only use apps that AndroZoo and VirusTotal
        had when Transcendent was sampled.
    """
    counts = monthly_counts(
        load_meta(reference_meta), "dex_date", lambda count: count >= 4)
    pool = build_pool(
        iter_androzoo(azoo_csv),
        lambda row, count: count >= vtt and (
            not emulate_transcendent or existed_for_transcend(row)),
    )
    for index in range(1, num_datasets + 1):
        sample = sample_matching(counts, pool, random.Random(index))
        meta = {
            entry["sha256"]: {"dex_date": entry["dex_date"],
                              "vt_detection": entry["vt_detection"]}
            for entry in sample
        }
        save_json(os.path.join(output_dir, f"meta_{index}.json"), meta)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Sample the emulated and current versions of Transcendent.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--num-datasets", type=int, default=3)
    parser.add_argument("--vtt", type=int, default=4)
    parser.add_argument("--azoo-csv",
                        default="data/latest_with-added-date.csv")
    parser.add_argument("--reference-meta",
                        default="data/meta_files/transcendent_meta.json")
    parser.add_argument("--output-dir",
                        default="data/timestamps/experiment_1")
    args = parser.parse_args(argv)
    for folder, emulate in OUTPUTS.items():
        sample_datasets(
            args.reference_meta, args.azoo_csv,
            os.path.join(args.output_dir, folder), args.num_datasets,
            args.vtt, emulate)


if __name__ == '__main__':
    main()
