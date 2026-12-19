import calendar
import datetime
import math
from typing import Iterator

from android_malware_detectors.datasets_utils.dates import (
    generate_dates_in_interval,
)

Window = tuple[datetime.date, datetime.date]


def training_slice_iterator(
    dataset_min_date: datetime.date,
    dataset_max_date: datetime.date,
    training_segment_size: int,
    test_segment_size: int,
    time_granularity: str,
    time_granularity_value: int,
) -> Iterator[Window]:
    """
    :param training_segment_size: time units in each training window.
    :param test_segment_size: time units in each test window.
    :param time_granularity: "daily", "weekly", "monthly" or "yearly".
    :param time_granularity_value: days, weeks, months or years per unit.
    :return: the first and last day of each training window.
    """
    dates, unit = _units(
        dataset_min_date, dataset_max_date,
        time_granularity, time_granularity_value,
    )
    for first in _starts(dates, training_segment_size, test_segment_size):
        last = first + training_segment_size - 1
        yield dates[first], _last_day(dates[last], unit)


def test_slice_iterator(
    dataset_min_date: datetime.date,
    dataset_max_date: datetime.date,
    training_segment_size: int,
    test_segment_size: int,
    time_granularity: str,
    time_granularity_value: int,
) -> Iterator[Window]:
    """
    Same parameters as training_slice_iterator.

    :return: the first and last day of each test window.
    """
    dates, unit = _units(
        dataset_min_date, dataset_max_date,
        time_granularity, time_granularity_value,
    )
    for first in _starts(dates, training_segment_size, test_segment_size):
        start = first + training_segment_size
        yield dates[start], _last_day(
            dates[start + test_segment_size - 1], unit
        )


def _units(
    start: datetime.date, end: datetime.date, granularity: str, value: int
) -> tuple[list[datetime.date], tuple[str, int]]:
    if granularity == "yearly":
        granularity, value = "monthly", 12 * value
    dates = generate_dates_in_interval(start, end, granularity, value)
    return dates, (granularity, value)


def _starts(dates: list, training_size: int, test_size: int) -> range:
    step = min(training_size, test_size)
    longest = max(training_size, test_size)
    if test_size >= training_size:
        count = math.floor((len(dates) - longest) / step)
    else:
        count = math.floor((len(dates) - training_size) / step)
    return range(0, max(count, 0) * step, step)


def _last_day(
    unit_start: datetime.date, unit: tuple[str, int]
) -> datetime.date:
    granularity, value = unit
    if granularity != "monthly":
        days = value * (7 if granularity == "weekly" else 1)
        return unit_start + datetime.timedelta(days=days - 1)
    years, month = divmod(unit_start.month - 1 + value - 1, 12)
    year, month = unit_start.year + years, month + 1
    return datetime.date(year, month, calendar.monthrange(year, month)[1])
