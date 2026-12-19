import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, NamedTuple, Optional

from experiments.common import CLASSIFIERS
from experiments.temporal_luck import config

ROOT = Path(__file__).resolve().parents[1]


class Step(NamedTuple):
    """
    A module to run with its arguments and the files it needs.
    """

    module: str
    arguments: list[str]
    inputs: list[str]


def figure_3(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Figure 3.
    """
    return [Step("timestamps.experiment_1.figure_3_generator", [],
                 ["data/timestamps/experiment_1", config.FAMILIES])]


def timestamp_tables(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Tables II and III.
    """
    inputs = ["data/unified_gp_metadata.json",
              "data/apk_vt_timestamps_db.json"]
    return [Step(f"timestamps.experiment_2.table_{n}_generator", [], inputs)
            for n in (2, 3)]


def temporal_luck(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Figures 1, 4, 5 and 9 and of Table IV.
    """
    inputs = ["data/datasets", "data/meta_files", config.FAMILIES]
    chosen = ["--classifiers", *args.classifiers]
    prefix = "temporal_luck.motivational."
    steps = [Step(prefix + name, chosen, inputs)
             for name in ("train_all", "evaluate_models", "comparison_plots")]
    steps += [Step(prefix + "motivational_plots", [classifier, dataset], [])
              for classifier in args.classifiers
              for dataset in config.DATASETS]
    return steps + [
        Step("temporal_luck.aut.compute_all_auts", chosen, inputs)]


def family_overlap(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Figure 2.
    """
    return [Step("family_overlap.figure_2_generator", [],
                 ["data/meta_files", config.FAMILIES])]


def table_5(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Table V.
    """
    return [Step("markets.table_5_generator", [],
                 ["data/latest_with-added-date.csv", "data/meta_files"])]


def markets(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Table VI.
    """
    subset = "data/app_markets/androzoo_subset.csv"
    arguments = [*args.classifiers, "--azoo-csv", subset, *_published(args)]
    inputs = [subset, "data/app_markets/shas", "data/app_markets/datasets"]
    return [Step("markets.evaluate_all_scenarios", arguments, inputs),
            Step("markets.table_6_generator", [], [])]


def vtt(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Figure 6.
    """
    return [_manifest_step("vtt.evaluate", "data/vtt/manifest.json", args)]


def sampling(args: argparse.Namespace) -> list[Step]:
    """
    :return: the steps of Figure 7 and Table VII.
    """
    return [_manifest_step(
        "sampling.evaluate", "data/sampling/manifest.json", args)]


EXPERIMENTS: dict[str, Callable[[argparse.Namespace], list[Step]]] = {
    "figure_3": figure_3,
    "timestamp_tables": timestamp_tables,
    "temporal_luck": temporal_luck,
    "family_overlap": family_overlap,
    "table_5": table_5,
    "markets": markets,
    "vtt": vtt,
    "sampling": sampling,
}


def parse_arguments(argv: Optional[list[str]]) -> argparse.Namespace:
    """
    :return: the arguments, with every experiment selected by default.
    """
    parser = argparse.ArgumentParser(
        description="Run the experiments of the paper. Saved models and "
                    "results are reused: delete them to compute them again.")
    parser.add_argument("experiments", nargs="*",
                        help=f"Any of: {', '.join(EXPERIMENTS)}. "
                             "All of them by default.")
    parser.add_argument("--classifiers", nargs="+", choices=CLASSIFIERS,
                        default=CLASSIFIERS)
    parser.add_argument("--published", action="store_true",
                        help="Use the settings of the paper if different.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Only print the commands.")
    parser.add_argument("--log-dir", default="experiment_outputs/logs")
    args = parser.parse_args(argv)
    unknown = sorted(set(args.experiments) - set(EXPERIMENTS))
    if unknown:
        parser.error(f"unknown experiments: {', '.join(unknown)}")
    args.experiments = args.experiments or list(EXPERIMENTS)
    return args


def run_step(step: Step, log_dir: Path, dry_run: bool) -> str:
    """
    Run one step, writing its output to a log file.

    :return: "ok", "dry run" or the reason why the step did not succeed.
    """
    command = [sys.executable, "-m", f"experiments.{step.module}",
               *step.arguments]
    print(" ".join(["python", *command[1:]]), flush=True)
    if dry_run:
        return "dry run"
    missing = [path for path in step.inputs if not (ROOT / path).exists()]
    if missing:
        return f"missing {', '.join(missing)}"
    log = log_dir / f"{_log_name(step)}.log"
    with open(log, "w") as output:
        code = subprocess.run(command, cwd=ROOT, stdout=output,
                              stderr=subprocess.STDOUT).returncode
    return "ok" if code == 0 else f"failed with code {code}, see {log}"


def main(argv: Optional[list[str]] = None) -> int:
    """
    Run the selected experiments and print a summary.

    :return: 1 if a step did not succeed, 0 otherwise.
    """
    args = parse_arguments(argv)
    log_dir = ROOT / args.log_dir
    if not args.dry_run:
        os.makedirs(log_dir, exist_ok=True)
        os.makedirs(ROOT / "experiment_outputs/timestamps", exist_ok=True)
    summary = [
        (name, step.module, run_step(step, log_dir, args.dry_run))
        for name in args.experiments
        for step in EXPERIMENTS[name](args)
    ]
    for name, module, status in summary:
        print(f"{name:18}{module:45}{status}")
    return int(any(status not in ("ok", "dry run")
                   for _, _, status in summary))


def _published(args: argparse.Namespace) -> list[str]:
    return ["--published"] if args.published else []


def _manifest_step(
    module: str, manifest: str, args: argparse.Namespace
) -> Step:
    arguments = [manifest, "--classifiers", *args.classifiers,
                 *_published(args)]
    return Step(module, arguments, [manifest])


def _log_name(step: Step) -> str:
    name = step.module.rsplit(".", 1)[-1]
    if name == "motivational_plots":
        return "_".join([name, *step.arguments])
    return name


if __name__ == '__main__':
    sys.exit(main())
