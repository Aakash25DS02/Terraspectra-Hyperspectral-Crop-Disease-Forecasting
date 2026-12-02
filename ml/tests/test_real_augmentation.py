import sys
from pathlib import Path

import torch

from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.dataset.real_data_loader import (
    RealHyperspectralDataset,
)

from ml.dataset.hyperspectral_augmentation import (
    HyperspectralSpatialAugmentation,
)


def main():

    torch.manual_seed(42)

    data_dir = ROOT / "data/real/kaggle_2026"

    stats_path = data_dir / "band_normalization.npz"

    train_manifest = data_dir / "train_manifest.csv"
    val_manifest = data_dir / "val_manifest.csv"

    original_train = RealHyperspectralDataset(
        train_manifest,
        normalization="per_band",
        stats_path=stats_path,
    )

    augmentation = HyperspectralSpatialAugmentation()

    augmented_train = RealHyperspectralDataset(
        train_manifest,
        normalization="per_band",
        stats_path=stats_path,
        transform=augmentation,
    )

    validation = RealHyperspectralDataset(
        val_manifest,
        normalization="per_band",
        stats_path=stats_path,
    )

    forced_flip = RealHyperspectralDataset(
        train_manifest,
        normalization="per_band",
        stats_path=stats_path,
        transform=HyperspectralSpatialAugmentation(
            horizontal_flip_probability=1.0,
            vertical_flip_probability=0.0,
            rotation_probability=0.0,
        ),
    )

    assert len(original_train) == 460
    assert len(augmented_train) == 460
    assert len(validation) == 115

    changed_samples = 0

    for index in range(10):

        original, original_label = original_train[index]

        augmented, augmented_label = augmented_train[index]

        flipped, flipped_label = forced_flip[index]

        assert original.shape == (1, 125, 32, 32)
        assert augmented.shape == original.shape

        assert original.dtype == augmented.dtype
        assert torch.isfinite(augmented).all()

        assert original_label.item() == augmented_label.item()
        assert original_label.item() == flipped_label.item()

        assert torch.equal(
            flipped,
            torch.flip(original, dims=(-1,)),
        )

        original_sorted = torch.sort(
            original.flatten(start_dim=2),
            dim=-1,
        ).values

        augmented_sorted = torch.sort(
            augmented.flatten(start_dim=2),
            dim=-1,
        ).values

        assert torch.equal(
            original_sorted,
            augmented_sorted,
        )

        if not torch.equal(original, augmented):
            changed_samples += 1

    assert changed_samples > 0

    assert validation.transform is None
    assert original_train.transform is None

    for index in range(5):

        image1, label1 = validation[index]
        image2, label2 = validation[index]

        assert torch.equal(image1, image2)
        assert torch.equal(label1, label2)

    loader = DataLoader(
        augmented_train,
        batch_size=4,
        shuffle=False,
        num_workers=0,
    )

    images, labels = next(iter(loader))

    assert images.shape == (4, 1, 125, 32, 32)
    assert labels.shape == (4,)
    assert torch.isfinite(images).all()

    print("=" * 65)
    print("TERRASPECTRA REAL AUGMENTATION INTEGRATION TEST")
    print("=" * 65)

    print("Training images:", len(augmented_train))
    print("Validation images:", len(validation))
    print("Training samples tested: 10")
    print("Spatially changed samples:", changed_samples)

    print("\nVERIFICATION RESULTS")
    print("-" * 65)

    print("Real image augmentation: PASSED")
    print("Forced horizontal flip: PASSED")
    print("Tensor shape preservation: PASSED")
    print("Spectral pixel preservation: PASSED")
    print("Class label preservation: PASSED")
    print("Default loader compatibility: PASSED")
    print("Validation augmentation disabled: PASSED")
    print("Validation consistency: PASSED")
    print("DataLoader batch compatibility: PASSED")

    print("\nBatch shape:", tuple(images.shape))
    print("Batch labels:", labels.tolist())

    print("=" * 65)
    print("ALL REAL AUGMENTATION TESTS PASSED!")
    print("=" * 65)


if __name__ == "__main__":
    main()
