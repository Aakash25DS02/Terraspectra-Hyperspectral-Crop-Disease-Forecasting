from pathlib import Path
import csv
import warnings

import numpy as np
import rasterio
import torch
from torch.utils.data import Dataset, DataLoader


class RealHyperspectralDataset(Dataset):
    def __init__(
        self,
        manifest_path,
        normalization="fixed",
        stats_path=None,
        transform=None
    ):
        self.manifest_path = Path(manifest_path)
        self.transform = transform

        if transform is not None and not callable(transform):
            raise TypeError("Transform must be callable")

        with self.manifest_path.open(newline="") as f:
            self.rows = list(csv.DictReader(f))

        if not self.rows:
            raise ValueError("Manifest is empty")

        if normalization not in ("fixed", "per_band"):
            raise ValueError(
                f"Unknown normalization: {normalization}"
            )

        self.normalization = normalization
        self.mean = None
        self.std = None

        if normalization == "per_band":
            if stats_path is None:
                raise ValueError(
                    "stats_path is required for per_band"
                )

            with np.load(stats_path, allow_pickle=False) as stats:
                self.mean = stats["mean"].astype(np.float32)
                self.std = stats["std"].astype(np.float32)

            if self.mean.shape != (125,) or self.std.shape != (125,):
                raise ValueError(
                    "Expected 125 normalization values"
                )

            if (
                not np.isfinite(self.mean).all()
                or not np.isfinite(self.std).all()
                or np.any(self.std <= 0)
            ):
                raise ValueError(
                    "Invalid normalization statistics"
                )

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        path = Path(row["filepath"])

        with warnings.catch_warnings():
            warnings.simplefilter(
                "ignore",
                rasterio.errors.NotGeoreferencedWarning
            )

            with rasterio.open(path) as src:
                if src.count == 125:
                    image = src.read()
                elif src.count == 126:
                    extra = src.read(126)

                    if not np.all(extra == 65535):
                        raise ValueError(f"Unexpected extra band: {path}")

                    image = src.read(indexes=list(range(1, 126)))
                else:
                    raise ValueError(f"Unexpected band count: {src.count}")

        if image.shape != (125, 32, 32):
            raise ValueError(f"Unexpected shape: {image.shape}")

        image = image.astype(np.float32)

        if not np.isfinite(image).all() or not np.any(image):
            raise ValueError(f"Invalid image: {path}")

        if self.normalization == "fixed":
            image = image / 65535.0
        else:
            image = (
                image - self.mean[:, None, None]
            ) / self.std[:, None, None]

        image = torch.from_numpy(
            np.ascontiguousarray(image)
        ).unsqueeze(0)
        label = torch.tensor(int(row["class_id"]), dtype=torch.long)

        if self.transform is not None:
            image = self.transform(image)

        return image, label


def main():
    root = Path("data/real/kaggle_2026")
    train = RealHyperspectralDataset(root / "train_manifest.csv")
    val = RealHyperspectralDataset(root / "val_manifest.csv")

    train_loader = DataLoader(train, batch_size=4, shuffle=True, num_workers=0)
    val_loader = DataLoader(val, batch_size=4, shuffle=False, num_workers=0)

    images, labels = next(iter(train_loader))

    print("TERRASPECTRA REAL DATA LOADER TEST")
    print("---------------------------------")
    print("Training images:", len(train))
    print("Validation images:", len(val))
    print("Batch shape:", tuple(images.shape))
    print("Labels:", labels.tolist())
    print("Data type:", images.dtype)
    print("Minimum value:", images.min().item())
    print("Maximum value:", images.max().item())

    assert images.shape == (4, 1, 125, 32, 32)
    assert torch.isfinite(images).all()
    assert images.min() >= 0
    assert images.max() <= 1

    print("\nReal data loader PASSED!")


if __name__ == "__main__":
    main()
