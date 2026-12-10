import csv
import unittest
from pathlib import Path

import numpy as np
import rasterio

from ml.inference.tiled_inference import TiledInferenceEngine


class TestTiledInference(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.engine = TiledInferenceEngine()

        manifest = Path(
            "data/real/kaggle_2026/val_manifest.csv"
        )

        with manifest.open() as file:
            samples = list(csv.DictReader(file))

        cls.patches = []
        cls.references = []

        for name in ["Healthy", "Rust", "Other"]:

            sample = next(
                row for row in samples
                if row["class_name"] == name
            )

            path = Path(sample["filepath"])

            with rasterio.open(path) as src:
                cube = src.read()[:125]

            result = cls.engine.service.predict(path)

            assert result["success"] is True

            probabilities = result["data"]["class_probabilities"]

            cls.patches.append(cube)

            cls.references.append(
                np.array([
                    probabilities[label]
                    for label in cls.engine.classes
                ])
            )

        print("\nDevice:", cls.engine.device)

    def test_single_patch_consistency(self):

        for patch, reference in zip(
            self.patches, self.references
        ):

            result = self.engine.predict(patch)

            np.testing.assert_allclose(
                result["probability_map"][:, 0, 0],
                reference,
                atol=1e-5,
                rtol=0
            )

            self.assertEqual(result["tile_count"], 1)

    def test_large_raster_consistency(self):

        cube = np.concatenate(
            self.patches, axis=2
        )

        result = self.engine.predict(cube, overlap=0)

        self.assertEqual(result["tile_count"], 3)

        self.assertEqual(
            result["class_map"].shape,
            (32, 96)
        )

        for index, reference in enumerate(self.references):

            np.testing.assert_allclose(
                result["probability_map"][
                    :, 0, index * 32
                ],
                reference,
                atol=1e-5,
                rtol=0
            )

        print("\nLarge raster:", cube.shape)
        print("Tiles:", result["tile_count"])
        print("Output:", result["class_map"].shape)
        print("Processing:", result["processing_time_ms"], "ms")

    def test_overlapping_inference(self):

        cube = np.tile(
            self.patches[0], (1, 2, 2)
        )

        result = self.engine.predict(cube, overlap=16)

        self.assertEqual(result["tile_count"], 9)

        self.assertEqual(
            result["probability_map"].shape,
            (3, 64, 64)
        )

        self.assertTrue(
            np.all(result["coverage_map"] > 0)
        )

        np.testing.assert_allclose(
            result["probability_map"].sum(axis=0),
            1.0,
            atol=1e-6
        )

    def test_irregular_raster(self):

        cube = np.tile(
            self.patches[0], (1, 3, 3)
        )[:, :75, :91]

        result = self.engine.predict(cube, overlap=0)

        self.assertEqual(
            result["class_map"].shape, (75, 91)
        )

        self.assertEqual(result["tile_count"], 9)

    def test_valid_additional_band(self):

        extra = np.full(
            (1, 32, 32), 65535, dtype=np.uint16
        )

        cube = np.concatenate(
            [self.patches[0], extra], axis=0
        )

        result = self.engine.predict(cube)

        np.testing.assert_allclose(
            result["probability_map"][:, 0, 0],
            self.references[0],
            atol=1e-5,
            rtol=0
        )

    def test_batch_consistency(self):

        cube = np.tile(
            np.concatenate(self.patches, axis=2),
            (1, 2, 1)
        )

        reference = self.engine.predict(
            cube, overlap=16, batch_size=1
        )

        for batch_size in (4, 8, 16):

            with self.subTest(batch_size=batch_size):

                result = self.engine.predict(
                    cube,
                    overlap=16,
                    batch_size=batch_size
                )

                np.testing.assert_allclose(
                    result["probability_map"],
                    reference["probability_map"],
                    atol=1e-5,
                    rtol=0
                )

                np.testing.assert_array_equal(
                    result["class_map"],
                    reference["class_map"]
                )

                np.testing.assert_array_equal(
                    result["coverage_map"],
                    reference["coverage_map"]
                )

                self.assertEqual(
                    result["tile_count"],
                    reference["tile_count"]
                )

    def test_invalid_batch_size(self):

        for batch_size in (0, -1, 17, 1.5, True):

            with self.subTest(batch_size=batch_size):

                with self.assertRaises(ValueError):

                    self.engine.predict(
                        self.patches[0],
                        batch_size=batch_size
                    )

    def test_invalid_band_count(self):

        with self.assertRaises(ValueError):
            self.engine.predict(
                np.ones((100, 32, 32), dtype=np.uint16)
            )

    def test_zero_raster(self):

        with self.assertRaises(ValueError):
            self.engine.predict(
                np.zeros((125, 32, 32), dtype=np.uint16)
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
