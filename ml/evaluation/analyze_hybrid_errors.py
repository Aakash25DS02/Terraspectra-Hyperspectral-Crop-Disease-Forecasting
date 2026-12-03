import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import torch
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from torch.utils.data import DataLoader
from sklearn.metrics import confusion_matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.hybrid_cnn_vit import HyperspectralHybridCNNViT
from ml.dataset.real_data_loader import RealHyperspectralDataset


def main():

    parser = argparse.ArgumentParser(
        description="Analyze hybrid model classification errors"
    )

    parser.add_argument(
        "--checkpoint",
        default="hybrid_wheat_optimized_20epochs_best.pth",
    )

    args = parser.parse_args()

    device = torch.device(
        "mps" if torch.backends.mps.is_available() else "cpu"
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

    assert class_names == ["Healthy", "Rust", "Other"]

    model = HyperspectralHybridCNNViT(
        num_classes=checkpoint["num_classes"],
        num_bands=checkpoint["num_bands"],
        patch_size=checkpoint["patch_size"],
        embed_dim=checkpoint["embed_dim"],
        num_heads=checkpoint["num_heads"],
        num_layers=checkpoint["num_layers"],
        feedforward_dim=checkpoint["feedforward_dim"],
        transformer_dropout=checkpoint["transformer_dropout"],
        classifier_dropout=checkpoint["classifier_dropout"],
    )

    model.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True,
    )

    model = model.to(device)
    model.eval()

    data_dir = ROOT / "data/real/kaggle_2026"
    stats_path = data_dir / "band_normalization.npz"

    with np.load(stats_path, allow_pickle=False) as stats:

        band_mean = stats["mean"]
        band_std = stats["std"]

        np.testing.assert_array_equal(
            band_mean,
            checkpoint["band_mean"].numpy(),
        )

        np.testing.assert_array_equal(
            band_std,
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

    records = []

    spectral_groups = {
        "Healthy correct": [],
        "Healthy predicted Rust": [],
        "Rust correct": [],
        "Rust predicted Healthy": [],
    }

    all_labels = []
    all_predictions = []

    sample_index = 0

    print("=" * 65)
    print("TERRASPECTRA HYBRID ERROR ANALYSIS")
    print("=" * 65)

    print("Device:", device)
    print("Checkpoint:", checkpoint_path.name)
    print("Validation samples:", len(dataset))

    with torch.no_grad():

        for images, labels in loader:

            logits = model(images.to(device))

            assert torch.isfinite(logits).all()

            probabilities = torch.softmax(
                logits, dim=1
            ).cpu().numpy()

            predictions = probabilities.argmax(axis=1)

            standardized_spectra = (
                images.squeeze(1)
                .mean(dim=(2, 3))
                .numpy()
            )

            raw_spectra = (
                standardized_spectra * band_std[None, :]
                + band_mean[None, :]
            )

            for i in range(len(labels)):

                actual = int(labels[i].item())
                predicted = int(predictions[i])

                row = dataset.rows[sample_index]

                assert actual == int(row["class_id"])

                confidence = float(
                    probabilities[i, predicted]
                )

                correct = actual == predicted

                record = {
                    "filepath": row["filepath"],
                    "actual_class": class_names[actual],
                    "predicted_class": class_names[predicted],
                    "correct": correct,
                    "confidence": confidence,
                    "healthy_probability": float(probabilities[i, 0]),
                    "rust_probability": float(probabilities[i, 1]),
                    "other_probability": float(probabilities[i, 2]),
                }

                records.append(record)

                all_labels.append(actual)
                all_predictions.append(predicted)

                if actual == 0 and predicted == 0:
                    spectral_groups["Healthy correct"].append(
                        raw_spectra[i]
                    )

                elif actual == 0 and predicted == 1:
                    spectral_groups["Healthy predicted Rust"].append(
                        raw_spectra[i]
                    )

                elif actual == 1 and predicted == 1:
                    spectral_groups["Rust correct"].append(
                        raw_spectra[i]
                    )

                elif actual == 1 and predicted == 0:
                    spectral_groups["Rust predicted Healthy"].append(
                        raw_spectra[i]
                    )

                sample_index += 1

    assert sample_index == len(dataset)

    matrix = confusion_matrix(
        all_labels,
        all_predictions,
        labels=[0, 1, 2],
    )

    correct_count = int(np.trace(matrix))
    accuracy = correct_count / len(dataset)

    assert abs(
        accuracy - checkpoint["val_accuracy"]
    ) < 1e-8

    errors = [
        row for row in records
        if not row["correct"]
    ]

    correct_records = [
        row for row in records
        if row["correct"]
    ]

    errors.sort(
        key=lambda row: row["confidence"],
        reverse=True,
    )

    healthy_to_rust = int(matrix[0, 1])
    rust_to_healthy = int(matrix[1, 0])

    healthy_rust_errors = (
        healthy_to_rust + rust_to_healthy
    )

    error_percentage = (
        healthy_rust_errors / len(errors) * 100
        if errors else 0.0
    )

    print("\nCLASSIFICATION ERROR SUMMARY")
    print("-" * 65)

    print(f"Accuracy: {accuracy * 100:.2f}%")
    print("Correct predictions:", correct_count)
    print("Incorrect predictions:", len(errors))

    print("\nConfusion matrix:")
    print(matrix)

    print("\nHEALTHY-RUST CONFUSION")
    print("-" * 65)

    print("Healthy predicted as Rust:", healthy_to_rust)
    print("Rust predicted as Healthy:", rust_to_healthy)
    print("Total Healthy-Rust errors:", healthy_rust_errors)

    print(
        f"Percentage of all errors: "
        f"{error_percentage:.2f}%"
    )

    print("\nCONFIDENCE ANALYSIS")
    print("-" * 65)

    if correct_records:

        correct_confidence = np.mean([
            row["confidence"]
            for row in correct_records
        ])

        print(
            f"Mean correct prediction confidence: "
            f"{correct_confidence * 100:.2f}%"
        )

    if errors:

        error_confidence = np.mean([
            row["confidence"]
            for row in errors
        ])

        print(
            f"Mean incorrect prediction confidence: "
            f"{error_confidence * 100:.2f}%"
        )

    high_confidence_errors = [
        row for row in errors
        if row["confidence"] >= 0.80
    ]

    print(
        "Incorrect predictions with confidence >= 80%:",
        len(high_confidence_errors),
    )

    print("\nTOP 10 HIGH-CONFIDENCE ERRORS")
    print("-" * 65)

    for row in errors[:10]:

        print(
            f"{Path(row['filepath']).name} | "
            f"Actual: {row['actual_class']} | "
            f"Predicted: {row['predicted_class']} | "
            f"Confidence: {row['confidence'] * 100:.2f}%"
        )

    report_dir = ROOT / "reports/real"
    report_dir.mkdir(parents=True, exist_ok=True)

    prefix = checkpoint_path.stem

    predictions_path = (
        report_dir / f"{prefix}_predictions.csv"
    )

    errors_path = (
        report_dir / f"{prefix}_errors.csv"
    )

    plot_path = (
        report_dir / f"{prefix}_error_spectra.png"
    )

    fields = list(records[0].keys())

    for path, rows in [
        (predictions_path, records),
        (errors_path, errors),
    ]:

        with path.open("w", newline="") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields,
            )

            writer.writeheader()
            writer.writerows(rows)

    bands = np.arange(1, 126)

    fig, axes = plt.subplots(
        1, 2,
        figsize=(15, 5),
        sharey=True,
    )

    comparisons = [
        (
            axes[0],
            "Healthy classification analysis",
            ["Healthy correct", "Healthy predicted Rust"],
        ),
        (
            axes[1],
            "Rust classification analysis",
            ["Rust correct", "Rust predicted Healthy"],
        ),
    ]

    for ax, title, groups in comparisons:

        for group in groups:

            spectra = spectral_groups[group]

            if not spectra:
                continue

            spectra = np.asarray(spectra)

            mean_spectrum = spectra.mean(axis=0)

            ax.plot(
                bands,
                mean_spectrum,
                linewidth=2,
                label=f"{group} (n={len(spectra)})",
            )

        ax.set_title(title)
        ax.set_xlabel("Spectral band index")
        ax.grid(alpha=0.3)
        ax.legend()

    axes[0].set_ylabel("Mean raw spectral intensity")

    fig.suptitle(
        "TerraSpectra Healthy-Rust Error Analysis"
    )

    fig.tight_layout()
    fig.savefig(plot_path, dpi=200)
    plt.close(fig)

    print("\nSPECTRAL GROUP COUNTS")
    print("-" * 65)

    for group, spectra in spectral_groups.items():
        print(f"{group}: {len(spectra)}")

    print("\nREPORTS SAVED")
    print("-" * 65)

    print("All predictions:", predictions_path)
    print("Misclassified images:", errors_path)
    print("Spectral comparison:", plot_path)

    print("\n" + "=" * 65)
    print("HYBRID ERROR ANALYSIS COMPLETED!")
    print("=" * 65)


if __name__ == "__main__":
    main()
