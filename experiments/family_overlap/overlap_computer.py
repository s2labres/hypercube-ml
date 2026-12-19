import datetime
from typing import Callable

import numpy as np

from experiments.common import Meta, detections, month_of

Families = dict[str, str]
Overlaps = dict[datetime.date, float]


def family_overlap(
    hashes: list[str], known_families: set[str], families: Families
) -> float:
    """
    :return: the fraction of hashes belonging to a known family. Hashes
        without a family count as unknown.
    """
    known = 0
    for sha in hashes:
        family = families.get(sha)
        if family and family.lower() in known_families:
            known += 1
    return known / len(hashes)


def group_malware(
    meta: Meta,
    date_type: str,
    vtt: int,
    period_of: Callable[[datetime.date], datetime.date],
) -> dict[datetime.date, list[str]]:
    """
    :param period_of: maps the month of a sample to the start of its period.
    :return: the malware hashes of each period.
    """
    periods: dict = {}
    for sha, entry in meta.items():
        month = month_of(entry.get(date_type))
        if month is not None and (detections(entry) or 0) >= vtt:
            periods.setdefault(period_of(month), []).append(sha)
    return dict(sorted(periods.items()))


def overlaps_with_training(
    meta: Meta,
    families: Families,
    date_type: str,
    vtt: int,
    training_year: int,
    period_of: Callable[[datetime.date], datetime.date],
) -> Overlaps:
    """
    :return: the family overlap of each period after the training year.
    """
    training = group_malware(
        meta, date_type, vtt, lambda month: month.replace(month=1))
    known = {
        families[sha].lower()
        for sha in training.get(datetime.date(training_year, 1, 1), [])
        if families.get(sha)
    }
    return {
        period: family_overlap(hashes, known, families)
        for period, hashes in group_malware(
            meta, date_type, vtt, period_of).items()
        if period.year > training_year
    }


def aggregate(overlaps: list[Overlaps]) -> tuple[Overlaps, Overlaps]:
    """
    :return: the mean and sample standard deviation of several datasets.
    """
    periods = sorted(set().union(*overlaps))
    mean, std = {}, {}
    for period in periods:
        values = [result[period] for result in overlaps if period in result]
        mean[period] = float(np.mean(values))
        std[period] = float(np.std(values, ddof=1)) if len(values) > 1 else 0.0
    return mean, std
