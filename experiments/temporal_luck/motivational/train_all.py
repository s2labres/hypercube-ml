import argparse
from typing import Optional

from experiments.common import CLASSIFIERS
from experiments.temporal_luck import config


def main(argv: Optional[list[str]] = None) -> None:
    """
    Train every classifier on each year of both datasets.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--classifiers", nargs="+", default=CLASSIFIERS)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--models-dir", default=config.MODELS_DIR)
    args = parser.parse_args(argv)
    evaluator = config.build_evaluator(args.data_dir, args.classifiers)
    evaluator.train_all(*config.PERIOD, 12, 12, "monthly", 1,
                        args.models_dir, config.FAMILIES)


if __name__ == '__main__':
    main()
