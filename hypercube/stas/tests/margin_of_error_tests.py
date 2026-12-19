import unittest

from hypercube.stas.margin_of_error_sampling import (
    compute_margin_of_error_sampling,
)


class MarginOfErrorTests(unittest.TestCase):
    def test_empty_population_needs_no_samples(self) -> None:
        population_size = 0

        sample_size = compute_margin_of_error_sampling(population_size, 1)

        self.assertEqual(sample_size, 0)

    def test_single_class(self) -> None:
        population_size = 10000

        sample_size = compute_margin_of_error_sampling(population_size, 1)

        self.assertEqual(sample_size, 4244)

    def test_bonferroni_adjustment_matches_table_vii(self) -> None:
        goodware_population, classes = 8890936, 12288

        sample_size = compute_margin_of_error_sampling(
            goodware_population, classes
        )

        self.assertEqual(sample_size, 26946)


if __name__ == '__main__':
    unittest.main()
