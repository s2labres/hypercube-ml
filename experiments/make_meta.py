import argparse
from typing import Optional

from android_malware_detectors.datasets_utils.dataset_loader import (
    load_dataset_hashes,
)

from experiments.common import iter_androzoo, save_json

KEYS = ["dex_date", "added", "vt_detection", "markets"]


def main(argv: Optional[list[str]] = None) -> None:
    """
    Write the meta file of the apps of a features file from the AndroZoo CSV.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("features")
    parser.add_argument("azoo_csv")
    parser.add_argument("output")
    args = parser.parse_args(argv)
    wanted = {sha.lower() for sha in load_dataset_hashes(args.features)}
    meta = [
        {"sha256": row["sha256"], **{key: row.get(key, "") for key in KEYS}}
        for row in iter_androzoo(args.azoo_csv) if row["sha256"] in wanted
    ]
    print(f"{len(meta)} of {len(wanted)} apps found")
    save_json(args.output, meta)


if __name__ == '__main__':
    main()
