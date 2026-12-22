import sys
from pathlib import Path

import numpy as np
import rasterio
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.model_loader import load_model


def preprocess_image(image_path, checkpoint):
    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError(image_path)

    num_bands = checkpoint["num_bands"]
    patch_size = checkpoint["patch_size"]

    with rasterio.open(image_path) as src:
        image = src.read()

    if image.shape[0] == num_bands + 1:
        if not np.all(image[-1] == 65535):
            raise ValueError("Unexpected additional spectral band")

        image = image[:num_bands]

    expected_shape = (
        num_bands,
        patch_size,
        patch_size
    )

    if image.shape != expected_shape:
        raise ValueError(
            f"Expected {expected_shape}, got {image.shape}"
        )

    if not np.isfinite(image).all():
        raise ValueError("Image contains invalid values")

    if not np.any(image):
        raise ValueError("Image contains only zero values")

    image = image.astype(np.float32)

    mean = torch.as_tensor(
        checkpoint["band_mean"]
    ).cpu().numpy().astype(np.float32)

    std = torch.as_tensor(
        checkpoint["band_std"]
    ).cpu().numpy().astype(np.float32)

    if mean.shape != (num_bands,):
        raise ValueError("Invalid normalization mean")

    if std.shape != (num_bands,):
        raise ValueError("Invalid normalization std")

    if not np.isfinite(mean).all():
        raise ValueError("Invalid mean values")

    if not np.isfinite(std).all() or np.any(std <= 0):
        raise ValueError("Invalid standard deviation")

    image = (
        image - mean[:, None, None]
    ) / std[:, None, None]

    if not np.isfinite(image).all():
        raise ValueError("Normalization failed")

    tensor = torch.from_numpy(
        np.ascontiguousarray(image)
    ).unsqueeze(0).unsqueeze(0)

    return tensor


if __name__ == "__main__":
    import csv

    model, checkpoint, device = load_model()

    manifest = (
        ROOT / "data" / "real" / "kaggle_2026"
        / "val_manifest.csv"
    )

    with manifest.open() as file:
        sample = next(csv.DictReader(file))

    image_path = ROOT / sample["filepath"]

    tensor = preprocess_image(
        image_path, checkpoint
    )

    print("=" * 55)
    print("TERRASPECTRA - INFERENCE PREPROCESSING")
    print("=" * 55)
    print("Image:", image_path.name)
    print("Actual class:", sample["class_name"])
    print("Tensor shape:", tuple(tensor.shape))
    print("Data type:", tensor.dtype)
    print("Minimum value:", tensor.min().item())
    print("Maximum value:", tensor.max().item())

    assert tensor.shape == (1, 1, 125, 32, 32)
    assert tensor.dtype == torch.float32
    assert torch.isfinite(tensor).all()

    with torch.inference_mode():
        output = model(tensor.to(device))

    assert output.shape == (1, 3)
    assert torch.isfinite(output).all()

    print("Output shape:", tuple(output.shape))
    print("Image validation: PASSED")
    print("Spectral normalization: PASSED")
    print("Real image inference: PASSED")
    print("=" * 55)
