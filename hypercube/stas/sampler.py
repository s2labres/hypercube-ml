import datetime
import logging
import random
from bisect import bisect_left
from pathlib import Path
from typing import Iterator, Optional, Union

from android_malware_detectors.datasets_utils.dates import parse_date
from android_malware_detectors.utils import load_json

from hypercube.stas.margin_of_error_sampling import (
    compute_margin_of_error_sampling,
)

LOGGER = logging.getLogger(__name__)

CLASSES_PER_YEAR = 4 * 2 ** 10

Timeline = list[tuple[datetime.date, str]]


class STASSampler:
    """
    Statistically representative, TESSERACT-guided Application Sampling.
    """

    def __init__(
        self,
        population_descriptor_json: Union[str, Path, list[dict]],
        sample_hash_type: str,
        timestamp_type: str,
        detections_key: str,
        vtt: int = 2,
        seed: Optional[int] = None,
    ) -> None:
        """
        :param population_descriptor_json: list of samples, or path to a
            JSON file containing it.
        :param sample_hash_type: key of the hash identifying each sample.
        :param timestamp_type: key of the timestamp of each sample. Samples
            with an empty timestamp are ignored.
        :param detections_key: key of the number of VirusTotal detections.
            Samples with no value are ignored.
        :param vtt: minimum number of detections of a malware sample. Samples
            with more than 0 and fewer than vtt detections are excluded.
        :param seed: seed making the sampling reproducible.
        """
        population = self._load_population(population_descriptor_json)
        self._random = random.Random(seed)
        malware, goodware = {}, {}
        for sample in population:
            detections = sample.get(detections_key)
            timestamp = sample.get(timestamp_type)
            if detections in ("", None) or timestamp in ("", None):
                continue
            detections = int(float(detections))
            if detections >= vtt:
                malware[sample[sample_hash_type]] = parse_date(timestamp)
            elif detections == 0:
                goodware[sample[sample_hash_type]] = parse_date(timestamp)
        self._malware = self._to_timeline(malware)
        self._goodware = self._to_timeline(goodware)

    def sample_dataset(
        self,
        start_date: datetime.date,
        end_date: datetime.date,
        time_granularity: Optional[str] = None,
        time_granularity_value: int = 1,
        malware_percentage: float = 0.1,
    ) -> list[str]:
        """
        Sample a dataset between two dates, both included.

        The malware sample size of each window is the margin of error sample
        size of its malware population, with 4096 classes for each calendar
        year in the window. Goodware is added to reach malware_percentage.

        :param start_date: first day of the dataset.
        :param end_date: last day of the dataset.
        :param time_granularity: None to sample the whole period at once, or
            "daily", "weekly", "monthly" or "yearly" to sample each window
            separately.
        :param time_granularity_value: days, weeks, months or years in each
            window.
        :param malware_percentage: fraction of malware, between 0 and 1.
        :return: the hashes of the sampled apps.
        """
        if not 0 < malware_percentage < 1:
            raise ValueError("malware_percentage must be between 0 and 1")
        dataset = []
        windows = _split_period(
            start_date, end_date, time_granularity, time_granularity_value
        )
        for window_start, window_end in windows:
            dataset += self._sample_window(
                window_start, window_end, malware_percentage
            )
        return dataset

    def _sample_window(
        self,
        start: datetime.date,
        end: datetime.date,
        malware_percentage: float,
    ) -> list[str]:
        malware = _hashes_between(self._malware, start, end)
        goodware = _hashes_between(self._goodware, start, end)
        last_day = end - datetime.timedelta(days=1)
        classes = CLASSES_PER_YEAR * (last_day.year - start.year + 1)
        malware_size = compute_margin_of_error_sampling(len(malware), classes)
        goodware_size = round(
            malware_size * (1 - malware_percentage) / malware_percentage
        )
        if goodware_size > len(goodware):
            LOGGER.warning(
                "%s - %s: %d goodware requested, %d available",
                start, last_day, goodware_size, len(goodware),
            )
            goodware_size = len(goodware)
        return (self._random.sample(malware, malware_size)
                + self._random.sample(goodware, goodware_size))

    @staticmethod
    def _load_population(
        descriptor: Union[str, Path, list[dict]]
    ) -> list[dict]:
        if isinstance(descriptor, list):
            return descriptor
        if isinstance(descriptor, (str, Path)):
            return load_json(descriptor)
        raise TypeError("Population descriptor must be a str, Path or list")

    @staticmethod
    def _to_timeline(samples: dict[str, datetime.date]) -> Timeline:
        return sorted((date, sha) for sha, date in samples.items())


def _hashes_between(
    timeline: Timeline, start: datetime.date, end: datetime.date
) -> list[str]:
    first = bisect_left(timeline, (start, ""))
    last = bisect_left(timeline, (end, ""))
    return [sha for _, sha in timeline[first:last]]


def _split_period(
    start: datetime.date,
    end: datetime.date,
    granularity: Optional[str],
    value: int,
) -> Iterator[tuple[datetime.date, datetime.date]]:
    limit = end + datetime.timedelta(days=1)
    while start < limit:
        if granularity is None:
            boundary = limit
        else:
            boundary = min(_next_boundary(start, granularity, value), limit)
        yield start, boundary
        start = boundary


def _next_boundary(
    date: datetime.date, granularity: str, value: int
) -> datetime.date:
    if value < 1:
        raise ValueError("time_granularity_value must be positive")
    if granularity in ("daily", "weekly"):
        days = value if granularity == "daily" else 7 * value
        return date + datetime.timedelta(days=days)
    if granularity == "yearly":
        return datetime.date(date.year + value, 1, 1)
    if granularity == "monthly":
        years, month = divmod(date.month - 1 + value, 12)
        return datetime.date(date.year + years, month + 1, 1)
    raise ValueError(f"Unknown time granularity: {granularity}")
