from typing import Optional

from android_malware_detectors.datasets_utils.dates import parse_date

from hypercube.temporal_luck.cli import build_evaluator, make_parser


def main(argv: Optional[list[str]] = None) -> None:
    """
    Evaluate the models saved by the trainer and print their A-AUT.
    """
    parser = make_parser("Evaluate on rolling time windows.")
    parser.add_argument("--models-dir",
                        default="trained_models/temporal_luck")
    parser.add_argument("--results-dir",
                        default="evaluation_results/temporal_luck")
    args = parser.parse_args(argv)
    build_evaluator(args).evaluate_all(
        args.models_dir, parse_date(args.start_date),
        parse_date(args.end_date), args.results_dir, args.time_granularity,
        args.time_granularity_value, args.training_window, args.test_window,
    )


if __name__ == '__main__':
    main()
