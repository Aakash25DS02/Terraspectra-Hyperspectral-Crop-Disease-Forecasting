import unittest

import numpy as np

from ml.inference.tiling import extract_tiles
from ml.inference.stitching import PredictionStitcher


class TestStitching(unittest.TestCase):

    def test_regular_raster(self):

        cube = np.ones((125, 128, 128), dtype=np.uint16)

        stitcher = PredictionStitcher(128, 128)

        for tile in extract_tiles(cube):
            stitcher.add(tile, [0.8, 0.1, 0.1])

        result = stitcher.finalize()

        self.assertEqual(
            result["probability_map"].shape,
            (3, 128, 128)
        )

        self.assertTrue(np.all(result["class_map"] == 0))
        self.assertTrue(np.all(result["coverage_map"] == 1))

    def test_overlap_averaging(self):

        cube = np.ones((125, 32, 48), dtype=np.uint16)

        tiles = list(extract_tiles(cube, overlap=16))

        stitcher = PredictionStitcher(32, 48)

        stitcher.add(tiles[0], [0.8, 0.1, 0.1])
        stitcher.add(tiles[1], [0.2, 0.7, 0.1])

        result = stitcher.finalize()

        np.testing.assert_allclose(
            result["probability_map"][:, 0, 20],
            [0.5, 0.4, 0.1],
            atol=1e-6
        )

        self.assertEqual(
            result["coverage_map"][0, 20], 2
        )

    def test_irregular_dimensions(self):

        cube = np.ones((125, 75, 91), dtype=np.uint16)

        stitcher = PredictionStitcher(75, 91)

        for tile in extract_tiles(cube):
            stitcher.add(tile, [0.1, 0.8, 0.1])

        result = stitcher.finalize()

        self.assertEqual(result["class_map"].shape, (75, 91))
        self.assertTrue(np.all(result["class_map"] == 1))
        self.assertTrue(np.all(result["coverage_map"] > 0))

    def test_small_raster(self):

        cube = np.ones((125, 20, 25), dtype=np.uint16)

        stitcher = PredictionStitcher(20, 25)

        for tile in extract_tiles(cube):
            stitcher.add(tile, [0.1, 0.1, 0.8])

        result = stitcher.finalize()

        self.assertEqual(result["class_map"].shape, (20, 25))
        self.assertTrue(np.all(result["class_map"] == 2))

    def test_probability_normalization(self):

        cube = np.ones((125, 64, 64), dtype=np.uint16)

        stitcher = PredictionStitcher(64, 64)

        for tile in extract_tiles(cube, overlap=16):
            stitcher.add(tile, [0.3, 0.4, 0.3])

        result = stitcher.finalize()

        np.testing.assert_allclose(
            result["probability_map"].sum(axis=0),
            1.0,
            atol=1e-6
        )

        np.testing.assert_allclose(
            result["confidence_map"],
            0.4,
            atol=1e-6
        )

    def test_incomplete_coverage(self):

        stitcher = PredictionStitcher(64, 64)

        with self.assertRaises(ValueError):
            stitcher.finalize()

    def test_invalid_probabilities(self):

        cube = np.ones((125, 32, 32), dtype=np.uint16)

        tile = next(extract_tiles(cube))

        stitcher = PredictionStitcher(32, 32)

        for probabilities in [
            [0.5, 0.5],
            [0.5, 0.5, 0.5],
            [-0.1, 0.5, 0.6],
            [np.nan, 0.5, 0.5]
        ]:
            with self.assertRaises(ValueError):
                stitcher.add(tile, probabilities)


if __name__ == "__main__":
    unittest.main(verbosity=2)
