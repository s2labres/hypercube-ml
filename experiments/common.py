import csv
import datetime
import json
import os
import sys
from typing import Iterator, Optional

import matplotlib.pyplot as plt
import numpy as np
from android_malware_detectors.datasets_utils.dates import parse_date
from android_malware_detectors.datasets_utils.dataset_loader import (
    load_dataset_hashes,
)

from hypercube.utils import get_model_class

CLASSIFIERS = ["DrebinSVM", "DeepDrebin", "HCC", "RAMDA", "MalScan"]
FEATURE_FILES = {
    "DrebinSVM": "drebin.json",
    "DeepDrebin": "drebin.json",
    "HCC": "drebin.json",
    "RAMDA": "ramda.pickle",
    "MalScan": "malscan.pickle",
}

Period = tuple[datetime.date, datetime.date]
Meta = dict[str, dict]


def year_period(first: int, last: Optional[int] = None) -> Period:
    """
    :return: the first day of year first and the last day of year last.
    """
    return (datetime.date(first, 1, 1),
            datetime.date(last or first, 12, 31))


def load_meta(path: str) -> Meta:
    """
    :param path: JSON list of entries with a sha256, or dict keyed by hash.
    :return: the entries keyed by lowercase hash.
    """
    with open(path) as meta_file:
        meta = json.load(meta_file)
    if isinstance(meta, list):
        return {entry["sha256"].lower(): entry for entry in meta}
    return {sha.lower(): entry for sha, entry in meta.items()}


def save_json(path: str, content: object) -> None:
    """
    Write content as JSON, creating the parent directories.
    """
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as output:
        json.dump(content, output)


def detections(entry: dict) -> Optional[int]:
    """
    :return: the VirusTotal detections of an entry, None if unknown.
    """
    value = entry.get("vt_detection")
    return None if value in ("", None) else int(float(value))


def iter_androzoo(csv_path: str) -> Iterator[dict]:
    """
    :return: the rows of an AndroZoo CSV with a header, lowercase hashes.
    """
    csv.field_size_limit(sys.maxsize)
    with open(csv_path, newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            row["sha256"] = row["sha256"].lower()
            yield row


def month_of(value: object) -> Optional[datetime.date]:
    """
    :return: the first day of the month of a timestamp, None if missing.
    """
    if value in ("", None):
        return None
    try:
        return parse_date(value, day=1)
    except ValueError:
        return None


def samples_by_month(
    meta: Meta, hashes: list[str], date_type: str, period: Period
) -> dict[datetime.date, list[str]]:
    """
    :return: the hashes dated within the period, grouped by month.
    """
    months: dict = {}
    for sha in hashes:
        month = month_of(meta.get(sha, {}).get(date_type))
        if month is not None and period[0] <= month <= period[1]:
            months.setdefault(month, []).append(sha)
    return dict(sorted(months.items()))


def make_labels(meta: Meta, hashes: list[str], vtt: int) -> dict[str, int]:
    """
    :return: 1 for hashes with at least vtt detections and 0 for the others,
        skipping hashes with unknown detections.
    """
    labels = {}
    for sha in hashes:
        count = detections(meta.get(sha, {}))
        if count is not None:
            labels[sha] = int(count >= vtt)
    return labels


def train_and_evaluate(
    classifier: str,
    features_path: str,
    meta: Meta,
    vtt: int,
    date_type: str,
    train_period: Period,
    test_period: Period,
    model_dir: str,
    train_arguments: Optional[dict] = None,
) -> dict[datetime.date, dict[str, float]]:
    """
    Train a classifier on one period and evaluate it month by month on
    another.

    :param train_arguments: keyword arguments of the detector train method.
    :return: f1, precision, recall and fpr of each test month.
    """
    hashes = [sha.lower() for sha in load_dataset_hashes(features_path)]
    labels = make_labels(meta, hashes, vtt)
    hashes = [sha for sha in hashes if sha in labels]
    train = samples_by_month(meta, hashes, date_type, train_period)
    train_hashes = sorted(sha for month in train.values() for sha in month)
    os.makedirs(model_dir, exist_ok=True)
    detector = get_model_class(classifier)(model_dir)
    detector.train(features_path, labels, train_hashes,
                   **(train_arguments or {}))
    return detector.evaluate_time_aware(
        features_path, labels,
        samples_by_month(meta, hashes, date_type, test_period),
        other_metrics=["fpr"],
    )


def plot_series(
    series: dict[str, tuple[list, list]], ylabel: str, save_path: str
) -> None:
    """
    Plot one line per series, with a band of one standard deviation.

    :param series: {label: (values, standard deviations)}.
    """
    figure, axis = plt.subplots()
    for label, (values, deviations) in series.items():
        x = np.arange(1, len(values) + 1)
        axis.plot(x, values, label=label)
        axis.fill_between(x, np.subtract(values, deviations),
                          np.add(values, deviations), alpha=0.3)
    axis.set_xlabel("Testing period (month)")
    axis.set_ylabel(ylabel)
    axis.set_ylim(0.0, 1.0)
    axis.grid()
    axis.legend()
    save_figure(figure, save_path)


def save_figure(figure: plt.Figure, save_path: str) -> None:
    """
    Save and close a figure, creating the parent directories.
    """
    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    figure.tight_layout()
    figure.savefig(save_path)
    plt.close(figure)
