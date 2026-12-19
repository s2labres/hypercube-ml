import numpy as np
from scipy.stats import norm


def compute_margin_of_error_sampling(
    population_size: int,
    number_of_classes: int,
    margin_of_error: float = 0.015,
    confidence_level: float = 0.99,
) -> int:
    """
    Compute the minimum sample size representing a population.

    Applies the margin of error formula with finite population correction,
    maximum variance (p = 0.5), and a Bonferroni adjustment over K classes:
    n = N / (1 + 4 * e^2 * (N - 1) / z^2), where z is the two-sided z-score
    at confidence 1 - (1 - confidence_level) / K.

    :param population_size: size N of the population to sample from.
    :param number_of_classes: number of classes K in the population.
    :param margin_of_error: margin of error e.
    :param confidence_level: confidence level, between 0 and 1.
    :return: the minimum sample size.
    """
    if population_size == 0:
        return 0
    alpha = (1 - confidence_level) / number_of_classes
    z_score = norm.ppf(1 - alpha / 2)
    correction = 4 * (population_size - 1) * margin_of_error ** 2
    return int(np.ceil(population_size / (correction / z_score ** 2 + 1)))
