import unittest

import numpy as np

from ml.inference.tiling import extract_tiles


class TestTiling(unittest.TestCase):

    def check_tiles(self, height, width, overlap, expected):
        cube = np.ones(
            (125, height, width),
            dtype=np.uint16
        )

        tiles = list(
            extract_tiles(cube, overlap=overlap)
        )

        self.assertEqual(len(tiles), expected)

        coverage = np.zeros(
            (height, width),
            dtype=np.int32
        )

        for tile in tiles:
            self.assertEqual(
                tile.data.shape, (125, 32, 32)
            )

            self.assertEqual(tile.data.dtype, cube.dtype)

            h = tile.valid_height
            w = tile.valid_width

            np.testing.assert_array_equal(
                tile.data[:, :h, :w],
                cube[
                    :,
                    tile.row:tile.row + h,
                    tile.col:tile.col + w
                ]
            )

            coverage[
                tile.row:tile.row + h,
                tile.col:tile.col + w
            ] += 1

        self.assertTrue(np.all(coverage > 0))

        print(
            f"\nRaster: {height}x{width} | "
            f"Overlap: {overlap} | "
            f"Tiles: {len(tiles)} | "
            "Coverage: 100%"
        )

    def test_regular_raster(self):
        self.check_tiles(128, 128, 0, 16)

    def test_overlapping_tiles(self):
        self.check_tiles(128, 128, 16, 49)

    def test_irregular_dimensions(self):
        self.check_tiles(75, 91, 0, 9)

    def test_small_raster(self):
        self.check_tiles(20, 25, 0, 1)

    def test_single_patch(self):
        self.check_tiles(32, 32, 0, 1)

    def test_invalid_bands(self):
        with self.assertRaises(ValueError):
            list(extract_tiles(np.zeros((100, 32, 32))))

    def test_invalid_overlap(self):
        with self.assertRaises(ValueError):
            list(extract_tiles(
                np.zeros((125, 32, 32)),
                overlap=32
            ))

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            list(extract_tiles(np.zeros((32, 32))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
