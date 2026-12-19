import datetime

import numpy as np

Results = dict[datetime.date, dict[str, float]]


def aut(results_by_date: Results, metric: str) -> float:
    """
    Area Under Time of a metric, as defined in TESSERACT.

    :param results_by_date: metrics of each time unit, e.g.
        {date(2021, 1, 1): {"f1": 0.97}, date(2021, 2, 1): {"f1": 0.87}}.
        At least two time units are needed.
    :param metric: metric to use.
    :return: the area under the metric, normalised to [0, 1].
    """
    if len(results_by_date) < 2:
        raise ValueError("AUT needs at least two time units")
    scores = np.asarray(
        [results_by_date[date][metric] for date in sorted(results_by_date)]
    )
    return float(np.trapezoid(scores) / (scores.shape[0] - 1))


def average_aut(
    results_by_split: list[Results], metric: str
) -> tuple[float, float]:
    """
    A-AUT: mean and standard deviation of the AUT of each train/test split.

    :param results_by_split: the results of each split, as accepted by aut.
    :param metric: metric to use.
    :return: the mean and the population standard deviation of the AUTs.
    """
    if not results_by_split:
        raise ValueError("A-AUT needs at least one split")
    auts = [aut(results, metric) for results in results_by_split]
    return float(np.mean(auts)), float(np.std(auts))
