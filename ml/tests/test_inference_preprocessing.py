import csv
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.dataset.real_data_loader import RealHyperspectralDataset
from ml.inference.model_loader import load_model
from ml.inference.preprocess import preprocess_image


DATA_ROOT = ROOT / "data" / "real" / "kaggle_2026"

MANIFEST = DATA_ROOT / "val_manifest.csv"
STATS = DATA_ROOT / "band_normalization.npz"


def main():
    print("=" * 65)
    print("TERRASPECTRA - INFERENCE PREPROCESSING CONSISTENCY TEST")
    print("=" * 65)

    model, checkpoint, device = load_model()

    dataset = RealHyperspectralDataset(
        manifest_path=MANIFEST,
        normalization="per_band",
        stats_path=STATS
    )

    with MANIFEST.open(newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(dataset) == len(rows)

    total = len(dataset)
    passed = 0
    max_difference = 0.0

    class_counts = {
        name: 0 for name in checkpoint["class_names"]
    }

    print("Device:", device)
    print("Validation images:", total)
    print("Testing all validation images...")
    print()

    for index, row in enumerate(rows):
        image_path = ROOT / row["filepath"]

        dataset_tensor, label = dataset[index]

        inference_tensor = preprocess_image(
            image_path,
            checkpoint
        )

        expected_tensor = dataset_tensor.unsqueeze(0)

        assert inference_tensor.shape == (
            1, 1, 125, 32, 32
        )

        assert inference_tensor.dtype == torch.float32

        assert torch.isfinite(inference_tensor).all()

        assert int(label) == int(row["class_id"])

        assert checkpoint["class_names"][int(label)] == (
            row["class_name"]
        )

        difference = (
            expected_tensor - inference_tensor
        ).abs().max().item()

        max_difference = max(
            max_difference, difference
        )

        torch.testing.assert_close(
            inference_tensor,
            expected_tensor,
            rtol=0,
            atol=0
        )

        class_counts[row["class_name"]] += 1
        passed += 1

        if passed % 25 == 0 or passed == total:
            print(f"Verified: {passed}/{total}")

    print()
    print("=" * 65)
    print("FINAL TEST RESULTS")
    print("=" * 65)

    print("Total images:", total)
    print("Passed:", passed)
    print("Failed:", total - passed)

    print(
        f"Maximum tensor difference: "
        f"{max_difference:.10f}"
    )

    print()
    print("Class-wise verification:")

    for name, count in class_counts.items():
        print(f"{name}: {count} images")

    print()
    print("Tensor shape verification: PASSED")
    print("Data type verification: PASSED")
    print("Class label verification: PASSED")
    print("Normalization consistency: PASSED")
    print("Exact tensor comparison: PASSED")
    print("=" * 65)
    print("ALL PREPROCESSING CONSISTENCY TESTS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    main()
