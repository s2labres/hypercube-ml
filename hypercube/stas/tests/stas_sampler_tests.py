import unittest
from datetime import date
from pathlib import Path
from typing import Optional
from unittest.mock import patch

from hypercube.stas.sampler import STASSampler

DATA_DIR = Path(__file__).parent / "data"
SIZE_FUNCTION = "hypercube.stas.sampler.compute_margin_of_error_sampling"


def make_samples(
    prefix: str, amount: int, timestamp: str, detections: object
) -> list[dict]:
    return [
        {"sha": f"{prefix}{index}", "date": timestamp, "vt": detections}
        for index in range(amount)
    ]


def make_sampler(
    population: list[dict], seed: Optional[int] = 0
) -> STASSampler:
    return STASSampler(population, "sha", "date", "vt", vtt=2, seed=seed)


def two_month_population() -> list[dict]:
    return (make_samples("jan_m", 3, "2021-01-10", 5)
            + make_samples("jan_g", 30, "2021-01-10", 0)
            + make_samples("feb_m", 2, "2021-02-28", 5)
            + make_samples("feb_g", 30, "2021-02-28", 0))


def count(dataset: list[str], prefix: str) -> int:
    return sum(sha.startswith(prefix) for sha in dataset)


class STASSamplerTests(unittest.TestCase):
    def test_labels_and_excluded_samples(self) -> None:
        population = (make_samples("mal", 1, "2021-01-01", "2.0")
                      + make_samples("good", 1, "2021-01-01", 0.0)
                      + make_samples("gray", 1, "2021-01-01", 1)
                      + make_samples("novt", 1, "2021-01-01", "")
                      + make_samples("nodate", 1, "", 9))
        sampler = make_sampler(population)

        dataset = sampler.sample_dataset(
            date(2021, 1, 1), date(2021, 1, 1), malware_percentage=0.5
        )

        self.assertEqual(dataset, ["mal0", "good0"])

    def test_goodware_is_exactly_nine_times_malware(self) -> None:
        population = (make_samples("m", 7, "2021-01-01", 3)
                      + make_samples("g", 100, "2021-01-01", 0))
        sampler = make_sampler(population)

        dataset = sampler.sample_dataset(date(2021, 1, 1), date(2021, 1, 2))

        self.assertEqual((count(dataset, "m"), count(dataset, "g")), (7, 63))

    def test_whole_period_has_classes_for_every_year(self) -> None:
        sampler = make_sampler(two_month_population())

        with patch(SIZE_FUNCTION, return_value=1) as size_mock:
            sampler.sample_dataset(date(2021, 1, 1), date(2023, 12, 31))

        size_mock.assert_called_once_with(5, 12288)

    def test_monthly_windows_include_the_end_date(self) -> None:
        sampler = make_sampler(two_month_population())

        dataset = sampler.sample_dataset(
            date(2021, 1, 1), date(2021, 2, 28), "monthly"
        )

        self.assertEqual(
            (count(dataset, "jan_m"), count(dataset, "feb_m")), (3, 2)
        )

    def test_window_boundaries_per_granularity(self) -> None:
        cases = [
            ("daily", 2, [(date(2021, 12, 30), date(2022, 1, 1)),
                          (date(2022, 1, 1), date(2022, 1, 3))]),
            ("weekly", 1, [(date(2021, 12, 30), date(2022, 1, 3))]),
            ("monthly", 1, [(date(2021, 12, 30), date(2022, 1, 1)),
                            (date(2022, 1, 1), date(2022, 1, 3))]),
            ("yearly", 1, [(date(2021, 12, 30), date(2022, 1, 1)),
                           (date(2022, 1, 1), date(2022, 1, 3))]),
        ]
        sampler = make_sampler([])
        for granularity, value, expected in cases:
            with self.subTest(granularity=granularity):
                with patch.object(
                    sampler, "_sample_window", return_value=[]
                ) as window_mock:
                    sampler.sample_dataset(
                        date(2021, 12, 30), date(2022, 1, 2),
                        granularity, value,
                    )

                windows = [c.args[:2] for c in window_mock.call_args_list]
                self.assertEqual(windows, expected)

    def test_scarce_goodware_is_all_taken_with_a_warning(self) -> None:
        population = (make_samples("m", 2, "2021-01-01", 3)
                      + make_samples("g", 4, "2021-01-01", 0))
        sampler = make_sampler(population)

        with self.assertLogs("hypercube.stas.sampler", "WARNING"):
            dataset = sampler.sample_dataset(
                date(2021, 1, 1), date(2021, 1, 1)
            )

        self.assertEqual(count(dataset, "g"), 4)

    def test_same_seed_gives_same_dataset(self) -> None:
        population = two_month_population()
        first = make_sampler(population, seed=7)
        second = make_sampler(population, seed=7)

        datasets = [
            sampler.sample_dataset(date(2021, 1, 1), date(2021, 2, 28))
            for sampler in (first, second)
        ]

        self.assertEqual(datasets[0], datasets[1])

    def test_population_loaded_from_path(self) -> None:
        path = DATA_DIR / "population_descriptor.json"
        sampler = STASSampler(
            path, "fake_hash", "timestamp", "num_detection", vtt=4
        )

        dataset = sampler.sample_dataset(
            date(2015, 1, 1), date(2015, 12, 31), malware_percentage=0.5
        )

        self.assertEqual(count(dataset, "m"), 3)

    def test_invalid_population_type(self) -> None:
        population = {"not": "a list"}

        with self.assertRaises(TypeError):
            make_sampler(population)

    def test_invalid_arguments(self) -> None:
        cases = [
            {"malware_percentage": 0},
            {"malware_percentage": 1},
            {"time_granularity": "hourly"},
            {"time_granularity": "monthly", "time_granularity_value": 0},
        ]
        sampler = make_sampler([])
        for arguments in cases:
            with self.subTest(**arguments):
                with self.assertRaises(ValueError):
                    sampler.sample_dataset(
                        date(2021, 1, 1), date(2021, 2, 1), **arguments
                    )


if __name__ == '__main__':
    unittest.main()
