import argparse
from typing import Optional

from experiments.common import CLASSIFIERS, save_json
from experiments.temporal_luck import config


def main(argv: Optional[list[str]] = None) -> None:
    """
    Compute Table IV: the AUT of each split and their A-AUT.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--classifiers", nargs="+", default=CLASSIFIERS)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--models-dir", default=config.MODELS_DIR)
    parser.add_argument("--results-dir",
                        default="evaluation_results/temporal_luck/aut")
    parser.add_argument(
        "--output",
        default="experiment_outputs/temporal_luck/table_4.json")
    args = parser.parse_args(argv)
    evaluator = config.build_evaluator(args.data_dir, args.classifiers)
    summary = evaluator.evaluate_all(
        args.models_dir, *config.PERIOD, args.results_dir)
    table: dict = {}
    for (classifier, dataset), (auts, mean, std) in summary.items():
        table.setdefault(dataset, {})[classifier] = {
            "aut": auts, "mean": mean, "std": std}
    save_json(args.output, table)


if __name__ == '__main__':
    main()
