import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.hybrid_cnn_vit import (
    HyperspectralHybridCNNViT,
)

from ml.dataset.real_data_loader import (
    RealHyperspectralDataset,
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--checkpoint",
        default="hybrid_wheat_smoke_best.pth",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("TERRASPECTRA HYBRID CHECKPOINT TEST")
    print("=" * 60)

    device = torch.device(
        "mps" if torch.backends.mps.is_available()
        else "cpu"
    )

    print(f"Device: {device}")

    checkpoint_path = (
        ROOT / "checkpoints/real" / args.checkpoint
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    print("\nSafe checkpoint loading: PASSED")

    assert checkpoint["architecture"] == "hybrid_cnn_vit"
    assert checkpoint["normalization"] == "per_band"
    assert checkpoint["class_names"] == [
        "Healthy", "Rust", "Other"
    ]

    print("Checkpoint metadata verification: PASSED")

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

    print("Strict model weight loading: PASSED")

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

    print("Normalization compatibility: PASSED")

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

    model = model.to(device)
    model.eval()

    correct = 0
    total = 0

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(device)
            labels = labels.to(device).long()

            logits = model(images)

            assert torch.isfinite(logits).all()

            predictions = logits.argmax(dim=1)

            correct += (
                predictions == labels
            ).sum().item()

            total += labels.size(0)

    accuracy = correct / total

    saved_accuracy = checkpoint["val_accuracy"]

    print("\nCHECKPOINT VERIFICATION RESULTS")

    print(f"Checkpoint: {checkpoint_path.name}")
    print(f"Saved epoch: {checkpoint['epoch']}")
    print(f"Validation samples: {total}")
    print(f"Correct predictions: {correct}")

    print(
        f"Saved accuracy: "
        f"{saved_accuracy * 100:.2f}%"
    )

    print(
        f"Reproduced accuracy: "
        f"{accuracy * 100:.2f}%"
    )

    difference = abs(
        accuracy - saved_accuracy
    )

    print(
        f"Accuracy difference: "
        f"{difference * 100:.8f} percentage points"
    )

    assert difference < 1e-8, (
        "Checkpoint accuracy reproduction failed."
    )

    print("\nAccuracy reproduction test: PASSED")

    print("=" * 60)
    print("ALL HYBRID CHECKPOINT TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()
