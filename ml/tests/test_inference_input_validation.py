import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
import rasterio
import torch

from rasterio.errors import (
    RasterioIOError,
    NotGeoreferencedWarning
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.predict import HyperspectralPredictor
from ml.inference.preprocess import preprocess_image


def write_tiff(path, image):

    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=image.shape[1],
        width=image.shape[2],
        count=image.shape[0],
        dtype=image.dtype
    ) as dst:

        dst.write(image)


def main():

    warnings.filterwarnings(
        "ignore",
        category=NotGeoreferencedWarning
    )

    print("=" * 65)
    print("TERRASPECTRA - INFERENCE INPUT VALIDATION TEST")
    print("=" * 65)

    predictor = HyperspectralPredictor()

    checkpoint = predictor.checkpoint

    passed = 0
    failed = 0

    def run_test(name, function, expected_error=None):

        nonlocal passed, failed

        try:
            function()

        except Exception as error:

            if (
                expected_error is not None
                and isinstance(error, expected_error)
            ):
                passed += 1
                print(f"[PASS] {name}")
                print(f"       Rejected: {error}")

            else:
                failed += 1
                print(f"[FAIL] {name}: {error}")

        else:

            if expected_error is None:
                passed += 1
                print(f"[PASS] {name}")

            else:
                failed += 1
                print(f"[FAIL] {name}: Invalid input accepted")

    with tempfile.TemporaryDirectory() as directory:

        folder = Path(directory)

        valid = np.full(
            (125, 32, 32),
            1500,
            dtype=np.uint16
        )

        valid_path = folder / "valid_125.tif"

        write_tiff(valid_path, valid)

        def test_valid():

            result = predictor.predict(valid_path)

            assert result["predicted_class"] in (
                predictor.class_names
            )

            assert 0 <= result["confidence"] <= 1

            assert abs(
                sum(result["class_probabilities"].values())
                - 1.0
            ) < 1e-6

        run_test(
            "Valid 125-band image",
            test_valid
        )

        extra = np.full(
            (1, 32, 32),
            65535,
            dtype=np.uint16
        )

        valid_126_path = folder / "valid_126.tif"

        write_tiff(
            valid_126_path,
            np.concatenate([valid, extra], axis=0)
        )

        def test_extra_band():

            first = preprocess_image(
                valid_path, checkpoint
            )

            second = preprocess_image(
                valid_126_path, checkpoint
            )

            torch.testing.assert_close(
                first, second, rtol=0, atol=0
            )

        run_test(
            "Valid 126-band image",
            test_extra_band
        )

        run_test(
            "Missing file",
            lambda: predictor.predict(
                folder / "missing.tif"
            ),
            FileNotFoundError
        )

        corrupted = folder / "corrupted.tif"

        corrupted.write_bytes(b"Invalid TIFF content")

        run_test(
            "Corrupted TIFF",
            lambda: predictor.predict(corrupted),
            RasterioIOError
        )

        invalid_images = {
            "RGB image": np.ones(
                (3, 32, 32), dtype=np.uint8
            ),

            "Incorrect spectral bands": np.ones(
                (124, 32, 32), dtype=np.uint16
            ),

            "Incorrect spatial dimensions": np.ones(
                (125, 64, 64), dtype=np.uint16
            ),

            "All-zero image": np.zeros(
                (125, 32, 32), dtype=np.uint16
            ),

            "Invalid additional band": np.concatenate(
                [
                    valid,
                    np.ones(
                        (1, 32, 32),
                        dtype=np.uint16
                    )
                ],
                axis=0
            ),

            "NaN pixel values": np.full(
                (125, 32, 32),
                np.nan,
                dtype=np.float32
            ),

            "Infinite pixel values": np.full(
                (125, 32, 32),
                np.inf,
                dtype=np.float32
            )
        }

        for index, (name, image) in enumerate(
            invalid_images.items()
        ):

            path = folder / f"invalid_{index}.tif"

            write_tiff(path, image)

            run_test(
                name,
                lambda: predictor.predict(path),
                ValueError
            )

        invalid_stats = [
            (
                "Invalid normalization mean",
                "band_mean",
                torch.zeros(124)
            ),
            (
                "Zero normalization std",
                "band_std",
                torch.zeros(125)
            ),
            (
                "Negative normalization std",
                "band_std",
                -torch.ones(125)
            )
        ]

        for name, key, value in invalid_stats:

            modified_checkpoint = dict(checkpoint)

            modified_checkpoint[key] = value

            run_test(
                name,
                lambda: preprocess_image(
                    valid_path,
                    modified_checkpoint
                ),
                ValueError
            )

    print()
    print("=" * 65)
    print("FINAL INPUT VALIDATION RESULTS")
    print("=" * 65)

    print("Total tests:", passed + failed)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise RuntimeError(
            f"{failed} input validation tests failed"
        )

    print("ALL INPUT VALIDATION TESTS PASSED")
    print("Temporary test files cleaned successfully")
    print("=" * 65)


if __name__ == "__main__":
    main()
