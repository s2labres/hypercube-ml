import unittest
from datetime import date

from hypercube.temporal_luck.aut import aut, average_aut


def monthly(*scores: float) -> dict:
    return {date(2021, month, 1): {"f1": score}
            for month, score in enumerate(scores, start=1)}


class AUTTests(unittest.TestCase):
    def test_aut_orders_by_date(self) -> None:
        results = dict(reversed(list(monthly(1.0, 0.5, 0.0, 0.0).items())))

        value = aut(results, "f1")

        self.assertAlmostEqual(value, 1 / 3)

    def test_aut_needs_two_time_units(self) -> None:
        results = monthly(0.5)

        with self.assertRaises(ValueError):
            aut(results, "f1")

    def test_average_aut_is_computed_over_splits(self) -> None:
        splits = [monthly(1.0, 1.0), monthly(0.5, 0.5)]

        mean, std = average_aut(splits, "f1")

        self.assertEqual((mean, std), (0.75, 0.25))

    def test_average_aut_needs_a_split(self) -> None:
        splits = []

        with self.assertRaises(ValueError):
            average_aut(splits, "f1")


if __name__ == '__main__':
    unittest.main()
