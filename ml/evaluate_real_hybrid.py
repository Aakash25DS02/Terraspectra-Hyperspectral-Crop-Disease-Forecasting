import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import torch

from torch.utils.data import DataLoader

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.hybrid_cnn_vit import (
    HyperspectralHybridCNNViT,
)

from ml.dataset.real_data_loader import (
    RealHyperspectralDataset,
)


def main():

    parser = argparse.ArgumentParser(
        description="Evaluate TerraSpectra hybrid CNN-ViT"
    )

    parser.add_argument(
        "--checkpoint",
        default="hybrid_wheat_20epochs_best.pth",
    )

    args = parser.parse_args()

    device = torch.device(
        "mps" if torch.backends.mps.is_available()
        else "cpu"
    )

    checkpoint_path = (
        ROOT / "checkpoints/real" / args.checkpoint
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    assert checkpoint["architecture"] == "hybrid_cnn_vit"
    assert checkpoint["normalization"] == "per_band"

    class_names = checkpoint["class_names"]

    assert class_names == [
        "Healthy", "Rust", "Other"
    ]

    model = HyperspectralHybridCNNViT(
        num_classes=checkpoint["num_classes"],
        num_bands=checkpoint["num_bands"],
        patch_size=checkpoint["patch_size"],
        embed_dim=checkpoint["embed_dim"],
        num_heads=checkpoint["num_heads"],
        num_layers=checkpoint["num_layers"],
        feedforward_dim=checkpoint["feedforward_dim"],
        transformer_dropout=checkpoint[
            "transformer_dropout"
        ],
        classifier_dropout=checkpoint[
            "classifier_dropout"
        ],
    )

    model.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True,
    )

    model = model.to(device)
    model.eval()

    data_dir = ROOT / "data/real/kaggle_2026"

    stats_path = data_dir / "band_normalization.npz"

    with np.load(
        stats_path,
        allow_pickle=False,
    ) as stats:

        np.testing.assert_array_equal(
            stats["mean"],
            checkpoint["band_mean"].numpy(),
        )

        np.testing.assert_array_equal(
            stats["std"],
            checkpoint["band_std"].numpy(),
        )

    dataset = RealHyperspectralDataset(
        data_dir / "val_manifest.csv",
        normalization="per_band",
        stats_path=stats_path,
    )

    loader = DataLoader(
        dataset,
        batch_size=4,
        shuffle=False,
        num_workers=0,
    )

    all_labels = []
    all_predictions = []

    print("=" * 60)
    print("TERRASPECTRA HYBRID MODEL EVALUATION")
    print("=" * 60)

    print("Device:", device)
    print("Checkpoint:", checkpoint_path.name)
    print("Best epoch:", checkpoint["epoch"])
    print("Validation samples:", len(dataset))
    print("Normalization: per_band")

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(device)

            logits = model(images)

            assert torch.isfinite(logits).all()

            predictions = logits.argmax(dim=1)

            all_labels.extend(
                labels.cpu().tolist()
            )

            all_predictions.extend(
                predictions.cpu().tolist()
            )

    class_ids = list(range(len(class_names)))

    accuracy = accuracy_score(
        all_labels,
        all_predictions,
    )

    macro_f1 = f1_score(
        all_labels,
        all_predictions,
        labels=class_ids,
        average="macro",
        zero_division=0,
    )

    weighted_f1 = f1_score(
        all_labels,
        all_predictions,
        labels=class_ids,
        average="weighted",
        zero_division=0,
    )

    report = classification_report(
        all_labels,
        all_predictions,
        labels=class_ids,
        target_names=class_names,
        digits=4,
        zero_division=0,
    )

    matrix = confusion_matrix(
        all_labels,
        all_predictions,
        labels=class_ids,
    )

    assert abs(
        accuracy - checkpoint["val_accuracy"]
    ) < 1e-8

    total_parameters = sum(
        p.numel() for p in model.parameters()
    )

    print("\nEVALUATION RESULTS")
    print("-" * 60)

    print(f"Accuracy: {accuracy:.4f}")
    print(f"Accuracy percentage: {accuracy * 100:.2f}%")
    print(f"Macro F1-score: {macro_f1:.4f}")
    print(f"Weighted F1-score: {weighted_f1:.4f}")
    print(f"Total parameters: {total_parameters:,}")

    print("\nClassification report:")
    print(report)

    print("Confusion matrix:")
    print(matrix)

    print("\nCLASS-WISE RECALL")

    for index, name in enumerate(class_names):

        support = matrix[index].sum()
        correct = matrix[index, index]

        recall = correct / support if support else 0.0

        print(
            f"{name}: {correct}/{support} "
            f"({recall * 100:.2f}%)"
        )

    report_dir = ROOT / "reports/real"

    report_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = (
        report_dir
        / f"{checkpoint_path.stem}_report.txt"
    )

    confusion_path = (
        report_dir
        / f"{checkpoint_path.stem}_confusion.csv"
    )

    with report_path.open("w") as file:

        file.write(
            "TERRASPECTRA HYBRID MODEL EVALUATION\n"
        )

        file.write("=" * 60 + "\n")

        file.write(
            f"Checkpoint: {checkpoint_path.name}\n"
        )

        file.write(
            f"Best epoch: {checkpoint['epoch']}\n"
        )

        file.write("Normalization: per_band\n")

        file.write(
            f"Validation samples: {len(dataset)}\n"
        )

        file.write(f"Accuracy: {accuracy:.4f}\n")
        file.write(f"Macro F1-score: {macro_f1:.4f}\n")
        file.write(f"Weighted F1-score: {weighted_f1:.4f}\n")

        file.write(
            f"Total parameters: {total_parameters}\n"
        )

        file.write("\nClassification report:\n")
        file.write(report)

        file.write("\nConfusion matrix:\n")
        file.write(str(matrix) + "\n")

    with confusion_path.open(
        "w",
        newline="",
    ) as file:

        writer = csv.writer(file)

        writer.writerow(class_names)
        writer.writerows(matrix.tolist())

    print("\nREPORTS SAVED")

    print("Classification report:", report_path)
    print("Confusion matrix:", confusion_path)

    print("\n" + "=" * 60)
    print("HYBRID MODEL EVALUATION COMPLETED!")
    print("=" * 60)


if __name__ == "__main__":
    main()
