import matplotlib.pyplot as plt
import numpy as np

from experiments.common import save_figure
from experiments.family_overlap.overlap_computer import Overlaps


def plot_family_overlaps(
    groups: dict[str, tuple[Overlaps, Overlaps]],
    save_path: str,
    colors: list[str],
    hatches: list,
) -> None:
    """
    Plot the yearly family overlap of each group of datasets as bars.

    :param groups: {label: (mean overlaps, standard deviations)}.
    """
    periods = sorted(set().union(*(mean for mean, _ in groups.values())))
    ticks = np.arange(len(periods)) * 2.5
    width = 0.5
    figure, axis = plt.subplots()
    for index, (label, (mean, std)) in enumerate(groups.items()):
        offset = (index - (len(groups) - 1) / 2) * width
        axis.bar(ticks + offset, [mean.get(p, 0.0) for p in periods], width,
                 yerr=[std.get(p, 0.0) for p in periods], label=label,
                 color=colors[index], hatch=hatches[index])
    axis.set_xticks(ticks, [str(p.year) for p in periods], rotation=45)
    axis.set_ylim(0.0, 1.0)
    axis.set_ylabel("% Family Overlap w/ Training")
    axis.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
    save_figure(figure, save_path)
