from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


def plot(frame: pd.DataFrame, labels: pd.DataFrame, output: Path) -> None:
    """Show synthetic assignments with a self-contained light background."""
    fig, ax = plt.subplots(figsize=(8, 4.4), facecolor="white")
    colors = ["#436579", "#213342", "#008170", "#ac5b25"]
    for group, color in zip(["S1", "S2", "R1", "R2"], colors):
        points = frame.loc[labels.type == group]
        ax.scatter(points["mean"], points["count"], s=24, alpha=.55, color=color, label=group)
    ax.set(title="Synthetic data   /   Later cohort", xlabel="Mean session duration (hours)",
           ylabel="Sessions", yticks=[1, 2, 3, 4])
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(.5, 1.01), frameon=False)
    ax.set_ylim(.65, 4.75)
    ax.spines[["right", "top"]].set_visible(False)
    fig.tight_layout()
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
