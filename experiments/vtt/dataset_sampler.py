import argparse
import os
import random
from typing import Callable, Optional

from experiments.common import (
    iter_androzoo,
    load_meta,
    save_json,
)
from experiments.imitation import (
    APIGRAPH_CUTOFF,
    build_pool,
    existed_for_transcend,
    monthly_counts,
    on_or_before,
    sample_matching,
)

REFERENCES = {
    "apigraph": ("vt_first_submission_date", 15),
    "transcendent": ("dex_date", 4),
}


def existed_for_apigraph(row: dict, malware: bool, sources: list[str]) -> bool:
    """
    :return: whether the row could have been part of APIGraph: crawled before
        2020, malware from the given sources and goodware from GooglePlay.
    """
    markets = row.get("markets", "").split("|")
    allowed = sources if malware else ["play.google.com"]
    return (on_or_before(row.get("added"), APIGRAPH_CUTOFF)
            and any(market in allowed for market in markets))


def build_candidates(
    dataset: str, azoo_csv: str, min_vtt: int, sources: list[str]
) -> dict:
    """
    :return: the goodware and malware that could have been in a dataset.
    """
    def keep(row: dict, count: int) -> bool:
        if 0 < count < min_vtt:
            return False
        if dataset == "transcendent":
            return existed_for_transcend(row)
        return existed_for_apigraph(row, count > 0, sources)

    return build_pool(iter_androzoo(azoo_csv), keep)


def filter_pool(pool: dict, keep: Callable[[int], bool]) -> dict:
    """
    :return: the apps of the pool with a kept number of detections.
    """
    return {
        month: [entry for entry in entries if keep(entry["vt_detection"])]
        for month, entries in pool.items()
    }


def sample_datasets(
    dataset: str,
    reference_meta: str,
    candidates: dict,
    output_dir: str,
    vtt: int,
    runs: int,
) -> None:
    """
    Resample a dataset with a different VTT, keeping its monthly number of
    malware and goodware.
    """
    date_type, original_vtt = REFERENCES[dataset]
    meta = load_meta(reference_meta)
    malware_counts = monthly_counts(
        meta, date_type, lambda count: count >= original_vtt)
    goodware_counts = monthly_counts(meta, date_type, lambda c: c == 0)
    malware = filter_pool(candidates, lambda count: count >= vtt)
    goodware = filter_pool(candidates, lambda count: count == 0)
    for run in range(1, runs + 1):
        generator = random.Random(run)
        sample = sample_matching(malware_counts, malware, generator)
        sample += sample_matching(goodware_counts, goodware, generator)
        save_json(os.path.join(
            output_dir, f"{dataset}_vtt{vtt}_v{run}_meta.json"), sample)


def main(argv: Optional[list[str]] = None) -> None:
    """
    Sample the datasets of the VTT experiment (Section VII).
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--azoo-csv",
                        default="data/latest_with-added-date.csv")
    parser.add_argument("--meta-dir", default="data/meta_files")
    parser.add_argument("--output-dir", default="data/vtt")
    parser.add_argument("--vtts", type=int, nargs="+", default=[2, 4, 15])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--malware-sources", nargs="+",
                        default=["VirusShare"])
    args = parser.parse_args(argv)
    for dataset in REFERENCES:
        reference = os.path.join(args.meta_dir, f"{dataset}_meta.json")
        candidates = build_candidates(
            dataset, args.azoo_csv, min(args.vtts), args.malware_sources)
        for vtt in args.vtts:
            sample_datasets(dataset, reference, candidates, args.output_dir,
                            vtt, args.runs)


if __name__ == '__main__':
    main()
