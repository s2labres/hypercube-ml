import unittest
from datetime import date

from hypercube.temporal_luck.temporal_windows import (
    test_slice_iterator,
    training_slice_iterator,
)

START, END = date(2020, 1, 1), date(2023, 12, 31)


def months(first: tuple, last: tuple) -> tuple[date, date]:
    return date(*first, 1), date(*last)


def windows(iterator: object, training: int, test: int) -> list:
    return list(iterator(START, END, training, test, "monthly", 1))


class TemporalWindowsTests(unittest.TestCase):
    def test_training_slice_iterator(self) -> None:
        years = [months((y, 1), (y, 12, 31)) for y in (2020, 2021, 2022)]
        cases = {
            (12, 12): years,
            (12, 15): years[:2],
            (12, 6): [
                years[0], months((2020, 7), (2021, 6, 30)),
                years[1], months((2021, 7), (2022, 6, 30)),
                years[2], months((2022, 7), (2023, 6, 30)),
            ],
            (12, 5): [
                years[0], months((2020, 6), (2021, 5, 31)),
                months((2020, 11), (2021, 10, 31)),
                months((2021, 4), (2022, 3, 31)),
                months((2021, 9), (2022, 8, 31)),
                months((2022, 2), (2023, 1, 31)),
                months((2022, 7), (2023, 6, 30)),
            ],
        }
        for sizes, expected in cases.items():
            with self.subTest(sizes=sizes):
                result = windows(training_slice_iterator, *sizes)

                self.assertEqual(result, expected)

    def test_test_slice_iterator(self) -> None:
        years = [months((y, 1), (y, 12, 31)) for y in (2021, 2022, 2023)]
        cases = {
            (12, 12): years,
            (12, 15): [months((2021, 1), (2022, 3, 31)),
                       months((2022, 1), (2023, 3, 31))],
            (12, 6): [
                months((y, m), (y, m + 5, 30 if m == 1 else 31))
                for y in (2021, 2022, 2023) for m in (1, 7)
            ],
            (12, 5): [
                months((2021, 1), (2021, 5, 31)),
                months((2021, 6), (2021, 10, 31)),
                months((2021, 11), (2022, 3, 31)),
                months((2022, 4), (2022, 8, 31)),
                months((2022, 9), (2023, 1, 31)),
                months((2023, 2), (2023, 6, 30)),
                months((2023, 7), (2023, 11, 30)),
            ],
        }
        for sizes, expected in cases.items():
            with self.subTest(sizes=sizes):
                result = windows(test_slice_iterator, *sizes)

                self.assertEqual(result, expected)

    def test_yearly_windows(self) -> None:
        arguments = (START, date(2022, 12, 31), 1, 1, "yearly", 1)

        result = list(test_slice_iterator(*arguments))

        self.assertEqual(result, [months((2021, 1), (2021, 12, 31)),
                                  months((2022, 1), (2022, 12, 31))])

    def test_weekly_and_daily_windows_end_on_their_last_day(self) -> None:
        cases = [("daily", date(2021, 2, 1), date(2021, 1, 2)),
                 ("weekly", date(2021, 3, 1), date(2021, 1, 14))]
        for granularity, end, last_day in cases:
            with self.subTest(granularity=granularity):
                arguments = (date(2021, 1, 1), end, 2, 2, granularity, 1)

                window = next(training_slice_iterator(*arguments))

                self.assertEqual(window[1], last_day)

    def test_period_shorter_than_one_split(self) -> None:
        arguments = (START, date(2020, 6, 30), 12, 12, "monthly", 1)

        result = list(training_slice_iterator(*arguments))

        self.assertEqual(result, [])


if __name__ == '__main__':
    unittest.main()
