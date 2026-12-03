import argparse
import csv
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "reports/real"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-name",
        default="20epochs",
    )

    args = parser.parse_args()

    history_path = (
        REPORT_DIR
        / f"hybrid_wheat_{args.run_name}_history.csv"
    )

    with history_path.open() as file:
        rows = list(csv.DictReader(file))

    if not rows:
        raise ValueError("Training history is empty.")

    epochs = np.array([
        int(row["epoch"]) for row in rows
    ])

    train_acc = np.array([
        float(row["train_accuracy"]) for row in rows
    ])

    val_acc = np.array([
        float(row["val_accuracy"]) for row in rows
    ])

    train_loss = np.array([
        float(row["train_loss"]) for row in rows
    ])

    val_loss = np.array([
        float(row["val_loss"]) for row in rows
    ])

    epoch_seconds = np.array([
        float(row["epoch_seconds"]) for row in rows
    ])

    gap = train_acc - val_acc

    best_acc_index = np.argmax(val_acc)
    best_loss_index = np.argmin(val_loss)
    max_gap_index = np.argmax(gap)

    report = [
        "TERRASPECTRA HYBRID TRAINING ANALYSIS",
        "=" * 60,
        f"Run: {args.run_name}",
        f"Total epochs: {len(epochs)}",
        "",
        "ACCURACY ANALYSIS",
        "-" * 60,
        f"Initial training accuracy: {train_acc[0]*100:.2f}%",
        f"Final training accuracy: {train_acc[-1]*100:.2f}%",
        f"Initial validation accuracy: {val_acc[0]*100:.2f}%",
        f"Final validation accuracy: {val_acc[-1]*100:.2f}%",
        f"Best validation accuracy: {val_acc.max()*100:.2f}%",
        f"Best accuracy epoch: {epochs[best_acc_index]}",
        f"Lowest validation accuracy: {val_acc.min()*100:.2f}%",
        f"Validation accuracy std: {val_acc.std()*100:.2f} pp",
        "",
        "LOSS ANALYSIS",
        "-" * 60,
        f"Initial training loss: {train_loss[0]:.4f}",
        f"Final training loss: {train_loss[-1]:.4f}",
        f"Initial validation loss: {val_loss[0]:.4f}",
        f"Final validation loss: {val_loss[-1]:.4f}",
        f"Minimum validation loss: {val_loss.min():.4f}",
        f"Best loss epoch: {epochs[best_loss_index]}",
        "",
        "GENERALIZATION GAP",
        "-" * 60,
        f"Final accuracy gap: {gap[-1]*100:.2f} pp",
        f"Maximum accuracy gap: {gap.max()*100:.2f} pp",
        f"Maximum gap epoch: {epochs[max_gap_index]}",
        f"Average accuracy gap: {gap.mean()*100:.2f} pp",
        "",
        "TRAINING TIME",
        "-" * 60,
        f"Average epoch time: {epoch_seconds.mean():.2f}s",
        f"Total epoch time: {epoch_seconds.sum()/60:.2f} minutes",
    ]

    report_text = "\n".join(report)

    print(report_text)

    report_path = (
        REPORT_DIR
        / f"hybrid_wheat_{args.run_name}_analysis.txt"
    )

    report_path.write_text(report_text + "\n")

    fig, axes = plt.subplots(
        3, 1,
        figsize=(10, 13),
    )

    axes[0].plot(
        epochs, train_acc * 100,
        marker="o", label="Training",
    )

    axes[0].plot(
        epochs, val_acc * 100,
        marker="s", label="Validation",
    )

    axes[0].set_title("Training and Validation Accuracy")
    axes[0].set_ylabel("Accuracy (%)")
    axes[0].legend()

    axes[1].plot(
        epochs, train_loss,
        marker="o", label="Training",
    )

    axes[1].plot(
        epochs, val_loss,
        marker="s", label="Validation",
    )

    axes[1].set_title("Training and Validation Loss")
    axes[1].set_ylabel("Loss")
    axes[1].legend()

    axes[2].plot(
        epochs, gap * 100,
        marker="o", label="Accuracy gap",
    )

    axes[2].axhline(
        0, linestyle="--",
    )

    axes[2].set_title("Training-Validation Accuracy Gap")
    axes[2].set_ylabel("Percentage points")
    axes[2].legend()

    for ax in axes:
        ax.set_xlabel("Epoch")
        ax.set_xticks(epochs)
        ax.grid(alpha=0.3)

    fig.tight_layout()

    plot_path = (
        REPORT_DIR
        / f"hybrid_wheat_{args.run_name}_training_curves.png"
    )

    fig.savefig(
        plot_path,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)

    print("\nReport saved:", report_path)
    print("Graphs saved:", plot_path)

    print("\nTRAINING ANALYSIS COMPLETED!")


if __name__ == "__main__":
    main()
