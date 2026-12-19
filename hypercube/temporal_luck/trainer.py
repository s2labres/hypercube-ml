from typing import Optional

from android_malware_detectors.datasets_utils.dates import parse_date

from hypercube.temporal_luck.cli import build_evaluator, make_parser


def main(argv: Optional[list[str]] = None) -> None:
    """
    Train classifiers on every training window.
    """
    parser = make_parser("Train on rolling time windows.")
    parser.add_argument("--families", default="data/all_families_db.json")
    parser.add_argument("--save-dir",
                        default="trained_models/temporal_luck")
    parser.add_argument("--compact-data", action="store_true")
    args = parser.parse_args(argv)
    build_evaluator(args).train_all(
        parse_date(args.start_date), parse_date(args.end_date),
        args.training_window, args.test_window, args.time_granularity,
        args.time_granularity_value, args.save_dir, args.families,
        args.compact_data,
    )


if __name__ == '__main__':
    main()
