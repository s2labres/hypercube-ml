import datetime
import logging
import random
from typing import Callable, Iterable

from android_malware_detectors.datasets_utils.dates import parse_date

from experiments.common import Meta, detections, month_of

LOGGER = logging.getLogger(__name__)

TRANSCEND_CUTOFFS = {
    2014: datetime.date(2017, 4, 8),
    2015: datetime.date(2017, 4, 8),
    2016: datetime.date(2017, 4, 8),
    2017: datetime.date(2019, 1, 12),
    2018: datetime.date(2019, 1, 12),
}
APIGRAPH_CUTOFF = datetime.date(2019, 12, 31)

Counts = dict[datetime.date, int]
Pool = dict[datetime.date, list[dict]]


def monthly_counts(
    meta: Meta, date_type: str, keep: Callable[[int], bool]
) -> Counts:
    """
    :param keep: whether a sample with this number of detections counts.
    :return: the number of kept samples of each month from 2014 to 2018.
    """
    counts: dict = {}
    for entry in meta.values():
        month = month_of(entry.get(date_type))
        count = detections(entry)
        if month is None or count is None or not keep(count):
            continue
        if 2014 <= month.year <= 2018:
            counts[month] = counts.get(month, 0) + 1
    return counts


def on_or_before(value: object, cutoff: datetime.date) -> bool:
    """
    :return: whether a timestamp exists and is not after the cutoff.
    """
    if value in ("", None):
        return False
    try:
        return parse_date(value) <= cutoff
    except ValueError:
        return False


def existed_for_transcend(row: dict) -> bool:
    """
    :return: whether AndroZoo had the app and its VirusTotal scan when the
        corresponding part of Transcendent was sampled.
    """
    month = month_of(row.get("dex_date"))
    cutoff = TRANSCEND_CUTOFFS.get(month.year) if month else None
    if cutoff is None:
        return False
    return (on_or_before(row.get("added"), cutoff)
            and on_or_before(row.get("vt_scan_date"), cutoff))


def build_pool(
    rows: Iterable[dict], keep: Callable[[dict, int], bool]
) -> Pool:
    """
    :param keep: whether a row with this number of detections is eligible.
    :return: eligible apps of 2014-2018 grouped by dex date month.
    """
    pool: dict = {}
    for row in rows:
        month = month_of(row.get("dex_date"))
        count = detections(row)
        if month is None or count is None or not 2014 <= month.year <= 2018:
            continue
        if keep(row, count):
            pool.setdefault(month, []).append({
                "sha256": row["sha256"], "dex_date": row["dex_date"],
                "vt_detection": count})
    return pool


def sample_matching(
    counts: Counts, pool: Pool, generator: random.Random
) -> list[dict]:
    """
    :return: for each month, as many apps of the pool as counts requires, or
        all of them when there are not enough.
    """
    sample = []
    for month, count in sorted(counts.items()):
        available = pool.get(month, [])
        if len(available) < count:
            LOGGER.warning("%s: %d requested, %d available",
                           month, count, len(available))
        sample += generator.sample(available, min(count, len(available)))
    return sample
