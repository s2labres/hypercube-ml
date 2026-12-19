import argparse
import json
import os
import random
from typing import Optional

from hypercube.stas.margin_of_error_sampling import (
    compute_margin_of_error_sampling,
)
from hypercube.stas.sampler import CLASSES_PER_YEAR, STASSampler

from experiments.common import detections, month_of, save_json, year_period

METHODS = ["dada", "stratified", "stas"]


def load_population(
    path: str, date_type: str, years: tuple[int, int]
) -> list[dict]:
    """
    :param path: JSON list of entries, or dict keyed by hash.
    :return: the entries dated within the years with known detections.
    """
    with open(path) as population_file:
        population = json.load(population_file)
    if isinstance(population, dict):
        population = [{"sha256": sha, **entry}
                      for sha, entry in population.items()]
    selected = []
    for entry in population:
        month = month_of(entry.get(date_type))
        if month and years[0] <= month.year <= years[1]:
            if detections(entry) is not None:
                selected.append(entry)
    return selected


def uniform_sample(
    hashes: list[str], years: int, generator: random.Random
) -> list[str]:
    """
    :return: a uniform sample with the margin of error size of the hashes.
    """
    size = compute_margin_of_error_sampling(
        len(hashes), CLASSES_PER_YEAR * years)
    return generator.sample(hashes, size)


def sample_hashes(
    method: str,
    population: list[dict],
    date_type: str,
    years: tuple[int, int],
    vtt: int,
    seed: int,
) -> list[str]:
    """
    :param method: "dada" (uniform over all apps), "stratified" (uniform over
        malware and goodware separately) or "stas".
    :return: the sampled hashes.
    """
    if method == "stas":
        sampler = STASSampler(population, "sha256", date_type,
                              "vt_detection", vtt, seed)
        period = year_period(*years)
        return sampler.sample_dataset(*period)
    if method not in METHODS:
        raise ValueError(f"Unknown sampling method: {method}")
    generator = random.Random(seed)
    malware = [e["sha256"] for e in population if detections(e) >= vtt]
    goodware = [e["sha256"] for e in population if detections(e) == 0]
    count = years[1] - years[0] + 1
    if method == "dada":
        return uniform_sample(malware + goodware, count, generator)
    return (uniform_sample(malware, count, generator)
            + uniform_sample(goodware, count, generator))


def main(argv: Optional[list[str]] = None) -> None:
    """
    Sample the datasets of the dataset size experiment (Section VIII).
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("population")
    parser.add_argument("--output-dir", default="data/sampling")
    parser.add_argument("--date-type", default="gp_date")
    parser.add_argument("--start-year", type=int, default=2021)
    parser.add_argument("--end-year", type=int, default=2023)
    parser.add_argument("--vtt", type=int, default=2)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args(argv)
    years = (args.start_year, args.end_year)
    population = load_population(args.population, args.date_type, years)
    entries = {entry["sha256"]: entry for entry in population}
    for method in METHODS:
        for run in range(1, args.runs + 1):
            hashes = sample_hashes(method, population, args.date_type, years,
                                   args.vtt, run)
            save_json(os.path.join(args.output_dir,
                                   f"{method}_v{run}_meta.json"),
                      [entries[sha] for sha in hashes])


if __name__ == '__main__':
    main()
