import argparse
import csv
import datetime
import hashlib
import os
import pickle
import random
from typing import Optional

import numpy as np

from experiments.common import save_json

CSV_FIELDS = ["sha256", "dex_date", "added", "vt_detection", "vt_scan_date",
              "markets"]
MARKETS = ["play.google.com", "anzhi", "appchina", "VirusShare"]
NOISE_FEATURES = 200


def make_apps(
    years: list[int], per_month: int, seed: int = 0
) -> list[dict]:
    """
    :return: synthetic apps, a third of which are malware, with every
        timestamp and market used by the experiments.
    """
    generator = random.Random(seed)
    apps = []
    for year in years:
        for month in range(1, 13):
            for index in range(per_month):
                apps.append(_make_app(
                    generator, datetime.date(year, month, 1), index))
    return apps


def _make_app(
    generator: random.Random, date: datetime.date, index: int
) -> dict:
    malware = index % 3 == 0
    sha = hashlib.sha256(
        f"{date}-{index}-{generator.random()}".encode()).hexdigest()
    day = date.replace(day=generator.randint(1, 28)).isoformat()
    market = MARKETS[(index // 3) % len(MARKETS)]
    return {
        "sha256": sha,
        "dex_date": day,
        "gp_date": day,
        "vt_first_submission_date": day,
        "added": day,
        "vt_scan_date": day,
        "vt_detection": 20 if malware else 0,
        "markets": market,
        "family": f"family{index % 4}" if malware else None,
    }


def write_features(
    directory: str, prefix: str, apps: list[dict], seed: int = 0
) -> None:
    """
    Write Drebin, RAMDA and MalScan features correlated with the labels.
    """
    os.makedirs(directory, exist_ok=True)
    generator = np.random.default_rng(seed)
    drebin, ramda, malscan = {}, {}, {}
    for app in apps:
        sha, malware = app["sha256"], app["vt_detection"] > 0
        features = {f"noise::{sha}_{i}": 1 for i in range(NOISE_FEATURES)}
        kind = "bad" if malware else "good"
        features.update({f"{kind}::{i}": 1 for i in range(20)})
        drebin[sha] = features
        vector = (generator.random(379) < 0.1).astype(np.float32)
        vector[:40] = float(malware)
        ramda[sha] = vector
        centrality = (generator.random(200) < 0.1) * generator.random(200)
        centrality[:20] = 1.0 if malware else 0.0
        malscan[sha] = centrality
    save_json(os.path.join(directory, f"{prefix}drebin.json"), drebin)
    for name, content in (("ramda", ramda), ("malscan", malscan)):
        path = os.path.join(directory, f"{prefix}{name}.pickle")
        with open(path, "wb") as features_file:
            pickle.dump(content, features_file)


def write_azoo_csv(path: str, apps: list[dict]) -> None:
    """
    Write the apps as an AndroZoo CSV with a header.
    """
    with open(path, "w", newline="") as azoo_file:
        writer = csv.DictWriter(azoo_file, CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(apps)


def write_data_directory(root: str, apps: list[dict]) -> None:
    """
    Write a mock of the data directory used by the experiments.
    """
    os.makedirs(root, exist_ok=True)
    write_azoo_csv(os.path.join(root, "latest_with-added-date.csv"), apps)
    save_json(os.path.join(root, "all_families_db.json"),
              {a["sha256"]: a["family"] for a in apps if a["family"]})
    for folder in ("apigraph", "transcendent"):
        save_json(os.path.join(root, "meta_files", f"{folder}_meta.json"),
                  apps)
        write_features(os.path.join(root, "datasets", folder),
                       f"{folder}_", apps)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Generate a mock data directory.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir")
    parser.add_argument("--years", type=int, nargs="+",
                        default=[2014, 2015, 2016, 2017, 2018])
    parser.add_argument("--per-month", type=int, default=12)
    args = parser.parse_args(argv)
    write_data_directory(args.output_dir,
                         make_apps(args.years, args.per_month))


if __name__ == '__main__':
    main()
