import argparse
import json
import os
import pickle
from typing import Optional

from android_malware_detectors.datasets_utils.dataset_loader import (
    load_dataset_hashes,
)

from hypercube.utils import get_model_class

from experiments.common import (
    CLASSIFIERS,
    FEATURE_FILES,
    iter_androzoo,
    make_labels,
)
from experiments.sets_evaluation import train_arguments

EXPERIMENTS = [
    "gp_gp", "gp_aa", "gp_even", "gp_prop",
    "aa_aa", "aa_gp", "aa_even", "aa_prop",
    "even_gp", "even_aa", "even_even",
    "prop_gp", "prop_aa", "prop_prop",
    "gpaa_gpaa", "gpaa_aagp", "aagp_gpaa", "aagp_aagp",
]


def load_hashes(shas_dir: str, config: str, split: str, run: int) -> list:
    """
    :return: the hashes of a split of a configuration.
    """
    path = os.path.join(shas_dir, config, f"{split}_{run}.json")
    with open(path) as shas_file:
        return [sha.lower() for sha in json.load(shas_file)]


def load_needed_meta(azoo_csv: str, shas_dir: str, runs: int) -> dict:
    """
    :return: the AndroZoo rows of every sampled app.
    """
    wanted: set = set()
    for config in {name for e in EXPERIMENTS for name in e.split("_")}:
        for split in ("train", "test"):
            for run in range(1, runs + 1):
                wanted.update(load_hashes(shas_dir, config, split, run))
    return {row["sha256"]: row for row in iter_androzoo(azoo_csv)
            if row["sha256"] in wanted}


def features_of(
    args: argparse.Namespace, classifier: str, config: str, split: str
) -> str:
    """
    :return: the features of a split of a configuration.
    """
    return os.path.join(args.features_dir, config,
                        f"{split}_compressed_{FEATURE_FILES[classifier]}")


def usable(
    hashes: list[str], features: str, labels: dict[str, int]
) -> list[str]:
    """
    :return: the hashes having both features and a label.
    """
    available = {sha.lower() for sha in load_dataset_hashes(features)}
    selected = [sha for sha in hashes if sha in available and sha in labels]
    if len(selected) < len(hashes):
        print(f"{features}: {len(hashes) - len(selected)} apps missing")
    return selected


def evaluate_run(
    args: argparse.Namespace,
    classifier: str,
    experiment: str,
    run: int,
    meta: dict,
) -> None:
    """
    Train on one configuration, test on another and save the metrics.
    """
    output_dir = os.path.join(args.output_dir, "exp", experiment, str(run),
                              classifier.lower())
    os.makedirs(output_dir, exist_ok=True)
    features, hashes, labels = {}, {}, {}
    for split, config in zip(("train", "test"), experiment.split("_")):
        features[split] = features_of(args, classifier, config, split)
        sampled = load_hashes(args.shas_dir, config, split, run)
        labels[split] = make_labels(meta, sampled, args.vtt)
        hashes[split] = usable(sampled, features[split], labels[split])
    detector = get_model_class(classifier)(output_dir)
    epochs = 5 if args.published else None
    detector.train(
        features["train"], labels["train"], sorted(hashes["train"]),
        **train_arguments(classifier, args.families, epochs))
    results = detector.evaluate(
        features["test"], {sha: labels["test"][sha] for sha in hashes["test"]},
        sorted(hashes["test"]))
    path = os.path.join(output_dir, f"performance_{run}.pkl")
    with open(path, "wb") as results_file:
        pickle.dump(results, results_file)


def parse_arguments(argv: Optional[list[str]]) -> argparse.Namespace:
    """
    :return: the arguments, --published implying VTT 4.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("models_list", nargs="+", choices=CLASSIFIERS)
    parser.add_argument("--azoo-csv",
                        default="data/latest_with-added-date.csv")
    parser.add_argument("--shas-dir", default="data/app_markets/shas")
    parser.add_argument("--features-dir", default="data/app_markets/datasets")
    parser.add_argument("--output-dir",
                        default="evaluation_results/app_markets")
    parser.add_argument("--families", default="data/all_families_db.json")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--vtt", type=int)
    parser.add_argument(
        "--published", action="store_true",
        help="Label with VTT 4 and train HCC for 5 epochs.")
    args = parser.parse_args(argv)
    if args.vtt is None:
        args.vtt = 4 if args.published else 2
    return args


def main(argv: Optional[list[str]] = None) -> None:
    """
    Run every train/test scenario of Table VI.
    """
    args = parse_arguments(argv)
    meta = load_needed_meta(args.azoo_csv, args.shas_dir, args.runs)
    for classifier in args.models_list:
        for experiment in EXPERIMENTS:
            for run in range(1, args.runs + 1):
                print(f"{classifier} | {experiment} | run {run}")
                evaluate_run(args, classifier, experiment, run, meta)


if __name__ == '__main__':
    main()
